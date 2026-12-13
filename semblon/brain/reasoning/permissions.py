"""Granular AI permissions. Always-denied ops are not toggles."""

from __future__ import annotations

from dataclasses import dataclass, field


ALWAYS_DENIED = frozenset(
    {
        "modify_originals",
        "unrestricted_filesystem",
        "automatic_identity",
        "destructive_archive",
    }
)


@dataclass(frozen=True)
class AiPermissions:
    analyse_selected: bool = False
    read_extracted_text: bool = False
    read_media_metadata: bool = False
    access_brain_knowledge: bool = False
    analyse_related: bool = False
    background_analysis: bool = False
    persist_observations: bool = False

    def allows(self, name: str) -> bool:
        if name in ALWAYS_DENIED:
            return False
        return bool(getattr(self, name, False))

    def as_dict(self) -> dict[str, bool]:
        return {
            "analyse_selected": self.analyse_selected,
            "read_extracted_text": self.read_extracted_text,
            "read_media_metadata": self.read_media_metadata,
            "access_brain_knowledge": self.access_brain_knowledge,
            "analyse_related": self.analyse_related,
            "background_analysis": self.background_analysis,
            "persist_observations": self.persist_observations,
        }


@dataclass
class AiRuntimePolicy:
    """Session policy: mode, permissions, visibility, retrieval participation."""

    mode: str = "native"
    permissions: AiPermissions = field(default_factory=AiPermissions)
    hide_ai_knowledge: bool = False
    ai_influences_retrieval: bool = True
    authorised_endpoints: frozenset[str] = field(default_factory=frozenset)
    max_requests_per_day: int = 100
    max_tokens_per_request: int = 4096
    max_images_per_request: int = 4
    max_retries: int = 1
    max_estimated_usd_per_day: float = 5.0
    max_background_usd_per_day: float = 1.0
