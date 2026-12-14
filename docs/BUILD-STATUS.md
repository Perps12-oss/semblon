## Current branch addendum — Optional AI reasoning foundation (2026-12-08)

**Branch:** `grok/ai-reasoning-foundation` · **Schema:** **13** · **ADR:** `docs/decisions/2026-12-08-optional-ai-reasoning.md`

Optional Native / Local / Connected AI as a BRAIN cognitive extension. Native `brain_observations` uniqueness preserved. New `brain_ai_*` tables with authority / review_status / lifecycle, dependencies, activity, cost ledger. Package `semblon/brain/reasoning/` — planner, evidence pack, router, egress, permissions, cost, mock provider (tests only), trait retrieval reuse. Focus **Interpret with AI** (distinct from Lens askPhoto) via `Application.interpret_with_ai` + shell bridge. PRODUCT / PROGRAMME / MWFP / SEM-ARCH AI-1…AI-8 updated. `Application.interpret_with_ai` resolves one provider for the selected mode: Local requires `destination_class=verified_local` on a loopback host; Connected requires `destination_class=authorised_remote` on a non-loopback host and an OS-backed credential slot. An unconfigured mode refuses. There is no local-to-connected fallback and no mock on this path.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/brain/test_reasoning.py tests/test_schema.py tests/brain/test_schema_9_migration.py -q
```

**Result:** `tests/brain/test_reasoning.py` + schema migration checks — **22 passed** (targeted). Full suite not run on this pass. Mock provider only for quality claims; Connected live quality not verified.

**Provider route (2026-12-14):** `python -m pytest tests/brain/test_reasoning.py tests/brain/test_reasoning_route.py tests/test_schema.py -q` — **23 passed**. Native and an unconfigured Local mode refuse. A Connected configuration is ignored while Local is selected. A missing Connected credential stops before any request. A verified loopback endpoint is the provider that is called.

Settings exposes Native / on this computer / Connected, and toggles for the open photo, words, date and size, and existing BRAIN knowledge. The connected key is an OS credential named by slot. A configured interpret sends a metadata-free JPEG of the open photo or the drawn region. Focus lists native recognition, what Semblon knows, and an unconfirmed AI interpretation on separate lines.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/brain/test_reasoning.py tests/brain/test_reasoning_route.py tests/brain/test_reasoning_image.py tests/test_ai_settings_shell.py -q
```

**Result (2026-12-14):** **20 passed**. The open photo's camera tag is absent from the JPEG and from the local request body. Text and metadata stay out of the pack when those toggles are off. The key slot is stored in `appearance.json`; the secret is not. Focus keeps the three readings on separate lines. Native mode does not show the AI line.

## Current branch addendum — Related to this photo (2026-11-05)

**Branch:** `grok/related-to-photo` · **Schema:** **12** · **Base:** `da5b0c2` (PR #221).

**Related to this photo — implemented on the production shell.** A focused photograph opens it from More… and from Ctrl+K. The sheet reads that photo's `HAS_TAG`, `HAS_OBJECT`, `HAS_FACE`, `CO_OCCURS`, and `SAME_AS` rows. Object same/different writes one human `H-OBJ` observation, one `brain_evidence` row, and one `SAME_AS` edge. A later model rebuild keeps edges that carry `human:` evidence. People open on the existing People desk. Person decisions go through `decide` → `review_board`. No new schema, viewer, or ingest path. Detail: `docs/brain/RELATED.md`.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/brain tests/test_contact_sheet.py tests/test_shell_visible.py -q --basetemp="$env:TEMP\pytest-related-ui"
.\.venv\Scripts\python.exe -m pytest tests/test_related_shell.py tests/test_local_lens.py::test_name_this_area_leaves_the_matches -q --basetemp="$env:TEMP\pytest-related-lens"
```

**Result:** brain + contact sheet + shell visible: **120 passed, 1 skipped, 1 failed**. The failure is pre-existing `test_no_engine_words_in_anything_a_person_reads` on unchanged `SettingsBody.qml` ("indexed"). Related shell tests and `test_name_this_area_leaves_the_matches` passed.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_related_shell.py tests/test_contact_sheet.py::test_photo_view_keeps_four_actions_in_view_and_no_debug_text tests/test_contact_sheet.py::test_more_menu_opens_from_keyboard_and_the_palette_offers_the_same_actions tests/test_local_lens.py::test_name_this_area_leaves_the_matches -q --basetemp="$env:TEMP\pytest-related-shell"
```

**Result (2026-11-06):** **9 passed**. The production overlay shows the object card ("Similar object", "Possible visual match").

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_related_journey.py -q --basetemp="$env:TEMP\pytest-related-journey"
```

**Result (2026-11-06):** **1 passed** in 12.89s. One sqlite file, four shells. Same survives a new shell. Different keeps the contradiction. `link_same_as` on identical centroids adds no edge and does not clear it. Naming goes through `decide` and is still "Ada" when Related opens again. A late read of the previous photo does not replace the current one. Schema stays 12. Not run: the full default suite, or this journey on a personal photo library.

## Current branch addendum — BRAIN Inc 1–4 (2026-11-05)

**Branch:** `grok/p4-capability-manifest` · **Schema:** **12** · **Cold start:** `docs/brain/HANDOVER.md`.

**BRAIN capability router (local evidence graph) — Inc 1–4 accepted.** Schema 9–12: capabilities/benchmarks → observations/evidence → `suggested` outcome → `brain_nodes`/`brain_edges` (Tag/Photo/ObjectCluster, HAS_TAG/HAS_OBJECT). Batch ObjectCluster via in-house DBSCAN over stored region embeddings (`existing_object_dbscan`). Tag sync reconciles `HAS_TAG` per photo (`support_count=1`). Zero new inference models. Identity thresholds untouched. `suggest_floor=0.40` provisional until the 100k pilot.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/brain -q --basetemp=.pytest-tmp-brain
```

**Result:** **53 passed**. Inc 4 accepted after the tag-sync reconcile fix. Next: 100k pilot **before** Inc 5. Do not CHECK-constrain `edge_type`. Details: `docs/brain/INC4.md`, `docs/brain/HANDOVER.md`.

## Current branch addendum — Invariant hardening P4 (2026-11-05)

**Branch:** `grok/p4-capability-manifest` · **Schema was 8 before BRAIN overlay; now 12 on this branch** · **Base:** merged P0–P3 on `main`.

**P4 capability manifest — implemented (Level 2).** Three-state handshake (`available` / `unavailable` / `incompatible`) over existing probes; identity gate on `identify_face`; category early-exit distinguishes pause vs missing; preflight + Settings + non-blocking notice; identity pause does not kill OCR/objects/regions. Status: `docs/invariants/P4-COMPLETION.md`.

Focused P4 verification (Windows):

```powershell
.\.venv\Scripts\python.exe -m pytest -q `
  tests/test_p4_capability_manifest.py tests/test_preflight.py `
  tests/test_category_backfill.py tests/test_identify.py `
  --basetemp=.pytest-tmp-p4
```

**Result at land:** **77 passed**. `tools/p0/` unchanged. Thresholds and `decisions.kind` unchanged. **P5 not started.** **Same branch later gained BRAIN schema 12 — see BRAIN addendum above.**

## Current branch addendum — Invariant hardening P3 (2026-11-05)

**Branch:** `grok/p3-source-integrity` · **Schema:** 8 · **Base:** merged P0–P2 on `main`.

**P3 source integrity — implemented (Level 2).** Single-buffer read→hash→decode; no `cv2.imread` fallback after imdecode failure; ingest observe/semantic + category/reembed/detail verify library sha256 before analysis; mismatch → `source_changed` / “Changed during scan — will retry.” Status: `docs/invariants/P3-COMPLETION.md`.

Focused P3 verification (Windows):

```powershell
.\.venv\Scripts\python.exe -m pytest -q `
  tests/test_p3_source_integrity.py tests/test_ingest_workers.py `
  tests/test_category_backfill.py tests/test_reembed.py tests/test_scan_tiers.py `
  --basetemp=.pytest-tmp-p3
```

**Result at land:** **58 passed**. `tools/p0/` unchanged. Thresholds and `decisions.kind` unchanged. **Superseded for active work by P4 addendum above.**

## Current branch addendum — Invariant hardening P2 (2026-11-05)

**Branch:** `grok/p2-decision-erasure` · **Schema:** 8 · **From P1 tip:** `56990af`.

**P2 human decision preservation + ErasureIntent DB — implemented (Level 2).** People redo no longer deletes faces that carry human decisions; schema-8 BEFORE DELETE triggers + `semblon_erasure_ok` fail closed without ErasureIntent; `delete_person` / `wipe_library` present authorised intent; rule-out copy says nothing was removed. Status: `docs/invariants/P2-COMPLETION.md`.

Focused P2 verification (Windows):

```powershell
.\.venv\Scripts\python.exe -m pytest -q `
  tests/test_p2_decision_erasure.py tests/test_schema.py tests/test_identify.py `
  tests/test_reembed.py tests/test_people_identity_g1.py tests/test_face005.py `
  tests/test_critique_p0.py tests/test_live.py tests/test_category_backfill.py `
  tests/test_ship_audit.py tests/test_review.py --basetemp=.pytest-tmp-p2
```

**Result at land:** **138 passed**. `tools/p0/` unchanged. Thresholds and `decisions.kind` unchanged. **Superseded for active work by P3 addendum above.**

## Current branch addendum — Invariant hardening P1 (2026-11-05)

**Branch:** `grok/p0-invariant-evidence` · **Schema:** 7 · **Freeze base:** `50722ef`.

**P1 identity trust boundary — implemented (Level 2).** Fail-closed compare/persist; gallery load validation; durable `identify_evaluations`; re-embed invalidates stale evaluations; live retention/identify writes evaluations and never auto-assigns `person_id`; People/inbox wording distinguishes Named / Not sure / Not checked yet (machine ACCEPT ≠ named). Status: `docs/invariants/P1-COMPLETION.md`.

Focused P1 verification (Windows):

```powershell
.\.venv\Scripts\python.exe -m pytest -q `
  tests/test_identify.py tests/test_p1_i1_baseline_detectors.py tests/test_schema.py `
  tests/test_reembed.py tests/test_people_identity_g1.py tests/test_face005.py `
  tests/test_critique_p0.py tests/test_live.py
```

**Result at land:** see commit message / `P1-EVIDENCE.md` (57 passed on the P1-focused set including live). `tools/p0/` unchanged vs freeze. Thresholds and `decisions.kind` unchanged. **Superseded for active work by P2 addendum above.**

## Current branch addendum — A→B→C→D evidence lock (retrieval + match geometry + release ops)

**Branch:** `cursor/abc-then-d-fb3d`. Evidence from this checkout’s code and docs. Not Gate C / Gate L PASS. Not a PhotoDisco rebuild.

### Phase A — retrieval path (CLOSED as landed)

| ID | Proposal | Verdict | Cite |
|---|---|---|---|
| A.1 | DINOv2 region pack pin/install/hash | **DONE** | `docs/REGION-PACK.md`; `tools/fetch_region_pack.py`; `ArchiveAdapter.install_region_pack`; Settings `region_pack` |
| A.2 | Whole + patch embedding backfill | **DONE path** | `semblon/category_backfill.py` Regions door; `modality=region_patch` / `scene`; on-demand detail in `region_search` |
| A.3 | `findSimilar` / whole return hits when pack present | **DONE path** | `ShellBridge.findSimilar` / `findSimilarWhole` → `remember_and_find_region`; unavailable without pack/region is honest |
| A.4 | SigLIP required | **DEFER** | Optional BYO; kind door SKIPPED when absent (`docs/SHIP-GATES.md`) |
| A.5 | Florence-2 describe | **REFUSED** | NanoDet DONE (`docs/OBJECT-PACK.md`); Florence-2 out of ship |
| A.6 | HNSW / sqlite-vec now | **REFUSED until measured** | `ann_index.py`; `ann_justified` false |

Owner Windows still proves scored hits with a real pack; Linux CI does not download weights.

### Phase B — match geometry UI

Adapter already publishes `match_nx`… into 6-tuple strip rows (`_publish_similar_result`). This branch draws those boxes on the similar strip and Focus overlay (including preview via `matchNormFor`), and zooms toward a match **once** on `openDiscoveryHit` (`focusMatchZoomRequested`) — not on every similar refresh. SAM2/ORB not required for this exit.

### Phase C — exploration / keeps

In-session `openDiscoveryHit` / `backToDiscovery` already restores the strip without re-query. Dual sidecars stay: `{store}.visual-discovery.json` (last search) and `{store}.discoveries.json` (kept finds). This branch: atomic JSON writes; rename (inline field) / delete kept finds; Keep action on Focus; keeps panel.

### Phase D — release ops (engineering only)

`packaging/msi/SIGNING_GATE.md`, `tools/msi/gate_l_verify_packs.py` (BYO hash evidence — not L PASS), `packaging/msi/smoke-clean-vm.ps1`. No offline-bundle MSI. No bundled weights.

## Current branch addendum — 2026-10-27 (Discover categories)

**Branch:** `feat/discover-category-entry` · **Draft PR:** [#200](https://github.com/Perps12-oss/semblon/pull/200). This addendum is branch work, not merged-main or release evidence.

- The production QML root is `native_shell/qml/Table.qml`, loaded by `native_shell/host.py`; `Shell.qml` / HomeLaunchpad navigation references in older inventories are stale. See `docs/UI-EXPOSURE-MAP.md`.
- Discover exposes People, Objects, Regions and Words in photos. It reuses the existing People desk, Focus, and text/object search modes over the one archive. It does not create separate galleries or trigger a full-library scan.
- Object search depends on saved object labels and the optional NanoDet BYO pack. Words-in-photos search depends on stored OCR observations and provider availability. A menu entry is not evidence of coverage.
- Settings → Check for new photos (`ShellBridge.rescanFolder`) walks folders already recorded on library runs and adds photos that are not there yet. It does not open a folder picker and it does not set `reprocess`. It is not a category-specific scan. New photos still go through the normal ingest path.
- **Category-specific full-library backfill: implemented on this branch, not release evidence.** Entry points: `semblon.category_backfill.run_category_backfill`, `JobEngine.submit_category`, `Application.submit_category`, `ShellBridge.startCategoryScan`. Coverage is `category_coverage` (schema 6), not the shared observe tier. People writes face rows only (no `persons`, no `faces.person_id`, no clustering). Objects call NanoDet only and return unavailable when the BYO pack is missing. Regions index frame then detail. Words keeps unavailable / read failure / execution failure / empty / text distinct. Discover shows Check people / objects / regions / words plus the job note. It does not scan just because the category was opened.
- **Search states and the people desk: implemented on this branch, not release evidence.** Object and word search name an unavailable checker, an unreadable photo, a failed check, and a photo not yet checked as different facts. An empty OCR read stays `NO_RESULT`. People backfill faces with status `ok` show on the review board as unassigned; `persons` and `faces.person_id` stay empty, and a later words check does not remove them. `JobEngine` rejects a second category while one is running.
- Tests actually run here: `python3 -m pytest -q --noconftest tests/test_category_backfill.py tests/test_schema.py tests/test_scan_tiers.py tests/test_discover_categories.py tests/test_observers.py tests/test_production.py` → **69 passed**. Full suite was not run (no PySide6, no onnxruntime). A real archive with the face, NanoDet, DINOv2 and OCR packs was not run.

# Semblon build status — completion programme tracker

**Authority:** this file is the single completion tracker for the 12-issue programme.  
**Architecture ledger:** `docs/COMPLETION-MATRIX.md` (closed migration / capability ledger).  
**Product contract:** `docs/PRODUCT.md` (vision fixed; this file does not amend it).  
**Roadmap sequence:** `docs/ROADMAP.md` (milestones only; not a second status SoT).

| Field | Value |
|---|---|
| Evidence date | 2026-10-25. PERF-6 harness shipped; tip `2db9af1`. Linux lab agreement is not a performance win. Measured owner photographic A/B **BLOCKED** (no SKY placement from this cloud run) / **PENDING** owner local run. Production `embed_bgr` untouched. |
| Branch | `cursor/native-face-inference-perf-9497` (PERF-6 harness) · PR [#188](https://github.com/Perps12-oss/semblon/pull/188) |
| Parent HEAD | `2db9af19e2f20a6c7e401c26542a6dd4356002d8` |
| Working tree at evidence | Owner ARM64 orchestrator + PowerShell runner; lab evidence retained; `owner-arm64-decision.json` **absent** — no invented native timings |

## Behaviour landed — Contact Sheet / Light Table

The shell is now one Roll with a film-edge time scrubber, a four-verb Light Table, a Ctrl+K palette, a loupe for "find a detail", and a People table. Design: `docs/UX-CONTACT-SHEET.md`. Backend additions are small bridge slots only; engine, schema and identity thresholds are unchanged.

## Behaviour landed — Temporal navigation strip (Phase 1)

The right-edge strip is chronological, not density-as-distance. Calendar years keep uniform time (empty years remain visible gaps without becoming destinations). The Roll Flickable owns navigate / redirect / cancel animation. Geometry lives in `semblon/native_shell/temporal_geometry.py` (`time_for_offset`, `offset_for_year`). Interaction is Idle → Armed → Tracking → Settling with a destination year pill and a frozen viewport segment during drag. Undated media stay a terminal section with a separate indicator. Schema and identity thresholds are unchanged.

Phase 2 (**landed** on this branch): intelligent photographic ribbon + hybrid temporal magnification. Chronological scale stays independent of density; density changes representation only. Capped deterministic representatives (`semblon/native_shell/temporal_ribbon.py`); idle year colour cells from thumb-cache peeks; local hover magnification year → month → day (hover never moves `contentY`; other years' calendar positions stay put); contextual preview panel with ≤4 representative photographs from existing thumb caches; click navigates to the period under the lens; drag keeps Phase 1 scrub. Acceptance: 10k July+August photographs → two coherent month cells, not 10k marks (`tests/test_temporal_ribbon.py`). Lens hover invariant: `tests/test_temporal_lens.py`. Spec: `docs/UX-CONTACT-SHEET.md`.

Phase 3 (**production**): precision temporal loupe — destination feedback during drag/settle (resolved year, photo count, empty-year context, full-archive vertical jump indicator, optional ≤4 cache-only thumbs). `loupe_enabled` / `ShellBridge.loupeEnabled` defaults **true**; `setLoupeEnabled(false)` restores the destination pill and Phase 1/2 click-nav. Gutter HOVER = year+count only; ribbon hover = Phase 2 lens (spatial exclusivity, no modifier). Magnified month/day clicks still navigate; bare year-click is a no-op (year jumps use drag). Undated drag shows “Undated” and release does not commit; Escape cancels. Keyboard ↑/↓/Home/End step among populated years. Empty-year copy predicts the same detent `commitDestination` / `Roll.navConsumedYear` consume (`YYYY is empty — will jump to ZZZZ`). Jump marks use Phase 1 canonical chronology only; Phase 2 density silhouette is decoration on that axis. Cache-only thumbs (`cs/`) prefer 96 and fall back to 384 on disk; tiles hide until Ready. Implementation: `qml/TemporalLoupe.qml`, `qml/Scrubber.qml`, Theme loupe tokens, `read_cached_thumb_any_tier`. Acceptance: `tests/test_temporal_loupe.py`. Owner-machine gates: Windows RTL placement, OS Reduce Motion, large-archive manual scrub.

Linux check: `xvfb-run -a .venv/bin/python -m pytest -q tests/test_temporal_loupe.py tests/test_temporal_navigation.py tests/test_temporal_lens.py tests/test_temporal_nav_audit.py tests/test_temporal_geometry.py tests/test_thumb_cache.py tests/test_temporal_ribbon.py` → **72 passed** (Phase 3 production + Phase 1/2 temporal regressions).

Navigation spike (content-owned): distant year, ~8k-photo year, in-flight redirect, and cancel all measured against actual `contentY` — redirect required stop-before-retarget so a finishing animation could not observe the new destination; after that fix, redirect and cancel hold.

Linux check on this branch: `xvfb-run -a .venv/bin/python -m pytest -q tests/test_temporal_geometry.py tests/test_temporal_navigation.py tests/test_roll_sections.py tests/test_contact_sheet.py tests/test_native_shell.py` → **111 passed, 1 skipped**.

Audit follow-up (Phase 1): undated terminal zone moved **outside** the dated calendar track (no 8% compression of year positions); Settling unfreezes the viewport segment and samples actual visible media day keys; archive mutation during Armed/Tracking/Settling aborts; wheel over the strip scrolls content without arming drag; RTL uses application layout direction. Verification: `xvfb-run -a .venv/bin/python -m pytest -q tests/test_temporal_geometry.py tests/test_temporal_nav_audit.py tests/test_temporal_navigation.py tests/test_roll_sections.py tests/test_contact_sheet.py tests/test_native_shell.py` → **123 passed, 1 skipped**. Windows archive manual acceptance and live OS Reduce Motion preference remain owner-machine checks.

## Behaviour landed — Safelight Desk

The production shell is still the only GUI (`semblon shell`). Home is a first-arrival desk: one promise, **Add a folder**, three steps, then Library, Visual discovery, and People. Everyday labels no longer name engines, packs, or search internals. A notice banner separates a failure, a missing extra, and work in progress, and says the original files were not changed. Identity thresholds, schema, and face comparison were not edited. Plan: `docs/ux-overhaul-plan.md`.

Linux check on this branch, 2026-10-24: `xvfb-run -a .venv/bin/python -m pytest -q` → **988 passed, 7 skipped**.

## Behaviour landed — Hybrid visual discovery (partial)

- Indexing runs the whole-picture pass for every photo first (`frame`), then the fine-detail pass (`detail`, `TIER_DETAIL`). Photos are searchable after the first pass. Both passes resume from `work_items.tier_done_mask`. Legacy full-depth rows count as detailed.
- Searches report coverage (`scan_tiers.semantic_coverage`, `coverage_note`) so unprepared photos are never silently excluded.
- `perf_evidence` writes timings only (no names, paths or queries) to `perf-evidence.jsonl`; `SEMBLON_PERF=0` disables it.
- The 15-piece baseline, identity thresholds and schema are unchanged.
- **On-demand detail (`semblon/detail_priority.py`, `region_search.promote_for_search` / `_refine_with_detail`):** a region search first answers from what exists (the first result), then promotes up to 8 promising photos that lack fine detail, from two doors: the best whole-picture matches (shortlist of 64) and the best colour matches among photos not prepared at all. It rescans only if something finished, and emits a `detailed` phase. Work runs on the interactive lane (background encodes yield), is cancellable, is claimed per photo so a search and the background pass never encode the same photo at once, and is stamped in `tier_done_mask` so it survives a restart. Failed encodes are not stamped. Searches over partly prepared libraries still say so (coverage note).
- **Benchmark (`tools/bench_hybrid.py`, run once, 2026-10, Windows ARM64 machine, x64 Python 3.12 under emulation, ONNX CPU only):** 40 stock photos plus 10 re-encoded copies (50 photos), 10 queries (a quarter-size crop of an original; the answer is its copy; P@5 is capped at 0.2). Each strategy ran in fresh processes; cold = first pass over the queries, warm = repeat.

| | A Exhaustive | B On demand | C Hybrid |
|---|---|---|---|
| Preparation before searching | 249 s | 0 s | 32 s (a second run: 71 s) |
| Recall@5 cold / warm | 1.0 / 1.0 | 0.6 / 0.6 | 1.0 / 1.0 |
| Precision@5 cold / warm | 0.20 / 0.20 | 0.15 / 0.13 | 0.20-0.22 / 0.20 |
| Time to first result (median, cold) | 4.4 s | 8.8 s | 1.1-1.2 s |
| Search completion (median, cold) | 4.4 s | 8.8 s | 17.5-25 s |
| Photos with fine detail after the 20 searches | 100% | 32% | 62% / 38% (two runs) |
| Peak memory (search / prep) | 557 / 538 MB | 691 / 53 MB | 1.07-1.10 GB / 272 MB |

  - Hybrid reaches a usable first answer about 4x sooner than exhaustive and is ready to search 8x (or 3.5x in the slower run) sooner, with the same recall here. Exhaustive had the fastest complete answers. Hybrid's complete answer is slower because each search blocks on promoting up to 8 photos and then repeats the full search. That cost was not a measured per-photo figure on the ARM64 machine.
  - **Linux x64 check, 2026-10-25, not the ARM64 machine** (Python 3.11, ONNX Runtime 1.30 CPU, 2 cores). Corpus: Kodak PhotoCD, 24 originals plus 8 recompressed smaller brighter copies (32 stills), 8 quarter-size crops, seed 7. Not the earlier 50-stock run and not an owner archive. `tools/bench_hybrid.py` on `a1fbe16`:

    | | A Exhaustive | B On demand | C Hybrid |
    |---|---|---|---|
    | Preparation | 36.0 s | 0 s | 3.8 s |
    | Recall@5 cold / warm | 1.0 / 1.0 | 0.5 / 0.5 | 1.0 / 1.0 |
    | Recall@5 before any extra detail | 1.0 | 0.5 | 1.0 |
    | Precision@5 cold | 0.20 | 0.15 | 0.20 |
    | First result, median, cold | 81 ms | 1344 ms | 98 ms |
    | Complete, median, cold | 81 ms | 1344 ms | 7592 ms |
    | Complete, median, warm | 70 ms | 168 ms | 120 ms |

    Hybrid cold phase sums for the 32 promotions: ONNX 27890 ms, persist 1278 ms, tensor 649 ms, decode 279 ms, embed 237 ms, proposals 46 ms, windows 1 ms, lane wait 0.1 ms. The time is the forward, not the queue and not the commit. About 870 ms of ONNX per promoted photo on this machine. The old "~3 s per photo" sentence does not describe this run.
  - On this corpus every hybrid hit was already in the first five before promotion (`hit_before_detail` 1.0). Detail added no top-five hit. Batch size 0 / 1 / 4 / 8 all kept Recall@5 at 1.0, with cold complete medians 32 ms / 1189 ms / 4205 ms / 7285 ms. That does **not** justify changing the batch of 8: these crops are large, and a small object is not in the set. The 15-piece grid stays.
  - Rescoring after every promoted photo, versus one rescore at the end: same Recall@5 (1.0) and the same ONNX time (~28 s). Ranking time was 8329 ms across 32 rescans versus 1260 ms across 4. The shell therefore keeps one rescore at the end. The first result is still published before that rescore. The per-photo hook remains for measurement and is not on the shell path.
  - Writer lock: during a 1189 ms detail forward, another thread took `writer_lock` in 0.02 ms. A second promotion of the same photo while the first was running was refused (`busy` 1, `duplicates_avoided` 1). After the commit, a repeat was `already_done` and the detail bit was set. Inference is outside the lock. The commit stays inside it.
  - Cancellation is not under 200 ms once a forward has started. Cancelling during one detail encode returned 550 ms after the flag, with nothing stamped. Cancelling before the forward, while a background detail pass was in progress, returned in 30 ms, also with nothing stamped. `session.run` is not interrupted. The bench's own background section did not measure contention: its idle searches had already detailed the library, so the following enrichment had nothing left to do.
  - On demand alone (B) lost recall (0.5 here, 0.6 on the earlier stock run): only the colour door can reach unprepared photos. Whole-picture indexing remains the path that kept recall.
  - Background enrichment (hybrid, run against a library with no detail yet): finished 98% of photos in 174 s (one photo stayed undetailed; not investigated). Searches during it took a median 25 s versus 15 s idle (1.6x slower), so background work yields only partly. Cancel latency was not measured (enrichment finished first). In-process duplicate avoidance counted 0 collisions in the benchmark; it is covered by unit tests, not demonstrated by the benchmark.
  - Run-to-run spread was large on this machine (hybrid prep 32 s versus 71 s). Treat these numbers as indicative.
- **Small-object recall, Linux x64, 2026-10-25, not Windows and not ARM64** (`tools/bench_small_object.py`, `docs/SMALL-OBJECT-RECALL.md`, raw `docs/evidence/small-object-recall.json`). Synthetic corpus only: 26 generated pictures, 20 labelled queries, seed `20261025`, checksum `9d904972…6307b`. No owner photographs. Same A/B/C calls as `bench_hybrid.py`. Grid and batch 8 were not changed. Three reps; recall did not move. Set Recall@5 (hits among every other picture of the same sprite, not "the one copy is in the top 5"): exhaustive 0.271, hybrid cold 0.229 before this query's promotion and 0.243 after, hybrid warm 0.271 once the cold pass had detailed all 26 photos, on demand 0.000. Very small (under 0.1% of the frame, three queries) is Recall@5 0 on every strategy, including after a 24 s full detail ingest, because the patch shortlist is empty and promotion never starts. One small clean medallion (`q-p02`, 37×37) is empty on hybrid and 0.429 on exhaustive: detail can rank it, and hybrid will not promote it. Promotion added a top-5 hit on 2 of 20 queries, both already had a hit, at about 8 s each; ONNX was ~21 s for 26 promotions (~817–848 ms each). The median hybrid complete time (~100 ms) is the median of queries that did not promote. Dev-only batches 0 and 1 added no recall; batch 4 knocked a true picture out of one top 5. Batch 8 stays. The 15-piece grid stays and is not adequate for the very-small band. This set is too small, and too synthetic, to say what a real library would do.
- **Remaining limitations:** the ARM64 numbers above are still one run on 50 stock photos, emulated x64. The Linux Kodak numbers are a different corpus (32 stills, quarter crops) and are not a replacement for that run or for an owner archive. Photos with no whole-picture pass can only be found via the colour door or the coverage disclosure; on the synthetic small-object set that door returned nothing. The promotion batch is still 8. Shrinking it kept recall on the Kodak crops and lost recall on the small-object dev pass, so it stays. An in-flight ONNX call still runs to completion. The 15-piece baseline was not reduced; the small-object run shows it still misses objects under about 0.1% of the frame. **Native ARM64 performance is unverified** (see `docs/PERF-P1-ARM64.md`). Windows cancellation and UI responsiveness on the owner machine have not been measured here. The small-object cancel probe ran after the library was already detailed, so it did not measure an in-flight forward.
- **Lena agreement (do not lower 0.98):** with the pinned 2023mar YuNet and SFace, the same aligned crop embedded by OpenCV `FaceRecognizerSF` and by the experimental ORT path is cosine 1.0 (raw max abs about 3e-6). The same landmarks through `alignCrop` and `align_crop` are cosine 1.0. The same 640 blob through YuNet agrees between ORT and OpenCV DNN to about 1e-5. End to end is about 0.918. Swapping only the ORT landmarks into the OpenCV aligner and recogniser reproduces that number: OpenCV runs the fixed 2023 graph at the view size (Lena 512, 4096 anchors) while standalone ORT is locked to the exported 640 input and letterboxes. Boxes still overlap (IoU about 0.96). The dynamic 2026may graph is end-to-end cosine 1.0. The test keeps 0.98 on a shared crop, and end to end only when `det_fixed_hw` is None. A fixed 640 graph must still be the same face (IoU ≥ 0.90) and the cosine gap must be the landmarks alone. Not wired into ingest.
- **Shutdown abort:** the full Linux suite was printing its pass count and then aborting (`bool_dealloc: deallocating True or False`, exit 134) during GC in `Py_FinalizeEx`. Half the files, and each quarter of the aborting half, exited 0. It is not the Lena assertion. Cause: PySide 6.12 `SignalInstance.emit` drops one reference to `True` on every Python emit (no-arg, int, str, and bool; `False` is not the value being dropped; QML signals do not do it). The suite holds enough other references that the count hits zero only while the interpreter is finalising. `semblon.native_shell.signal_guard` puts the reference back, and only while a probe still sees the drop. After that guard, two full-suite processes exited 0: 1147 passed, 3 skipped (PowerShell installer, Windows peak RSS, `SEMBLON_VISIBLE_SHELL`). The emit repro exits 0 three times under `tests/test_signal_emit_guard.py`.

## Status vocabulary

| Status | Meaning |
|---|---|
| NOT STARTED | No verified implementation |
| IN PROGRESS | Work exists; acceptance unmet |
| BLOCKED | Named external decision, dependency, or environment prevents completion |
| IMPLEMENTED | Code/config exists; verification incomplete |
| VERIFIED | All defined acceptance criteria pass with recorded evidence |
| DEFERRED | Explicit documented product decision excludes the item from this release |
| OUT OF SHIP | Same finish: an accepted decision, or the schema freeze, excludes the item. Not an open task. |

## Gates

| Gate | Meaning | Status |
|---|---|---|
| A — Core product | Archive continuity, Similar honesty, context where metadata permits | **VERIFIED** (offscreen production shell + unit). Visible desktop `SEMBLON_VISIBLE_SHELL=1` not required for these acceptance criteria; optional residual. |
| B — Engineering baseline | Supported CI on the current workflow | **GREEN on this commit** `558cbb212bfacd27dc63ce27637ca0a97124e784`. Both `ci / test` jobs succeeded: [run 40122825488](https://github.com/Perps12-oss/semblon/actions/runs/40122825488/job/120957878614) and [run 40122814924](https://github.com/Perps12-oss/semblon/actions/runs/40122814924/job/120957843502). Devin Review succeeded on the same pull request. Linux `xvfb-run -a .venv/bin/python -m pytest -q` → exit 0, **988 passed, 7 skipped**. That commit is on `main` via merge `db6d9ad` (PR #184). The merge is not a release. The 2026-10-23 cost cut still means Actions ran Windows Python 3.12 only; Ubuntu, 3.11, 3.13, 3.14, the lock compile, and `pip-audit` were not those jobs. |
| C — Release | Offline clean install + intended assets + **signed** installer | **BLOCKED** on the certificate. Weights are bring-your-own (`docs/decisions/2026-10-16-identity-engine-redistribution.md`). Unsigned MSI is not Gate C. Owner steps: `docs/SHIP-GATES.md`. |

## Dual verdict

| Verdict | Value |
|---|---|
| **1. Product and engineering completion** | **NOT COMPLETE** — Gate A verified. Gate B is green on commit `558cbb2`, which is on `main` via PR #184. That merge is not a release. Gate C is not signed. Confirmatory precision, Q/L/I/P, ARM64 OpenCV load, and whole-machine stress are not PASS. |
| **2. Release readiness** | **NOT READY** — Gate C signed MSI smoke has not been run. Weights stay bring-your-own. |
| **3. This roadmap pass (milestones 1–3)** | **COMPLETE** — acceptance evidenced (prior Gate A pass) |

Out of ship by an existing decision or by the schema freeze: **02** encryption, **08** product screen capture, albums (not a product workflow; no new table). See `docs/SHIP-GATES.md`.

## Twelve-item programme

| ID | Priority | Status | Evidence / remaining |
|---|---|---|---|
| 01 Win crash / Python matrix | P0 | **GREEN on this commit** for the current `ci / test` job | Windows Python 3.12 `test` succeeded twice on `558cbb212bfacd27dc63ce27637ca0a97124e784` (the two job URLs under Gate B). Not the 3.11–3.14 × Ubuntu matrix. On `main` via PR #184. Not a release. |
| 02 Encrypted store | P2 | OUT OF SHIP | `docs/decisions/2026-10-16-store-encryption-deferred.md` lines 7–9. Plaintext store. Do not claim SQLCipher or DPAPI. |
| 03 Signed offline MSI | P1 | IMPLEMENTED (eng) / BLOCKED (cert) | `tools/msi/build-msi.ps1` + `.github/workflows/msi-release.yml` (WiX v4/v5 via `dotnet tool wix`). Signs only when `CODE_SIGNING_PFX_*` secrets set; unsigned upload is engineering-only. |
| 04 Identity engine / pack | P0 | **IMPLEMENTED** (YuNet+SFace runtime) / **BLOCKED** (L redistribute, Q Semblon eval, P native ARM64) | Production path still OpenCV DNN. Lab ORT adapter (`semblon/experimental/inference`) runs the **same** ONNX files; Linux proxy identity-safety **PASS** (P/R 1.0, mean cosine ≈1.0). Native Windows ARM64 speed not claimed. See `docs/PERF-INFERENCE-BACKENDS.md`. Gates: L OPEN, Q OPEN (provisional eps=0.45), I partial, P partial. PRODUCT.md FaceKit wording unchanged. |
| 05 Hashed dependency lock | P1 | IMPLEMENTED | `requirements.lock.txt` is present. The green `ci / test` jobs on this commit do not run the lock compile. Not PASS. |
| 06 FaceKit owner workflow | P1 | IMPLEMENTED / BLOCKED (run) | `tools/facekit_owner_evidence.py` + `.github/workflows/facekit-owner.yml` + `docs/FACEKIT-OWNER.md`. No owner pack on this machine — evidence JSON not PASS. |
| 07 Retired Tk / review.html / spike | P1 | IMPLEMENTED | Unchanged. |
| 08 Screen-capture privacy | P1 | OUT OF SHIP | `docs/decisions/2026-10-16-screen-capture-deferred.md` lines 7–9. Lab capture only. |
| 09 Visual-memory search | P0 | **CLOSED** for the synthetic rank bar. Precision is not PASS. | `docs/evidence/lens-retrieval-eval.json`: `status` **PASS** (line 2), `counts.passed` **5** (line 319), `precision` **null** (line 6), kind door **SKIPPED** (lines 65, 126, 187, 247, 308), `ann_justified` **false** (line 326). SigLIP is not installed. ANN is out of ship. Photographic milestone 2 stays the separate verified set. |
| 10 Archive continuity | P0 | **VERIFIED** | Missing Focus notice; ingest rename reconnect; copy/basename safety; Gate A journey on Unicode folder. |
| 11 Contextual discovery | P1 | **VERIFIED** | `openFocusInContext` day scope includes same-day neighbours and excludes other days; missing-date honest. |
| 12 Unified experience + docs | P0/P1 | **VERIFIED** (milestones 1–4). Milestone 7 synthetic bar closed. | Gate A journey. Milestone 4 keep-a-discovery is verified. Gate B is green on this commit. Gate C is not PASS. |

## Behaviour landed this blocker-resolution pass

1. CI: matrix job renamed `test-matrix`; aggregate job `name: test` with `if: always()` fails closed on matrix result.
2. Clean Python 3.14 venv evidence under `docs/evidence/clean-314-*` (nonshell + shell after Essentials QML fix).
3. Shell.qml: removed `import QtMultimedia` / MediaPlayer stubs so Essentials-only installs load.
4. FaceKit owner evidence helper + workflow_dispatch job (no download).
5. buffalo_l: explicit BYO / no redistribution decision (keep FaceKit; do not swap engines).
6. MSI release workflow: optional Authenticode via secrets; unsigned when absent.

## Verification log — PERF-6 harness (2026-10-25)

| Item | Result |
|---|---|
| Tip commit | `2db9af19e2f20a6c7e401c26542a6dd4356002d8` |
| `ci / test` on tip | **GREEN** — push [40184732258](https://github.com/Perps12-oss/semblon/actions/runs/40184732258) and PR [40184734224](https://github.com/Perps12-oss/semblon/actions/runs/40184734224) both `success` |
| Owner photographic 48-still A/B on SKY | **NOT RUN** — measured verdict **BLOCKED** / **PENDING** |
| Self-hosted worker SKY | Connected / idle / `approved=true` / `eligibleForSubagent=true` (`workerId` `9ffb6f5f-6d61-5fff-9f2e-4ba1cc8a6ad6`, `cursor.private_worker.os=windows`) |
| Cloud → SKY placement | **FAILED** twice from this tooling path (`bc-78cc5d10`, `bc-3fa853a6` → `ERROR`, `privateWorkerId=null`). This Linux agent cannot collect owner timings. |
| Invented native speedup | **None** — no `owner-arm64-*.json` on disk |
| Exact owner command (repo root on SKY) | `powershell -NoProfile -ExecutionPolicy Bypass -File tools\perf_inference_owner_arm64.ps1 -Corpus "<owner-photographic-48still>"` |
| After owner run | Commit `docs/evidence/perf-inference/owner-arm64-*.json`; update this file + `docs/PERF-INFERENCE-IMPLEMENTATION-PLAN.md` from `owner-arm64-decision.json`. Do not cut over production. Do not run 1K/5K/10K. |

## Verification log — PERF inference lab (2026-10-25, Linux x64 cloud)

| Command | Result |
|---|---|
| `SEMBLON_PERF_FACE_PACK=/tmp/semblon-perf-lab/models` + Zoo SHA-256 check | 2023mar + SFace match `IDENTITY-PACK.md` pins |
| `tools/perf_inference_build_corpus.py --out docs/evidence/perf-inference-48still` | 48 stills + manifest |
| `tools/perf_inference_bench.py --corpus …/stills` | `backend-bench.json` — OpenCV DNN faster on native Linux; ORT compatible |
| `tools/perf_inference_identity_eval.py` | lab agreement **PASS** (P/R 1.0, mean cosine ≈1.0) |
| `tools/perf_inference_resolution_sweep.py` | Keep `DETECT_LONG_SIDE=1280`; smaller caps lose recall |
| `pytest tests/test_experimental_inference.py` (+ yunet/production/opencv_probe) | **30 passed, 1 skipped** |
| `xvfb-run -a .venv/bin/python -m pytest -q` | **993 passed, 7 skipped** |
| Production `semblon/engine.py` embed path | **not modified** |

Native Windows ARM64 timing was **not** run on this agent. Do not invent speedup vs emulated 5K.

## Verification log (commands actually run)

Environment: Windows ARM64 host; `.venv-312` for discovery slices.

| Command | Result |
|---|---|
| `pytest tests/test_similar_faces.py` + adapter honesty | **7 passed** (slice A) |
| `pytest tests/test_discovery_slice_b.py` + People desk tests | **7 passed** (slice B) |
| `pytest tests/test_discovery_slice_c.py` | **3 passed** (slice C) |
| `pytest tests/test_discovery_slice_d.py` + region/Gate A Similar | **7 passed** (`--basetemp=.pytest-tmp-slice-d*`) |
| Live user database | **not modified** |
| `.venv-312` `tools/eval_visual_discovery.py` | **exit 0** — synthetic glyphs, DINOv2 ViT-S/14, floor 0.76, Recall@5 1.0, Precision@5 0.857 (`docs/evidence/visual-discovery-eval.json`). An earlier MobileNetV2-7 run (Precision@5 0.633) is not the file on disk. |
| `pytest tests/test_visual_discovery.py tests/test_region_search.py tests/test_discovery_slice_d.py tests/test_similar_faces.py --basetemp .pytest-tmp-vd-mobilenet` | **23 passed** |
| `pytest` visual discovery + `test_shell_add_folder_indexes_appearance_and_draw_finds_it` + video-track desk `--basetemp .pytest-tmp-vd-shell2` | **16 passed** (114s) |

### Tests covering Gate A (unchanged)

| Test | Covers |
|---|---|
| `test_gate_a_archive_similar_and_context_journey` | Unicode folder, histogram Similar, day neighbours, missing, rename reconnect |
| `test_open_focus_reports_missing_original` | Missing path Focus |
| `test_open_focus_in_context_without_day_stays_honest` | No invented date |
| `test_open_focus_in_context_scopes_day_when_mtime_exists` | Day scope |
| `test_ingest_updates_path_when_original_moved` | Ingest reconnect |
| `test_region_similar_unicode_path_finds_colour_match` | Unicode region Similar |
| `test_whole_image_similar_basis_says_colour_histogram` | Whole-image basis |
| `test_windows_journey_launch_ingest_browse_search_theme_restart_recover` | Empty→ingest→browse shell |

## Behaviour landed — discovery slice A

1. Domain: `search_similar_faces(store, face_id)` — same-`pack_id` `compare()`, best score per other media, provisional threshold from `identity_config.DEFAULT_THRESHOLD`, no decisions / no `person_id` writes.
2. Shell: Focus face box click → `findSimilarFaces` → results strip labelled **Same face**. Region Similar is DINOv2 when the pack is installed (**Similar look**). Whole-image Similar prefers the scene vector of that model. Colour histogram is the labelled fallback (**Colour only**), not the primary path.
3. CLI: `semblon search --similar-face FACE --store …` (lab/read-only).

## Behaviour landed — discovery slice B

1. People desk: board `band` plumbed; titles “Candidate group” / “Strong candidate group” / named; honesty note that groups ≠ persons; review counts include need-review / strong.
2. Focus: “Review this group” when selected face maps to a board subject → leaves Focus, opens People, selects that group. No auto-name.
3. Q thresholds unchanged (still provisional in `identity_config.py`).

## Behaviour landed — discovery slice C

1. Named People row → `personId` + `memory.history` → day chips (newest first) and **Browse in Time**.
2. Day chip / Browse → close People → `openFocusInContext` (Gate A archive-wide day neighbours). Honest empty if no dated stills.
3. Explicit **Show only this person** Field filter (opt-in); day neighbours stay archive-wide until that filter is on. No auto-name.

## Behaviour landed — Lens-local region honesty (2026-11-01)

1. Focus region search **crop-forwards** the selection (`prefer_crop_forward=True`). Full-frame `roi_query_tokens` stay available for lab (`prefer_crop_forward=False`) but are not the Focus default — they carry absolute positional signal that locked match boxes to the query corner.
2. Match boxes require **geometric consensus** over per-token argmaxes. Slice 2D upgrades this to **scale+translation** verify (`geometric_consensus`); inconsistent correspondences publish `location_uncertain` with a zero `match_norm`.
3. Flat / low-information crops gate to **Colour only** with `region.LOW_INFO` and the strip line “pick a more detailed area.” They do not claim **Similar look**.
4. Adapter / fuse never override a colour basis with a **Similar look** `strip_label`. Advanced mode exposes `searchDebugLine`: door | basis | engine | query_source | crop | stage1 | verify | hit norms | uncertain count.
5. Tests: `tests/test_region_localization.py` (+ discovery slice D / selection retrieval / region search / match geometry / lens responsiveness). Identity thresholds and face door unchanged.

## Behaviour landed — two-stage region verify / Slice 2D (2026-11-01)

1. Stage 1: crop CLS exact neighbours in `modality=region` (`shortlist_media_by_cls`, K≈50). Never scans whole-frame `scene`. Not FAISS — SQLite / exact matrix.
2. Stage 2: patch late-interaction only against that shortlist (full gallery only when Stage 1 is unavailable / empty / no patch overlap).
3. Stage 3: scale+translation geometric verify → box or no box. Supersedes standalone 2C (relative descriptors) and translation-only over-hiding on scale-variant matches.
4. Debug fields: `stage1_status`, `stage1_count`, `stage1_k`, `verify=scale+translation`.

## Behaviour landed — Lens-parity Focus backlog (2026-11-01)

1. **Box refine:** after a region find, Focus selection shows edge/corner handles; drag calls `adjustSelectionBox`, release calls `commitSelectionPixels` and re-searches.
2. **Whole-photo escalate:** on a hit photo (`canEscalateWhole`), “Search this whole photo” runs `searchWholeFocus` → `findSimilarWhole` without a new pipeline.
3. **Dots as initial boxes:** hotspot menu “Search this area by look” → `adoptDotAsRegion` (region door, including faces; not Same face).
4. **Multi-dot AND:** pin up to four dots (`togglePinnedDot`); `searchPinnedDots` intersects face + region result media ids (“Combined find”).
5. **LOW_INFO recovery:** when the flat-crop gate fires (`lowInfoRecovery`), Expand selection / Search the whole photo / Draw again — not a dead end.
6. Identity thresholds and face door defaults unchanged. Owner-archive measurement still gates accuracy claims.

## Behaviour landed — discovery slice D

1. Whole / region / face Similar all publish through shared adapter + Focus strip (`similarBasis` / `similarBasisLabel`).
2. Ready-state basis note visible above the strip (not only empty/unavailable).
3. Current basis labels: **Similar look**, **Colour only**, **Same face**, **Text in the selection**, **Unknown region**. Slice D originally shipped colour-histogram wording for region and whole-image Similar. That wording is historical. The primary region path is the DINOv2 crop index.

## Behaviour landed — discovery slice E (OCR / objects BYO)

1. `search_text` joins `media_id`, returns `media_ids` + basis “Text in photos (OCR substring)”; respects active Field via `within_media_ids`; shell text mode sets Field. Label: text in photos — not a person. Tesseract OS/BYO (present on this machine).
2. NanoDet BYO pack (`docs/OBJECT-PACK.md`): pin + SHA required; OpenCV DNN postprocess matches 3-level ONNX layout; observe when ready; `search_object` / CLI `--object` / shell Search objects. Live detect evidenced (person/couch). Contours stay `opencv-contour` / `region`. MSI fail-closed on `.onnx` (L OPEN — not bundled).
3. People desk: tracks “Track (not a person)”; unresolved → inbox; person-only Field filter; Focus → People prefers named person when face already named. Offscreen tests in `test_ae_shell_programme.py`.

## Behaviour landed — region encoder (2026-10-17)

1. Production region encoder is DINOv2 ViT-S/14 ONNX (Apache-2.0). An earlier session-init hang was a lock deadlock in this module; after the fix the first embed was about 2s and the next under 1s on emulated x64. MobileNetV2-7 logits are not the production representation.
2. The measured ranking is in the section below and in `docs/evidence/visual-discovery-eval.json`.

## Capability notes

- Setup check is `semblon lab preflight`. It reads `requirements.txt` and `requirements-dev.txt` pins and the existing pack probes. A pin that already matches is skipped. `--install ID` installs that one item into the active virtual environment and marks it ready only after a second check sees the installed version. A pip call that returns without that version stays failed. The report exits non-zero when a required pin is not ready or any check failed. A missing optional model is printed and does not by itself fail the report. An unreadable requirements file or package list is a failed row, not a silent skip. It does not change system Python, does not install unpinned extras, and does not download identity weights, CLIP weights, or a signing certificate. Settings lists capabilities that are not ready, with one Install button each, and does not open that list during ordinary browsing. Install and check failures stay visible in primary mode as `Setup:` lines. Colour-only search stays labelled as colour when the region model is absent. The pytest session prints required gaps, including the reason, and does not fail the suite for them.
- Region Similar uses pinned DINOv2 ViT-S/14 CLS vectors (`modality=region`) when the pack is installed. Whole-image Similar prefers `scene`, then `clip`, then appearance. Colour histogram (`appearance/rgb8@1`) is only the labelled fallback. Not face identity.
- Focus face Similar is face embedding (same pack); not a name; not auto-assign.
- People desk groups are hypotheses until Name; Name remains the only person-create path.
- Named person → Time uses archive day scope (neighbours may include other people that day) unless person-only filter is explicit.
- Results chrome is one strip; basis labels stay distinct per door.
- Pack gate unchanged. ARM64 OpenCV load remains BLOCKED historically (`docs/PERF-P1-ARM64.md`).
- Identity runtime is YuNet + SFace (`opencv/yunet_sface`); buffalo_l retired from deps (BYO historical only).
- **PERF inference lab (2026-10-25):** experimental `ort_yunet_sface` vs `opencv_dnn` on a 48-still lab corpus. Production path not switched. Linux numerical agreement PASS is **not** a throughput claim. Evidence: `docs/PERF-INFERENCE-BACKENDS.md`, `docs/evidence/perf-inference/`.
- **PERF-6 owner ARM64 (2026-10-25):** harness **READY**; measured A/B **BLOCKED** / **PENDING**. Tools: `tools/perf_inference_owner_arm64.ps1` + `tools/perf_inference_owner_arm64.py` (A emulated x64 OpenCV vs B native ARM64 ORT; refuses lab stand-in). SKY worker was connected but cloud placement ERROR'd (`bc-78cc5d10`, `bc-3fa853a6`). Owner must run the PowerShell command above on SKY with the photographic 48-still folder. Do not cut over until `owner-arm64-decision.json` exists. Plan: `docs/PERF-INFERENCE-IMPLEMENTATION-PLAN.md`.
- Object/OCR search never votes on identity. NanoDet/SFace/YuNet MSI bundling remains L OPEN.

## Outstanding blockers (exact)

1. **GHA `ci / test` on this commit** — **closed.** Both jobs succeeded on `558cbb212bfacd27dc63ce27637ca0a97124e784`: https://github.com/Perps12-oss/semblon/actions/runs/40122825488/job/120957878614 and https://github.com/Perps12-oss/semblon/actions/runs/40122814924/job/120957843502. Devin Review succeeded. On `main` via merge `db6d9ad` (PR #184). Not a release. The wider Python matrix was not these jobs.
2. **FaceKit owner pack run** (issue 06) — helper/workflow ready; needs real pack → PASS evidence JSON.
3. **Identity weight redistribution** (Gate C) — YuNet/SFace and historical buffalo_l are BYO. Commercial redistribute still UNAVAILABLE. `docs/PRODUCT.md` still names FaceKit as the only engine; that sentence was not rewritten.
4. **Authenticode certificate** (Gate C) — signing path in `msi-release.yml`; secrets not provisioned.
5. WiX owner run on a machine with WiX + (optional) cert — workflow exists; not executed here.
6. **Named-face recluster** — repaired: a multi-face `name` decision now locks every `policy.face_ids` entry, and `name_faces` refuses a conflicting `attach_to_person_id`. `merge_clusters` still copies one shared `person_id` onto survivor faces; that stamp is the tested review contract (`tests/test_review.py`), not an unapproved threshold change.
7. **Store is plaintext.** **Closed as out of ship.** `docs/decisions/2026-10-16-store-encryption-deferred.md` lines 7–9. Do not claim SQLCipher or DPAPI.
8. **Replaced file path** — repaired in `claim_new_media`: the previous digest no longer keeps the path, so an old crop cannot read the new bytes. Confirmed identities on the old digest are not deleted.
9. **Erasure centroid** — repaired: deleting a person drops or rebuilds `clusters.centroid` from the faces that remain.
10. **`docs/PERF-P1-ARM64.md` identity cell** — corrected. The 2026-09-22 FaceKit / `eps=0.40` sentence is historical. Current engine text is YuNet + SFace. The OpenCV load block is unchanged. No threshold was edited.

The 2026-10-22 audit, repairs, and the commands actually run are in `docs/audits/PRODUCTION-READINESS-AUDIT.md`. Release verdict there: **NOT READY FOR RELEASE**.

## Behaviour landed — photographic patch retrieval (2026-10-18)

1. Contract centre of gravity is point → understand → find (`docs/PRODUCT.md`, `docs/decisions/2026-10-18-local-visual-discovery.md`). Archive, people, and time stay supporting capabilities.
2. Ingest stores every content patch of the frame plus overlapping windows (`modality=region_patch`, pack id ending `/patch`). A query crop is scored by late interaction against those patches. Proposal CLS rows remain only when the patch map is absent. No new columns. No face writes.
3. The selection says face, a detector class, text, one local noun that beats "no specific name", or unlabelled region. The noun is not a person and does not choose the matches. A missing naming weight stays unlabelled. It does not invent a product or a person.
4. A result carries `match_norm`. Opening that result draws the box on the photo. Back still returns to the previous search.
5. **Keep this find** writes `{store}.discoveries.json` (query, selection, hits, match boxes). Opening a kept find restores that search.
6. Command: `.venv-312\Scripts\python.exe tools\eval_photo_regions.py` → **exit 0**. Sources are scikit-image photographs. Viewpoint is a homography of the crop on another photograph. Lighting is gamma plus a colour cast. The distractor is the crop's mean colour on another photograph.

| Query | Viewpoint rank | Lighting rank | Own distractor | Match box |
|---|---|---|---|---|
| chelsea | 1 (0.564) | 2 (0.546) | absent | yes / yes |
| clock | 1 (0.526) | 4 (0.501) | 6 | yes / yes |
| coins | 2 (0.424) | 1 (0.706) | absent | yes / yes |
| camera | 2 (0.613) | 1 (0.627) | absent | yes / yes |

Coins lighting had proposal IoU 0.0 and was still rank 1, so the hit is not one of the six proposal boxes. Clock's own colour distractor is rank 6, behind both true hits. Other library photos can still sit between those two hits (clock lighting is rank 4). That impurity is in the JSON. It is not a missed positive.

Floors, chosen on this run: token cosine 0.35, mean score 0.28, coverage 0.28.

## Behaviour landed — discovery workspace (2026-10-18)

The archive shell is unchanged as a browser. Focus is the discovery surface.

1. The selection is a clear crop on the stored rectangle: white corner brackets and a dim on the picture outside the frame. A drawn region stays unnamed and is not replaced by a nearby detection. A click on a face, read text, or detector box adopts that box. A click that misses those boxes stays a small rectangle on the point. A contour is not a snap target. An empty similar search says nothing was close enough. Edges and corners resize it. Dragging inside it moves it. Click still points. Drag still draws. Ctrl+wheel, trackpad pinch, and touch pinch zoom the photo (1×–8×). Middle-drag or Alt-drag pans. Left and Right move to the previous and next photo and reset that zoom. Search this area repeats the search on that rectangle.
2. Similar search runs off the UI thread. The strip says it is looking, Cancel search and Escape drop a late result, and a newer search replaces a slower one.
3. Each result draws its match box on that thumbnail (fit, not a crop that hides the box). The open match photo draws the same box. The query outline stays on the query photo. The line under the strip says a match is a similar region, not proof it is the same object.
4. Kept finds restore the query photo, the rectangle, and the match boxes.
5. Index copy distinguishes still indexing, this photo already searchable, coarse index only, and not indexed. A scan shows a card with a progress bar and Pause or Cancel. The card does not cover the library, so photos already added can still be opened. The grid reloads as that count moves.
6. Scores and the index state word sit in Advanced. Primary shows the photo, the selection, the understanding line, and the matches.
7. Settings **Clear library** asks first (No is the default). Yes deletes the folder index, names, and the two discovery sidecars beside the store. Original files stay on disk. Display settings stay. **Reset defaults** still only clears appearance and caches.

Indexing cost is unchanged: up to nine ONNX passes per still. The 16-image photographic run remains the retrieval measurement. A larger-library timing and memory run was not taken. A desktop grab of this shell is `docs/evidence/discovery-workspace.png` when that file is present; offscreen tests cover the sequence without it.

## Behaviour landed — local region retrieval (2026-10-17)

Historical. The photographic patch result above replaces the glyph-only claim for region search.

1. Encoder: DINOv2 ViT-S/14 ONNX, Apache-2.0, CLS token, letterbox 224, ImageNet mean/std, L2. `pack_id` `region/dinov2-vits14@1/f22797eabf810a75/cls`. Vectors live in existing `embeddings` rows (`modality` `region` for crops, `scene` for the whole frame). Observation kind is `clip` with `display: false`. No new columns.
2. Ingest indexes contour/object crops plus one scene vector when the pack probes ready. The query embeds only the selection. Source media is excluded. Results dedupe by media. Score floor is 0.76 cosine.
3. Focus: point or draw searches. An object or text box click searches. A face box click stays on face similarity. Opening a result keeps the result strip (`openDiscoveryHit`); day scope is a separate action. Last search is stored beside the sqlite file as `{stem}.visual-discovery.json`.
4. Labels a person can read: "Similar look", "Same face", "Text in the selection", "Colour only", "Unknown region".
5. PDF, HEIC, and TIFF are not opened. A video tile opens sampled frame 0, not a player.
6. Machine for this evidence: Windows ARM64 host, emulated x64 Python (`.venv-312`, `platform.machine()` ARM64, `PROCESSOR_ARCHITECTURE` AMD64). Not native ARM64. MSI, CI, and native ARM64 were not run.

Synthetic glyph eval (`tools/eval_visual_discovery.py`, not a photo benchmark), floor 0.76:

| Metric | Value |
|---|---|
| Recall@5 (query has at least one other mark) | 1.0 |
| Other-mark recall@5 | 0.4 |
| Precision@5 | 0.857 |
| Colour-bar top1 | 0 |
| Top1 not a mark | 1 (clutter crop includes a disc) |
| Index, this floor-0.76 run | 19.924 s |
| Query mean / max | 0.676 s / 0.969 s |

Same-glyph neighbours on this fixture often score about 0.78–0.88. Rotated or darker variants of the first mark fall under the floor and are not returned. That is not reliable same-object retrieval across viewpoints.

A border-background suppression variant (`cls-fg`) was measured on this same glyph set and rejected: other-mark recall@5 stayed 0.4 and precision@5 fell to 0.667. Production stays CLS with floor 0.76. The rejected run is `docs/evidence/visual-discovery-eval-cls-fg-rejected.json`.

Generated textured objects (not photographs): `tools/eval_rendered_regions.py` — 3 mug queries, other-mug hit@5 1.0, a same-tint tile was never top1 but did appear in the list (scores about 0.79–0.83). `docs/evidence/visual-discovery-eval-rendered.json`.

Visible shell grab: `docs/evidence/visual-discovery-shell-windows.png` shows **Similar look** and `Similar (Similar look): 1 match.` on a generated mug. See `docs/evidence/visual-discovery-shell.md`.

Setup: `py -3 tools/fetch_region_pack.py` once. Search does not download.

## Behaviour landed — Focus discovery chrome (2026-10-23)

The search operations are unchanged. Focus presents them as one action, a results tray, and a visible running state.

1. With a region selected, the primary action is **Find similar**. **Describe this area** names the crop. **Find this person** appears only when the photo has a face box, and it uses the existing face search. Duplicates, whole-photo search, quality, Same look / Same kind, a word, and part chips sit in **More**.
2. The file-details drawer stays closed until **Details**. The photo keeps the width of the stage. Matches scroll in `focusTray` across the bottom, with the match rectangle on each thumbnail. Opening a thumbnail still uses `openDiscoveryHit`.
3. A running search shows an indeterminate spinner immediately (`focusSearchSpinner`), the backend note, and **Cancel search**. The phase chip stays hidden until that search is no longer busy, so a first look is not presented as finished. Completion, an empty list, cancel, and failure replace the spinner with the existing note. No percentage is invented.
4. Timings, the door name, retrieval detail, and the diagnostics panel stay on Advanced. A match is still not proof it is the same object.

## Behaviour landed — three search doors (2026-10-19)

The 2026-10-23 Focus chrome is how these doors appear now. This section records the operations as they landed.

1. Focus has separate controls for **Similar region**, **Same face**, **Duplicates**, and **Whole photo**. Similar region searches the highlighted area. Duplicates stays an exact and near-copy scan and does not replace that strip.
2. The result strip carries a phase badge. Focus also shows the time to the first look and the time to the refined result.
3. **Name this area** shows a confidence chip when the face, detector, or local noun has a score. An unlabelled area has no invented score.
4. Keys in Focus: S similar region, W whole photo, F same face, Ctrl+D duplicates.
5. Command: `python3 -m pytest tests/test_search_doors.py tests/test_local_lens.py tests/test_discovery_slice_d.py::test_unified_basis_messages_are_allowlisted tests/test_native_shell.py::test_focus_qml_keeps_the_strip_and_a_primary_similar_action tests/test_shell_frontend.py::test_qml_has_no_hardcoded_chrome_colors tests/test_shell_adapter.py::test_qml_exposes_four_operations_and_hides_places tests/test_discovery_workspace.py -q` → **20 passed, 1 skipped**.

## Behaviour landed — name the highlighted area (2026-10-19)

1. **Name this area** reads the highlighted crop and shows a face, a detector class, text, one local noun, or an unlabelled region. The similar strip stays as it is.
2. Similar search no longer waits on that naming model. A stored face, object, or text line can still appear with the matches. The noun runs only when Name this area is used.
3. Moving the box or opening another photo drops a name that has not finished. The name is not a person and it is not written onto a face.
4. Command: `python3 -m pytest tests/test_local_lens.py tests/test_discovery_slice_d.py::test_unified_basis_messages_are_allowlisted tests/test_similarity_quality.py tests/test_shell_frontend.py::test_every_qml_action_maps_to_a_real_bridge_slot_or_property tests/test_shell_frontend.py::test_qml_has_no_hardcoded_chrome_colors -q` → **24 passed, 1 skipped**.

## Behaviour landed — progressive similar search (2026-10-19)

1. Balanced and Max publish a Fast first look, then replace it with the fuller pass. Fast stays a single pass. The phase is named in Focus: First look, Refined, Fast look, or Kept the first look.
2. The highlighted box is stored once. The refine pass does not write a second user region, a face, or an embedding.
3. Cancel during refine keeps the first look on the strip. A fuller pass that comes back empty keeps those hits too.
4. Command: `python3 -m pytest tests/test_similarity_quality.py tests/test_discovery_workspace.py tests/test_discovery_slice_d.py tests/test_shell_frontend.py::test_qml_has_no_hardcoded_chrome_colors tests/test_shell_frontend.py::test_every_qml_action_maps_to_a_real_bridge_slot_or_property tests/test_region_search.py tests/test_visual_discovery.py -q` → **37 passed, 1 skipped**.

## Behaviour landed — search quality profiles (2026-10-19)

1. Settings and Focus expose **Fast**, **Balanced**, and **Max**. The choice is stored in `appearance.json` as `search_quality`. It is not a schema column and it does not change face identity.
2. Fast tightens region and whole-image floors and returns fewer hits. Max lowers those floors and keeps a wider result list. Duplicate scan stays the separate Duplicates action.
3. Focus shows the active quality beside the selection. A region search and a whole-image search both read the saved profile.
4. Command: `python3 -m pytest tests/test_similarity_quality.py tests/test_discovery_workspace.py tests/test_shell_frontend.py::test_qml_has_no_hardcoded_chrome_colors -q` → **13 passed**. Settings Fast / Balanced / Max are real controls, and Fast raises the colour and scene floors used by Similar.

## Behaviour landed — editorial Home launchpad (2026-10-18)

1. Home is a permanent stage (`showHome` / `homeOpen`), empty or populated. Adding a folder does not hide it.
2. Sidebar: Home, Library, People, Add folder, Settings. Library opens the timeline Field. Visual discovery opens Focus on a still (or Add a folder when empty).
3. Home cards: Library, Visual discovery, People. **Explore all capabilities** opens a filterable catalogue of actions the shell already runs.
4. Primary / Advanced and Atmosphere moved into the Settings sheet. Native Windows caption follows the shell background when DWM allows it.

## Behaviour landed — selection retrieval (SQ-5–SQ-7)

1. A screen selection runs one local retrieval: region/image similarity, OCR substring search, and object-label search. Hits merge by photo. Each hit keeps the basis that found it (`Similar look`, `Text in photos (OCR substring)`, `COCO object detection (NanoDet)`). Text-only mode does not run visual similarity. A missing region model stays unavailable when no other door matched.
2. Similar search reads the exact derived matrix through `index_provider.active_vector_index`. SQLite embeddings stay authoritative. ANN is named and disabled. FAISS and Chroma are not product dependencies.
3. Object detection and the vision-language describer are optional providers (`optional_providers`). A missing weight is reported. Neither provider writes face identity.
4. When the current search needs the object model or the local description, the shell offers one install button on that same screen. Confirmation downloads the pinned NanoDet file, or writes the local pixel-describer marker, then runs that search again. Search itself does not download. NanoDet MSI bundling stays blocked.

## Behaviour landed — multi-leg local retrieval (2026-10-19)

**Status:** IMPLEMENTED on the interactive path. Optional VLM judge and ANN stay off this path. Branch `cursor/lens-retrieval-strategy-1388`.

Focus **Similar region** now accepts a query spec (`look` / `kind`, a word, a part) and, after the Fast first look, fuses DINOv2 / colour with OCR+BM25, NanoDet class, and optional SigLIP same-kind recall via Reciprocal Rank Fusion plus a cheap feature rerank. Fast stays a single visual pass. Missing packs skip that door; they do not fail the search. Chrome uses **Same look**, **Same kind**, **Add a word**, and part chips. No model names. No identity writes. No new columns. No Chroma/FAISS.

After the fused list is on screen, a cheap match check can reorder the top hits (colour + local pixel description). The strip says **Checked the matches**. Fast skips this. A missing VLM does not block the grid. No identity writes.

Labelled eval harness (`semblon/lens_eval.py`, `tools/eval_lens_retrieval.py`) scores highlight / relevant / hard-negative tuples: brand text, same kind, same look, part vs whole, same-colour confuser. `--eval-set synthetic` prints ranks and `relevant_above_hard_neg` only. Precision stays refused without `--eval-set confirmatory`. No frozen confirmatory file is in the tree (`docs/LENS-CONFIRMATORY.md`). Historical synthetic run: **3/5**. Current synthetic run: **5/5** after pool-relative features; weights were not retuned. Kind door `SKIPPED` without SigLIP. ANN is out of ship. Report: `docs/evidence/lens-retrieval-eval.json`.

Command: `python3 -m pytest tests/test_lens_eval.py tests/test_lens_retrieval.py tests/test_selection_retrieval.py tests/test_discovery_slice_d.py tests/test_search_doors.py tests/test_similarity_quality.py tests/test_region_search.py tests/test_local_lens.py tests/test_discovery_slice_e.py tests/test_visual_discovery.py tests/test_discovery_workspace.py tests/test_shell_frontend.py::test_every_qml_action_maps_to_a_real_bridge_slot_or_property -q` → **80 passed, 2 skipped**.

Plan: `docs/decisions/2026-10-19-lens-style-retrieval.md`. Roadmap milestone 7.

## Behaviour landed — calendar column and photo field (2026-10-20)

1. Library stage at least 900 px wide places the calendar column on the left and the existing photo field on the right. `archiveSplit` remembers the ratio. Narrower windows stack the field underneath. Scope, Focus, Home, People, and Settings keep their current actions.
2. Years, Months, and Days change only the left column. Month cells show at most six thumbs. Years are twelve real month cards. Pinch or Ctrl+wheel moves between those densities and does not change the media scope. Scrolling the photos follows the visible month only.
3. `revealDay` highlights a date without filtering. A no-date chip opens the undated bucket. Person and folder filters can mark days. Opening a photo shows file name, archive day, pixel size, and byte size inside Focus.
4. Command: `QT_QPA_PLATFORM=offscreen python3 -m pytest tests/test_timeline_view.py -q` → **13 passed**.

## Behaviour landed — one library workspace (2026-10-23)

The calendar fills the library pane. A date (or the no-date chip) replaces it with that day's grid. A photo replaces the grid with Focus. Back and Escape take one step, and the task tray closes first. Year, month, and density stay on the calendar. Folder, moment, and Everything selections open the same grid. The split handle stays stored and is not shown. Contract: `docs/TIMELINE-VIEW.md`.

Command: `xvfb-run -a .venv/bin/python -m pytest -q tests/test_timeline_view.py tests/test_library_tasks.py tests/test_thumb_cache.py tests/test_shell_frontend.py tests/test_discovery_workspace.py tests/test_native_shell.py` → **95 passed**.

## Behaviour landed — library work tray and grid thumbs (2026-10-23)

1. The library is one workspace (calendar, then the day's grid, then Focus). A bottom pill stays on every depth. `Quiet` means nothing is scanning, and the sheet offers check-for-new-files or add-a-folder. A running add is `1 task`; a search at the same time makes `2 tasks`. Pause, resume, and cancel live on that sheet. A top-right chip shows `Scanning · current / total` and opens the same sheet. The old scan card no longer covers the field.
2. Grid thumbs write one 384 px JPEG under `<store stem>.thumbs/` the first time a file is decoded. The next cell reads that JPEG. Focus frames stay in memory. Clear library deletes the folder. No new table and no writes into the photo folder.
3. Command: `xvfb-run -a .venv/bin/python -m pytest -q tests/test_library_tasks.py tests/test_thumb_cache.py tests/test_timeline_view.py tests/test_shell_frontend.py tests/test_discovery_workspace.py tests/test_native_shell.py` → **95 passed**.

## Behaviour landed — pool-relative rerank (2026-10-24)

1. `feature_rerank` divides look, text, object, kind, and RRF by the best value of that feature in the candidate pool, then applies the existing weights (look 0.45 / 0.18, kind 0.18 / 0.42, text 0.22, object 0.15, RRF 0.30, word bonus 0.08, RRF `k` 60). No weight constant was edited. No floor was edited. S1 was not touched.
2. `brand-acme` and `part-logo` place the relevant hit above the hard negative. The kind door is still `SKIPPED` (SigLIP pack absent). That skip is the missing-pack contract, not a failed search.
3. Confirmatory precision stays null. The loader and the manifest rules are `docs/LENS-CONFIRMATORY.md`. Gates B and C procedures are `docs/SHIP-GATES.md`.
4. Command: `.venv/bin/python tools/eval_lens_retrieval.py --eval-set synthetic` → exit 0, status **PASS**, 5/5, precision null, `ann_justified` false, `exact_scan_ms` 43.428 on this run (corpus 10). Identity rows were not written. `--eval-set confirmatory` → exit 1, status `not_confirmatory`, precision null. That refusal is the missing frozen file, not a rank-bar failure.
5. Command: `xvfb-run -a .venv/bin/python -m pytest -q` → exit 0, **988 passed, 7 skipped** (Linux Python 3.12, offscreen Qt).
6. Gate B on this same commit: both GitHub `ci / test` jobs succeeded (URLs in the Gates table). Devin Review succeeded. That green is commit `558cbb2`, now on `main` via PR #184. The merge is not a release.

## What this file will not absorb

Architecture migration status stays in `docs/COMPLETION-MATRIX.md`. Closed FACE gates stay in `docs/FACE-GATES.md`. Product vision stays in `docs/PRODUCT.md`.

- Contact Sheet polish pass (PR #187): drop-zone first run, sticky month header, day breaks, clearer scrubber, receding bar, plain-words install dialogs, keyboard loupe and People actions. See docs/UX-CONTACT-SHEET.md.
- Contact Sheet fix-up pass (PR #187): month grouping and header corrected (per-month sections and counts), real day rows, even scrubber, in-theme confirm sheet replaces native pop-ups, pressed and focus states on the bottom bar. See docs/UX-CONTACT-SHEET.md.

## Fix-up pass 2

- Roll uses exact row geometry; header and scrubber always name the month at the top (one header only).
- Days use the local time zone (DST-aware) via semblon/clock.py.
- People: fanned face stacks, one searchable Same as... picker, same-name prompt, no joining two named people.
- Photo view: Back, Previous, Next, Find this part again, plus a More menu. No debug text.
- Tidy up copies is a real review view (Keep this one, plain confirm, Recycle Bin).
- Plain wording for the preflight confirm; both add-on sheets show their size.


## Capture dates and the Recycle Bin

- Day and month use the camera's capture date (DateTimeOriginal, with its offset when present) read from the file; the file's saved time is the fallback. Nothing is stored: the schema has no capture-date column, so it is read at browse time and cached in memory. A persisted date would need a new media column plus a one-time backfill at ingest; not built.
- Binning copies in Tidy up removes them from the library at once (semblon/forget.py). Restoring from the Bin and rescanning the folder adds them back.


## Dedupe engine (`semblon/dedupe/`)

Isolated, stdlib-only port of the reusable engine of Perps12-oss/dedup. No schema change, no new runtime dependency, no store/identity/Qt/OpenCV imports (enforced by `tests/test_dedupe_deletion_and_boundary.py`).

- Modules: `discovery` (threaded filtered walk, dir-mtime incremental manifest), `hashing` (size, partial, full), `grouping`, `pipeline` (`scan_exact`: events, cancellation, workers), `path_policy`, `resume` (hash-cache and manifest checkpoint, JSON shape only), `deletion` (keeper plan, re-verify, audit; removal is an injected callback), `models`.
- SHA-256 is the only authority. dedup's XXHash64/MD5/BLAKE3 strategies were dropped. Size and a partial SHA-256 (head, middle, tail) only decide which files get a full read; `DuplicateGroup` rejects non-SHA-256 digests. Tested: files with identical size and identical partial samples but different bytes are not grouped.
- `semblon/duplicates.py` exact matching now delegates to `scan_exact` over the unchanged `candidate_files` scope (library paths plus sibling stills). Output is pinned equal to the old path (`tests/test_duplicates_characterization.py`). Set `SEMBLON_DUPLICATES_LEGACY_EXACT=1` to force the old per-file SHA-256 path. The near matcher (aHash/dHash) is unchanged, as are Find Similar and DINOv2 region search.
- Not ported: UI, DI, theme, ApplicationRuntime, thumbnails (Semblon already has them).
- Scan history (diagnostics only): `record_scan`/`load_history` in `semblon/dedupe_sidecar.py` keep the last 50 scans (duration, files, hashed, cache hits, bytes read, cancelled, groups) in a `scans` table of the same sidecar. Never used for decisions.
- Tidy polish: set cards animate out and neighbours slide up when copies are binned, the empty state fades in, all durations follow reduced motion; the result message says whether nothing, or only some copies, moved because they changed.
- Resumability: the persisted hash cache is the resume mechanism (an interrupted scan keeps its finished digests); `dedupe/resume.py` JSON checkpoints stay unused by production by design.
- Sidecar cache (P3): `semblon/dedupe_sidecar.py` (outside the engine package, so the import boundary holds) persists the hash cache to `<store stem>.dedupe.sqlite`. Keys include path, size and mtime_ns, so a changed file is rehashed. A missing or corrupt sidecar means an empty cache. No main-store schema change. A second scan of an unchanged library reads no file bytes.
- Tidy deletion (P4): exact sets carry their SHA-256; `bridge._bin_copies` calls `verify_against_keeper` (re-hashes keeper and copy) before the Recycle Bin and skips any copy that no longer matches. Still gated by Tidy's explicit confirm. Near sets are unchanged.
- Candidate discovery is cancellable (`candidate_files(want_cancel=)`); API cancel latency is about 1 ms.
- Benchmark: `python tools/bench_dedupe.py --files 2000` (generated fixture, temp dir). Reference run, 2000 files / 736 MB, warm cache: legacy 11.1 s / 676 MB read; dedupe via duplicates.py 2.7 s; engine alone 1.3 s / 344 MB read; CEREBRO-style serial size to SHA-256 3.4 s / 319 MB read. All four produce the same 227 groups.
- Warm sidecar (`--files 1000 --repeat 3`, photos): legacy 5.4 s, via duplicates.py cold 1.33 s, warm 1.15 s (remaining time is the folder walk and stat, not hashing), engine 0.61 s, CEREBRO-style 1.29 s; parity held.
- Profiles (`--profile photos|decoys|small|large`, 800 files, warm cache; legacy / via duplicates.py / engine / CEREBRO-style): decoys 4.0 / 1.4 / 0.67 / 2.5 s (engine reads 224 MB vs 388 MB, so partial hashing pays off with many same-size decoys); small 2.1 / 0.87 / 0.30 / 0.52 s; large 16.5 / 1.8 / 1.2 / 6.4 s. Group parity held in every profile.
