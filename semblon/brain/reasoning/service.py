"""Application-facing interpret loop: plan → route → egress → validate → persist."""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from typing import Any

from semblon.brain.reasoning.cost import check_budget, record_spend
from semblon.brain.reasoning.egress import EgressBoundary, EgressError
from semblon.brain.reasoning.lifecycle import (
    list_active_for_media,
    persist_interpretation,
    record_activity,
)
from semblon.brain.reasoning.modes import IntelligenceMode, parse_mode
from semblon.brain.reasoning.permissions import AiRuntimePolicy
from semblon.brain.reasoning.evidence_pack import _table_exists, collect_native_context
from semblon.brain.reasoning.planner import plan_interpret
from semblon.brain.reasoning.providers import ReasoningProvider
from semblon.brain.reasoning.router import CapabilityRouter
from semblon.brain.reasoning.traits import active_traits_for_media, media_ids_matching_traits
from semblon.brain.reasoning.validator import validate_claims


@dataclass(frozen=True)
class InterpretResult:
    ok: bool
    observation_id: int | None
    reused: bool
    claims: list[dict[str, Any]]
    related_media: list[dict[str, Any]]
    provider_name: str | None
    request_id: str | None
    error: str | None
    activity_outcome: str


def interpret_media(
    conn: sqlite3.Connection,
    media_id: str,
    policy: AiRuntimePolicy,
    providers: list[ReasoningProvider] | None = None,
    *,
    region: dict[str, float] | None = None,
    image_bytes: bytes | None = None,
    background: bool = False,
) -> InterpretResult:
    mode = parse_mode(policy.mode)
    if mode is IntelligenceMode.NATIVE:
        return InterpretResult(
            False, None, False, [], [], None, None,
            "Native intelligence mode — generative AI is off",
            "refused_native",
        )
    if background and not policy.permissions.background_analysis:
        return InterpretResult(
            False, None, False, [], [], None, None,
            "background_analysis permission is off",
            "refused_permission",
        )
    if not policy.permissions.persist_observations and not policy.permissions.analyse_selected:
        return InterpretResult(
            False, None, False, [], [], None, None,
            "analyse_selected permission is off",
            "refused_permission",
        )

    try:
        plan = plan_interpret(conn, media_id, policy, region=region)
    except PermissionError as exc:
        return InterpretResult(
            False, None, False, [], [], None, None, str(exc), "refused_permission"
        )

    # None and [] both mean "no provider". The mock is opt-in for tests.
    provs = list(providers) if providers else []
    if not provs:
        label = "local" if mode is IntelligenceMode.LOCAL else "connected"
        message = f"No authorised {label} provider is configured."
        record_activity(
            conn,
            request_id=plan.pack.request_id,
            mode=mode.value,
            provider_name="none",
            provider_kind="none",
            endpoint_host=None,
            destination_class="none",
            capability_id=plan.capability_id,
            media_id=media_id,
            permissions=policy.permissions.as_dict(),
            egress_summary={"refused": message},
            outcome="refused_route",
            error_redacted=message,
        )
        conn.commit()
        return InterpretResult(
            False, None, False, [], [], None, plan.pack.request_id,
            message, "refused_route",
        )

    router = CapabilityRouter(provs)
    try:
        provider = router.route(
            plan.capability_id,
            mode,
            authorised_endpoints=policy.authorised_endpoints,
        )
    except (LookupError, PermissionError, ValueError) as exc:
        record_activity(
            conn,
            request_id=plan.pack.request_id,
            mode=mode.value,
            provider_name="none",
            provider_kind="none",
            endpoint_host=None,
            destination_class="none",
            capability_id=plan.capability_id,
            media_id=media_id,
            permissions=policy.permissions.as_dict(),
            egress_summary={"refused": str(exc)},
            outcome="refused_route",
            error_redacted=str(exc),
        )
        conn.commit()
        return InterpretResult(
            False, None, False, [], [], None, plan.pack.request_id, str(exc), "refused_route"
        )

    budget = check_budget(
        conn,
        provider.name,
        max_requests_per_day=policy.max_requests_per_day,
        max_estimated_usd_per_day=policy.max_estimated_usd_per_day,
        estimated_usd=0.01 if provider.kind == "connected" else 0.0,
        background=background,
        max_background_usd_per_day=policy.max_background_usd_per_day,
    )
    if not budget.allowed:
        record_activity(
            conn,
            request_id=plan.pack.request_id,
            mode=mode.value,
            provider_name=provider.name,
            provider_kind=provider.kind,
            endpoint_host=provider.endpoint_host,
            destination_class=provider.destination_class,
            capability_id=plan.capability_id,
            media_id=media_id,
            permissions=policy.permissions.as_dict(),
            egress_summary={"budget": budget.reason},
            outcome="refused_budget",
            error_redacted=budget.reason,
        )
        conn.commit()
        return InterpretResult(
            False, None, False, [], [], provider.name, plan.pack.request_id,
            budget.reason, "refused_budget",
        )

    egress = EgressBoundary(authorised_hosts=policy.authorised_endpoints)
    try:
        response = egress.dispatch(provider, plan.pack, image_bytes=image_bytes)
    except EgressError as exc:
        record_activity(
            conn,
            request_id=plan.pack.request_id,
            mode=mode.value,
            provider_name=provider.name,
            provider_kind=provider.kind,
            endpoint_host=provider.endpoint_host,
            destination_class=provider.destination_class,
            capability_id=plan.capability_id,
            media_id=media_id,
            permissions=policy.permissions.as_dict(),
            egress_summary={"error": "egress_failed"},
            outcome="egress_error",
            error_redacted=str(exc),
        )
        conn.commit()
        return InterpretResult(
            False, None, False, [], [], provider.name, plan.pack.request_id,
            str(exc), "egress_error",
        )

    validated = validate_claims(plan.pack, response.claims)
    claim_dicts = [
        {
            "kind": c.kind,
            "text": c.text,
            "traits": c.traits,
            "evidence_refs": c.evidence_refs,
            "confidence": c.confidence,
            "caveats": c.caveats,
            "refs_ok": c.refs_ok,
            "support_weight": c.support_weight,
        }
        for c in validated.claims
    ]
    if not claim_dicts:
        record_activity(
            conn,
            request_id=plan.pack.request_id,
            mode=mode.value,
            provider_name=provider.name,
            provider_kind=provider.kind,
            endpoint_host=provider.endpoint_host,
            destination_class=provider.destination_class,
            capability_id=plan.capability_id,
            media_id=media_id,
            permissions=policy.permissions.as_dict(),
            egress_summary={"rejected": validated.rejected},
            outcome="validation_failed",
            tokens_in=response.tokens_in,
            tokens_out=response.tokens_out,
            error_redacted="; ".join(validated.rejected) or "no claims",
        )
        conn.commit()
        return InterpretResult(
            False, None, False, [], [], provider.name, plan.pack.request_id,
            "validation failed: " + ("; ".join(validated.rejected) or "no claims"),
            "validation_failed",
        )

    if not policy.permissions.persist_observations:
        record_activity(
            conn,
            request_id=plan.pack.request_id,
            mode=mode.value,
            provider_name=provider.name,
            provider_kind=provider.kind,
            endpoint_host=provider.endpoint_host,
            destination_class=provider.destination_class,
            capability_id=plan.capability_id,
            media_id=media_id,
            permissions=policy.permissions.as_dict(),
            egress_summary={"ephemeral": True},
            outcome="ephemeral_ok",
            tokens_in=response.tokens_in,
            tokens_out=response.tokens_out,
            cost_estimate_usd=response.estimated_usd,
        )
        conn.commit()
        return InterpretResult(
            True, None, False, claim_dicts, [], provider.name, plan.pack.request_id,
            None, "ephemeral_ok",
        )

    deps = [("media", media_id, "subject")]
    for ref in plan.pack.evidence_refs:
        if ref.kind != "media":
            deps.append((ref.kind, ref.id, "evidence"))

    outcome = persist_interpretation(
        conn,
        media_id=media_id,
        capability_id=plan.capability_id,
        provider_name=provider.name,
        provider_kind=provider.kind,
        model_id=response.model_id,
        model_version=response.model_version,
        request_id=plan.pack.request_id,
        input_fingerprint=_fingerprint(plan.pack, image_bytes),
        evidence_revision=plan.pack.evidence_revision,
        payload={"claims": claim_dicts, "rejected": validated.rejected},
        confidence=claim_dicts[0].get("confidence"),
        region=region,
        dependency_refs=deps,
    )
    record_spend(
        conn,
        provider.name,
        tokens_in=response.tokens_in,
        tokens_out=response.tokens_out,
        images=1 if image_bytes else 0,
        estimated_usd=response.estimated_usd,
        background=background,
    )
    record_activity(
        conn,
        request_id=plan.pack.request_id,
        mode=mode.value,
        provider_name=provider.name,
        provider_kind=provider.kind,
        endpoint_host=provider.endpoint_host,
        destination_class=provider.destination_class,
        capability_id=plan.capability_id,
        media_id=media_id,
        permissions=policy.permissions.as_dict(),
        egress_summary={
            "destination_class": provider.destination_class,
            "claims": len(claim_dicts),
            "reused": outcome.reused,
        },
        outcome="persisted" if not outcome.reused else "reused",
        tokens_in=response.tokens_in,
        tokens_out=response.tokens_out,
        cost_estimate_usd=response.estimated_usd,
    )

    traits = active_traits_for_media(
        conn,
        media_id,
        ai_influences_retrieval=policy.ai_influences_retrieval,
        hide_ai_knowledge=policy.hide_ai_knowledge,
    )
    related = media_ids_matching_traits(
        conn,
        traits,
        exclude_media_id=media_id,
        ai_influences_retrieval=policy.ai_influences_retrieval,
        hide_ai_knowledge=policy.hide_ai_knowledge,
    )
    conn.commit()
    return InterpretResult(
        True,
        outcome.observation_id,
        outcome.reused,
        claim_dicts,
        related,
        provider.name,
        plan.pack.request_id,
        None,
        "persisted" if not outcome.reused else "reused",
    )


def _fingerprint(pack, image_bytes: bytes | None) -> str:
    base = pack.input_fingerprint()
    if not image_bytes:
        return base
    digest = hashlib.sha256(image_bytes).digest()
    return hashlib.sha256(base.encode("utf-8") + b"\0" + digest).hexdigest()


def focus_ai_panel(
    conn: sqlite3.Connection,
    media_id: str,
    policy: AiRuntimePolicy,
) -> dict[str, Any]:
    """Payload for Focus provenance bands."""
    active = []
    if not policy.hide_ai_knowledge:
        active = list_active_for_media(conn, media_id)
    traits = active_traits_for_media(
        conn,
        media_id,
        ai_influences_retrieval=policy.ai_influences_retrieval,
        hide_ai_knowledge=policy.hide_ai_knowledge,
    )
    related = media_ids_matching_traits(
        conn,
        traits,
        exclude_media_id=media_id,
        ai_influences_retrieval=policy.ai_influences_retrieval,
        hide_ai_knowledge=policy.hide_ai_knowledge,
    )
    native, brain, _contradictions, _revision = collect_native_context(
        conn, media_id, include_brain=True
    )
    labels: list[str] = []
    for obs in native:
        payload = obs.get("payload") or {}
        tags = payload.get("tags") if isinstance(payload, dict) else None
        if isinstance(tags, list):
            for tag in tags:
                label = tag.get("label") if isinstance(tag, dict) else tag
                if label:
                    labels.append(str(label))
    brain_lines: list[str] = []
    photo_ids = [int(node["node_id"]) for node in brain if node.get("node_id") is not None]
    if photo_ids and _table_exists(conn, "brain_edges"):
        photo_id = photo_ids[0]
        linked = conn.execute(
            """SELECT n.label
                 FROM brain_edges e
                 JOIN brain_nodes n ON n.id = e.target_node_id
                WHERE e.source_node_id = ?
                  AND n.node_type != 'Photo'
                ORDER BY n.label
                LIMIT 4""",
            (photo_id,),
        ).fetchall()
        for row in linked:
            label = row["label"]
            if label and str(label) != media_id:
                brain_lines.append(str(label))
        conflict = conn.execute(
            """SELECT COUNT(*) FROM brain_edges
                WHERE contradiction_state != 'none'
                  AND (source_node_id = ? OR target_node_id = ?)""",
            (photo_id, photo_id),
        ).fetchone()
        count = int(conflict[0] if conflict else 0)
        if count:
            brain_lines.append(f"{count} conflicting notes")
    return {
        "mode": policy.mode,
        "ai_observations": active,
        "traits": traits,
        "related_by_traits": related,
        "native_labels": labels[:8],
        "brain_lines": brain_lines[:4],
    }
