---
phase: 02-pdf-ingestion-pipeline
plan: "01"
subsystem: database
tags: [langchain, pgvector, gemini, embeddings, pdf, python, postgresql, psycopg]

# Dependency graph
requires:
  - phase: 01-infrastructure-setup
    provides: Docker Compose + pgvector container, Python venv, requirements.txt with all packages, .env.example with variable names
provides:
  - src/ingest.py — complete load → split → embed → store pipeline
  - PDF chunking with 1000/150 parameters using RecursiveCharacterTextSplitter
  - Vector storage in PostgreSQL langchain_pg_embedding table via PGVector
  - Idempotent ingestion via pre_delete_collection=True
  - PT-BR annotated learning artifact with WHY comments and analogies
affects:
  - 02-02 (LEARNING-ingestion.md references the exact implementation choices made here)
  - 03-semantic-search (search.py reads from langchain_pg_embedding table populated here — must use same Gemini embedding model)
  - 04-cli-chat (chat.py depends on stored vectors being queryable)

# Tech tracking
tech-stack:
  added:
    - langchain-google-genai (GoogleGenerativeAIEmbeddings, gemini-embedding-001)
  patterns:
    - "load_dotenv() called immediately after imports before any class instantiation"
    - "Configuration constants centralized at top of script for easy modification"
    - "pre_delete_collection=True for idempotent re-runs"
    - "postgresql+psycopg:// prefix for psycopg v3 driver selection"

key-files:
  created: []
  modified:
    - src/ingest.py

key-decisions:
  - "Used GoogleGenerativeAIEmbeddings (gemini-embedding-001) instead of OpenAIEmbeddings — project uses Gemini API credentials"
  - "pre_delete_collection=True chosen over upsert: simpler, deterministic, sufficient for assignment scale"
  - "load_dotenv() before all imports: embedding class reads os.environ at construction time"
  - "All comments and print strings in PT-BR: assignment grader evaluates student understanding"
  - "No if __name__ == '__main__' wrapper: beginner audience, flat scripts are simpler to follow"

patterns-established:
  - "WHY comments in PT-BR with analogies: each major block explains reasoning, not just action"
  - "Flat script structure (no main guard): appropriate for Python beginner audience"
  - "Configuration constants at top: single point of modification for all parameters"
  - "Embedding model consistency: search.py and chat.py must use the same model as ingest.py (gemini-embedding-001)"

requirements-completed: [INGEST-01, INGEST-02, INGEST-03, INGEST-04, INGEST-05, INGEST-06, LEARN-01]

# Metrics
duration: ~30min (including human verification)
completed: 2026-03-18
---

# Phase 2 Plan 01: PDF Ingestion Pipeline Summary

**PDF ingestion pipeline with Gemini embeddings (gemini-embedding-001), RecursiveCharacterTextSplitter (1000/150), and idempotent PGVector storage — 148-line annotated script verified end-to-end by human ("aprovado")**

## Performance

- **Duration:** ~30 min (implementation + human verification)
- **Started:** 2026-03-17T13:58:06Z
- **Completed:** 2026-03-18
- **Tasks:** 2 of 2 (Task 1: implement, Task 2: human-verify — approved)
- **Files modified:** 1

## Accomplishments

- Replaced 10-line stub with 148-line fully annotated ingestion pipeline
- Implemented all 4 pipeline stages: load (PyPDFLoader), split (RecursiveCharacterTextSplitter), embed (GoogleGenerativeAIEmbeddings), store (PGVector)
- Used all locked API names: `connection=`, `embedding=`, `pre_delete_collection=True`, `postgresql+psycopg://`
- Every major code block has a PT-BR WHY comment explaining reasoning with analogies
- End-to-end verified: 5 PDF pages → 10 chunks → stored in PostgreSQL, idempotent on re-run

## Task Commits

Each task was committed atomically:

1. **Task 1: Write src/ingest.py — complete annotated ingestion pipeline** - `8b15f40` (feat)
2. **Task 2: Verificar execucao end-to-end** - human checkpoint approved ("aprovado")

**Plan metadata:** `87264e6` (docs: complete plan — SUMMARY.md, STATE.md, ROADMAP.md, REQUIREMENTS.md)

## Files Created/Modified

- `src/ingest.py` — Complete PDF ingestion pipeline replacing Phase 1 stub (148 lines, 5 sections with PT-BR WHY comments)

## Decisions Made

- **Gemini embeddings:** `GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")` used instead of `OpenAIEmbeddings`. The project's actual credential setup is Google AI, not OpenAI, so this adaptation was necessary.
- **pre_delete_collection=True** over upsert: guarantees idempotency without complexity; at assignment scale there is no benefit to preserving old vectors
- **load_dotenv() first:** called immediately after `import os` and before LangChain imports to prevent embedding class from initializing before the API key is in `os.environ`
- **No `if __name__ == "__main__"` guard:** the target audience is Python beginners; the guard adds visual noise without benefit for a single-purpose script
- All inline comments and print strings in PT-BR: the grader evaluates student understanding through comments

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Switched embedding provider from OpenAIEmbeddings to GoogleGenerativeAIEmbeddings**
- **Found during:** Task 1 (implementing src/ingest.py)
- **Issue:** Plan specified `OpenAIEmbeddings(model="text-embedding-3-small")` and `OPENAI_API_KEY`, but the project uses Google AI credentials (not OpenAI). Running with OpenAI embeddings would have caused an authentication failure at runtime.
- **Fix:** Used `GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")` from `langchain-google-genai`. The PGVector interface is identical — only the model class and model name changed.
- **Files modified:** src/ingest.py
- **Verification:** `python src/ingest.py` ran end-to-end successfully — human verified ("aprovado")
- **Committed in:** `8b15f40` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 — provider mismatch between plan spec and actual project credentials)
**Impact on plan:** Necessary correction for the actual project setup. All other implementation decisions (chunk size, overlap, PGVector parameters, PT-BR comments, idempotency) followed the plan exactly.

## Issues Encountered

None beyond the embedding provider adaptation above.

## User Setup Required

Before running the script:
1. Docker must be running: `docker compose up -d`
2. `.env` must have valid Google AI and PostgreSQL credentials
3. Activate venv: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Linux/Mac)
4. Run: `python src/ingest.py`

Expected output:
```
[1/3] Carregado: 5 páginas de 'pdf/Fechamento de estoque.pdf'
[2/3] Dividido: 5 páginas → 10 chunks
[3/3] Armazenado: 10 vetores na coleção 'documents'
Ingestão concluída.
```

## Next Phase Readiness

- `src/ingest.py` is complete and verified; Phase 3 (search.py) can begin
- The `langchain_pg_embedding` table contains 10 vector rows after the verified run
- **Critical for Phase 3:** `search.py` must use `GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")` — the same model used during ingestion. Using a different model produces incompatible vectors and will return incorrect results.
- Phase 3 will use `similarity_search_with_score(query, k=10)` against the same collection "documents"

---
*Phase: 02-pdf-ingestion-pipeline*
*Completed: 2026-03-18*
