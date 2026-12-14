"""Deterministic task planner — what investigation helps (not which model)."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from typing import Any

from semblon.brain.reasoning.capabilities import CAP_INTERPRET_OBJECT, CAP_INTERPRET_SCENE
from semblon.brain.reasoning.evidence_pack import (
    EvidencePack,
    EvidenceRef,
    PayloadManifest,
    ResourceBudget,
    collect_native_context,
    visible_observations,
)
from semblon.brain.reasoning.permissions import AiRuntimePolicy


@dataclass(frozen=True)
class PlanStep:
    kind: str
    detail: str


@dataclass(frozen=True)
class ReasoningPlan:
    capability_id: str
    steps: list[PlanStep]
    pack: EvidencePack
    needs_provider: bool


def plan_interpret(
    conn: sqlite3.Connection,
    media_id: str,
    policy: AiRuntimePolicy,
    *,
    region: dict[str, float] | None = None,
    request_id: str | None = None,
) -> ReasoningPlan:
    """Build an investigation plan for Focus Interpret-with-AI."""
    if policy.mode == "native":
        raise PermissionError("Native intelligence mode does not run generative AI")
    if not policy.permissions.analyse_selected:
        raise PermissionError("analyse_selected permission is off")

    include_brain = policy.permissions.access_brain_knowledge
    native, brain, contradictions, revision = collect_native_context(
        conn, media_id, include_brain=include_brain
    )
    native = visible_observations(
        native,
        text=policy.permissions.read_extracted_text,
        metadata=policy.permissions.read_media_metadata,
    )

    steps = [
        PlanStep("load_media", media_id),
        PlanStep("collect_native", f"{len(native)} native observations"),
    ]
    if include_brain:
        steps.append(PlanStep("collect_brain", f"{len(brain)} nodes, {len(contradictions)} contradictions"))
    if region:
        steps.append(PlanStep("focus_region", json_region(region)))
        capability_id = CAP_INTERPRET_OBJECT
        task_def = (
            "Interpret the selected region. Return structured traits and a short "
            "scene-safe description. Do not invent archive records or identities."
        )
    else:
        capability_id = CAP_INTERPRET_SCENE
        task_def = (
            "Interpret the photograph. Return a structured scene hypothesis and "
            "distinguishing object traits. Do not invent archive records or identities."
        )
    steps.append(PlanStep("multimodal_reason", capability_id))

    refs = [EvidenceRef(kind="media", id=media_id, revision=revision)]
    for obs in native:
        refs.append(EvidenceRef(kind="brain_observation", id=str(obs["id"])))

    manifest = PayloadManifest(
        include_image=True,
        image_scope="crop" if region else "full",
        include_ocr=policy.permissions.read_extracted_text,
        include_metadata=policy.permissions.read_media_metadata,
        include_brain_summaries=include_brain,
    )
    budget = ResourceBudget(
        max_tokens=policy.max_tokens_per_request,
        max_images=min(1, policy.max_images_per_request),
        max_retries=policy.max_retries,
        max_estimated_usd=min(0.05, policy.max_estimated_usd_per_day),
    )
    rid = request_id or str(uuid.uuid4())
    pack = EvidencePack(
        task_id="interpret",
        capability_id=capability_id,
        media_id=media_id,
        region=region,
        evidence_refs=refs,
        native_observations=list(native),
        brain_summaries=list(brain) if include_brain else [],
        human_decisions=[],
        contradictions=list(contradictions) if include_brain else [],
        permissions=policy.permissions.as_dict(),
        payload_manifest=manifest,
        task_definition=task_def,
        budget=budget,
        evidence_revision=revision,
        request_id=rid,
    )
    return ReasoningPlan(
        capability_id=capability_id,
        steps=steps,
        pack=pack,
        needs_provider=True,
    )


def json_region(region: dict[str, float]) -> str:
    return ",".join(f"{k}={region[k]:.4f}" for k in sorted(region))
