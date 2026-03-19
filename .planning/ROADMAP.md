# Roadmap: Semantic Search System with PDF Ingestion

**Milestone:** v1.0 — MBA IA Assignment Submission
**Created:** 2026-03-14

---

## Phase Overview

| Phase | Name | Goal | Requirements |
|-------|------|------|--------------|
| 1 | 2/2 | Complete   | 2026-03-14 |
| 2 | 2/2 | Complete   | 2026-03-18 |
| 3 | 1/1 | Complete    | 2026-03-18 |
| 4 | 2/3 | In Progress|  |
| 5 | Documentation & Delivery | README, LEARNING docs finalized, public GitHub repo | DELIVER-01..04 |

---

## Phase 1: Infrastructure Setup

**Goal:** A working development environment where PostgreSQL + pgVector is running in Docker, Python venv is configured, and all dependencies install cleanly.

**Success Criteria:**
- `docker compose up -d` starts without errors
- `psql` or Python can connect to the database and `SELECT * FROM pg_extension WHERE extname = 'vector'` returns a row
- `pip install -r requirements.txt` completes without errors in a fresh venv
- `.env.example` documents all required variables; `.env` (git-ignored) is in place with real values

**Key Learning Objectives:**
- Why Docker exists and what "containerization" solves for reproducibility
- Why pgVector is an extension, not a separate database
- What `psycopg` v3 is and why it's different from `psycopg2`
- How environment variables protect API keys from being committed to git

**Files to Create:**
- `docker-compose.yml` — PostgreSQL + pgVector service
- `docker/init.sql` — `CREATE EXTENSION IF NOT EXISTS vector`
- `requirements.txt` — pinned dependencies
- `.env.example` — variable template
- `.gitignore` — exclude `.env`, `venv/`, `__pycache__/`, `*.pdf`
- `docs/LEARNING-infrastructure.md` — Docker, pgVector, psycopg concepts

**Requirements:** INFRA-01, INFRA-02, INFRA-03, INFRA-04, INFRA-05, INFRA-06, LEARN-06

**Plans:** 2/2 plans complete

Plans:
- [x] 01-01-PLAN.md — Docker + Python infrastructure files (docker-compose.yml, init.sql, requirements.txt, .env.example, .gitignore, src/ stubs)
- [x] 01-02-PLAN.md — Learning companion document (docs/LEARNING-infrastructure.md)

---

## Phase 2: PDF Ingestion Pipeline

**Goal:** `python src/ingest.py` loads `document.pdf`, splits it into chunks, generates embeddings, and stores vectors in PostgreSQL. Printout confirms how many documents and chunks were processed.

**Success Criteria:**
- `python src/ingest.py` runs without errors
- Database contains rows in `langchain_pg_embedding` matching expected chunk count
- Re-running the script is safe (idempotent behavior documented)
- Inline comments explain WHY each component exists
- `docs/LEARNING-ingestion.md` explains Document objects, text splitting, embeddings, pgVector storage

**Key Learning Objectives:**
- What a LangChain `Document` object is and why this abstraction exists
- Why `RecursiveCharacterTextSplitter` > `CharacterTextSplitter` for PDFs
- Why 1000 char chunks with 150 overlap is a principled default (chars ≈ one paragraph; 15% overlap prevents boundary cut-offs)
- What embeddings ARE (coordinate-based meaning representation) and why they enable semantic search
- How `PGVector.from_documents()` works under the hood

**Files to Create:**
- `src/ingest.py` — heavily annotated ingestion script
- `docs/LEARNING-ingestion.md` — companion learning document
- `document.pdf` — a sample PDF to test with (or documented placement instructions)

**Requirements:** INGEST-01..06, LEARN-01, LEARN-04

**Plans:** 2/2 plans complete

Plans:
- [x] 02-01-PLAN.md — src/ingest.py: complete annotated ingestion pipeline (INGEST-01..06 + LEARN-01) — verified end-to-end 2026-03-18
- [ ] 02-02-PLAN.md — docs/LEARNING-ingestion.md: PT-BR companion learning document (LEARN-04)

---

## Phase 3: Semantic Search

**Goal:** `python src/search.py` accepts a query, vectorizes it, and returns the 10 most semantically similar chunks from the database with their similarity scores.

**Success Criteria:**
- `python src/search.py "your question here"` returns results
- Output shows chunk text + similarity score for each of the k=10 results
- Results are semantically relevant (not just keyword matches)
- Inline comments explain cosine similarity, distance metrics, and how k affects results

**Key Learning Objectives:**
- How cosine similarity works (intuitive: "angle between meaning vectors")
- Why k=10 is a reasonable number (too few = miss multi-part answers; too many = overwhelm LLM context)
- How similarity search is fundamentally different from `LIKE '%keyword%'` SQL queries
- What the similarity scores mean and how to interpret them

**Files to Create:**
- `src/search.py` — annotated search script
- `docs/LEARNING-rag.md` (started — retrieval section)

**Requirements:** SEARCH-01..04, LEARN-02

**Plans:** 1/1 plans complete

Plans:
- [ ] 03-01-PLAN.md — src/search.py + docs/LEARNING-rag.md retrieval section (SEARCH-01..04, LEARN-02)

---

## Phase 4: CLI Chat Interface

**Goal:** `python src/chat.py` runs a REPL loop where the user types questions and receives answers grounded only in the PDF content. Questions outside the PDF context return the specified fallback message.

**Success Criteria:**
- REPL loop runs continuously until user exits
- Questions about PDF content get accurate, grounded answers
- Questions outside PDF context return "Não tenho informações necessárias para responder sua pergunta."
- Prompt template matches exactly the spec format (CONTEXTO + REGRAS + PERGUNTA DO USUÁRIO)
- Inline comments explain RAG pattern, prompt engineering decisions
- `docs/LEARNING-rag.md` complete with RAG vs fine-tuning, prompt engineering, hallucination prevention

**Key Learning Objectives:**
- The RAG pattern: why RETRIEVAL + GENERATION are two separate phases
- Why the LLM doesn't answer from training knowledge (prompt grounding)
- How the prompt template structures the task for the LLM
- RAG vs fine-tuning: when to use each, cost implications, update cycle
- What "hallucination" is and how the prompt prevents it

**Files to Create:**
- `src/chat.py` — heavily annotated CLI chat script
- `docs/LEARNING-rag.md` — complete RAG learning companion

**Requirements:** CHAT-01..07, LEARN-03, LEARN-05

**Plans:** 2/3 plans executed

Plans:
- [ ] 04-01-PLAN.md — src/chat.py + .env.example OPENAI_API_KEY (CHAT-01..07, LEARN-03)
- [ ] 04-02-PLAN.md — docs/LEARNING-rag.md generation sections 7-10 (LEARN-05)
- [ ] 04-03-PLAN.md — end-to-end human verification checkpoint

---

## Phase 5: Documentation & Delivery

**Goal:** The project is fully documented and ready for public GitHub submission as an MBA assignment deliverable.

**Success Criteria:**
- `README.md` walks a fresh user from zero to working chat in <10 minutes
- All three LEARNING.md documents are complete and reviewed
- Repository is public on GitHub
- Project passes a clean-environment smoke test following only the README
- All LEARNING docs use beginner-friendly language with analogies

**Key Documentation:**
- README sections: What this is, Prerequisites, Setup, Run, How it works, Learning resources
- LEARNING docs reviewed for beginner accessibility (analogies, not jargon)
- Code inline comments reviewed for completeness

**Files to Create/Finalize:**
- `README.md` — complete execution guide
- Review and polish all `docs/LEARNING-*.md` files
- Final review of inline comments in all `src/` files

**Requirements:** DELIVER-01..04

**Plans:** 2 plans

Plans:
- [ ] 05-01-PLAN.md — Fix bugs (.env.example, ingest.py comment, .gitignore) + write README.md in PT-BR (DELIVER-01, DELIVER-03, DELIVER-04)
- [ ] 05-02-PLAN.md — LEARNING docs review pass + human checkpoint: make repo public + smoke test (DELIVER-02, DELIVER-04)

---

## Dependencies Between Phases

```
Phase 1 (Infrastructure)
    └── Phase 2 (Ingestion)
            └── Phase 3 (Search)
                    └── Phase 4 (Chat)
                                └── Phase 5 (Docs)
```

**Phases are strictly sequential** — each phase depends on the previous one working correctly.

---

## Risk Register

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| `gpt-5-nano` model name not recognized by OpenAI API | Medium | Verify at runtime; fallback to `gpt-4o-mini` if needed |
| psycopg2 accidentally installed instead of psycopg v3 | High (beginner) | Explicit instructions in Phase 1; pinned `psycopg[binary]` in requirements.txt |
| Re-ingestion creates duplicate vectors | High | Document `docker compose down -v` reset procedure; consider idempotency via collection name |
| PDF has scanned pages (no text layer) | Medium | Note in README that PDFs must have text layer; no OCR support in v1 |
| OpenAI API rate limits during bulk embedding | Low | Single document; unlikely to hit limits for an MBA-scale PDF |

---
*Roadmap created: 2026-03-14*
*Last updated: 2026-03-19 — Phase 5 planned: 2 plans (05-01, 05-02)*
