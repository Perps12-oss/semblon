"""Typed evidence contract for AI tasks."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class EvidenceRef:
    kind: str
    id: str
    revision: str | None = None


@dataclass(frozen=True)
class PayloadManifest:
    include_image: bool
    image_scope: str  # none | crop | full
    include_ocr: bool
    include_metadata: bool
    include_brain_summaries: bool
    byte_estimate: int = 0


@dataclass(frozen=True)
class ResourceBudget:
    max_tokens: int
    max_images: int
    max_retries: int
    max_estimated_usd: float
    wall_ms: int = 60_000


@dataclass
class EvidencePack:
    task_id: str
    capability_id: str
    media_id: str
    region: dict[str, float] | None
    evidence_refs: list[EvidenceRef]
    native_observations: list[dict[str, Any]]
    brain_summaries: list[dict[str, Any]]
    human_decisions: list[dict[str, Any]]
    contradictions: list[dict[str, Any]]
    permissions: dict[str, bool]
    payload_manifest: PayloadManifest
    task_definition: str
    budget: ResourceBudget
    evidence_revision: str
    request_id: str
    extras: dict[str, Any] = field(default_factory=dict)

    def input_fingerprint(self) -> str:
        body = {
            "capability_id": self.capability_id,
            "media_id": self.media_id,
            "region": self.region,
            "evidence_revision": self.evidence_revision,
            "task_definition": self.task_definition,
            "refs": [asdict(r) for r in self.evidence_refs],
            "read_text": bool(self.permissions.get("read_extracted_text")),
            "read_metadata": bool(self.permissions.get("read_media_metadata")),
            "read_brain": bool(self.permissions.get("access_brain_knowledge")),
            "image_scope": self.payload_manifest.image_scope,
        }
        raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def to_provider_dict(self) -> dict[str, Any]:
        """Subset a provider may see — never raw SQL or unrestricted paths."""
        return {
            "task_id": self.task_id,
            "capability_id": self.capability_id,
            "media_id": self.media_id,
            "region": self.region,
            "task_definition": self.task_definition,
            "native_observations": self.native_observations,
            "brain_summaries": self.brain_summaries,
            "human_decisions": self.human_decisions,
            "contradictions": self.contradictions,
            "evidence_refs": [asdict(r) for r in self.evidence_refs],
            "evidence_revision": self.evidence_revision,
            "budget": asdict(self.budget),
        }


_TEXT_KEYS = ("text", "ocr", "words", "lines", "transcript", "tokens")
_META_KEYS = ("exif", "metadata", "datetime", "gps", "camera", "width", "height", "path")


def visible_observations(
    observations: list[dict[str, Any]],
    *,
    text: bool,
    metadata: bool,
) -> list[dict[str, Any]]:
    """Drop text and file details the current permissions do not allow."""
    kept: list[dict[str, Any]] = []
    for obs in observations:
        cap = str(obs.get("capability_id") or "").lower()
        if not text and any(token in cap for token in ("ocr", "text")):
            continue
        if not metadata and any(token in cap for token in ("exif", "meta", "gps")):
            continue
        payload = dict(obs.get("payload") or {})
        payload.pop("path", None)
        if not text:
            for key in _TEXT_KEYS:
                payload.pop(key, None)
        if not metadata:
            for key in _META_KEYS:
                payload.pop(key, None)
        cleaned = dict(obs)
        cleaned["payload"] = payload
        kept.append(cleaned)
    return kept


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def collect_native_context(
    conn: sqlite3.Connection,
    media_id: str,
    *,
    include_brain: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], str]:
    native: list[dict[str, Any]] = []
    brain: list[dict[str, Any]] = []
    contradictions: list[dict[str, Any]] = []
    parts: list[str] = [f"media:{media_id}"]

    if _table_exists(conn, "brain_observations"):
        rows = conn.execute(
            """SELECT id, capability_id, provider_name, payload_json, confidence, created_at
               FROM brain_observations WHERE media_id=? ORDER BY id""",
            (media_id,),
        ).fetchall()
        for row in rows:
            payload = json.loads(row[3]) if row[3] else {}
            native.append(
                {
                    "id": int(row[0]),
                    "capability_id": row[1],
                    "provider_name": row[2],
                    "payload": payload,
                    "confidence": row[4],
                }
            )
            parts.append(f"nobs:{row[0]}:{row[5]}")

    if include_brain and _table_exists(conn, "brain_edges"):
        rows = conn.execute(
            """SELECT id, edge_type, confidence, contradiction_state, updated_at
               FROM brain_edges
               WHERE contradiction_state != 'none'
               ORDER BY id LIMIT 50"""
        ).fetchall()
        for row in rows:
            contradictions.append(
                {
                    "edge_id": int(row[0]),
                    "edge_type": row[1],
                    "confidence": row[2],
                    "state": row[3],
                }
            )
            parts.append(f"edge:{row[0]}:{row[4]}")

    if include_brain and _table_exists(conn, "brain_nodes"):
        # Related photo node if present
        row = conn.execute(
            """SELECT id, node_type, label, status, updated_at FROM brain_nodes
               WHERE node_type='Photo' AND label=? LIMIT 1""",
            (media_id,),
        ).fetchone()
        if row:
            brain.append(
                {
                    "node_id": int(row[0]),
                    "node_type": row[1],
                    "label": row[2],
                    "status": row[3],
                }
            )
            parts.append(f"node:{row[0]}:{row[4]}")

    revision = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return native, brain, contradictions, revision
