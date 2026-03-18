---
phase: 02-pdf-ingestion-pipeline
plan: "02"
subsystem: documentation
tags: [langchain, pgvector, gemini, embeddings, pdf, python, learning-doc, pt-br]

# Dependency graph
requires:
  - phase: 02-pdf-ingestion-pipeline
    plan: "01"
    provides: src/ingest.py with Gemini embeddings — the implementation this document explains
provides:
  - docs/LEARNING-ingestion.md — PT-BR companion learning document for src/ingest.py
affects:
  - 03-semantic-search (LEARNING-search.md should mirror this document's structure)
  - 04-cli-chat (LEARNING-chat.md should mirror this document's structure)

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Learning docs mirror structure of previous phase docs (LEARNING-infrastructure.md) for consistency"
    - "Analogies precede technical definitions — analogy-first structure for beginner audience"
    - "Technical terms (Document, PGVector, embedding, chunk) kept in English as code identifiers"

key-files:
  created:
    - docs/LEARNING-ingestion.md
  modified: []

key-decisions:
  - "Documented gemini-embedding-001 (768 dimensions) instead of plan-template OpenAI text-embedding-3-small (1536 dims) — matches actual implementation in src/ingest.py"
  - "Used 7-section structure mirroring LEARNING-infrastructure.md for project consistency"
  - "Included critical warning about embedding model consistency between ingest.py and search.py"

patterns-established:
  - "LEARNING docs always reference the actual implementation, never the original plan spec if they differ"
  - "Each conceptual section: analogy first, then why it matters, then technical details"

requirements-completed: [LEARN-04]

# Metrics
duration: ~10min
completed: 2026-03-18
---

# Phase 2 Plan 02: LEARNING-ingestion.md Summary

**PT-BR companion learning document for the PDF ingestion pipeline — 309 lines covering Document objects, RecursiveCharacterTextSplitter rationale, Gemini embeddings (gemini-embedding-001), and PGVector.from_documents() internals with idempotency explanation**

## Performance

- **Duration:** ~10 min
- **Started:** 2026-03-18T21:13:46Z
- **Completed:** 2026-03-18
- **Tasks:** 1 of 1
- **Files modified:** 1

## Accomplishments

- Created `docs/LEARNING-ingestion.md` — 309 lines, entirely in PT-BR
- All five required sections present: Document object, text splitting, embeddings, PGVector internals, correct parameter names
- All required analogies present: shipping container, GPS coordinates, filing cabinet, apagar o quadro
- Reflects actual implementation with Gemini embeddings (gemini-embedding-001, 768 dims) not plan-template OpenAI
- SQL verification commands included for post-ingestion checks
- Critical warning included: search.py must use the same gemini-embedding-001 model

## Task Commits

Each task was committed atomically:

1. **Task 1: Write docs/LEARNING-ingestion.md — PT-BR companion learning document** - `28aa9b7` (docs)

**Plan metadata:** *(included in final metadata commit)*

## Files Created/Modified

- `docs/LEARNING-ingestion.md` — PT-BR learning companion for `src/ingest.py` (309 lines, 7 sections)

## Decisions Made

- **Adapted embedding dimensions:** Plan template stated "1536 floats" (OpenAI text-embedding-3-small). Actual model is `gemini-embedding-001` with 768 dimensions. The document was written with the correct 768 dimension figure to match the actual implementation.
- **Added embedding consistency warning:** A dedicated callout warns that `search.py` must use the same `gemini-embedding-001` model — missing this would produce silent wrong results during semantic search.
- **7-section structure:** Mirrored the heading numbering pattern of `docs/LEARNING-infrastructure.md` for project consistency.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corrected embedding dimensions from 1536 to 768**
- **Found during:** Task 1 (writing the document)
- **Issue:** Plan template specified "text-embedding-3-small → 1536 floats". The actual model used in `src/ingest.py` is `gemini-embedding-001`, which produces 768 dimensions by default. Writing 1536 would be factually incorrect.
- **Fix:** All dimension references in the document use 768, and the actual model name `gemini-embedding-001` is used throughout.
- **Files modified:** docs/LEARNING-ingestion.md
- **Verification:** Document verified to reference `gemini-embedding-001` and 768 dimensions, not OpenAI values.
- **Committed in:** `28aa9b7` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 — factual correction of embedding dimensions to match actual model)
**Impact on plan:** Necessary correction — the learning document must match the actual code. All other content (analogies, section structure, PT-BR language, idempotency explanation, parameter table) followed the plan exactly.

## Issues Encountered

None.

## User Setup Required

None — this plan produces only a documentation file with no external service dependencies.

## Next Phase Readiness

- Phase 2 is now fully complete: `src/ingest.py` (verified end-to-end) + `docs/LEARNING-ingestion.md`
- Phase 3 (semantic search — `search.py`) can begin
- **Critical for Phase 3:** `search.py` must use `GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")` — same model as ingestion
- `docs/LEARNING-search.md` (Phase 3 learning doc) should follow the same 7-section analogy-first structure established here

## Self-Check: PASSED

- `docs/LEARNING-ingestion.md` exists: FOUND
- Task commit `28aa9b7` exists: FOUND
- Metadata commit `ef71e8c` exists: FOUND

---
*Phase: 02-pdf-ingestion-pipeline*
*Completed: 2026-03-18*
