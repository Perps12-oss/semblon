"""Retrieval reuse of active AI traits — cumulative intelligence feedback."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

# Placeholder, not a retrieval key. Unlabelled photos must not form one group.
_NON_LINKING_TRAITS = frozenset({"unknown"})


def _linking_trait(value: object) -> str:
    token = str(value).strip().lower()
    if not token or token in _NON_LINKING_TRAITS:
        return ""
    return token


def active_traits_for_media(
    conn: sqlite3.Connection,
    media_id: str,
    *,
    ai_influences_retrieval: bool = True,
    hide_ai_knowledge: bool = False,
) -> list[str]:
    if hide_ai_knowledge or not ai_influences_retrieval:
        return []
    rows = conn.execute(
        """SELECT payload_json, review_status FROM brain_ai_observations
           WHERE media_id=? AND lifecycle='active'
             AND review_status NOT IN ('rejected')
             AND authority IN ('ai_interpretation','supported_conclusion','human_confirmed')""",
        (media_id,),
    ).fetchall()
    traits: set[str] = set()
    for payload_json, _review in rows:
        payload = json.loads(payload_json) if payload_json else {}
        for claim in payload.get("claims") or []:
            if not isinstance(claim, dict):
                continue
            if claim.get("refs_ok") is False:
                continue
            for trait in claim.get("traits") or []:
                t = _linking_trait(trait)
                if t:
                    traits.add(t)
    return sorted(traits)


def media_ids_matching_traits(
    conn: sqlite3.Connection,
    traits: list[str],
    *,
    exclude_media_id: str | None = None,
    limit: int = 50,
    ai_influences_retrieval: bool = True,
    hide_ai_knowledge: bool = False,
) -> list[dict[str, Any]]:
    """Find other media whose active AI observations share traits.

    This is the minimum cognitive feedback loop: interpretation → trait index → candidates.
    """
    if hide_ai_knowledge or not ai_influences_retrieval or not traits:
        return []
    wanted = {_linking_trait(t) for t in traits}
    wanted.discard("")
    if not wanted:
        return []
    rows = conn.execute(
        """SELECT id, media_id, payload_json FROM brain_ai_observations
           WHERE lifecycle='active' AND review_status NOT IN ('rejected')
           ORDER BY id DESC LIMIT 2000"""
    ).fetchall()
    scored: dict[str, dict[str, Any]] = {}
    for oid, media_id, payload_json in rows:
        if exclude_media_id and media_id == exclude_media_id:
            continue
        payload = json.loads(payload_json) if payload_json else {}
        found: set[str] = set()
        for claim in payload.get("claims") or []:
            if not isinstance(claim, dict):
                continue
            if claim.get("refs_ok") is False:
                continue
            for trait in claim.get("traits") or []:
                t = _linking_trait(trait)
                if t in wanted:
                    found.add(t)
        if not found:
            continue
        prev = scored.get(media_id)
        overlap = len(found)
        if prev is None or overlap > prev["overlap"]:
            scored[media_id] = {
                "media_id": media_id,
                "overlap": overlap,
                "matched_traits": sorted(found),
                "observation_id": int(oid),
            }
    ranked = sorted(scored.values(), key=lambda r: (-r["overlap"], r["media_id"]))
    return ranked[:limit]
