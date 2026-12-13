"""Reasoning provider protocol and concrete adapters."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol

from semblon.brain.reasoning.capabilities import ReasoningCapability
from semblon.brain.reasoning.evidence_pack import EvidencePack


@dataclass(frozen=True)
class ProviderResponse:
    claims: list[dict[str, Any]]
    raw_text: str
    model_id: str
    model_version: str | None
    tokens_in: int = 0
    tokens_out: int = 0
    estimated_usd: float = 0.0


class ReasoningProvider(Protocol):
    name: str
    kind: str  # local | connected
    endpoint_host: str | None
    destination_class: str  # verified_local | authorised_remote | unknown
    capabilities: frozenset[ReasoningCapability]

    def available(self) -> bool: ...

    def interpret(self, pack: EvidencePack, *, image_bytes: bytes | None) -> ProviderResponse: ...


@dataclass
class MockReasoningProvider:
    """Deterministic provider for tests and Native-off measurement baselines."""

    name: str = "mock_reasoner"
    kind: str = "local"
    endpoint_host: str | None = None
    destination_class: str = "verified_local"
    capabilities: frozenset[ReasoningCapability] = frozenset(
        {
            ReasoningCapability.VISUAL_UNDERSTANDING,
            ReasoningCapability.OBJECT_INTERPRETATION,
            ReasoningCapability.STRUCTURED_OUTPUT,
            ReasoningCapability.CONTEXTUAL_REASONING,
        }
    )
    model_id: str = "mock-1"
    model_version: str = "1"

    def available(self) -> bool:
        return True

    def interpret(self, pack: EvidencePack, *, image_bytes: bytes | None) -> ProviderResponse:
        labels = []
        for obs in pack.native_observations:
            payload = obs.get("payload") or {}
            tags = payload.get("tags") if isinstance(payload, dict) else None
            if isinstance(tags, list):
                for tag in tags:
                    label = tag.get("label") if isinstance(tag, dict) else tag
                    if label:
                        labels.append(str(label))
        label_bit = ", ".join(labels[:5]) if labels else "unlabelled region"
        interpretation = (
            f"Possible scene involving {label_bit}."
            if pack.region is None
            else f"Object traits consistent with {label_bit}."
        )
        traits = sorted({lbl.lower() for lbl in labels if str(lbl).strip()})
        claims = [
            {
                "kind": "scene_interpretation" if pack.region is None else "object_interpretation",
                "text": interpretation,
                "traits": traits,
                "evidence_refs": [{"kind": "media", "id": pack.media_id}],
                "confidence": 0.4,
                "caveats": ["mock_provider", "unconfirmed"],
            }
        ]
        return ProviderResponse(
            claims=claims,
            raw_text=json.dumps(claims),
            model_id=self.model_id,
            model_version=self.model_version,
            tokens_in=32,
            tokens_out=64,
            estimated_usd=0.0,
        )


@dataclass
class OpenAiCompatibleProvider:
    """Connected OpenAI-compatible HTTP adapter — always via egress."""

    name: str
    endpoint_host: str
    base_url: str
    model_id: str
    api_key_slot: str
    destination_class: str = "authorised_remote"
    kind: str = "connected"
    capabilities: frozenset[ReasoningCapability] = frozenset(
        {
            ReasoningCapability.VISUAL_UNDERSTANDING,
            ReasoningCapability.OBJECT_INTERPRETATION,
            ReasoningCapability.STRUCTURED_OUTPUT,
            ReasoningCapability.CONTEXTUAL_REASONING,
            ReasoningCapability.TEXT_REASONING,
        }
    )
    model_version: str | None = None
    _available: bool = True

    def available(self) -> bool:
        return self._available

    def interpret(self, pack: EvidencePack, *, image_bytes: bytes | None) -> ProviderResponse:
        # Execution is performed by egress.dispatch_openai_compatible.
        raise RuntimeError("OpenAiCompatibleProvider.interpret must run through egress")


@dataclass
class OllamaProvider:
    """Local Ollama HTTP adapter — still routed through egress; destination_class matters."""

    name: str = "ollama"
    endpoint_host: str = "127.0.0.1"
    base_url: str = "http://127.0.0.1:11434"
    model_id: str = "llava"
    destination_class: str = "unknown"  # HTTP local is not verified non-forwarding
    kind: str = "local"
    capabilities: frozenset[ReasoningCapability] = frozenset(
        {
            ReasoningCapability.VISUAL_UNDERSTANDING,
            ReasoningCapability.OBJECT_INTERPRETATION,
            ReasoningCapability.STRUCTURED_OUTPUT,
            ReasoningCapability.CONTEXTUAL_REASONING,
        }
    )
    model_version: str | None = None
    _available: bool = False

    def available(self) -> bool:
        return self._available

    def interpret(self, pack: EvidencePack, *, image_bytes: bytes | None) -> ProviderResponse:
        raise RuntimeError("OllamaProvider.interpret must run through egress")
