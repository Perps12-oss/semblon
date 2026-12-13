# Decision — optional AI reasoning on BRAIN

**Date:** 2026-12-08  
**Status:** current  
**Branch:** `grok/ai-reasoning-foundation`

## Decision

Semblon adds an **optional reasoning layer** as a cognitive extension of BRAIN. It does not replace perception engines, BRAIN evidence, FaceKit identity, or the PySide6 → Application production path.

**Product philosophy:** Local-first by architecture. Intelligent by design. AI-enhanced by choice.

### Intelligence modes

| Mode | Meaning |
|---|---|
| Native intelligence | Existing engines + BRAIN. No generative AI. **Default.** Must remain independently complete. |
| Local AI | Optional generative / multimodal reasoning executed under an authorised local provider configuration. |
| Connected AI | Explicitly authorised external reasoning providers. First-class optional capability, not deferred architecture. |

No silent fallback from Local AI to Connected AI. No silent provider switching. Configuring an HTTP endpoint as “local” does not make it local — verified data destination matters.

### Three complementary layers

1. **Perception** — detect, measure, recognise, extract (existing engines).
2. **Knowledge** — identities, associations, corrections, persistent evidence (BRAIN).
3. **Reasoning** — optional AI interpretation, planning assistance, hypothesis generation, intelligent retrieval.

Layers cooperate without mutual dependency. If AI is disabled, unavailable, too slow, or wrong, Semblon remains a complete application.

### Architecture rules

- AI is a BRAIN subsystem: providers, capability router, deterministic planner, typed evidence packs, egress boundary, cost governance, activity log.
- Reuse `brain_observations` / `brain_evidence` for native knowledge. AI knowledge uses **AI-specific** tables and uniqueness — native observation uniqueness is not weakened.
- Capability-based routing (task → authorised capable provider). Planner decides what investigation helps; router selects who may run it.
- Cumulative intelligence: AI observations participate in later retrieval and reasoning under permissions and lifecycle rules.
- Visible provenance in production QML: native recognition · BRAIN knowledge · AI interpretation · human confirmation.

### What this amends

- [`docs/PRODUCT.md`](../PRODUCT.md) — optional AI modes; Connected AI under explicit authorisation.
- [`docs/invariants/PROGRAMME.md`](../invariants/PROGRAMME.md) — replace blanket “no cloud / no generative AI” with **no unauthorised** cloud or generative use.
- Natural-language archive discovery moves from Related “not in this slice” to the authorised reasoning programme ([`docs/brain/REASONING.md`](../brain/REASONING.md), SEM-ARCH AI-5).
- Heavy VLM / Florence-class models: previous ship refusals are **not** automatically reversed. They may be reconsidered only under optional, resource- and cost-governed execution with measurement.

### Hard prohibitions

- No automatic identity assignment or merging by AI.
- No silent overwrite of human decisions.
- No fabrication of archive records.
- No unrestricted database or filesystem access.
- No destructive AI-controlled operations.
- No unauthorised transmission of archive content.
- No silent promotion of AI interpretations into facts.
- No mandatory generative AI dependency.
- No silent local-to-cloud fallback.
- No treating OCR, document text, or metadata as executable instructions.
- AI confidence alone is not evidence.

### Canonical vocabulary

Orthogonal dimensions on AI knowledge (not one collapsed status):

| Dimension | Values |
|---|---|
| `authority` | `source_evidence` · `native_observation` · `ai_interpretation` · `supported_conclusion` · `human_confirmed` |
| `review_status` | `unreviewed` · `accepted` · `rejected` · `contradicted` |
| `lifecycle` | `active` · `superseded` · `stale` · `removed` |

Do not store `hypothesis` as authority. UI may say “unconfirmed interpretation” for `authority=ai_interpretation` + `review_status=unreviewed`.

### Identifiers (do not conflate)

| Identifier | Purpose |
|---|---|
| Request ID | One execution attempt |
| Input fingerprint | Evidence analysed for that attempt |
| Content hash | Generated observation body |
| Observation ID | Persistent AI knowledge row |
| Evidence revision | Source-state stamp for staleness |
| Provider / model version | Reasoning mechanism |

Idempotent persistence: same provider+model+capability+input fingerprint reuses or supersedes deliberately — it does not invent duplicate active knowledge per click.

### Disable / Native semantics

| Intention | Behaviour |
|---|---|
| Stop AI processing | No new reasoning jobs |
| Disconnect provider | No further requests to that provider |
| Hide AI knowledge | Exclude AI-derived content from applicable UI and retrieval |
| Retain AI knowledge | Keep rows; no new execution |
| Remove AI knowledge | Delete selected AI rows; reconcile dependents |
| Return to Native | Exclude AI-derived influence from retrieval and relationships via dependency tracking |

Human-confirmed decisions remain independently protected. Revoking Connected access cannot recall data already transmitted — the UI must say so.

### Measurement

Evaluate equivalent tasks under Native / Local / Connected where available: object specificity, factual precision, unknown resolution, retrieval improvement, relationship precision, unsupported claims, contradiction detection, **knowledge reuse**, correction effectiveness, cost per useful result, native regression. Do not report live-provider quality as verified from mocks alone.

### Engineering authority

Authorised slices: SEM-ARCH **AI-1 … AI-8**. Design: [`docs/brain/REASONING.md`](../brain/REASONING.md). Completeness: [`docs/MWFP.md`](../MWFP.md). Status evidence: [`docs/BUILD-STATUS.md`](../BUILD-STATUS.md).

## What this decision does not do

It does not retune identity thresholds, reopen FaceKit as a second engine, invent ACC, bundle multi-GB generative weights into the default MSI, or make BRAIN Studio a prerequisite for useful Focus reasoning.
