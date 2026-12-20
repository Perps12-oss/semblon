# Semblon Repository Maintenance & Refactoring Ledger

**Last Run:** 2026-12-20 | **HEAD audited:** `4d6ea5d0c8d093ee54e8117f65bc0e34316eae8b` | **Branch:** `maintenance/audit-2026-12-20` | **Active Tier:** Tier 1

## Progress Overview
- Tracked blob files at indexed tree: 824 (tree not truncated)
- Code candidates: 474 (Python/QML/JS/TS/PowerShell/batch; generated/vendor/build paths excluded)
- Tier 1: 33 | Tier 2: 124 | Tier 3: 80 | Tier 4: 237
- Pending audit: 471 code candidates
- Needs re-audit: 0 | Audited ready for fix: 3 | Cross-module refactors: 0
- Completed & verified: 0 | Frozen: 0
- Non-code tracked files: 350; tracked for inventory, not counted in code-tier budget
- Static analysis/tests: not run (GitHub API-only environment; no checkout/runtime)
- Source changes: none

## Branch Safety
- Open PRs inspected: PR #233 is unrelated; no open maintenance/audit PR found.
- Branch inventory inspected: 48 branches; no `maintenance/audit-*` branch existed before this run.
- Main baseline: `4d6ea5d0c8d093ee54e8117f65bc0e34316eae8b`.
- Working branch created from that exact main commit. Never write to or merge main.

## Master Queue

### Tier 1 — Critical Core, Storage & Safety Boundary
- [ ] `semblon/ann_index.py` — [PENDING AUDIT]
- [ ] `semblon/app_reset.py` — [PENDING AUDIT]
- [ ] `semblon/archive_session.py` — [AUDITED - READY FOR FIX]
- [ ] `semblon/brain/reasoning/permissions.py` — [AUDITED - READY FOR FIX]
- [ ] `semblon/dedupe/__init__.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe/deletion.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe/discovery.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe/grouping.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe/hashing.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe/models.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe/path_policy.py` — [AUDITED - READY FOR FIX]
- [ ] `semblon/dedupe/pipeline.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe/resume.py` — [PENDING AUDIT]
- [ ] `semblon/dedupe_sidecar.py` — [PENDING AUDIT]
- [ ] `semblon/identity_config.py` — [PENDING AUDIT]
- [ ] `semblon/index_provider.py` — [PENDING AUDIT]
- [ ] `semblon/ingest.py` — [PENDING AUDIT; large file, reserve full-file budget]
- [ ] `semblon/pixel_index.py` — [PENDING AUDIT]
- [ ] `semblon/process.py` — [PENDING AUDIT]
- [ ] `semblon/store.py` — [PENDING AUDIT]
- [ ] `semblon/text_index.py` — [PENDING AUDIT]
- [ ] Tier 1 tests/tools (12 files) — [PENDING AUDIT]

### Tier 2 — Core Processing & AI Pipelines
- 124 code candidates indexed from the recursive tree; [PENDING AUDIT]. Individual path queue to be expanded as this tier becomes active.

### Tier 3 — UI, CLI & Glue Code
- 80 code candidates indexed from the recursive tree; [PENDING AUDIT]. Individual path queue to be expanded as this tier becomes active.

### Tier 4 — Utilities, Scripts & Legacy Helpers
- 237 code candidates indexed from the recursive tree; [PENDING AUDIT]. Individual path queue to be expanded as this tier becomes active.

## Active Phase 2 Plans

### `semblon/dedupe/path_policy.py`
- **Commit audited:** `4d6ea5d0c8d093ee54e8117f65bc0e34316eae8b`; blob `6575540f33dc29a76541145e4930aae591a6a88d`; 44 lines.
- **Necessity:** Essential (shared filesystem boundary for dedupe discovery).
- **Dependency map:** Upstream: `semblon/dedupe/discovery.py` imports all five helpers; test coverage in `tests/test_dedupe_engine.py`. Downstream: stdlib `os`, `pathlib.Path`.
- **Function audit:**
  - `canonical_path` (10–18): Essential. Resolves symlinks; catches OSError/RuntimeError and falls back to absolute/raw path. Fallback is deliberately best-effort; callers must not treat failure as proof of containment.
  - `path_key` (21–23): Essential. Normalizes separators/case according to host OS, but does not itself resolve aliases; call sites must canonicalize where security/containment matters.
  - `is_fs_root` (26–28): Essential. Root check after canonicalization; no mutation.
  - `is_hidden_name` (31–32): Essential. Dot-name convention only; Windows hidden attributes are not covered. Verify this is intended policy rather than an accidental platform gap.
  - `build_exclusion_keys` (35–36): Essential. Canonicalizes and normalizes configured exclusions; empty strings filtered.
  - `is_excluded` (39–44): Essential. Component-boundary prefix test avoids sibling-prefix false positives; relies on exclusion keys being generated under compatible normalization.
- **Finding P1-1 [Containment fallback ambiguity]:** If canonical resolution fails, `canonical_path` returns absolute/raw path and `is_excluded` may proceed as if that key were trustworthy. In discovery, an inaccessible path may therefore fail closed only incidentally through stat/scandir, not through an explicit unresolved-path result. Audit whether exclusion policy requires fail-closed behavior on resolution errors. Do not change semantics without tests for inaccessible roots, symlinks and Windows paths.
- **Finding P1-2 [Windows hidden attribute gap — confirm policy]:** `is_hidden_name` detects dot-prefixed names only. Windows hidden/system attributes are not checked. Could allow scanning hidden folders/files when include_hidden is false. Determine whether this option promises dotfile-only behavior or platform hidden semantics from product/docs and UI.
- **Phase 2 plan:** Preserve API. Add focused tests for symlink-to-excluded-target, unresolved/inaccessible path behavior, drive roots, UNC roots, case normalization, sibling-prefix names, and Windows hidden attributes if policy requires them. Only change code if tests establish a correctness gap.
- **Verification:** `pytest tests/test_dedupe_engine.py`; Windows-specific tests on Windows; configured Ruff/type checks for this module. Not run.

### `semblon/brain/reasoning/permissions.py`
- **Commit audited:** `4d6ea5d0c8d093ee54e8117f65bc0e34316eae8b`; blob `9384b84b60d1bf72d092f5931d8be4c94ca3dcbc`; 49 lines.
- **Necessity:** Essential (optional AI permission boundary).
- **Dependency map:** Upstream: `semblon/application.py` constructs both dataclasses; `tests/brain/test_reasoning.py` and `tests/brain/test_reasoning_image.py` exercise policy behavior. Downstream: stdlib dataclasses only. Exact runtime enforcement sites in reasoning service/provider/planner remain to be mapped before any edits.
- **Function/class audit:**
  - `AiPermissions` dataclass: Essential; frozen, seven explicit opt-in booleans default false.
  - `AiPermissions.allows` (25–28): Essential. Explicit deny list takes precedence; unknown names resolve false via getattr default. Safe against arbitrary attribute lookup changing permission state.
  - `AiPermissions.as_dict` (30–40): Essential. Explicit allowlist prevents leaking arbitrary dataclass attributes.
  - `AiRuntimePolicy` dataclass: Essential. Holds mutable session policy, endpoint allowlist and numeric budgets; currently no __post_init__ validation or immutable wrapper.
- **Finding P1-3 [Unvalidated runtime budgets]:** `max_requests_per_day`, `max_tokens_per_request`, `max_images_per_request`, `max_retries`, and USD ceilings accept negative, non-finite or otherwise nonsensical values at construction. Determine whether all consuming code clamps/rejects these values. If not, add boundary validation with tests; do not assume dataclass defaults guarantee valid runtime values.
- **Finding P1-4 [Policy mutation semantics]:** Runtime policy is mutable and its `permissions` object is frozen. Trace whether references are shared across sessions or async jobs; mutation during an in-flight request could create inconsistent authorization/accounting. Do not freeze or redesign until ownership/callers are mapped.
- **Phase 2 plan:** Trace every consumer of each budget and authorised_endpoints; add tests for zero/negative/NaN/infinite limits, invalid mode, and policy mutation during request if reachable. Keep defaults and serialized/API contracts stable.
- **Verification:** `pytest tests/brain/test_reasoning.py tests/brain/test_reasoning_image.py`; configured Ruff/type checks. Not run.

### `semblon/archive_session.py`
- **Commit audited:** `4d6ea5d0c8d093ee54e8117f65bc0e34316eae8b`; blob `d2e4851ae9a6e570e6cdb2ab16b4f353e8f55337`; 335 lines.
- **Necessity:** Essential (Python-owned archive view/session state).
- **Dependency map:** Upstream: `semblon/application.py` constructs and exports `ArchiveSession`; `tests/test_archive_session.py` covers timeline, focus, history and job port. Downstream: `semblon.store.connect_readonly`, `.clock.local_day/capture_moment`, SQLite, threading and pathlib. QML/shell consumers and all call sites of `invalidate_reads` still need a repo-wide trace.
- **Function/class audit:**
  - `Lens.parameter`, `time_lens`, `day_key`, `MediaRef.name/day`, `Desk`, `ViewState`, `JobPort`: Essential value objects/protocol; no mutation of media.
  - `ArchiveSession.__init__`: Essential; initializes per-thread read connections and shared caches.
  - `invalidate_reads`: Essential; clears caches and increments generation under lock.
  - `_read_conn`: Essential; thread-local read-only SQLite connection; stale generation connection closed on next access; SQLite errors return None.
  - `lens_history`, `count`, `window`, `_timeline`, `days`, `media`, `index_of`: Essential read/query surface. SQL is static/parameterized; failures collapse to empty/zero/None. `_timeline` fetches every matching row with fetchall then caches all MediaRef values, despite `window` docstring saying “Never the whole library.” The existing 1,000-row test checks returned page size, not memory/query boundedness.
  - `open_focus`, `move_focus`, `clear_focus`, `push_lens`, `back`, `wordmark`, `escape`, `open_desk`: Essential state transitions; history list has no explicit cap.
  - `add_folder`, `job_active`, `job_state`: Essential job-port façade; delegates ingest without direct filesystem mutation.
  - `_set_focus`, `_snapshot`, `_restore`: Essential internal state helpers.
  - `_media`: Essential row conversion; calls capture_moment(path, mtime), which may perform filesystem metadata reads; cost scales with full timeline.
- **Finding P1-5 [Unbounded timeline materialization]:** `_timeline` executes an unbounded SELECT + fetchall and builds a second Python object list plus index dictionary. `window(offset, limit)` only bounds the returned slice, not database reads or resident memory. For a large visual archive this can consume memory proportional to the entire library and block the caller while capture timestamps are read. The current test name overstates its guarantee. This is a concrete mismatch between API documentation and implementation.
- **Finding P1-6 [Cache invalidation race]:** `invalidate_reads` clears caches/increments generation under lock, but `count`, `_timeline` and `media` do their DB work outside the lock and later unconditionally publish results. An in-flight pre-invalidation query can repopulate stale cache after invalidation. Capture generation before query and compare under lock before publishing, or serialize invalidation/read publication. Add deterministic concurrency regression tests.
- **Finding P1-7 [Error observability]:** SQLite errors are silently represented as zero/empty/None in `count`, `_timeline`, `media`. UI may show an empty archive on database failure. Verify intended degraded-state contract and add diagnostic signal/logging without exposing paths or breaking UI contracts.
- **Finding P1-8 [Unbounded history]:** Every `push_lens` appends a ViewState without cap. Repeated navigation can grow memory for session lifetime. Confirm UX requires full back history; if yes, cap with a documented maximum and test eviction.
- **Phase 2 plan:** Treat timeline paging and invalidation race as high priority. Inspect QML consumers and store indexes/order semantics before designing SQL pagination because sorting currently uses capture_moment-derived sort_ns, not a stored DB field. Likely requires a dedicated cross-module design if ordering must be persisted/materialized; preserve current deterministic ordering. Add tests proving DB rows fetched per window are bounded (or explicitly revise product contract), stale in-flight query cannot republish after invalidation, SQLite failures are observable, and history policy is bounded or documented.
- **Verification:** `pytest tests/test_archive_session.py`; targeted SQLite fake/trace tests; performance/memory test on synthetic 100k rows; Ruff/type checks. Not run.
- **Status:** AUDITED - READY FOR FIX (implementation deferred until query/order and UI contracts are mapped; P1-5 may become CROSS-MODULE REFACTOR).

## Cross-Module Refactors
- None formally opened. Archive timeline pagination may require a dedicated ticket after ordering semantics and consumers are traced.

## Critical Warnings
- No confirmed data-loss vulnerability established in this audit batch.
- Archive timeline memory scaling and cache invalidation race require priority follow-up.
- No source fixes or tests executed; no file is completed or verified.

## Run Limitations
- GitHub REST/contents access available; local clone, shell, Python runtime, static analyzers and test execution unavailable in this run.
- Tree inventory is complete (GitHub reports `truncated=false`), but line-by-line audits cover only the three named Tier 1 modules. Remaining 471 code candidates are pending.
