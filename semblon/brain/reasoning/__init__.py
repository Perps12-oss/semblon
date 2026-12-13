"""Optional AI cognitive layer on BRAIN (ADR 2026-12-08)."""

from __future__ import annotations

from semblon.brain.reasoning.lifecycle import (
    AUTHORITIES,
    LIFECYCLES,
    REVIEW_STATUSES,
    persist_interpretation,
    set_review_status,
)
from semblon.brain.reasoning.modes import IntelligenceMode, parse_mode
from semblon.brain.reasoning.service import InterpretResult, interpret_media
from semblon.brain.reasoning.traits import active_traits_for_media, media_ids_matching_traits

__all__ = [
    "AUTHORITIES",
    "LIFECYCLES",
    "REVIEW_STATUSES",
    "IntelligenceMode",
    "InterpretResult",
    "active_traits_for_media",
    "interpret_media",
    "media_ids_matching_traits",
    "parse_mode",
    "persist_interpretation",
    "set_review_status",
]
