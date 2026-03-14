# Research Summary — Semantic Search with PDF Ingestion

**Synthesized:** 2026-03-14
**Agents:** 4 parallel researchers covering LangChain ingestion, pgVector, RAG/embeddings, Docker setup

---

## Critical Decisions Confirmed by Research

| Decision | Confirmed Approach | Why |
|----------|-------------------|-----|
| Text splitter | `RecursiveCharacterTextSplitter` (NOT `CharacterTextSplitter`) | Recursive tries `\n\n → \n → space → ""` — guarantees all chunks fit within size even with irregular PDF whitespace |
| Vector store package | `langchain-postgres` (NOT `langchain-community.vectorstores.PGVector`) | `langchain-community` version is deprecated as of LangChain v0.3 |
| Database driver | `psycopg` v3 (`pip install psycopg[binary]`) — NOT `psycopg2` | `langchain-postgres` requires v3; connection string uses `postgresql+psycopg://` |
| Index type | HNSW with cosine distance | No training step needed, handles incremental inserts, better out-of-the-box performance than IVFFlat |
| Similarity metric | Cosine similarity | text-embedding-3-small produces normalized vectors; cosine is the correct metric |
| k value | k=10 | k=1 misses multi-part questions; k=50 triggers "lost in the middle" degradation; k=10 uses ~2,500 tokens of context budget |
| Embedding model | `text-embedding-3-small` | Outperforms ada-002 on MTEB benchmarks at ~5x lower cost |

---

## Key Findings by Area

### LangChain Ingestion (Agent 1)

- `PyPDFLoader` produces one `Document` per PDF page with `{"source": filename, "page": N}` metadata automatically
- The `Document` object is the core abstraction — every later phase builds on it
- 1000 char chunks ≈ one paragraph of prose (natural "fact" granularity); 150-char overlap (15%) prevents boundary cut-offs without causing retrieval redundancy
- LangChain v0.3 split into separate packages: `langchain-community`, `langchain-text-splitters`, `langchain-openai`, `langchain-postgres`
- **Most likely setup failure:** Installing `psycopg2-binary` instead of `psycopg[binary]`

### pgVector (Agent 2)

- pgVector is NOT a compromise — for a single-service stack, it's the right tool. Dedicated vector DBs (Pinecone, Qdrant) add operational overhead for no benefit at MBA-project scale
- pgVector extends PostgreSQL with a `vector` column type and `<=>` (cosine), `<->` (L2), `<#>` (inner product) operators
- `CREATE EXTENSION IF NOT EXISTS vector` in an init SQL file is mandatory — the Docker image compiles pgvector in but does NOT auto-activate it
- Official Docker image: `pgvector/pgvector:pg16` (NOT the old `ankane/pgvector`)
- LangChain auto-creates `langchain_pg_embedding` and `langchain_pg_collection` tables — but does NOT create performance indexes. Must `CREATE INDEX USING hnsw` explicitly after ingestion.

### RAG Patterns & Embeddings (Agent 3)

- RAG = "just-in-time knowledge injection" — the vector DB acts as a librarian handing curated pages to the LLM right before it answers
- Anti-hallucination prompt requires three elements: "ONLY from context" + exact fallback phrase + "do NOT use external knowledge"
- The spec's exact prompt template is correctly designed — use it as-is
- Most common RAG failure is **retrieval miss** (not generation) — the 150-char overlap in chunking is the primary mitigation
- `gpt-5-nano` is an unusual model name — may be a new model or placeholder; verify availability at runtime
- Advanced concepts for LEARNING.md: HyDE, re-ranking, multi-query retrieval

### Docker & Python Setup (Agent 4)

- Project structure is **mandated verbatim** by `docs/instrucoes.md` — do not deviate
- Python runs OUTSIDE Docker; only PostgreSQL runs in Docker — `localhost:5432` is correct from Python
- Re-ingestion creates DUPLICATES — `langchain-postgres` inserts new rows each time. Fix: `docker compose down -v` before re-ingesting
- `requirements.txt` (not pyproject.toml) is the correct tool — it's what the spec mandates
- `venv` activation is the single most common beginner failure point — must be prominent in README

---

## Pitfalls to Highlight in LEARNING.md

1. **psycopg2 vs psycopg v3** — wrong driver causes cryptic connection errors
2. **Missing `CREATE EXTENSION vector`** — pgvector image doesn't auto-activate; error messages are confusing
3. **Re-ingestion duplicates** — running ingest.py twice creates duplicate vectors; need `docker compose down -v` reset
4. **venv not activated** — packages install globally, version conflicts occur silently
5. **`localhost` in Docker** — Python connects to `localhost:5432`; this works because port is published
6. **`gpt-5-nano` model name** — verify this is the correct OpenAI model string at runtime
7. **Chars ≠ tokens** — 1000 char chunks ≈ 250 tokens; beginners confuse these

---

## Architecture Mental Models (for LEARNING.md)

| Concept | Analogy |
|---------|---------|
| Embeddings | Map coordinates for meaning — similar meanings cluster near each other in multi-dimensional space |
| pgVector | A filing cabinet that sorts by "meaning" instead of alphabetically |
| RAG | An open-book exam — the LLM can use the retrieved "cheat sheet" but can't make up answers |
| Chunks | Flash cards — each card is one idea/paragraph that can be retrieved independently |
| k=10 | "Give me the 10 most relevant flash cards for this question" |
| Docker | A self-contained recipe that guarantees anyone can recreate the exact same environment |

---

## Open Questions (Verify at Runtime)

1. `gpt-5-nano` — confirm this model string is available via `ChatOpenAI`
2. Exact `langchain-postgres` version pin compatible with `psycopg[binary]` as of March 2026
3. Whether `PGVector.from_documents()` has upsert/deduplication support in current version
4. pgvector version in `pgvector/pgvector:pg16` image — may be 0.7.x or 0.8.x as of early 2026
