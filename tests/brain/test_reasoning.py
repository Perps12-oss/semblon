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


def test_forget_photo_removes_ai_observation_and_dependency(tmp_path):
    from semblon.forget import forget_files

    conn = _seed(tmp_path)
    store = tmp_path / "r.sqlite"
    path = str(tmp_path / "m1.jpg")
    try:
        conn.execute("UPDATE media SET path=? WHERE media_id='m1'", (path,))
        conn.commit()
        first = interpret_media(conn, "m1", _policy(), [MockReasoningProvider()])
        second = interpret_media(conn, "m2", _policy(), [MockReasoningProvider()])
        assert first.ok and second.ok
        assert conn.execute("SELECT COUNT(*) FROM brain_ai_dependencies").fetchone()[0] >= 2
    finally:
        conn.close()

    assert forget_files(store, [path]) == 1
    conn = connect(store)
    try:
        assert conn.execute("SELECT COUNT(*) FROM media WHERE media_id='m1'").fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM brain_ai_observations WHERE media_id='m1'"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM brain_ai_observations WHERE media_id='m2'"
        ).fetchone()[0] == 1
        assert conn.execute(
            "SELECT COUNT(*) FROM brain_ai_dependencies d JOIN brain_ai_observations o ON o.id=d.observation_id WHERE o.media_id='m1'"
        ).fetchone()[0] == 0
    finally:
        conn.close()


def test_unrelated_contradiction_does_not_change_fingerprint(tmp_path):
    from semblon.brain.reasoning.evidence_pack import collect_native_context

    conn = _seed(tmp_path)
    try:
        now = "t"
        for label in ("m1", "other-a", "other-b"):
            conn.execute(
                """INSERT INTO brain_nodes(
                     node_type, label, confidence, status, first_seen, last_seen,
                     member_count, confidence_model_version, created_at, updated_at)
                   VALUES ('Photo', ?, 1, 'confirmed', ?, ?, 0, 1, ?, ?)""",
                (label, now, now, now, now),
            )
        ids = {
            row[0]: int(row[1])
            for row in conn.execute("SELECT label, id FROM brain_nodes")
        }

        def edge(src, tgt, state):
            conn.execute(
                """INSERT INTO brain_edges(
                     source_node_id, target_node_id, edge_type, confidence,
                     support_count, contradict_count, first_seen, last_seen,
                     contradiction_state, created_at, updated_at)
                   VALUES (?, ?, 'SAME_AS', 0.2, 0, 1, ?, ?, ?, ?, ?)""",
                (ids[src], ids[tgt], now, now, state, now, now),
            )

        edge("other-a", "other-b", "contradicted")
        _, _, quiet, revision = collect_native_context(conn, "m1", include_brain=True)
        assert quiet == []
        edge("m1", "other-a", "contradicted")
        _, _, linked, changed = collect_native_context(conn, "m1", include_brain=True)
        assert [row["edge_id"] for row in linked] != []
        assert all(
            row["edge_id"] != conn.execute(
                """SELECT id FROM brain_edges
                   WHERE source_node_id=? AND target_node_id=?""",
                (ids["other-a"], ids["other-b"]),
            ).fetchone()[0]
            for row in linked
        )
        assert changed != revision
        _, _, _, same = collect_native_context(conn, "m1", include_brain=True)
        assert same == changed
    finally:
        conn.close()


def test_route_refusal_activity_survives_close(tmp_path):
    class _NoCapability:
        name = "empty"
        kind = "local"
        endpoint_host = None
        destination_class = "verified_local"
        capabilities = frozenset()

        def available(self):
            return True

        def interpret(self, pack, *, image_bytes):
            raise AssertionError("refused provider must not run")

    conn = _seed(tmp_path)
    store = tmp_path / "r.sqlite"
    try:
        result = interpret_media(conn, "m1", _policy(), [_NoCapability()])
        assert result.ok is False
        assert result.activity_outcome == "refused_route"
    finally:
        conn.close()
    conn = connect(store)
    try:
        row = conn.execute("SELECT outcome FROM brain_ai_activity").fetchone()
        assert row[0] == "refused_route"
    finally:
        conn.close()


def test_unlabelled_photos_are_not_related(tmp_path):
    conn = _seed(tmp_path)
    try:
        first = interpret_media(conn, "m1", _policy(), [MockReasoningProvider()])
        second = interpret_media(conn, "m2", _policy(), [MockReasoningProvider()])
        assert first.ok and second.ok
        assert first.claims[0]["traits"] == []
        assert first.related_media == []
        assert second.related_media == []
        assert active_traits_for_media(conn, "m1") == []
        assert media_ids_matching_traits(conn, ["unknown"], exclude_media_id="m1") == []
    finally:
        conn.close()


def test_unknown_citation_is_not_stored_as_knowledge(tmp_path):
    from semblon.brain.reasoning.providers import ProviderResponse

    class _Invented:
        name = "invented"
        kind = "local"
        endpoint_host = None
        destination_class = "verified_local"
        capabilities = MockReasoningProvider().capabilities

        def available(self):
            return True

        def interpret(self, pack, *, image_bytes):
            return ProviderResponse(
                claims=[
                    {
                        "kind": "scene_interpretation",
                        "text": "This cites a photograph that is not in the pack.",
                        "traits": ["watch"],
                        "evidence_refs": [{"kind": "media", "id": "invented-media"}],
                        "confidence": 0.9,
                        "caveats": [],
                    }
                ],
                raw_text="{}",
                model_id="invented-1",
                model_version="1",
            )

    conn = _seed(tmp_path)
    store = tmp_path / "r.sqlite"
    try:
        result = interpret_media(conn, "m1", _policy(), [_Invented()])
        assert result.ok is False
        assert result.activity_outcome == "validation_failed"
        assert result.claims == []
        assert conn.execute(
            "SELECT COUNT(*) FROM brain_ai_observations"
        ).fetchone()[0] == 0
    finally:
        conn.close()
    conn = connect(store)
    try:
        assert conn.execute("SELECT outcome FROM brain_ai_activity").fetchone()[0] == "validation_failed"
    finally:
        conn.close()


def test_connected_spend_accumulates_past_the_flat_estimate(tmp_path):
    from semblon.brain.reasoning.cost import (
        CONNECTED_REQUEST_USD,
        charge_usd,
        check_budget,
        record_spend,
    )

    assert charge_usd("connected", 0.0) == CONNECTED_REQUEST_USD
    assert charge_usd("local", 0.0) == 0.0
    conn = _seed(tmp_path)
    try:
        record_spend(
            conn,
            "openai",
            tokens_in=3,
            tokens_out=4,
            images=0,
            estimated_usd=charge_usd("connected", 0.0),
            background=True,
        )
        conn.commit()
        blocked = check_budget(
            conn,
            "openai",
            max_requests_per_day=100,
            max_estimated_usd_per_day=CONNECTED_REQUEST_USD,
            estimated_usd=charge_usd("connected"),
            background=True,
            max_background_usd_per_day=CONNECTED_REQUEST_USD,
        )
        assert blocked.allowed is False
    finally:
        conn.close()


def test_openai_adapter_reports_the_connected_estimate(monkeypatch):
    from semblon.brain.reasoning.cost import CONNECTED_REQUEST_USD
    from semblon.brain.reasoning.egress import EgressBoundary
    from semblon.brain.reasoning.evidence_pack import (
        EvidencePack,
        PayloadManifest,
        ResourceBudget,
    )
    from semblon.brain.reasoning.providers import OpenAiCompatibleProvider

    monkeypatch.setattr(
        "semblon.brain.reasoning.egress.load_secret",
        lambda slot: "sk-test",
    )
    boundary = EgressBoundary(authorised_hosts=frozenset({"api.example.test"}))

    def _fake_post(url, body, *, headers):
        return {
            "choices": [{"message": {"content": '{"claims":[]}'}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 4},
        }

    boundary._post_json = _fake_post
    provider = OpenAiCompatibleProvider(
        name="openai",
        endpoint_host="api.example.test",
        base_url="https://api.example.test/v1",
        model_id="gpt-test",
        api_key_slot="slot",
    )
    pack = EvidencePack(
        task_id="interpret",
        capability_id="R_interpret_scene",
        media_id="m1",
        region=None,
        evidence_refs=[],
        native_observations=[],
        brain_summaries=[],
        human_decisions=[],
        contradictions=[],
        permissions={},
        payload_manifest=PayloadManifest(
            include_image=False,
            image_scope="none",
            include_ocr=False,
            include_metadata=False,
            include_brain_summaries=False,
        ),
        task_definition="Interpret",
        budget=ResourceBudget(
            max_tokens=16,
            max_images=0,
            max_retries=0,
            max_estimated_usd=0.05,
        ),
        evidence_revision="rev",
        request_id="req",
    )
    response = boundary._openai_compatible(
        provider, pack, image_bytes=None, api_key_slot=None
    )
    assert response.estimated_usd == CONNECTED_REQUEST_USD
    assert response.tokens_in == 3


def test_pinned_credential_buffer_outlives_the_blob():
    import ctypes

    from semblon.brain.reasoning.credentials import _pinned_blob

    secret = b"super-secret-key"
    blob, pinned = _pinned_blob(secret)
    assert ctypes.string_at(blob.pbData, blob.cbData) == secret
    assert pinned.raw.startswith(secret)
