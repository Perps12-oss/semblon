"""Application routes Focus AI to an authorised provider. The mock stays in tests."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from semblon.application import Application
from semblon.brain.reasoning.modes import IntelligenceMode
from semblon.brain.reasoning.providers import (
    OpenAiCompatibleProvider,
    OllamaProvider,
)
from semblon.brain.reasoning.registry import resolve_providers
from semblon.brain.reasoning.router import CapabilityRouter
from semblon.store import connect, init_db

_AI_ENV = (
    "SEMBLON_AI_CONFIG",
    "SEMBLON_AI_LOCAL_URL",
    "SEMBLON_AI_LOCAL_MODEL",
    "SEMBLON_AI_LOCAL_DESTINATION",
    "SEMBLON_AI_CONNECTED_URL",
    "SEMBLON_AI_CONNECTED_MODEL",
    "SEMBLON_AI_CONNECTED_SLOT",
    "SEMBLON_AI_CONNECTED_DESTINATION",
)


@pytest.fixture
def isolated_ai(monkeypatch, tmp_path):
    for name in _AI_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SEMBLON_AI_CONFIG", str(tmp_path / "absent-reasoning.json"))
    return tmp_path


def _library(tmp_path):
    store = tmp_path / "library.sqlite"
    conn = connect(store)
    init_db(conn)
    conn.execute(
        """INSERT INTO runs(run_id, started_at, software_version, pack_id,
           embedding_dim, embedding_norm, config_json, runtime_json, arch, execution)
           VALUES ('run-ai','t','0.0.1','pack',2,'l2','{}','{}','x64','native')"""
    )
    photo = tmp_path / "m1.jpg"
    _jpeg_with_camera_tag(photo)
    conn.execute(
        "INSERT INTO media VALUES (?,?,?,?,?,?,?,?)",
        ("m1", "folder", str(photo), "sha-m1", 32, 16, 1, 1),
    )
    conn.commit()
    conn.close()
    return store


def _jpeg_with_camera_tag(path):
    from PIL import Image

    image = Image.new("RGB", (32, 16), (180, 20, 20))
    exif = Image.Exif()
    exif[0x010F] = "SECRET_CAMERA"
    image.save(path, format="JPEG", exif=exif)


def _ai_rows(store):
    conn = connect(store)
    try:
        observations = conn.execute("SELECT COUNT(*) FROM brain_ai_observations").fetchone()[0]
        activity = conn.execute(
            "SELECT outcome, provider_name FROM brain_ai_activity"
        ).fetchall()
        return observations, [tuple(row) for row in activity]
    finally:
        conn.close()


def test_registry_keeps_modes_apart(tmp_path):
    path = tmp_path / "reasoning.json"
    path.write_text(
        json.dumps(
            {
                "local": {
                    "enabled": True,
                    "base_url": "http://127.0.0.1:11434",
                    "model_id": "llava",
                    "destination_class": "verified_local",
                },
                "connected": {
                    "enabled": True,
                    "base_url": "https://api.example.com/v1",
                    "model_id": "remote-model",
                    "api_key_slot": "slot",
                    "destination_class": "authorised_remote",
                },
            }
        ),
        encoding="utf-8",
    )
    local = resolve_providers("local", config_path=path, environ={})
    connected = resolve_providers("connected", config_path=path, environ={})
    assert [p.name for p in local.providers] == ["ollama"]
    assert local.endpoints == frozenset({"127.0.0.1"})
    assert [p.name for p in connected.providers] == ["openai_compatible"]
    assert connected.endpoints == frozenset({"api.example.com"})
    assert resolve_providers("native", config_path=path, environ={}).providers == ()


def test_registry_rejects_unverified_or_mislabelled_destinations(tmp_path):
    path = tmp_path / "reasoning.json"
    path.write_text(
        json.dumps(
            {
                "local": {
                    "base_url": "http://127.0.0.1:11434",
                    "model_id": "llava",
                    "destination_class": "verified_local",
                }
            }
        ),
        encoding="utf-8",
    )
    unknown = {
        "SEMBLON_AI_LOCAL_URL": "http://127.0.0.1:11434",
        "SEMBLON_AI_LOCAL_MODEL": "llava",
        "SEMBLON_AI_LOCAL_DESTINATION": "unknown",
    }
    assert resolve_providers("local", config_path=path, environ=unknown).providers == ()
    public_local = {
        "SEMBLON_AI_LOCAL_URL": "https://models.example.com",
        "SEMBLON_AI_LOCAL_MODEL": "llava",
        "SEMBLON_AI_LOCAL_DESTINATION": "verified_local",
    }
    assert resolve_providers("local", config_path=path, environ=public_local).providers == ()
    loopback_cloud = {
        "SEMBLON_AI_CONNECTED_URL": "http://127.0.0.1:11434",
        "SEMBLON_AI_CONNECTED_MODEL": "llava",
        "SEMBLON_AI_CONNECTED_SLOT": "slot",
        "SEMBLON_AI_CONNECTED_DESTINATION": "authorised_remote",
    }
    assert resolve_providers("connected", config_path=path, environ=loopback_cloud).providers == ()
    with_secret = {
        "SEMBLON_AI_CONNECTED_URL": "https://user:secret@api.example.com/v1",
        "SEMBLON_AI_CONNECTED_MODEL": "m",
        "SEMBLON_AI_CONNECTED_SLOT": "slot",
        "SEMBLON_AI_CONNECTED_DESTINATION": "authorised_remote",
    }
    assert resolve_providers("connected", config_path=path, environ=with_secret).providers == ()


def test_router_requires_verified_destination_and_allow_list():
    unverified = OllamaProvider(destination_class="unknown", _available=True)
    router = CapabilityRouter([unverified])
    with pytest.raises(LookupError):
        router.route(
            "R_interpret_scene",
            IntelligenceMode.LOCAL,
            authorised_endpoints=frozenset({"127.0.0.1", "localhost"}),
        )
    verified = OllamaProvider(destination_class="verified_local", _available=True)
    local_router = CapabilityRouter([verified])
    with pytest.raises(LookupError):
        local_router.route(
            "R_interpret_scene",
            IntelligenceMode.LOCAL,
            authorised_endpoints=frozenset(),
        )
    chosen = local_router.route(
        "R_interpret_scene",
        IntelligenceMode.LOCAL,
        authorised_endpoints=frozenset({"127.0.0.1"}),
    )
    assert chosen.name == "ollama"
    remote = OpenAiCompatibleProvider(
        name="openai_compatible",
        endpoint_host="api.example.com",
        base_url="https://api.example.com/v1",
        model_id="remote-model",
        api_key_slot="slot",
    )
    with pytest.raises(LookupError):
        CapabilityRouter([remote]).route(
            "R_interpret_scene",
            IntelligenceMode.LOCAL,
            authorised_endpoints=frozenset({"api.example.com"}),
        )


def test_application_native_refuses(isolated_ai, tmp_path):
    store = _library(tmp_path)
    result = Application(store).interpret_with_ai("m1", mode="native")
    assert result["ok"] is False
    assert result["outcome"] == "refused_native"
    assert result["provider_name"] is None
    observations, _activity = _ai_rows(store)
    assert observations == 0


def test_application_unconfigured_local_refuses(isolated_ai, tmp_path):
    store = _library(tmp_path)
    result = Application(store).interpret_with_ai("m1", mode="local")
    assert result["ok"] is False
    assert result["outcome"] == "refused_route"
    assert result["error"] == "No authorised local provider is configured."
    observations, activity = _ai_rows(store)
    assert observations == 0
    assert activity == [("refused_route", "none")]


def test_application_local_ignores_connected_configuration(isolated_ai, monkeypatch, tmp_path):
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_URL", "https://api.example.com/v1")
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_MODEL", "remote-model")
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_SLOT", "slot")
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_DESTINATION", "authorised_remote")
    store = _library(tmp_path)
    result = Application(store).interpret_with_ai("m1", mode="local")
    assert result["outcome"] == "refused_route"
    assert result["provider_name"] is None
    observations, _activity = _ai_rows(store)
    assert observations == 0


def test_application_connected_missing_key_stops_before_the_network(isolated_ai, monkeypatch, tmp_path):
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_URL", "https://example.invalid/v1")
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_MODEL", "remote-model")
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_SLOT", "semblon-test-missing-key")
    monkeypatch.setenv("SEMBLON_AI_CONNECTED_DESTINATION", "authorised_remote")
    store = _library(tmp_path)
    result = Application(store).interpret_with_ai("m1", mode="connected")
    assert result["ok"] is False
    assert result["outcome"] == "egress_error"
    assert result["provider_name"] == "openai_compatible"
    assert "API key missing" in (result["error"] or "")
    observations, activity = _ai_rows(store)
    assert observations == 0
    assert activity == [("egress_error", "openai_compatible")]


def test_application_local_calls_the_configured_endpoint(isolated_ai, monkeypatch, tmp_path):
    class _Refuse(BaseHTTPRequestHandler):
        body = b""

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            _Refuse.body = self.rfile.read(length) if length else b""
            self.send_response(404)
            self.end_headers()

        def log_message(self, fmt, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), _Refuse)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    monkeypatch.setenv("SEMBLON_AI_LOCAL_URL", f"http://127.0.0.1:{port}")
    monkeypatch.setenv("SEMBLON_AI_LOCAL_MODEL", "llava")
    monkeypatch.setenv("SEMBLON_AI_LOCAL_DESTINATION", "verified_local")
    store = _library(tmp_path)
    try:
        result = Application(store).interpret_with_ai("m1", mode="local")
    finally:
        server.shutdown()
        thread.join(timeout=5)
    assert result["ok"] is False
    assert result["outcome"] == "egress_error"
    assert result["provider_name"] == "ollama"
    assert b"SECRET_CAMERA" not in _Refuse.body
    assert b'"images"' in _Refuse.body
    observations, activity = _ai_rows(store)
    assert observations == 0
    assert activity == [("egress_error", "ollama")]
