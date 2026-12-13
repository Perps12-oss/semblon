# SEMBLON — Contracts V1.1-corrected
**Status:** AUTHORITATIVE schema / CLI / runtime  
**Date:** 2026-09-09  
**Note:** 2026-09-13 — staging pointer and CLI surface clarified. No column changes.
**Production UI (2026-10-05):** does not change this schema. The shell baseline is `docs/ARCHITECTURE.md` (PySide6 → Application). `review.html` is retired.
**Schema v6 (2026-10-27):** adds `category_coverage` only — see Schema versions below. Authorized by `docs/decisions/2026-10-27-category-backfill.md`.

This file is the only schema authority.
Planned work is `docs/SEM-ARCH-V1.4.md`. Status: `docs/COMPLETION-MATRIX.md`. There is no `SEMBLON_IMPLEMENTATION_PLAN.md` and no OBS / SIM / FACE-n successor clock.
Do not invent columns beyond the stamped migration list in `semblon/store.py`.
Do not implement the pre-correction V1.1 draft.

## Pack identity

`pack_family` = insightface/buffalo_l (human label only).  
`pack_id` = family + pack_version + adapter_version + weight_sha256.  
`compare()` keys off pack_id.

## Runtime

Every run stores `runtime_json` plus columns arch, execution (native|emulated), ort_version.  
FACE-000 requires x64 native and ARM64 native or fail+emulated.

## DDL

See repository file as written in planning. Implement:

- PRAGMA WAL + foreign_keys
- runs (pack_id, runtime_json, config_json, timings_json, arch, execution)
- media UNIQUE(sha256); path is first-seen only
- observations UNIQUE(media_id, frame_id, run_id) + stills unique index WHERE frame_id IS NULL
- faces bbox x1 y1 x2 y2; embedding CHECK length=4*dim; FK cluster_id, person_id
- clusters snapshots face_count, min_intra
- persons status active|retired
- cluster_person
- decisions score_top1, score_top2, margin
- eval_sets frozen flag; confirmatory immutable
- eval_pairs CHECK (face_a < face_b)

Full SQL is in the planning pack; do not invent columns.

## CLI

**Surface (2026-10-15):** `semblon shell` is the only GUI command. Tk `home`, `review-ui`, and `canvas` are retired. `process` does not write `review.html`. `export` is person-folder views (`--views`) only. Do not resurrect `review.html`, those Tk clients, or a second storage path.

Implemented now: `lab profile` (FACE-000); `process` (happy-path ingest -> cluster; does not write `review.html`; owns `run_id`; default store under `%LOCALAPPDATA%\\Semblon\\store.sqlite`); `shell` (sole production UI: PySide6 `.[gui]` → `Application`; archive, People review over `review_board`/`review.py`, Focus observation overlays, job Pause/Cancel/Resume, Advanced activity); `ingest` (FACE-005: skip sha256 already in `media` unless `--reprocess`; same-run skip unchanged; S7a: video files in the folder are sampled at 1 Hz into `observations.frame_id`/`t_ms` with `media.source_type=video`; no new columns; pipeline is hash → skip → decode/embed → batched writer; one FaceAnalysis session; video frames stream (never materialize all sampled frames); optional experimental `--workers N` default 1 hashes stills in parallel with bounded in-flight work — does not change thresholds/pack/provider; no `--batch` until batched inference exists); `cluster --run`; `export --run --views` (person folders as views; originals stay put; rejected/low_quality held out; hardlink or copy); `review --run --store {merge,split,ignore,note}` plus `rule-out` when Ruled-out gate ON (default ON; ship claim CLOSED / DONE — `docs/CONTRACTS-RULED-OUT.md`) (0.4; writes `decisions`; merge/split keep existing kinds; ignore/note/rule-out use kind `reject` + `policy_json` action discriminate; re-cluster does not clobber them); `name` / `merge` / `split` remain as aliases; `name --face` enrols an unassigned inbox face (refuses clustered faces — name the cluster); `name --track` / `name --faces` enrol derived-track members as one person (track id is never person id; no cluster created); `lab observatory` snapshot / freeze / compare / enter; `lab eval` (FACE-002: create / pair / freeze / mine / score). `lab eval score` prints FAR/FRR only for a frozen `confirmatory_hard` set (`--eval-set confirmatory` or that set's id). Underpowered sets report counts and refuse rates. Remine (`lab eval mine`) writes `mined_discovery` only. `identify --run --store [{--face|--image}]` (FACE-004 / FACE-005; 1:N vs active persons on **any** run, never vs clusters; omit `--face`/`--image` to identify unnamed ok faces on `--run`; ACCEPT only if exactly one person is at/above the identity threshold; writes `decisions.kind=identify` with top1/top2/margin; does not auto-assign `faces.person_id`; `--image` probes are not enrolled). `inbox --run --store` (FACE-005; KNOWN / UNKNOWN / REVIEW_REQUIRED / REJECTED; read-only of meaning). `tracks --run --store` (S7b; derived IoU+time tracks per video Media; read-only; no new columns; untracked faces stay valid; not a person and not a cluster; embeddings do not vote).

`stats --run --store` (read-only JSON counts; FAR/FRR only if confirmatory is measurable). `report --run --store --out` (read-only markdown; writes `--out` only, never the store). `lab backup --store --out` (WAL-aware copy; does not write the source). `lab restore --from --store [--force]` (refuses to overwrite unless `--force`).

`memory history --person --store` / `memory together --store` / `memory events --store` (S6; read-only; optional `--run`; time from EXIF then filename then `mtime_ns`; video observations add in-file `t_ms` to that time; place is folder plus GPS if EXIF has it; named video faces appear as history items plus per-media `presence` intervals; together is same still or same clip; no geocoding; no new columns). Time/place/co-appearance must not change `compare()` or clustering.

`watch FOLDER` (poll + incremental ingest; cancellable). `live --source` (webcam index or RTSP; `source_type=live`). Observation overlays live in shell Focus (non-identity). Ingest-family commands that address a stored run require `--run`. Exit 0/2/3 as specified. `identify` unknown is exit 0.

`--observers` comma list: `face,color,object,text,clip,pose`. Face is identity. Extras never vote on `compare()` / DBSCAN / identify. Missing OCR/CLIP/pose libraries persist an unavailable/error item, not a crash.

`observations` remains a source/frame slot (`media_id`, `frame_id`, `run_id`) for the identity path.

Schema **v2** (migration engine) adds `observation_items`, `embeddings`, `tracks`, `observation_groups`, `relationships`, `events`. Face identity embeddings stay on `faces`. `embeddings.modality='face'` is forbidden. `compare_space()` refuses face identity. Extra observers never write `faces.person_id`. Dense visual search stores one vector per content patch as `embeddings.modality='region_patch'` with its own `pack_id` (`…/patch`). That is not a new column and it is not identity.

### Schema versions (stamped in `schema_meta`)

| Version | What it adds | Identity effect |
|---|---|---|
| 1 | Base biometric + library tables | — |
| 2 | `observation_items`, `embeddings`, tracks/groups/relationships/events | Face identity stays on `faces`; `embeddings.modality='face'` forbidden |
| 3–5 | Work-queue / decisions rebuild / related (see `semblon/store.py` migrations) | No identity-threshold changes |
| 6 | `category_coverage` — per-media, per-category (`people`\|`objects`\|`regions`\|`words`) check state for Discover backfill | People rows may write face detections/embeddings only. Never `persons`, never `faces.person_id`, never cluster. Not the shared observe tier. |
| 7 | `identify_evaluations` — durable ACCEPT/UNKNOWN probe outcomes | Machine evaluations only; not a second identity store; naming stays human |
| 8 | BEFORE DELETE triggers on `persons`, named `faces`, human `decisions` (`name`/`reject`/`merge`/`split`/`note`) calling `semblon_erasure_ok` | Fail-closed erasure; maintenance must not present ErasureIntent; thresholds / `decisions.kind` unchanged |
| 9 | `brain_benchmarks`, `brain_capabilities` | No identity effect |
| 10 | `brain_observations`, `brain_evidence` + erasure triggers; identify outcome adds `tagged` | Native observation uniqueness `(media_id, capability_id, pack)` unchanged by later AI tables |
| 11 | identify outcome adds `suggested` | Face suggest only; not naming |
| 12 | `brain_nodes`, `brain_edges` + erasure triggers | ObjectCluster ≠ Person |
| **13** | Optional AI: `brain_ai_observations`, `brain_ai_dependencies`, `brain_ai_activity` (+ cost counters). Native `brain_observations` uniqueness **preserved**. AI uniqueness is AI-scoped. Vocabulary: `authority` / `review_status` / `lifecycle` | AI never writes `faces.person_id` or face embeddings. ADR 2026-12-08 |

`SCHEMA_VERSION` in `semblon/store.py` is **13**. Further tables or columns need a new stamped migration and an update here before merge.

Progress `on_event` kinds: `queued` / `started` / `progress` / `partial` / `completed` / `failed` / `cancelled` / `stalled`. Skip is an `outcome` on `progress` (`skipped_seen`, `skipped_same_run`), not a silent success. Cancel stamps `runs.finished_at` and `runs.notes=cancelled`. SIGINT is cooperative at file boundaries. Writer commits in batches (every N files or ~100 ms), not necessarily per file; cancelled work that already committed stays. Cancelled work must not emit `completed`. A stall watchdog may emit `stalled`; it does not kill the job. `process --resume` continues the latest unfinished run for that folder: same `run_id` for cancelled ingest (same-run skip), then cluster. It does not write `review.html`. Completed stages are skipped (`outcome=skipped_stage`). No new columns. Progress events carry wall-clock `clock`, `elapsed_s`, and `eta_s` only when files already done give a real rate. Stills percent is `files_processed/files_total` (0–100) with **monotonic** `files_processed`; never invent a denominator. Progress emits are time-throttled; the final tick for a file set is always emitted.

`search --person` / `--people` / `--face --run` / `--similar ITEM` (lookup of named persons or identify vs persons; `--similar` is same-modality+pack only and refuses face identity; not a vector DB; similarity is not identity). `lab integrity --store` (read-only; exit 3 if unfinished/orphans). `lab models` (weight presence; does not download). `lab providers` (optional extra availability).

## Observation primitives (ARCH-001)

Docs/conceptual only. No new columns. Map of SEM-ARCH nouns onto today's store:

| Primitive | Today | In store? |
|---|---|---|
| Media | `media` (`sha256` unique, `path` first-seen, `source_type` ∈ folder\|video\|live) | yes |
| Observation | `observations` is a source/frame slot; a face observation lives in `faces` | yes (face-shaped) |
| Embedding | `faces.embedding` + run `pack_id` (family + versions + weight hashes) | yes (face only) |
| Evidence | `decisions` rows, cluster `min_intra`, export JSON evidence block | partial |
| Hypothesis / group | `clusters` (stills DBSCAN only; video held out) | yes (faces) |
| Track | derived IoU+time per video Media (`semblon tracks`); also snapshotted to `tracks` | yes (v2 snapshot; track ≠ person) |
| Entity | `persons` after `name` only | yes |
| Relationship | S6 together/history; also `relationships` with `confirmed=0` | yes (v2 snapshot) |
| Event | S6 crude time/folder bursts; also `events` with `confirmed=0` | yes (v2 snapshot) |
| Decision | `decisions` (identify/merge/split/name/reject/note) | yes |

## Ruled out (R3 / CONTRACTS slice)

**Named slice:** `docs/CONTRACTS-RULED-OUT.md`. Durable negative identity decision, distinct from Ignore/deferred.

- **Store:** no new columns. `decisions.kind=reject` + `policy_json.action=rule_out` (Ignore remains `action=ignore`).
- **Code:** `rule_out_subject` / `apply_rule_out` gated by `SEMBLON_RULED_OUT` (default **ON**; opt out `=0`; canonical gate: `semblon.gates.RULED_OUT`). Home Inspector + review-ui expose **Rule out**.
- **Product wire:** **CLOSED / DONE** by owner 2026-09-21 (`SEM-ARCH-V1.4` §I.5).
- **PROPOSED only (not landed):** dedicated `decisions.kind='rule_out'` CHECK expansion if policy discrimination proves insufficient.

Frozen rule: detector → observation; grouping → hypothesis; human → decision. `cluster ≠ person`. `group ≠ entity`. Unknown is valid.

Embedding envelope (conceptual, ARCH-001 name / ARCH-003 map): modality, provider/`pack_id`, dimensions, normalisation, version, vector. Incompatible spaces never compare. Face identity remains FaceKit/`pack_id` only. Full map: **Embedding envelope (ARCH-003)** below.

`ObservationProvider`: thin `FaceKitProvider` class in `semblon/providers.py` (CPU recorded). Ingest/identify still call `engine.load_app()`. No second provider is authorized. GPU is not claimed.

`ObservationGroup`: today's `clusters` — related under a model/config, not “the same thing”. Do not retune `eps=0.40`.

## Embedding envelope (ARCH-003)

Docs/conceptual. **No new columns.** Face identity `compare()` stays `pack_id` + dim + l2 payload (`semblon/compare.py`). `buffalo_l` is a family name, not the compare key.

| Envelope field | Today (face identity) | In store? |
|---|---|---|
| modality | implicit: face only | no separate column (face-shaped `faces`) |
| provider / pack_id | `runs.pack_id`, `faces.embedding_pack` | yes |
| dimensions | `faces.embedding_dim`, `runs.embedding_dim` | yes |
| normalisation | `runs.embedding_norm` CHECK `l2` | yes |
| version | packed inside `pack_id` (family@version/adapter/sha) | yes (packed) |
| vector | `faces.embedding` BLOB | yes (face only) |

**Legal:** face↔face inside the same `pack_id` and dim.

**Illegal:** `pack_id` mismatch; dim mismatch; silently mixing a future object/OCR/CLIP space into identity `compare()`; treating family name `buffalo_l` as the key.

No second embedding space exists. This slice does not add one. Grouping (`clusters`) and entities (`persons`) are not envelope fields.

## Metrics

FAR/FRR on confirmatory sets only. Mined tail is discovery. Remine does not refresh confirmatory.

Local dump confirmatory (`docs/FACE-002-CONFIRMATORY.md`): 22 pairs; FAR 0/11, FRR 1/11 at frozen threshold 0.60. That is harness-measurable on this dump, not a 10k or public-FRTE claim. Identify is 1:N vs named persons, never clusters. Cluster ≠ person. STRONG ≠ person until `name`. Pair labels ≠ cluster/person ground truth.

Gate index: `docs/FACE-GATES.md`. Incremental ingest + inbox are implemented (1.1). S7a sampled video ingest is implemented. `ingest --workers` hashes stills with bounded submission (single FaceAnalysis / single SQLite writer; `docs/PERF-WORKERS-HARNESS.md`); product default remains 1 until owner measure `default_gate` PASS + separate PR. No `--batch` / `embed_batch` until batched inference exists. Product-default workers>1 and GPU EP remain measurement-gated, not P1-blocked.
