"""Capability router — which authorised provider may run the planned task."""

from __future__ import annotations

from dataclasses import dataclass

from semblon.brain.reasoning.capabilities import TASK_CAPABILITIES, ReasoningCapability
from semblon.brain.reasoning.modes import IntelligenceMode
from semblon.brain.reasoning.providers import ReasoningProvider


@dataclass(frozen=True)
class RouteDecision:
    provider: ReasoningProvider
    refused_reason: str | None = None


class CapabilityRouter:
    def __init__(self, providers: list[ReasoningProvider]):
        self._providers = list(providers)

    def route(
        self,
        capability_id: str,
        mode: IntelligenceMode,
        *,
        authorised_endpoints: frozenset[str],
    ) -> ReasoningProvider:
        if mode is IntelligenceMode.NATIVE:
            raise PermissionError("Native mode has no generative provider")
        required = TASK_CAPABILITIES.get(capability_id)
        if not required:
            raise ValueError(f"unknown capability: {capability_id}")

        candidates: list[ReasoningProvider] = []
        for provider in self._providers:
            if not provider.available():
                continue
            if mode is IntelligenceMode.LOCAL and provider.kind != "local":
                continue
            if mode is IntelligenceMode.CONNECTED and provider.kind != "connected":
                continue
            if not required.issubset(provider.capabilities):
                continue
            if provider.kind == "local" and provider.destination_class != "verified_local":
                continue
            if provider.kind == "connected" and provider.destination_class != "authorised_remote":
                continue
            if provider.endpoint_host and provider.endpoint_host not in authorised_endpoints:
                continue
            candidates.append(provider)

        if not candidates:
            raise LookupError(
                f"no authorised {mode.value} provider for {capability_id}"
            )
        # Prefer structured-output capable providers already filtered; first match.
        return candidates[0]


def provider_has(provider: ReasoningProvider, cap: ReasoningCapability) -> bool:
    return cap in provider.capabilities
