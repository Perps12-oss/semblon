"""Settings for optional understanding, offscreen."""

from __future__ import annotations

import json

from PySide6.QtCore import QObject
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from semblon.brain.reasoning.lifecycle import persist_interpretation
from semblon.native_shell.host import build_shell
from semblon.store import connect, init_db
from semblon.ui_prefs import appearance_path


def _spin(app, seconds=0.4):
    import time

    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)


def test_settings_choose_mode_permissions_and_keep_the_key_out_of_the_library(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    photo = tmp_path / "a.png"
    img = QImage(80, 60, QImage.Format.Format_RGB32)
    img.fill(QColor("#885522"))
    img.save(str(photo))
    store = tmp_path / "s.sqlite"
    conn = connect(store)
    init_db(conn)
    conn.execute(
        "INSERT INTO media VALUES (?,?,?,?,?,?,?,?)",
        ("m1", "folder", str(photo), "h", 80, 60, 1, 1),
    )
    conn.execute(
        """INSERT INTO brain_observations(
             media_id, capability_id, provider_name, payload_json,
             confidence, content_hash, created_at)
           VALUES (?,?,?,?,?,?,?)""",
        ("m1", "C1", "objects", '{"tags":[{"label":"watch"}]}', 0.9, "h", "t"),
    )
    now = "t"
    conn.execute(
        """INSERT INTO brain_nodes(
             node_type, label, confidence, status, first_seen, last_seen,
             member_count, confidence_model_version, created_at, updated_at)
           VALUES ('Photo','m1',1.0,'confirmed',?,?,0,1,?,?)""",
        (now, now, now, now),
    )
    photo_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute(
        """INSERT INTO brain_nodes(
             node_type, label, confidence, status, first_seen, last_seen,
             member_count, confidence_model_version, created_at, updated_at)
           VALUES ('Tag','red mug',0.5,'candidate',?,?,0,1,?,?)""",
        (now, now, now, now),
    )
    tag_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute(
        """INSERT INTO brain_edges(
             source_node_id, target_node_id, edge_type, confidence,
             support_count, contradict_count, first_seen, last_seen,
             contradiction_state, created_at, updated_at)
           VALUES (?,?, 'HAS_TAG', 1.0, 1, 0, ?,?, 'none',?,?)""",
        (photo_id, tag_id, now, now, now, now),
    )
    persist_interpretation(
        conn,
        media_id="m1",
        capability_id="interpret_scene",
        provider_name="ollama",
        provider_kind="local",
        model_id="local",
        model_version=None,
        request_id="r1",
        input_fingerprint="fp",
        evidence_revision="rev",
        payload={"claims": [{"text": "A red mug on a table"}]},
        confidence=0.4,
    )
    conn.commit()
    conn.close()

    saved = {}

    def _store(slot, secret):
        saved["slot"] = slot
        saved["secret"] = secret

    monkeypatch.setattr("semblon.brain.reasoning.credentials.store_secret", _store)
    app = QApplication.instance() or QApplication([])
    _window, engine = build_shell(store, app=app)
    root = engine.rootObjects()[0]
    root.resize(1100, 800)
    root.show()
    _spin(app, 0.6)
    bridge = engine._semblon_bridge
    root.setProperty("settingsOpen", True)
    _spin(app, 0.4)

    native = root.findChild(QObject, "aiModeNative")
    local = root.findChild(QObject, "aiModeLocal")
    photo_toggle = root.findChild(QObject, "aiPermPhoto")
    slot = root.findChild(QObject, "aiKeySlot")
    secret = root.findChild(QObject, "aiKeyValue")
    save = root.findChild(QObject, "aiSaveKey")
    assert native is not None and local is not None
    assert photo_toggle is not None and slot is not None and secret is not None and save is not None
    assert bridge.intelligenceMode == "native"
    assert native.property("selected") is True

    bridge.setIntelligenceMode("local")
    bridge.setAiPermission("analyse_selected", True)
    _spin(app, 0.2)
    assert bridge.intelligenceMode == "local"
    assert local.property("selected") is True
    assert photo_toggle.property("selected") is True

    slot.setProperty("text", "home-slot")
    secret.setProperty("text", "super-secret-value")
    bridge.saveAiCredential(slot.property("text"), secret.property("text"))
    assert saved == {"slot": "home-slot", "secret": "super-secret-value"}
    prefs = json.loads(appearance_path(store).read_text(encoding="utf-8"))
    assert prefs["intelligence_mode"] == "local"
    assert prefs["ai_analyse_selected"] is True
    assert prefs["ai_key_slot"] == "home-slot"
    assert "super-secret-value" not in appearance_path(store).read_text(encoding="utf-8")

    secret.setProperty("text", "")
    _spin(app, 0.1)
    root.grabWindow().save("/opt/cursor/artifacts/ai-settings.png")

    root.setProperty("settingsOpen", False)
    bridge.openFocus("m1")
    bridge.setIntelligenceMode("local")
    _spin(app, 0.5)
    reading = bridge.aiPanelText
    assert "watch" in reading
    assert "red mug" in reading
    assert "A red mug on a table" in reading
    assert "Unconfirmed interpretation" in reading
    card = root.findChild(QObject, "aiReading")
    assert card is not None
    assert "red mug" in str(card.property("text"))
    root.grabWindow().save("/opt/cursor/artifacts/ai-focus-reading.png")
