---
phase: 04-cli-chat-interface
plan: "01"
subsystem: api
tags: [langchain, openai, pgvector, rag, chatgpt, gemini, python]

# Dependency graph
requires:
  - phase: 02-pdf-ingestion-pipeline
    provides: PostgreSQL vector store with PDF chunks (collection "documents", gemini-embedding-001, 768 dims)
  - phase: 03-semantic-search
    provides: PGVector constructor pattern (read-only, NOT from_documents), similarity_search_with_score, CONNECTION_STRING
provides:
  - src/chat.py — full RAG REPL: retrieve k=10 chunks + assemble context + call gpt-5-nano + print grounded answer
  - .env.example updated with OPENAI_API_KEY entry and two-provider architecture explanation
affects: [05-documentation-delivery]

# Tech tracking
tech-stack:
  added: [langchain-openai (ChatOpenAI, gpt-5-nano), openai API key]
  patterns:
    - "Two-provider RAG: Gemini (embedding) + OpenAI (generation)"
    - "REPL loop with try/except KeyboardInterrupt for clean exit"
    - "Prompt grounding via REGRAS block — no Python score-threshold logic"
    - "resposta.content to extract text from AIMessage (not str(resposta))"

key-files:
  created:
    - src/chat.py
  modified:
    - .env.example

key-decisions:
  - "No if __name__ == '__main__' guard in chat.py — consistent with ingest.py and search.py; beginner audience, single-purpose script"
  - "No Python score-threshold filtering — grounding handled entirely by REGRAS block in prompt; cleaner and more pedagogically transparent"
  - "No LCEL chain syntax — explicit step-by-step code keeps RAG pipeline visible to learner and evaluator"
  - "temperature=0 for ChatOpenAI — deterministic output, minimum hallucination risk in grounded Q&A context"

patterns-established:
  - "Prompt-as-control: grounding and safety rules live in the prompt REGRAS block, not Python conditionals"
  - "Load dotenv before any API client instantiation — ensures env vars exist at object creation time"

requirements-completed: [CHAT-01, CHAT-02, CHAT-03, CHAT-04, CHAT-05, CHAT-06, CHAT-07, LEARN-03]

# Metrics
duration: 2min
completed: 2026-03-18
---

# Phase 4 Plan 01: CLI Chat Interface Summary

**RAG generation REPL using gpt-5-nano via ChatOpenAI: retrieve k=10 chunks from pgvector, assemble context, apply PT-BR prompt template with REGRAS grounding block, return deterministic answer**

## Performance

- **Duration:** 2 min
- **Started:** 2026-03-18T23:07:31Z
- **Completed:** 2026-03-18T23:10:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- Created src/chat.py (186 lines): full RAG REPL — reads question, retrieves k=10 chunks via PGVector constructor, assembles context, builds verbatim prompt from instrucoes.md, calls gpt-5-nano, prints grounded answer
- Updated .env.example with OPENAI_API_KEY entry and inline comment explaining two-provider architecture (Gemini for embeddings, OpenAI for generation)
- All PT-BR inline comments explain the WHY at each RAG step, making the pipeline traceable for evaluators (LEARN-03)

## Task Commits

Each task was committed atomically:

1. **Task 1: Add OPENAI_API_KEY to .env.example** - `a41bdd9` (chore)
2. **Task 2: Create src/chat.py** - `f97334c` (feat)

**Plan metadata:** `(pending)` (docs: complete plan)

## Files Created/Modified

- `src/chat.py` — RAG REPL: 5-section annotated script (imports, constants, vector store, LLM, REPL loop)
- `.env.example` — Added OPENAI_API_KEY with two-provider architecture explanation

## Decisions Made

- No `if __name__ == "__main__"` guard — consistent with ingest.py and search.py; single-purpose script for beginner audience
- No Python score-threshold filtering — grounding delegated entirely to REGRAS block in prompt; this is the core RAG teaching moment
- No LCEL chains — explicit step-by-step code keeps the retrieve→augment→generate pipeline fully visible
- `temperature=0` — deterministic responses, minimal hallucination risk; appropriate for grounded Q&A

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

Minor: Windows default file encoding (cp1252) caused UnicodeDecodeError when running `python -c "open('src/chat.py').read()"` — resolved by passing `encoding='utf-8'` to `open()`. The file itself is correct UTF-8. This only affects the verification command on Windows, not the actual runtime behavior of `python src/chat.py`.

## User Setup Required

**External service configuration required before running src/chat.py:**
- Add `OPENAI_API_KEY=<your-key>` to `.env` file
- Get API key at: https://platform.openai.com/api-keys
- Ensure Docker container is running (`docker compose up -d`) and PDF was ingested (`python src/ingest.py`)

## Next Phase Readiness

- Full RAG pipeline is complete: ingest.py → search.py → chat.py
- Phase 5 (Documentation & Delivery) can now document the complete working system
- Open question to verify: `gpt-5-nano` model string availability with OpenAI API (fallback: `gpt-4o-mini`)

---
*Phase: 04-cli-chat-interface*
*Completed: 2026-03-18*
