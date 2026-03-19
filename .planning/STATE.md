---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
current_phase: Phase 5 — Documentation & Delivery (05-02 Task 1 complete, awaiting checkpoint)
status: in_progress
last_updated: "2026-03-19T15:41:00Z"
progress:
  total_phases: 5
  completed_phases: 4
  total_plans: 10
  completed_plans: 9
---

# Project State

**Last updated:** 2026-03-19
**Current phase:** Phase 5 — Documentation & Delivery (05-02 Task 1 complete, checkpoint pending)
**Overall progress:** 5 / 5 phases started; 9/10 plans complete (05-02 partial — LEARNING-rag.md corrected)
**Last session stopped at:** Completed 05-02 Task 1 — LEARNING-rag.md corrected (ChatGoogleGenerativeAI/gemini-2.5-flash-lite); paused at checkpoint:human-verify for GitHub publication + smoke test

---

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-03-14)

**Core value:** A working CLI that answers questions grounded ONLY in the ingested PDFs — demonstrating mastery of the full load → split → embed → store → retrieve → generate pipeline.
**Current milestone:** v1.0 — MBA IA Assignment Submission

---

## Current Position

**Next action:** Awaiting human checkpoint (Task 2): make GitHub repo public + run end-to-end smoke test following README. Type "aprovado" to continue and finalize plan 05-02.

**What's ahead:**
1. Phase 1: Infrastructure Setup — Docker, Python venv, requirements.txt, .env
2. Phase 2: PDF Ingestion Pipeline — ingest.py + LEARNING docs
3. Phase 3: Semantic Search — search.py
4. Phase 4: CLI Chat Interface — chat.py + RAG LEARNING docs
5. Phase 5: Documentation & Delivery — README, GitHub

---

## Phase Status

| Phase | Name | Status | Plans | Summary |
|-------|------|--------|-------|---------|
| 1 | Infrastructure Setup | **Complete** | 2 | 01-01-SUMMARY.md, 01-02-SUMMARY.md |
| 2 | PDF Ingestion Pipeline | **Complete** | 2 | 02-01-SUMMARY.md, 02-02-SUMMARY.md |
| 3 | Semantic Search | **Complete** | 1 | 03-01-SUMMARY.md |
| 4 | CLI Chat Interface | **Complete** | 2 | 04-01-SUMMARY.md, 04-02-SUMMARY.md |
| 5 | Documentation & Delivery | **In Progress** | 2 (partial) | 05-01-SUMMARY.md, 05-02-SUMMARY.md (partial — checkpoint pending) |

---

## Key Context

### Assignment Spec
- Source: `docs/instrucoes.md`
- Deliverable: Public GitHub repo + README with execution instructions
- Grading criteria: Working system + demonstrable understanding of each component
- Language: Portuguese (prompt templates and CLI output are in PT-BR)

### Fixed Parameters (do not change)
- Chunk size: 1000 characters
- Overlap: 150 characters
- Embedding model: `text-embedding-3-small`
- LLM: `gpt-5-nano` (verify availability at runtime; fallback: `gpt-4o-mini`)
- k value: 10 nearest neighbors
- Text splitter: `RecursiveCharacterTextSplitter`

### Mandatory Project Structure
```
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── src/
│   ├── ingest.py
│   ├── search.py
│   └── chat.py
├── document.pdf
└── README.md
```

### Critical Package Notes
- Use `langchain-postgres` (NOT `langchain-community.vectorstores.PGVector` — deprecated)
- Use `psycopg[binary]` (psycopg v3, NOT `psycopg2-binary`)
- Connection string prefix: `postgresql+psycopg://` (not `postgresql+psycopg2://`)
- Docker image: `pgvector/pgvector:pg16` (not the old `ankane/pgvector`)

### Learner Profile
- Python beginner — explain concepts with analogies, not just technical definitions
- MBA assignment context — explanations must be demonstrable to evaluators
- Learning style: Both inline comments AND companion LEARNING.md docs
- Workflow: Interactive mode

---

## Decisions Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-03-14 | `RecursiveCharacterTextSplitter` over `CharacterTextSplitter` | Recursive guarantees chunk size compliance with irregular PDF whitespace |
| 2026-03-14 | `langchain-postgres` package | `langchain-community` PGVector is deprecated in v0.3+ |
| 2026-03-14 | psycopg v3 (`psycopg[binary]`) | Required by `langchain-postgres`; psycopg2 will fail |
| 2026-03-14 | HNSW index with cosine distance | Best out-of-box ANN performance; cosine correct for normalized embeddings |
| 2026-03-14 | Phases are strictly sequential | Each phase is a prerequisite for the next (infra → ingest → search → chat) |
| 2026-03-14 | PT-BR learning docs use analogies-first structure | MBA assignment: evaluator needs to see student understanding, not just working code |
| 2026-03-14 | Document four pitfalls (vs three required) | Port 5432 conflict is a real failure mode; over-documenting pitfalls has no downside |
| 2026-03-17 | `pre_delete_collection=True` over upsert | Simpler, deterministic idempotency at assignment scale — no benefit to preserving old vectors |
| 2026-03-17 | No `if __name__ == "__main__"` guard in ingest.py | Beginner audience; guard adds visual noise without benefit for a single-purpose script |
| 2026-03-18 | `GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")` instead of `OpenAIEmbeddings` | Project uses Gemini API credentials; OpenAI embeddings would fail authentication. All phases (search, chat) must use the same model. |
| 2026-03-18 | LEARNING-ingestion.md documents 768 dims (gemini-embedding-001) not 1536 (OpenAI plan template) | Learning doc must match actual implementation — factual accuracy over plan template fidelity |
| 2026-03-18 | PGVector constructor (not from_documents) for search.py | from_documents deletes the collection — read-only search must use constructor |
| 2026-03-18 | "Distância coseno (menor = mais similar)" label in search output | Counter-intuitive lower=better output needs explicit clarification for evaluators |
| 2026-03-18 | Few-shot prompting (3 EXAMPLES in prompt) documented in LEARNING-rag.md | LLMs learn from patterns, not just instructions — 3 examples make refusal behavior consistent, not just described |
| 2026-03-18 | RAG vs Fine-tuning decision table added to LEARNING-rag.md | Evaluator needs decision framework: RAG chosen because document is source of truth, questions are dynamic, pipeline is auditable |
| 2026-03-18 | temperature=0 for ChatOpenAI in chat.py | Deterministic output; higher temperature increases hallucination risk in grounded Q&A context |
| 2026-03-18 | Grounding via REGRAS block in prompt, not Python score-threshold | Prompt is the control mechanism — no Python filtering needed; cleaner, more pedagogically transparent |
| 2026-03-18 | No LCEL chains in chat.py | Explicit retrieve→augment→generate steps keep the RAG pipeline traceable for learner and evaluator |
| 2026-03-19 | README written in PT-BR with 11 sections | Evaluator must be able to reach working chat in under 10 minutes following only the README |
| 2026-03-19 | OPENAI_API_KEY removed from .env.example | chat.py uses ChatGoogleGenerativeAI — OpenAI key is stale and causes evaluator confusion |
| 2026-03-19 | ingest.py comments corrected to 768/gemini-embedding-001 | Comments must match actual implementation — 1536/text-embedding-3-small was factually wrong |
| 2026-03-19 | LEARNING-rag.md Section 7 corrected to ChatGoogleGenerativeAI/gemini-2.5-flash-lite | Learning doc must match actual implementation — ChatOpenAI/gpt-5-nano was stale after Phase 4 model switch |

---

## Open Questions

- [ ] Verify `gpt-5-nano` model string is valid with OpenAI API (Phase 4)
- [ ] Confirm exact `langchain-postgres` version pin compatible with psycopg v3 (Phase 1)
- [x] Check whether `PGVector.from_documents()` supports upsert/deduplication in current version (Phase 2) — resolved: used pre_delete_collection=True for idempotency

---

## Research Summary

See `.planning/research/SUMMARY.md` for key findings.
Research files:
- `01-langchain-ingestion.md` — Document loaders, text splitting, LangChain v0.3 packages
- `02-pgvector.md` — pgVector architecture, indexes, similarity metrics, Docker setup
- `03-rag-embeddings.md` — RAG pattern, embedding models, k value, hallucination prevention
- `04-docker-setup.md` — Docker Compose, Python project structure, pitfalls

---
*State initialized: 2026-03-14*
