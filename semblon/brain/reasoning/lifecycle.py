"""AI observation persistence, supersession, review, and removal."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

AUTHORITIES = frozenset(
    {
        "source_evidence",
        "native_observation",
        "ai_interpretation",
        "supported_conclusion",
        "human_confirmed",
    }
)
REVIEW_STATUSES = frozenset({"unreviewed", "accepted", "rejected", "contradicted"})
LIFECYCLES = frozenset({"active", "superseded", "stale", "removed"})


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class PersistOutcome:
    observation_id: int
    reused: bool
    superseded_ids: list[int]


def persist_interpretation(
    conn: sqlite3.Connection,
    *,
    media_id: str,
    capability_id: str,
    provider_name: str,
    provider_kind: str,
    model_id: str,
    model_version: str | None,
    request_id: str,
    input_fingerprint: str,
    evidence_revision: str,
    payload: dict[str, Any],
    confidence: float | None,
    region: dict[str, float] | None = None,
    dependency_refs: list[tuple[str, str, str]] | None = None,
) -> PersistOutcome:
    """Idempotent active write on (capability, provider, model, input_fingerprint)."""
    content = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    now = _now()

    existing = conn.execute(
        """SELECT id, content_hash FROM brain_ai_observations
           WHERE capability_id=? AND provider_name=? AND model_id=?
             AND input_fingerprint=? AND lifecycle='active'""",
        (capability_id, provider_name, model_id, input_fingerprint),
    ).fetchone()
    if existing is not None:
        oid = int(existing[0])
        if existing[1] == content_hash:
            return PersistOutcome(oid, reused=True, superseded_ids=[])
        # Same input, different content → supersede prior active row.
        conn.execute(
            """UPDATE brain_ai_observations
               SET lifecycle='superseded', superseded_by=NULL, updated_at=?
               WHERE id=?""",
            (now, oid),
        )
        superseded = [oid]
    else:
        superseded = []

    rx = ry = rw = rh = None
    if region:
        rx, ry, rw, rh = region.get("x"), region.get("y"), region.get("w"), region.get("h")

    cur = conn.execute(
        """INSERT INTO brain_ai_observations(
             media_id, region_x, region_y, region_w, region_h,
             capability_id, authority, review_status, lifecycle,
             provider_name, provider_kind, model_id, model_version,
             request_id, input_fingerprint, content_hash, evidence_revision,
             payload_json, confidence, superseded_by, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            media_id,
            rx,
            ry,
            rw,
            rh,
            capability_id,
            "ai_interpretation",
            "unreviewed",
            "active",
            provider_name,
            provider_kind,
            model_id,
            model_version,
            request_id,
            input_fingerprint,
            content_hash,
            evidence_revision,
            content,
            confidence,
            None,
            now,
            now,
        ),
    )
    new_id = int(cur.lastrowid)
    if superseded:
        conn.execute(
            "UPDATE brain_ai_observations SET superseded_by=? WHERE id=?",
            (new_id, superseded[0]),
        )
    for kind, dep_id, role in dependency_refs or []:
        conn.execute(
            """INSERT INTO brain_ai_dependencies(
                 observation_id, depends_on_kind, depends_on_id, role, created_at)
               VALUES (?,?,?,?,?)""",
            (new_id, kind, dep_id, role, now),
        )
    return PersistOutcome(new_id, reused=False, superseded_ids=superseded)


def set_review_status(
    conn: sqlite3.Connection,
    observation_id: int,
    review_status: str,
) -> None:
    if review_status not in REVIEW_STATUSES:
        raise ValueError(f"invalid review_status: {review_status}")
    conn.execute(
        """UPDATE brain_ai_observations
           SET review_status=?, updated_at=? WHERE id=? AND lifecycle!='removed'""",
        (review_status, _now(), observation_id),
    )


def mark_removed(conn: sqlite3.Connection, observation_id: int) -> None:
    conn.execute(
        """UPDATE brain_ai_observations
           SET lifecycle='removed', updated_at=? WHERE id=?""",
        (_now(), observation_id),
    )


def mark_stale_for_revision(
    conn: sqlite3.Connection, media_id: str, current_revision: str
) -> int:
    cur = conn.execute(
        """UPDATE brain_ai_observations
           SET lifecycle='stale', updated_at=?
           WHERE media_id=? AND lifecycle='active'
             AND evidence_revision!=?""",
        (_now(), media_id, current_revision),
    )
    return int(cur.rowcount or 0)


def record_activity(
    conn: sqlite3.Connection,
    *,
    request_id: str,
    mode: str,
    provider_name: str,
    provider_kind: str,
    endpoint_host: str | None,
    destination_class: str,
    capability_id: str,
    media_id: str | None,
    permissions: dict[str, bool],
    egress_summary: dict[str, Any],
    outcome: str,
    cost_estimate_usd: float | None = None,
    tokens_in: int | None = None,
    tokens_out: int | None = None,
    error_redacted: str | None = None,
) -> None:
    now = _now()
    conn.execute(
        """INSERT INTO brain_ai_activity(
             request_id, mode, provider_name, provider_kind, endpoint_host,
             destination_class, capability_id, media_id, permissions_json,
             egress_summary_json, cost_estimate_usd, tokens_in, tokens_out,
             outcome, error_redacted, created_at, finished_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            request_id,
            mode,
            provider_name,
            provider_kind,
            endpoint_host,
            destination_class,
            capability_id,
            media_id,
            json.dumps(permissions, separators=(",", ":")),
            json.dumps(egress_summary, separators=(",", ":")),
            cost_estimate_usd,
            tokens_in,
            tokens_out,
            outcome,
            error_redacted,
            now,
            now,
        ),
    )


def list_active_for_media(
    conn: sqlite3.Connection,
    media_id: str,
    *,
    include_rejected: bool = False,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT id, capability_id, authority, review_status, lifecycle,
                  provider_name, provider_kind, model_id, model_version,
                  payload_json, confidence, created_at
           FROM brain_ai_observations
           WHERE media_id=? AND lifecycle='active'
           ORDER BY id DESC""",
        (media_id,),
    ).fetchall()
    out: list[dict[str, Any]] = []
    for row in rows:
        if not include_rejected and row[3] == "rejected":
            continue
        out.append(
            {
                "id": int(row[0]),
                "capability_id": row[1],
                "authority": row[2],
                "review_status": row[3],
                "lifecycle": row[4],
                "provider_name": row[5],
                "provider_kind": row[6],
                "model_id": row[7],
                "model_version": row[8],
                "payload": json.loads(row[9]),
                "confidence": row[10],
                "created_at": row[11],
            }
        )
    return out
