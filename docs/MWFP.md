# Semblon Desktop — Minimum Working Finished Product (MWFP)

**Authority:** product completeness definition for Desktop.  
**Product contract:** [`docs/PRODUCT.md`](PRODUCT.md)  
**Sequenced outcomes:** [`docs/ROADMAP.md`](ROADMAP.md)  
**Evidence:** [`docs/BUILD-STATUS.md`](BUILD-STATUS.md)  
**Optional AI:** [`docs/decisions/2026-12-08-optional-ai-reasoning.md`](decisions/2026-12-08-optional-ai-reasoning.md)

MWFP defines when Desktop is product-complete. It is not a second governance programme and not an implementation plan.

Native intelligence must satisfy its own release requirements with AI disabled. Local and Connected AI are opt-in completeness criteria for AI-enhanced configurations.

| Domain | Completeness intent | AI role |
|---|---|---|
| Archive | Enter, browse, Focus, honest missing/moved paths, originals untouched by erase | Optional interpretation of selected media |
| Identity | FaceKit-only; cluster → review → person → name; unknown valid | Never assigns or merges identity |
| BRAIN | Evidence, graph, Related, human object decisions, provenance | Cognitive extension; not a parallel store |
| Optional AI reasoning | Absent or governed Local/Connected with egress, lifecycle, measurement | Modes Native / Local / Connected |
| Discovery | Point → understand → find; category checks; kept finds | Trait reuse + later NL planning (AI-5) |
| Temporal intelligence | Ribbon / loupe / day context | Optional change-over-time investigation |
| Deduplication | Honest duplicate handling without silent archive loss | Assist investigation only |
| Production workspace | PySide6 `semblon shell` → Application | AI visible in Field/Focus/Lens/Discover as landed |
| Data sovereignty | Local-first; Connected only when authorised; inspectable activity | Explicit permissions + cost limits |
| Distribution | Signed, versioned package; BYO identity weights; generative weights not default-bundled | Optional model download |

Status of each row is recorded in BUILD-STATUS as slices land. ROADMAP sequences user outcomes that close gaps against this ledger.
