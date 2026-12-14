"""Metadata-free image payload and permission redaction."""

from __future__ import annotations

from PIL import Image

from semblon.brain.reasoning.evidence_pack import visible_observations
from semblon.brain.reasoning.image_payload import prepared_image_jpeg
from semblon.brain.reasoning.lifecycle import persist_interpretation
from semblon.brain.reasoning.permissions import AiPermissions, AiRuntimePolicy
from semblon.brain.reasoning.planner import plan_interpret
from semblon.brain.reasoning.service import focus_ai_panel
from semblon.store import connect, init_db


def test_prepared_jpeg_drops_exif_and_crops(tmp_path):
    path = tmp_path / "photo.jpg"
    image = Image.new("RGB", (40, 20), (255, 0, 0))
    for x in range(20, 40):
        for y in range(20):
            image.putpixel((x, y), (0, 0, 255))
    exif = Image.Exif()
    exif[0x010F] = "SECRET_CAMERA"
    image.save(path, format="JPEG", exif=exif)
    assert b"SECRET_CAMERA" in path.read_bytes()

    whole = prepared_image_jpeg(path)
    assert whole[:2] == b"\xff\xd8"
    assert b"SECRET_CAMERA" not in whole

    crop = prepared_image_jpeg(path, {"x": 0.5, "y": 0, "w": 0.5, "h": 1})
    with Image.open(__import__("io").BytesIO(crop)) as got:
        pixel = got.getpixel((got.size[0] // 2, got.size[1] // 2))
    assert pixel[2] > pixel[0]


def test_plan_omits_text_metadata_and_brain_when_off(tmp_path):
    store = tmp_path / "s.sqlite"
    conn = connect(store)
    init_db(conn)
    conn.execute(
        "INSERT INTO media VALUES (?,?,?,?,?,?,?,?)",
        ("m1", "folder", str(tmp_path / "m1.jpg"), "sha", 10, 10, 1, 1),
    )
    conn.execute(
        """INSERT INTO brain_observations(
             media_id, capability_id, provider_name, payload_json,
             confidence, content_hash, created_at)
           VALUES (?,?,?,?,?,?,?)""",
        (
            "m1",
            "ocr",
            "ocr",
            '{"text":"SECRET_LINE","tags":[{"label":"watch"}]}',
            0.9,
            "h",
            "t",
        ),
    )
    conn.commit()
    policy = AiRuntimePolicy(
        mode="local",
        permissions=AiPermissions(
            analyse_selected=True,
            read_extracted_text=False,
            read_media_metadata=False,
            access_brain_knowledge=False,
        ),
    )
    plan = plan_interpret(conn, "m1", policy)
    blob = __import__("json").dumps(plan.pack.to_provider_dict())
    assert "SECRET_LINE" not in blob
    assert plan.pack.brain_summaries == []
    conn.close()


def test_focus_panel_keeps_three_readings_apart(tmp_path):
    store = tmp_path / "s.sqlite"
    conn = connect(store)
    init_db(conn)
    conn.execute(
        "INSERT INTO media VALUES (?,?,?,?,?,?,?,?)",
        ("m1", "folder", str(tmp_path / "m1.jpg"), "sha", 10, 10, 1, 1),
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
    policy = AiRuntimePolicy(mode="local", permissions=AiPermissions(analyse_selected=True))
    panel = focus_ai_panel(conn, "m1", policy)
    assert panel["native_labels"] == ["watch"]
    assert panel["brain_lines"] == ["red mug"]
    assert panel["ai_observations"][0]["payload"]["claims"][0]["text"] == "A red mug on a table"
    hidden = AiRuntimePolicy(
        mode="native",
        permissions=AiPermissions(),
        hide_ai_knowledge=True,
    )
    assert focus_ai_panel(conn, "m1", hidden)["ai_observations"] == []
    conn.close()


def test_visible_observations_keep_object_tags():
    rows = visible_observations(
        [
            {
                "capability_id": "C1",
                "payload": {"tags": [{"label": "watch"}], "text": "SECRET_LINE", "path": "/secret"},
            }
        ],
        text=False,
        metadata=False,
    )
    assert rows[0]["payload"]["tags"] == [{"label": "watch"}]
    assert "text" not in rows[0]["payload"]
    assert "path" not in rows[0]["payload"]
