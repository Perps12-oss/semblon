"""Declared reasoning capabilities — separate from provider identity."""

from __future__ import annotations

from enum import Enum


class ReasoningCapability(str, Enum):
    TEXT_REASONING = "text_reasoning"
    VISUAL_UNDERSTANDING = "visual_understanding"
    MULTI_IMAGE = "multi_image"
    STRUCTURED_OUTPUT = "structured_output"
    OBJECT_INTERPRETATION = "object_interpretation"
    CONTEXTUAL_REASONING = "contextual_reasoning"
    CONTRADICTION_INVESTIGATION = "contradiction_investigation"
    RELATIONSHIP_DISCOVERY = "relationship_discovery"
    QUERY_PLANNING = "query_planning"


# Task ids used by the planner / Focus vertical.
CAP_INTERPRET_SCENE = "R_interpret_scene"
CAP_INTERPRET_OBJECT = "R_interpret_object"

TASK_CAPABILITIES: dict[str, frozenset[ReasoningCapability]] = {
    CAP_INTERPRET_SCENE: frozenset(
        {
            ReasoningCapability.VISUAL_UNDERSTANDING,
            ReasoningCapability.STRUCTURED_OUTPUT,
            ReasoningCapability.CONTEXTUAL_REASONING,
        }
    ),
    CAP_INTERPRET_OBJECT: frozenset(
        {
            ReasoningCapability.OBJECT_INTERPRETATION,
            ReasoningCapability.VISUAL_UNDERSTANDING,
            ReasoningCapability.STRUCTURED_OUTPUT,
        }
    ),
}
