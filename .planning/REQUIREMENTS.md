# Requirements: Semantic Search System with PDF Ingestion

**Defined:** 2026-03-14
**Core Value:** A working CLI where asking a question returns an answer grounded ONLY in the ingested PDFs — demonstrating mastery of the full load → split → embed → store → retrieve → generate pipeline.

---

## v1 Requirements

### Infrastructure (INFRA)

- [ ] **INFRA-01**: Docker Compose starts a PostgreSQL + pgVector database with `docker compose up -d`
- [ ] **INFRA-02**: `CREATE EXTENSION IF NOT EXISTS vector` runs automatically on database initialization (via init.sql)
- [ ] **INFRA-03**: Python virtual environment (`venv`) is created and documented
- [ ] **INFRA-04**: `requirements.txt` installs all dependencies correctly (langchain-postgres, psycopg[binary], not psycopg2)
- [ ] **INFRA-05**: `.env.example` documents required environment variables (OPENAI_API_KEY, DB connection string)
- [ ] **INFRA-06**: Project directory matches the mandated structure: `docker-compose.yml`, `requirements.txt`, `.env.example`, `src/ingest.py`, `src/search.py`, `src/chat.py`, `document.pdf`, `README.md`

### Ingestion Pipeline (INGEST)

- [x] **INGEST-01**: `src/ingest.py` loads a PDF file using `PyPDFLoader` from `langchain_community.document_loaders`
- [x] **INGEST-02**: Text is split into chunks of exactly 1000 characters with 150-character overlap using `RecursiveCharacterTextSplitter`
- [x] **INGEST-03**: Each chunk is converted to an embedding vector using `GoogleGenerativeAIEmbeddings` with model `gemini-embedding-001` (project uses Google AI credentials, not OpenAI)
- [x] **INGEST-04**: Vectors are stored in PostgreSQL via `PGVector` from `langchain_postgres`
- [x] **INGEST-05**: Script is idempotent — re-running does not create duplicate vectors (handled via collection reset or documented `docker compose down -v` reset procedure)
- [x] **INGEST-06**: Script prints progress feedback (documents loaded, chunks created, vectors stored)

### Semantic Search (SEARCH)

- [x] **SEARCH-01**: `src/search.py` connects to the vector store and performs similarity search
- [x] **SEARCH-02**: Similarity search uses `similarity_search_with_score(query, k=10)` returning 10 nearest neighbors
- [x] **SEARCH-03**: Results are displayed with similarity scores for diagnostic/learning purposes
- [x] **SEARCH-04**: Script accepts a query as input (argument or prompt) and returns formatted results

### CLI Chat Interface (CHAT)

- [x] **CHAT-01**: `src/chat.py` runs a continuous REPL loop: user types a question, system returns an answer, loop repeats
- [x] **CHAT-02**: User question is vectorized and searched against the vector store (k=10)
- [x] **CHAT-03**: Retrieved chunks are assembled into a context block and injected into the specified prompt template
- [x] **CHAT-04**: Prompt template matches exactly the spec: CONTEXTO + REGRAS + fallback phrase + PERGUNTA DO USUÁRIO
- [x] **CHAT-05**: LLM model is `gpt-5-nano` (verify availability; fallback to `gpt-4o-mini` if unavailable)
- [x] **CHAT-06**: Answer is grounded ONLY in PDF content — questions outside context return "Não tenho informações necessárias para responder sua pergunta."
- [x] **CHAT-07**: CLI exits gracefully (Ctrl+C or empty input)

### Learning Documentation (LEARN)

- [x] **LEARN-01**: `src/ingest.py` contains rich inline comments explaining WHY each step exists, not just what it does
- [x] **LEARN-02**: `src/search.py` contains inline comments explaining similarity search, cosine distance, and k value effects
- [x] **LEARN-03**: `src/chat.py` contains inline comments explaining the RAG pattern and prompt engineering decisions
- [x] **LEARN-04**: `docs/LEARNING-ingestion.md` — companion doc covering: PDF loaders, text splitting rationale, embedding concepts, pgVector storage
- [x] **LEARN-05**: `docs/LEARNING-rag.md` — companion doc covering: RAG pattern, why k=10, prompt engineering, hallucination prevention, RAG vs fine-tuning
- [x] **LEARN-06**: `docs/LEARNING-infrastructure.md` — companion doc covering: Docker containerization rationale, pgVector architecture, why not dedicated vector DBs

### Delivery (DELIVER)

- [x] **DELIVER-01**: `README.md` contains clear execution instructions: setup venv, configure .env, start Docker, run ingest, run chat
- [ ] **DELIVER-02**: Project is in a public GitHub repository
- [x] **DELIVER-03**: `document.pdf` is included (or README documents where to place it)
- [x] **DELIVER-04**: Project works end-to-end from a clean environment following only the README instructions

---

## v2 Requirements

### Enhanced Retrieval

- **V2-01**: Support ingesting multiple PDF files in a single run
- **V2-02**: Display source page numbers in chat answers
- **V2-03**: Configurable k value via CLI argument
- **V2-04**: Similarity score threshold guard (skip generation if max score too low)

### Advanced RAG

- **V2-05**: Conversational memory (multi-turn questions referencing previous context)
- **V2-06**: HyDE (Hypothetical Document Embedding) for improved retrieval
- **V2-07**: Support for Gemini embeddings (models/embedding-001) as an alternative to OpenAI

### Developer Experience

- **V2-08**: Automated test for ingestion (verify expected number of chunks created)
- **V2-09**: Logging with configurable verbosity

---

## Out of Scope

| Feature | Reason |
|---------|--------|
| Web UI / REST API | CLI is sufficient for learning the pipeline; UI adds complexity without pedagogical value |
| Authentication / multi-user | Single-user local tool; security hardening is out of scope for this assignment |
| Real-time / folder-watching ingestion | Batch ingestion sufficient for the MBA deliverable |
| Fine-tuning | Contrasted with RAG in LEARNING.md but not implemented; RAG is the demonstrated approach |
| Non-PDF document types | Assignment specifies PDF; generalization is a v2 concern |
| pyproject.toml / poetry | Assignment spec mandates `requirements.txt` + `venv` |
| psycopg2 support | langchain-postgres requires psycopg v3; supporting both adds complexity |

---

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| INFRA-01 | Phase 1 | Pending |
| INFRA-02 | Phase 1 | Pending |
| INFRA-03 | Phase 1 | Pending |
| INFRA-04 | Phase 1 | Pending |
| INFRA-05 | Phase 1 | Pending |
| INFRA-06 | Phase 1 | Pending |
| INGEST-01 | Phase 2 | Complete |
| INGEST-02 | Phase 2 | Complete |
| INGEST-03 | Phase 2 | Complete |
| INGEST-04 | Phase 2 | Complete |
| INGEST-05 | Phase 2 | Complete |
| INGEST-06 | Phase 2 | Complete |
| SEARCH-01 | Phase 3 | Complete |
| SEARCH-02 | Phase 3 | Complete |
| SEARCH-03 | Phase 3 | Complete |
| SEARCH-04 | Phase 3 | Complete |
| CHAT-01 | Phase 4 | Complete |
| CHAT-02 | Phase 4 | Complete |
| CHAT-03 | Phase 4 | Complete |
| CHAT-04 | Phase 4 | Complete |
| CHAT-05 | Phase 4 | Complete |
| CHAT-06 | Phase 4 | Complete |
| CHAT-07 | Phase 4 | Complete |
| LEARN-01 | Phase 2 | Complete |
| LEARN-02 | Phase 3 | Complete |
| LEARN-03 | Phase 4 | Complete |
| LEARN-04 | Phase 2 | Complete |
| LEARN-05 | Phase 4 | Complete |
| LEARN-06 | Phase 1 | Complete |
| DELIVER-01 | Phase 5 | Complete |
| DELIVER-02 | Phase 5 | Pending |
| DELIVER-03 | Phase 5 | Complete |
| DELIVER-04 | Phase 5 | Complete |

**Coverage:**
- v1 requirements: 30 total
- Mapped to phases: 30
- Unmapped: 0 ✓

---
*Requirements defined: 2026-03-14*
*Last updated: 2026-03-18 — Phase 2 verified complete (INGEST-01..06, LEARN-01, LEARN-04); INGEST-03 description corrected to reflect actual Gemini implementation*
