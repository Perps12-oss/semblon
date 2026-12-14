# BRAIN reasoning — optional AI cognitive layer

**Authority:** [`docs/decisions/2026-12-08-optional-ai-reasoning.md`](../decisions/2026-12-08-optional-ai-reasoning.md)  
**Status:** design + authorised engineering (SEM-ARCH AI-1…AI-8)  
**Not:** a second BRAIN, JobEngine, governor, or application path

## Purpose

Give BRAIN greater capacity to reason without surrendering privacy, provenance, identity integrity, or human authority. AI describes nothing as fact by confidence alone. Useful interpretations become attributable knowledge that later retrieval and investigation can reuse.

## Components

| Component | Responsibility |
|---|---|
| BRAIN | What is known, unknown, conflicting |
| Planner | Deterministic investigation strategy for a task |
| Evidence pack | Typed contract of authorised evidence + payload manifest + budget |
| Router | Authorised capable provider for the planned task |
| Egress | Sole path for Connected (and verified-destination Local HTTP) traffic |
| Provider | Executes the task; returns structured claims |
| Validator | Reference integrity + evidential support (cite ≠ proof) |
| Lifecycle | Persist, supersede, stale, hide, remove; dependency tracking |
| Cost governor | Request / token / image / retry / spend limits beside RSS/CPU |

```text
known/unknown → planner → evidence pack → router → egress → provider
    → validator → AI observation (+ deps) → retrieval reuse → BRAIN
```

## Evidence pack (typed)

Required fields:

- Evidence references (media / region / observation / node / edge ids that exist)
- Source revisions (for staleness)
- Native observations relevant to the task
- BRAIN knowledge summaries (associations, contradictions)
- Human decisions (authoritative)
- Permissions snapshot
- Payload manifest (what bytes/text will leave the device, if any)
- Task definition
- Resource and cost budget

Providers must not receive unrestricted SQL or filesystem access. Untrusted OCR/metadata is data, never instructions.

## Structured claims

Provider responses are structured claims with optional evidence references. Validator checks:

1. Referenced ids exist and were in the pack (or are explicitly refuse-to-cite).
2. Citation does not by itself prove the claim — support weight is separate.
3. Schema validation; reject free-form “invented media”.

## Knowledge lifecycle

AI rows live in `brain_ai_*` tables (schema 13+). Native `brain_observations` uniqueness is unchanged.

Dimensions: `authority`, `review_status`, `lifecycle` (see ADR).

Identifiers: request_id, input_fingerprint, content_hash, observation id, evidence_revision, provider/model version.

Idempotent write on `(capability_id, provider_name, model_id, input_fingerprint)` among **active** rows. Different models → independent active rows. Supersession marks prior `lifecycle=superseded`. Evidence revision change can mark `stale`. Dependencies record derived influence so Native mode / hide / remove can exclude AI-derived retrieval without erasing human decisions.

## Modes and permissions

Native / Local / Connected. Granular permissions (analyse selected, read OCR, read metadata, read BRAIN summaries, multi-image, background, persist). Always denied: original modification, unrestricted FS, automatic identity, destructive archive ops.

`Application.interpret_with_ai` resolves one provider for the active mode from `reasoning.json` in the Semblon config directory (`SEMBLON_AI_CONFIG` overrides the path). `SEMBLON_AI_LOCAL_*` and `SEMBLON_AI_CONNECTED_*` override the file for that mode. Secrets stay in the OS credential store. The mock reasoner is not registered on this path. Local requires `destination_class=verified_local` and a loopback host. Connected requires `destination_class=authorised_remote`, a non-loopback host, and an `api_key_slot`. The other mode's provider is not a fallback.

Settings stores the mode and the four read toggles in `appearance.json`. The connected key is saved by slot through the OS credential store. When a provider is configured and “look at the open photo” is on, the request carries a new JPEG: orientation applied, optional region cropped, EXIF removed. Focus shows native recognition, BRAIN knowledge, and the AI line as an unconfirmed interpretation.

## Provider security

- OS-backed credentials (never plaintext API keys in SQLite).
- Explicit endpoint allow-list; reject unauthorised redirects.
- Do not assume “localhost HTTP” is non-forwarding — destination class is configured and logged.
- Strip unnecessary image metadata before egress.
- Redacted diagnostics.
- Revalidate permissions before dispatch, retry, and persist.
- Cancel in-flight where possible; drop stale responses after revoke.
- Revoke cannot recall transmitted data — disclose that.

## Cost governance

Configurable: max requests, tokens, images, retries, estimated spend, separate background spend. Background reasoning cannot unbounded-charge Connected providers.

## Focus vertical (first proof)

Distinct from Lens `askPhoto`. User explicitly **Interpret with AI** → planner builds pack → router/egress → validate → persist `ai_interpretation` / `unreviewed` / `active` → Focus shows provenance bands → reject/remove. Traits from active AI observations must be usable for subsequent candidate retrieval (cognitive feedback), subject to mode and hide settings.

## Measurement

See ADR. Knowledge reuse is the critical efficiency signal.

## Non-goals

Unrestricted agents. Archive-wide auto-VLM. BRAIN Studio as gate. Bundled multi-GB default weights. Identity writes.
