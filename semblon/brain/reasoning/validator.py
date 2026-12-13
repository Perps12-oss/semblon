"""Validate provider claims: schema + reference integrity. Cite ≠ proof."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from semblon.brain.reasoning.evidence_pack import EvidencePack


@dataclass(frozen=True)
class ValidatedClaim:
    kind: str
    text: str
    traits: list[str]
    evidence_refs: list[dict[str, str]]
    confidence: float | None
    caveats: list[str]
    refs_ok: bool
    support_weight: float  # 0..1 — citation alone does not imply support


@dataclass(frozen=True)
class ValidationResult:
    claims: list[ValidatedClaim]
    rejected: list[str]


def validate_claims(pack: EvidencePack, claims: list[dict[str, Any]]) -> ValidationResult:
    allowed = {(r.kind, r.id) for r in pack.evidence_refs}
    allowed.add(("media", pack.media_id))
    out: list[ValidatedClaim] = []
    rejected: list[str] = []
    for i, raw in enumerate(claims):
        kind = str(raw.get("kind") or "interpretation")
        text = str(raw.get("text") or "").strip()
        if not text:
            rejected.append(f"claim[{i}]: empty text")
            continue
        traits_raw = raw.get("traits") or []
        if not isinstance(traits_raw, list):
            rejected.append(f"claim[{i}]: traits must be a list")
            continue
        traits = [str(t).strip().lower() for t in traits_raw if str(t).strip()]
        refs_raw = raw.get("evidence_refs") or []
        refs: list[dict[str, str]] = []
        refs_ok = True
        if isinstance(refs_raw, list):
            for ref in refs_raw:
                if not isinstance(ref, dict):
                    refs_ok = False
                    continue
                rk = str(ref.get("kind") or "")
                rid = str(ref.get("id") or "")
                if (rk, rid) not in allowed:
                    refs_ok = False
                    rejected.append(f"claim[{i}]: unknown ref {rk}:{rid}")
                    continue
                refs.append({"kind": rk, "id": rid})
        else:
            refs_ok = False
            rejected.append(f"claim[{i}]: evidence_refs must be a list")
        conf = raw.get("confidence")
        confidence = float(conf) if conf is not None else None
        caveats_raw = raw.get("caveats") or []
        caveats = [str(c) for c in caveats_raw] if isinstance(caveats_raw, list) else []
        # An unknown or malformed citation is not knowledge. Drop the claim
        # so its text and traits cannot be persisted or retrieved.
        if not refs_ok:
            if not rejected or not str(rejected[-1]).startswith(f"claim[{i}]:"):
                rejected.append(f"claim[{i}]: invalid evidence refs")
            continue
        # Citation integrity is necessary but not sufficient for support.
        support = 0.25 if refs else 0.0
        if any(c in {"unconfirmed", "mock_provider"} for c in caveats):
            support = min(support, 0.2)
        out.append(
            ValidatedClaim(
                kind=kind,
                text=text,
                traits=traits,
                evidence_refs=refs,
                confidence=confidence,
                caveats=caveats,
                refs_ok=refs_ok,
                support_weight=support,
            )
        )
    return ValidationResult(claims=out, rejected=rejected)
