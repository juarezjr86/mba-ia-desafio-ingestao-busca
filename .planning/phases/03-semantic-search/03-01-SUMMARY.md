---
phase: 03-semantic-search
plan: 01
subsystem: search
tags: [langchain-postgres, pgvector, gemini-embedding-001, cosine-distance, HNSW, semantic-search, RAG]

# Dependency graph
requires:
  - phase: 02-pdf-ingestion
    provides: populated pgvector collection "documents" with 768-dim Gemini embeddings
provides:
  - src/search.py — annotated CLI semantic search script, k=10, cosine distance scores
  - docs/LEARNING-rag.md — PT-BR companion doc covering RAG retrieval half (Part 1 of 2)
affects: [04-cli-chat, docs/LEARNING-rag.md will be extended in Phase 4 with generation section]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - Read-only PGVector via constructor (not from_documents) for search queries
    - similarity_search_with_score returns cosine DISTANCE not similarity — lower is better
    - Same embedding model required across ingest and search (768-dim gemini-embedding-001)

key-files:
  created:
    - src/search.py
    - docs/LEARNING-rag.md
  modified: []

key-decisions:
  - "PGVector constructor (not from_documents) for read-only search — from_documents would delete all stored vectors"
  - "k=10 explicit (not LangChain default k=4) — covers multi-part answers without overwhelming LLM context window"
  - "Output label is Distância coseno with (menor = mais similar) — prevents evaluator misreading low scores as bad results"

patterns-established:
  - "Search script follows identical 6-section PT-BR annotated structure as ingest.py"
  - "COLLECTION_NAME and EMBEDDING_MODEL constants must stay in sync between ingest.py and search.py"

requirements-completed: [SEARCH-01, SEARCH-02, SEARCH-03, SEARCH-04, LEARN-02]

# Metrics
duration: 3min
completed: 2026-03-18
---

# Phase 3 Plan 01: Semantic Search Summary

**Semantic search CLI (search.py) using PGVector read-only constructor + gemini-embedding-001, returning 10 results with cosine distance scores, plus PT-BR RAG retrieval learning doc**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-18T00:19:33Z
- **Completed:** 2026-03-18T00:22:45Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- `src/search.py` built with 6 PT-BR annotated sections matching ingest.py style exactly
- CLI + interactive fallback modes, explicit k=10, cosine distance labels with lower=better clarification
- `docs/LEARNING-rag.md` created covering RAG concept, semantic vs SQL search, cosine distance angle analogy, k=10 rationale, and read-only PGVector connection pattern
- Both queries tested end-to-end against live pgVector database — 10 thematically relevant results returned

## Task Commits

Each task was committed atomically:

1. **Task 1: Create src/search.py** - `67170cf` (feat)
2. **Task 2: Create docs/LEARNING-rag.md** - `f18274e` (docs)

## Smoke Test Output

```
$ python src/search.py "fechamento de estoque"

Top 10 resultados para: 'fechamento de estoque'

[1] Distância coseno: 0.2122  (menor = mais similar)
    transferidos como saldo inicial da data informada no parâmetro "Data-base para executar o
fechamento". Ao realizar a virada de saldos, o Sistema atualiza os registros do arquivo "SB9 — Saldos Iniciais"...

[2] Distância coseno: 0.2125  (menor = mais similar)
    MANUAL PROTHEUS ESTOQUE/CUSTOS — FECHAMENTO MENSAL DE ESTOQUE
    O fechamento de estoque é uma obrigação contábil e fiscal...

... [10 results total, all distance scores between 0.21 and 0.27]
```

Semantic relevance verified: `"custos variáveis"` query returned chunks discussing custo de entrada,
inventory recalculation, and stock procedures — all thematically relevant (scores 0.28–0.35).

## Files Created/Modified

- `src/search.py` — 6-section annotated semantic search script: imports, constants, query capture, PGVector connect, similarity_search_with_score(k=10), result display
- `docs/LEARNING-rag.md` — PT-BR RAG retrieval companion doc with lawyer analogy, SQL vs semantic search, embeddings as GPS coordinates, cosine distance angle analogy + interpretation table, k=10 tradeoff

## Decisions Made

- **PGVector constructor vs from_documents**: Used `PGVector(embeddings=..., ...)` constructor for read-only access. `from_documents()` would destroy the Phase 2 vector store. This is documented prominently in search.py comments.
- **"Distância coseno" label with "(menor = mais similar)"**: Counter-intuitive output (lower=better) needs explicit clarification or evaluators misread score 0.15 as "only 15% similar".
- **No `if __name__ == "__main__"` guard**: Consistent with ingest.py — single-purpose script for beginner audience, guard adds visual noise without benefit.

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered

None. The PGVector database was populated from Phase 2 and connected without errors. Cosine distance scores in the 0.21–0.35 range confirm excellent semantic match quality for the test queries.

## User Setup Required

None — no external service configuration required beyond what was already set up in Phase 1 (.env credentials, Docker pgVector).

## Next Phase Readiness

- `src/search.py` is ready to be called from `src/chat.py` in Phase 4
- `docs/LEARNING-rag.md` has the note explaining it will be extended with the Generation section in Phase 4
- The `vector_store.similarity_search_with_score(query, k=K)` pattern from search.py will be directly reused in chat.py's retrieval step

---
*Phase: 03-semantic-search*
*Completed: 2026-03-18*
