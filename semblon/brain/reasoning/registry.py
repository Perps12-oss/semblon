"""Resolve the one provider authorised for the active intelligence mode.

Configuration lives in ``reasoning.json`` under the Semblon config directory.
``SEMBLON_AI_CONFIG`` overrides that path. Environment variables override the
file for the mode they name. API keys are not read from either place.

Local AI is a loopback endpoint whose destination class is ``verified_local``.
Connected AI is a non-loopback endpoint whose destination class is
``authorised_remote``. A configured provider of the other mode is ignored.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from semblon.brain.reasoning.credentials import config_dir
from semblon.brain.reasoning.providers import (
    OpenAiCompatibleProvider,
    OllamaProvider,
    ReasoningProvider,
)

VERIFIED_LOCAL = "verified_local"
AUTHORISED_REMOTE = "authorised_remote"
_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1"})

_LOCAL_URL = "SEMBLON_AI_LOCAL_URL"
_LOCAL_MODEL = "SEMBLON_AI_LOCAL_MODEL"
_LOCAL_DESTINATION = "SEMBLON_AI_LOCAL_DESTINATION"
_CONNECTED_URL = "SEMBLON_AI_CONNECTED_URL"
_CONNECTED_MODEL = "SEMBLON_AI_CONNECTED_MODEL"
_CONNECTED_SLOT = "SEMBLON_AI_CONNECTED_SLOT"
_CONNECTED_DESTINATION = "SEMBLON_AI_CONNECTED_DESTINATION"
_CONFIG = "SEMBLON_AI_CONFIG"


@dataclass(frozen=True)
class ResolvedProviders:
    providers: tuple[ReasoningProvider, ...]
    endpoints: frozenset[str]


def resolve_providers(
    mode: str,
    *,
    config_path: Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> ResolvedProviders:
    """Providers and allow-listed hosts for ``mode``. Native returns none."""
    key = str(mode or "native").strip().lower()
    if key == "native":
        return ResolvedProviders((), frozenset())
    env = os.environ if environ is None else environ
    file_cfg = _read_config(config_path, env)
    if key == "local":
        provider = _local_provider(env, file_cfg)
    elif key == "connected":
        provider = _connected_provider(env, file_cfg)
    else:
        provider = None
    if provider is None:
        return ResolvedProviders((), frozenset())
    host = provider.endpoint_host or ""
    endpoints = frozenset({host}) if host else frozenset()
    return ResolvedProviders((provider,), endpoints)


def _config_path(config_path: Path | None, environ: Mapping[str, str]) -> Path | None:
    if config_path is not None:
        return config_path
    override = (environ.get(_CONFIG) or "").strip()
    if override:
        return Path(override)
    return config_dir() / "reasoning.json"


def _read_config(config_path: Path | None, environ: Mapping[str, str]) -> dict:
    path = _config_path(config_path, environ)
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _local_provider(
    environ: Mapping[str, str], file_cfg: dict
) -> OllamaProvider | None:
    if (environ.get(_LOCAL_URL) or "").strip():
        spec = {
            "base_url": environ.get(_LOCAL_URL, ""),
            "model_id": environ.get(_LOCAL_MODEL, ""),
            "destination_class": environ.get(_LOCAL_DESTINATION, ""),
        }
    else:
        raw = file_cfg.get("local")
        spec = raw if isinstance(raw, dict) else None
        if spec is not None and spec.get("enabled") is False:
            return None
    if spec is None:
        return None
    host, base_url = _http_host(str(spec.get("base_url") or ""), loopback=True)
    model_id = str(spec.get("model_id") or "").strip()
    destination = str(spec.get("destination_class") or "").strip()
    if host is None or base_url is None or not model_id or destination != VERIFIED_LOCAL:
        return None
    return OllamaProvider(
        endpoint_host=host,
        base_url=base_url,
        model_id=model_id,
        destination_class=VERIFIED_LOCAL,
        _available=True,
    )


def _connected_provider(
    environ: Mapping[str, str], file_cfg: dict
) -> OpenAiCompatibleProvider | None:
    if (environ.get(_CONNECTED_URL) or "").strip():
        spec = {
            "base_url": environ.get(_CONNECTED_URL, ""),
            "model_id": environ.get(_CONNECTED_MODEL, ""),
            "api_key_slot": environ.get(_CONNECTED_SLOT, ""),
            "destination_class": environ.get(_CONNECTED_DESTINATION, ""),
        }
    else:
        raw = file_cfg.get("connected")
        spec = raw if isinstance(raw, dict) else None
        if spec is not None and spec.get("enabled") is False:
            return None
    if spec is None:
        return None
    host, base_url = _http_host(str(spec.get("base_url") or ""), loopback=False)
    model_id = str(spec.get("model_id") or "").strip()
    slot = str(spec.get("api_key_slot") or "").strip()
    destination = str(spec.get("destination_class") or "").strip()
    if (
        host is None
        or base_url is None
        or not model_id
        or not slot
        or destination != AUTHORISED_REMOTE
    ):
        return None
    return OpenAiCompatibleProvider(
        name="openai_compatible",
        endpoint_host=host,
        base_url=base_url,
        model_id=model_id,
        api_key_slot=slot,
        destination_class=AUTHORISED_REMOTE,
    )


def _http_host(url: str, *, loopback: bool) -> tuple[str | None, str | None]:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        return None, None
    if parsed.username or parsed.password:
        return None, None
    host = (parsed.hostname or "").lower()
    if not host:
        return None, None
    is_loopback = host in _LOOPBACK
    if loopback != is_loopback:
        return None, None
    return host, url.strip().rstrip("/")
