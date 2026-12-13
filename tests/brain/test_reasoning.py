"""Optional AI reasoning — schema 13, lifecycle, trait reuse (ADR 2026-12-08)."""

from __future__ import annotations

import sqlite3

from semblon.brain.reasoning.lifecycle import persist_interpretation, set_review_status
from semblon.brain.reasoning.permissions import AiPermissions, AiRuntimePolicy
from semblon.brain.reasoning.providers import MockReasoningProvider
from semblon.brain.reasoning.service import interpret_media
from semblon.brain.reasoning.traits import active_traits_for_media, media_ids_matching_traits
from semblon.store import SCHEMA_VERSION, connect, init_db


def _seed(tmp_path, media_ids=("m1", "m2")):
    store = tmp_path / "r.sqlite"
    conn = connect(store)
    init_db(conn)
    conn.execute(
        """INSERT INTO runs(run_id, started_at, software_version, pack_id,
           embedding_dim, embedding_norm, config_json, runtime_json, arch, execution)
           VALUES ('run-ai','t','0.0.1','pack',2,'l2','{}','{}','x64','native')"""
    )
    for i, mid in enumerate(media_ids):
        conn.execute(
            "INSERT INTO media VALUES (?,?,?,?,?,?,?,?)",
            (mid, "folder", str(tmp_path / f"{mid}.jpg"), f"sha-{mid}", 10, 10, i + 1, 1),
        )
    conn.commit()
    return conn


def _policy(**kwargs) -> AiRuntimePolicy:
    perms = AiPermissions(
        analyse_selected=True,
        access_brain_knowledge=True,
        persist_observations=True,
    )
    return AiRuntimePolicy(mode=kwargs.pop("mode", "local"), permissions=perms, **kwargs)


def test_schema_13_ai_tables(tmp_path):
    conn = _seed(tmp_path)
    try:
        assert SCHEMA_VERSION == "13"
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "brain_ai_observations" in tables
        assert "brain_ai_dependencies" in tables
        assert "brain_ai_activity" in tables
        assert "brain_ai_cost_ledger" in tables
        # Native uniqueness index preserved
        indexes = {
            r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")
        }
        assert "ux_brain_observations_media_cap_pack" in indexes
        assert "ux_brain_ai_obs_active_identity" in indexes
    finally:
        conn.close()


def test_native_mode_refuses(tmp_path):
    conn = _seed(tmp_path)
    try:
        result = interpret_media(conn, "m1", _policy(mode="native"), [MockReasoningProvider()])
        assert result.ok is False
        assert result.activity_outcome == "refused_native"
    finally:
        conn.close()


def test_interpret_persists_and_reuses(tmp_path):
    conn = _seed(tmp_path)
    try:
        # Seed a native observation so the mock has traits to lift.
        conn.execute(
            """INSERT INTO brain_observations(
                 media_id, region_x, region_y, region_w, region_h,
                 capability_id, provider_name, model_pack_hash,
                 payload_json, confidence, content_hash, created_at)
               VALUES ('m1',NULL,NULL,NULL,NULL,'C1','nanodet',NULL,
                 '{"tags":[{"label":"watch"}]}',0.9,'h1','t')"""
        )
        conn.commit()
        first = interpret_media(conn, "m1", _policy(), [MockReasoningProvider()])
        assert first.ok
        assert first.observation_id is not None
        assert first.reused is False
        assert first.claims
        assert "watch" in (first.claims[0].get("traits") or [])
        second = interpret_media(conn, "m1", _policy(), [MockReasoningProvider()])
        assert second.ok
        assert second.reused is True
        assert second.observation_id == first.observation_id
        row = conn.execute(
            "SELECT authority, review_status, lifecycle FROM brain_ai_observations WHERE id=?",
            (first.observation_id,),
        ).fetchone()
        assert tuple(row) == ("ai_interpretation", "unreviewed", "active")
    finally:
        conn.close()


def test_trait_retrieval_feedback(tmp_path):
    conn = _seed(tmp_path)
    try:
        for mid, label in (("m1", "watch"), ("m2", "watch")):
            conn.execute(
                """INSERT INTO brain_observations(
                     media_id, capability_id, provider_name, payload_json,
                     confidence, content_hash, created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (mid, "C1", "nanodet", f'{{"tags":[{{"label":"{label}"}}]}}', 0.9, f"h-{mid}", "t"),
            )
        conn.commit()
        a = interpret_media(conn, "m1", _policy(), [MockReasoningProvider()])
        b = interpret_media(conn, "m2", _policy(), [MockReasoningProvider()])
        assert a.ok and b.ok
        traits = active_traits_for_media(conn, "m1")
        assert "watch" in traits
        related = media_ids_matching_traits(conn, traits, exclude_media_id="m1")
        assert any(r["media_id"] == "m2" for r in related)
        # Native mode / hide excludes AI influence
        assert active_traits_for_media(conn, "m1", hide_ai_knowledge=True) == []
        assert media_ids_matching_traits(conn, traits, ai_influences_retrieval=False) == []
    finally:
        conn.close()


def test_reject_excludes_from_retrieval(tmp_path):
    conn = _seed(tmp_path)
    try:
        conn.execute(
            """INSERT INTO brain_observations(
                 media_id, capability_id, provider_name, payload_json,
                 confidence, content_hash, created_at)
               VALUES ('m1','C1','nanodet','{"tags":[{"label":"watch"}]}',0.9,'h','t')"""
        )
        conn.commit()
        result = interpret_media(conn, "m1", _policy(), [MockReasoningProvider()])
        set_review_status(conn, result.observation_id, "rejected")
        conn.commit()
        assert active_traits_for_media(conn, "m1") == []
    finally:
        conn.close()


def test_native_observation_uniqueness_untouched(tmp_path):
    conn = _seed(tmp_path)
    try:
        conn.execute(
            """INSERT INTO brain_observations(
                 media_id, capability_id, provider_name, model_pack_hash,
                 payload_json, confidence, content_hash, created_at)
               VALUES ('m1','C1','nanodet','pack','{}',0.5,'h','t')"""
        )
        conn.commit()
        with __import__("pytest").raises(sqlite3.IntegrityError):
            conn.execute(
                """INSERT INTO brain_observations(
                     media_id, capability_id, provider_name, model_pack_hash,
                     payload_json, confidence, content_hash, created_at)
                   VALUES ('m1','C1','nanodet','pack','{}',0.5,'h2','t')"""
            )
    finally:
        conn.close()


def test_idempotent_active_ai_identity(tmp_path):
    conn = _seed(tmp_path)
    try:
        first = persist_interpretation(
            conn,
            media_id="m1",
            capability_id="R_interpret_scene",
            provider_name="mock",
            provider_kind="local",
            model_id="mock-1",
            model_version="1",
            request_id="r1",
            input_fingerprint="fp1",
            evidence_revision="rev1",
            payload={"claims": [{"text": "a", "traits": ["x"]}]},
            confidence=0.4,
        )
        second = persist_interpretation(
            conn,
            media_id="m1",
            capability_id="R_interpret_scene",
            provider_name="mock",
            provider_kind="local",
            model_id="mock-1",
            model_version="1",
            request_id="r2",
            input_fingerprint="fp1",
            evidence_revision="rev1",
            payload={"claims": [{"text": "a", "traits": ["x"]}]},
            confidence=0.4,
        )
        assert second.reused and second.observation_id == first.observation_id
        # Different model → independent active observation
        other = persist_interpretation(
            conn,
            media_id="m1",
            capability_id="R_interpret_scene",
            provider_name="mock",
            provider_kind="local",
            model_id="mock-2",
            model_version="1",
            request_id="r3",
            input_fingerprint="fp1",
            evidence_revision="rev1",
            payload={"claims": [{"text": "b", "traits": ["y"]}]},
            confidence=0.4,
        )
        assert other.observation_id != first.observation_id
        n = conn.execute(
            "SELECT COUNT(*) FROM brain_ai_observations WHERE lifecycle='active'"
        ).fetchone()[0]
        assert n == 2
    finally:
        conn.close()
