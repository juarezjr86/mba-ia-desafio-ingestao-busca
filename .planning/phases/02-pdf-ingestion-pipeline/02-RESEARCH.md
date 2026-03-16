# Phase 2: PDF Ingestion Pipeline — Research

**Researched:** 2026-03-16
**Domain:** LangChain document ingestion, text splitting, OpenAI embeddings, pgVector storage
**Confidence:** HIGH — all critical API signatures verified against the installed packages in the project venv

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| INGEST-01 | `src/ingest.py` loads PDF using `PyPDFLoader` from `langchain_community.document_loaders` | PyPDFLoader API verified in installed venv (langchain-community 0.4.1). PDF in `pdf/` directory is confirmed loadable — 5 pages, 10 chunks with 1000/150 params. |
| INGEST-02 | Text split into 1000-char chunks with 150-char overlap using `RecursiveCharacterTextSplitter` | Verified in venv (langchain-text-splitters 1.1.1). Actual test run confirmed 10 chunks from sample PDF. |
| INGEST-03 | Each chunk converted to embedding vector using `OpenAIEmbeddings` with `text-embedding-3-small` | langchain-openai 1.1.11 installed. `OPENAI_API_KEY` env var path confirmed. |
| INGEST-04 | Vectors stored in PostgreSQL via `PGVector` from `langchain_postgres` | langchain-postgres 0.0.17 installed. `from_documents()` signature verified directly. Key param is `connection=` (NOT `connection_string=`). |
| INGEST-05 | Script is idempotent — re-running does not create duplicate vectors | `pre_delete_collection=True` in `from_documents()` is the correct mechanism in v0.0.17. Alternatively: instantiate PGVector with `pre_delete_collection=True` then call `add_documents()`. |
| INGEST-06 | Script prints progress feedback (documents loaded, chunks created, vectors stored) | Pure Python `print()` calls. Research identifies the exact quantities to report and when. |
| LEARN-01 | `src/ingest.py` contains rich inline comments explaining WHY each step exists | Research provides full WHY rationale for every component: Document object, recursive splitting, 1000/150 params, embeddings, PGVector.from_documents() internals. |
| LEARN-04 | `docs/LEARNING-ingestion.md` covers PDF loaders, text splitting rationale, embedding concepts, pgVector storage | Research provides all conceptual content: analogies, decision rationale, and beginner-friendly explanations in PT-BR. |
</phase_requirements>

---

## Summary

Phase 2 implements the complete ingestion pipeline: PDF file on disk becomes 1536-dimensional vectors stored in PostgreSQL. The pipeline has four distinct steps — load, split, embed, store — each handled by a dedicated LangChain component. Every component uses the `Document` object as its input/output contract, which is the core abstraction to understand.

All critical packages are already installed in the project venv and verified. The `langchain-postgres` package (v0.0.17) has a different constructor signature than older documentation suggests: the parameter is `connection=` (not `connection_string=`), and `embeddings=` is the first positional argument (not `embedding_function=`). These distinctions matter for correct code. The `from_documents()` class method accepts `pre_delete_collection=True` to ensure idempotency.

A real sample PDF already exists in the `pdf/` subdirectory (`Fechamento de estoque.pdf` — a TOTVS inventory manual, 5 pages, produces 10 chunks with the mandated 1000/150 parameters). The script must reference this path correctly.

**Primary recommendation:** Use `PGVector.from_documents(documents=chunks, embedding=embeddings_model, connection=conn_str, collection_name="documents", pre_delete_collection=True)` — this one call handles embedding + storage + idempotency together.

---

## Standard Stack

### Core

| Library | Installed Version | Purpose | Why Standard |
|---------|------------------|---------|--------------|
| `langchain-community` | 0.4.1 | `PyPDFLoader` lives here | Third-party loader integrations are in community package |
| `langchain-text-splitters` | 1.1.1 | `RecursiveCharacterTextSplitter` | Split from core in v0.3+ — must be listed separately |
| `langchain-openai` | 1.1.11 | `OpenAIEmbeddings` | Provider-specific package, maintained by OpenAI |
| `langchain-postgres` | 0.0.17 | `PGVector` vector store | Replaces deprecated `langchain-community` PGVector |
| `pypdf` | 6.8.0 | PDF text extraction (required by PyPDFLoader) | PyPDFLoader does NOT auto-install pypdf |
| `psycopg[binary]` | 3.3.3 | PostgreSQL driver | langchain-postgres requires psycopg v3, NOT psycopg2 |
| `python-dotenv` | 1.2.2 | Load `.env` into `os.environ` | Standard .env management |

All packages are already in `requirements.txt` (frozen from the project venv).

### Supporting

| Library | Installed Version | Purpose | When to Use |
|---------|------------------|---------|-------------|
| `langchain-core` | 1.2.19 | `Document` base class | Imported automatically; useful for type hints |
| `openai` | 2.28.0 | Direct OpenAI API (auto-dependency) | Not imported directly in ingest.py |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `PyPDFLoader` | `PyMuPDFLoader` (pymupdf) | PyMuPDF has better text extraction for complex layouts but adds a binary dependency. Use PyPDFLoader since PDF is confirmed to load correctly. |
| `from_documents()` | `add_documents()` on existing store | `from_documents()` is the clean one-call pattern for a fresh ingestion. `add_documents()` is better for incremental additions but needs separate store instantiation. |

**Installation:** Already complete. No new packages needed.

---

## Architecture Patterns

### Recommended Project Structure (existing, confirmed by Phase 1)

```
project root/
├── docker-compose.yml         # PostgreSQL + pgVector service
├── docker/
│   └── init.sql               # CREATE EXTENSION vector (runs on first container start)
├── requirements.txt           # All dependencies (frozen)
├── .env                       # Real credentials (git-ignored)
├── .env.example               # Template (committed)
├── pdf/
│   └── Fechamento de estoque.pdf  # Sample PDF (confirmed loadable)
├── src/
│   ├── ingest.py              # THIS PHASE — to be written
│   ├── search.py              # Phase 3
│   └── chat.py                # Phase 4
└── docs/
    ├── LEARNING-infrastructure.md  # Phase 1 (done)
    └── LEARNING-ingestion.md       # THIS PHASE — to be written
```

**Note:** The spec says `document.pdf` at root, but the actual PDF lives in `pdf/Fechamento de estoque.pdf`. The script must use the correct path. Either reference `pdf/Fechamento de estoque.pdf` directly or create a `document.pdf` symlink/copy at root. Recommend documenting the actual path in the script and noting it in LEARNING-ingestion.md.

### Pattern 1: The Four-Step Ingestion Pipeline

**What:** Load → Split → Embed+Store (PGVector handles embed and store as one operation)
**When to use:** Every time the script runs. Steps are sequential and each feeds the next.

```python
# Source: verified against langchain-postgres 0.0.17 in project venv

import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

load_dotenv()  # Must be before any OpenAI calls

# Step 1: Load
PDF_PATH = "pdf/Fechamento de estoque.pdf"
loader = PyPDFLoader(PDF_PATH)
documents = loader.load()                     # List[Document], one per page
print(f"Loaded {len(documents)} pages from {PDF_PATH}")

# Step 2: Split
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150,
    add_start_index=True,
)
chunks = splitter.split_documents(documents)  # List[Document], many per page
print(f"Split into {len(chunks)} chunks")

# Step 3+4: Embed and Store (PGVector does both in one call)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

CONNECTION_STRING = (
    f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:"
    f"{os.getenv('POSTGRES_PASSWORD')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB')}"
)

vector_store = PGVector.from_documents(
    documents=chunks,
    embedding=embeddings,                     # Note: 'embedding', not 'embedding_function'
    connection=CONNECTION_STRING,             # Note: 'connection', not 'connection_string'
    collection_name="documents",
    pre_delete_collection=True,               # Idempotency: wipe before re-ingesting
)
print(f"Stored {len(chunks)} vectors in PostgreSQL collection 'documents'")
```

### Pattern 2: The Document Object — Universal Data Contract

**What:** Every pipeline step speaks `Document`. Splitting preserves metadata and extends it.
**When to use:** Understanding this makes every error message and debug output make sense.

```python
# Source: verified — actual metadata from running PyPDFLoader on project PDF

# After loader.load(), each Document has:
# doc.page_content  → the text of that page
# doc.metadata      → dict with: source, page, page_label, total_pages,
#                     producer, creator, title, author, subject, etc.

# After splitter.split_documents(), each chunk has:
# chunk.page_content  → the chunk text (≤ 1000 chars)
# chunk.metadata      → ALL parent metadata PLUS:
#                       'start_index': character offset in original page text

# Example from actual run on project PDF:
# chunks[0].metadata = {
#   'source': 'pdf/Fechamento de estoque.pdf',
#   'page': 0,
#   'page_label': '1',
#   'total_pages': 5,
#   'start_index': 0,
#   'title': 'MANUAL PROTHEUS',
#   ...
# }
```

### Pattern 3: Connection String Construction

**What:** Build the PostgreSQL connection string from individual env vars.
**When to use:** In every script that connects to the database (ingest.py, search.py, chat.py).

```python
# Source: matches .env.example variable names from Phase 1

CONNECTION_STRING = (
    f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:"
    f"{os.getenv('POSTGRES_PASSWORD')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB')}"
)
# Produces: postgresql+psycopg://user:password@localhost:5432/vectordb
# Note: 'postgresql+psycopg' (v3 driver) — NOT 'postgresql+psycopg2'
```

### Anti-Patterns to Avoid

- **`connection_string=` in PGVector():** The v0.0.17 constructor uses `connection=`, not `connection_string=`. Using the wrong name silently passes `None` and causes a confusing connection error.
- **`from langchain_community.vectorstores import PGVector`:** This is the DEPRECATED import path. Always use `from langchain_postgres import PGVector`.
- **`from langchain.document_loaders import PyPDFLoader`:** This is the pre-v0.3 monolithic import. Always use `from langchain_community.document_loaders import PyPDFLoader`.
- **Calling `PGVector.from_documents()` without `pre_delete_collection=True`:** Every run inserts new rows. Two runs = double the chunks in the database. search.py and chat.py will return duplicates.
- **Forgetting `load_dotenv()` before OpenAI calls:** `OpenAIEmbeddings()` reads `OPENAI_API_KEY` from `os.environ` automatically — but only if `load_dotenv()` was called first. Without it, you get `AuthenticationError`.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF text extraction | Custom `pypdf` parsing loop | `PyPDFLoader` | Handles encoding, page iteration, metadata injection automatically |
| Text chunking algorithm | Custom string splitting | `RecursiveCharacterTextSplitter` | Handles edge cases: no paragraph breaks, mid-word splits, overlap math |
| Embedding API calls | Direct `openai.embeddings.create()` loop | `OpenAIEmbeddings` inside `PGVector.from_documents()` | Batching, retry logic, and LangChain type system handled for you |
| PostgreSQL vector INSERT | Custom SQL with `psycopg` | `PGVector.from_documents()` | Handles schema creation, serialization, collection management |
| Idempotency logic | Hash-based deduplication | `pre_delete_collection=True` | One flag replaces a complex "check if exists" system |

**Key insight:** PGVector.from_documents() is doing three things in a loop: calling OpenAI's embeddings API for each chunk, then inserting (text, vector, metadata) into PostgreSQL. The abstraction value is in the batching, error handling, and schema management — none of which are trivial to replicate correctly.

---

## Common Pitfalls

### Pitfall 1: Wrong PGVector Parameter Names (v0.0.17 breaking change from older docs)

**What goes wrong:** Code from tutorials uses `connection_string=` or `embedding_function=` as keyword arguments. In langchain-postgres 0.0.17, these parameters are named `connection=` and `embedding=`. The wrong name causes a TypeError or silently passes None.

**Why it happens:** Most online examples were written for older langchain-community PGVector, which had different parameter names.

**How to avoid:** Use the signatures verified against the installed package:
- Constructor: `PGVector(embeddings=..., connection=..., collection_name=...)`
- `from_documents()`: `PGVector.from_documents(documents=..., embedding=..., connection=..., collection_name=...)`

**Warning signs:** `TypeError: __init__() got an unexpected keyword argument 'connection_string'`

### Pitfall 2: PDF Path Resolution

**What goes wrong:** The assignment spec says `document.pdf` at project root, but the actual PDF is in `pdf/Fechamento de estoque.pdf`. `PyPDFLoader("document.pdf")` fails with `FileNotFoundError`.

**Why it happens:** The actual project deviated from the spec's exact placement.

**How to avoid:** Use `pdf/Fechamento de estoque.pdf` as the path in ingest.py, OR create a `document.pdf` at root (copy or symlink). The LEARNING-ingestion.md should document this clearly with instructions for replacing it.

**Recommendation:** Use the `pdf/` subdirectory path in the script but add a comment explaining where to place a different PDF.

### Pitfall 3: Re-Ingestion Without `pre_delete_collection=True`

**What goes wrong:** Running `python src/ingest.py` a second time creates 10 more rows (for this PDF). The database now has 20 rows. `similarity_search(k=10)` returns duplicate chunks. The LLM receives the same passage multiple times.

**Why it happens:** `PGVector.from_documents()` calls `add_documents()` which always INSERTs new rows.

**How to avoid:** Always pass `pre_delete_collection=True` to `from_documents()`. This drops the collection before inserting. For this assignment this is the correct idempotency strategy (see INGEST-05).

**Warning signs:** After running ingest.py twice, `SELECT COUNT(*) FROM langchain_pg_embedding` returns double the expected count.

### Pitfall 4: The Sample PDF Produces Only 10 Chunks

**What goes wrong:** The test PDF (`Fechamento de estoque.pdf`) is a 5-page document that produces only 10 chunks. If a student's evaluator questions the low chunk count, it may look like the script isn't working.

**Why it happens:** The PDF has light text content — mostly whitespace and structured manual entries. 10 chunks is correct and expected for this document.

**How to avoid:** The script's print output should clearly state both page count AND chunk count. Inline comments should explain that chunk count depends on PDF content density.

**Warning signs:** Evaluator confusion. Mitigate by documenting the expected output in the script.

### Pitfall 5: Metadata Keys Have Changed in langchain-community 0.4.1

**What goes wrong:** Older tutorials show `doc.metadata['page']` returning an integer page number. In the installed version, the metadata dict contains additional keys: `producer`, `creator`, `creationdate`, `title`, `author`, `subject`, `moddate`, `source`, `total_pages`, `page`, `page_label`. Code checking `if 'source' in metadata` works fine, but code assuming minimal metadata may behave unexpectedly.

**Why it happens:** PyPDFLoader in langchain-community 0.4.1 extracts full PDF XMP metadata, not just source/page.

**How to avoid:** Treat `doc.metadata` as "may contain more than expected." Access specific keys, don't assume a minimal schema. Print `chunks[0].metadata` during development to see the actual structure.

### Pitfall 6: `create_extension=True` Redundancy

**What goes wrong:** Nothing fails, but understanding is muddied. The init.sql in Phase 1 already runs `CREATE EXTENSION IF NOT EXISTS vector`. The `PGVector` constructor has `create_extension=True` as default. Both work — they're both safe due to `IF NOT EXISTS`.

**Why it happens:** LangChain added `create_extension` as a convenience for environments where you can't control the init SQL.

**How to avoid:** Leave `create_extension=True` (default) in the constructor. It's safe to run twice. The comment in the code should acknowledge both mechanisms exist.

---

## Code Examples

Verified patterns from running against the actual installed packages:

### Complete ingest.py Structure

```python
# Source: verified against langchain-postgres 0.0.17, langchain-community 0.4.1,
#         langchain-text-splitters 1.1.1, langchain-openai 1.1.11 in project venv

import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

# WHY load_dotenv() here at the top?
# os.environ is set up once at process start. If we call load_dotenv() after
# importing OpenAIEmbeddings, it's fine — we just can't construct OpenAIEmbeddings()
# without the key being in os.environ at that moment.
load_dotenv()

# ─── CONFIGURATION ──────────────────────────────────────────────────────────
PDF_PATH = "pdf/Fechamento de estoque.pdf"
COLLECTION_NAME = "documents"
CHUNK_SIZE = 1000    # characters
CHUNK_OVERLAP = 150  # characters (15% overlap)
EMBEDDING_MODEL = "text-embedding-3-small"

CONNECTION_STRING = (
    f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:"
    f"{os.getenv('POSTGRES_PASSWORD')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB')}"
)

# ─── STEP 1: LOAD ───────────────────────────────────────────────────────────
loader = PyPDFLoader(PDF_PATH)
documents = loader.load()
print(f"[1/3] Loaded: {len(documents)} pages from '{PDF_PATH}'")

# ─── STEP 2: SPLIT ──────────────────────────────────────────────────────────
splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    add_start_index=True,
)
chunks = splitter.split_documents(documents)
print(f"[2/3] Split: {len(documents)} pages → {len(chunks)} chunks")

# ─── STEP 3+4: EMBED + STORE ────────────────────────────────────────────────
embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)

vector_store = PGVector.from_documents(
    documents=chunks,
    embedding=embeddings,
    connection=CONNECTION_STRING,
    collection_name=COLLECTION_NAME,
    pre_delete_collection=True,   # idempotency: safe to re-run
)
print(f"[3/3] Stored: {len(chunks)} vectors in collection '{COLLECTION_NAME}'")
print("Ingestion complete.")
```

### Verifying the Result (for debugging/learning)

```python
# After ingestion, verify rows exist in the database:
# (This is for the LEARNING.md — shows what PGVector created)

# From psql or any SQL client:
# SELECT COUNT(*) FROM langchain_pg_embedding;
# -- Should return: {len(chunks)}

# SELECT document, cmetadata->>'page', cmetadata->>'source'
# FROM langchain_pg_embedding LIMIT 3;
# -- Shows: text content, page number, source filename for first 3 chunks
```

### What PGVector.from_documents() Does Internally

```
For each chunk in chunks:
    1. Calls OpenAI API: embeddings.embed_documents([chunk.page_content])
       → Returns [[float, float, ...]]  (1536 floats for text-embedding-3-small)

    2. Runs SQL INSERT:
       INSERT INTO langchain_pg_embedding
           (id, collection_id, embedding, document, cmetadata)
       VALUES
           (uuid, collection_uuid, '[0.02, -0.31, ...]'::vector,
            'chunk text here', '{"source": "pdf/...", "page": 0, ...}'::jsonb)

Result: langchain_pg_embedding has len(chunks) new rows.
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `from langchain.vectorstores import PGVector` | `from langchain_postgres import PGVector` | LangChain v0.3 (2024) | `community` version deprecated; must use `langchain-postgres` package |
| `connection_string=` kwarg | `connection=` kwarg | langchain-postgres 0.0.x → 0.0.17 | Tutorials using old name silently fail |
| `embedding_function=` kwarg (old PGVector) | `embedding=` (new PGVector) | When migrated to langchain-postgres | Same issue — wrong kwarg name |
| `langchain.document_loaders` | `langchain_community.document_loaders` | v0.2 package split | Old import path causes ImportError |
| `PyPDF2` library | `pypdf` library | pypdf project renamed (2023) | Requirements.txt must say `pypdf`, not `PyPDF2` |

**Deprecated/outdated:**
- `from langchain.vectorstores import PGVector`: broken in v0.3+
- `psycopg2-binary`: incompatible with langchain-postgres; only `psycopg[binary]` works
- `connection_string=` parameter name: renamed to `connection=` in langchain-postgres

---

## Learning Content for LEARNING-ingestion.md (PT-BR)

The companion document must cover these concepts at beginner level, in PT-BR, with analogies:

### Why the Document Object Exists

**Analogy:** Like a shipping container in logistics — any type of cargo (PDF, Word, HTML) goes inside a standard container. The crane (splitter), the ship (embedder), and the port (vector store) all handle the same container shape without caring what's inside.

**Technical answer:** It provides a universal contract so all pipeline stages can be written once and reused with any source. `page_content` holds the text; `metadata` holds context. Both survive all transformations.

### Why RecursiveCharacterTextSplitter Over CharacterTextSplitter

**Analogy:** CharacterTextSplitter is like cutting a book by counting characters and cutting at exactly position 1000, regardless of whether you're mid-word, mid-sentence, or mid-paragraph. RecursiveCharacterTextSplitter is like a careful editor who first tries to cut between chapters, then between paragraphs, then between sentences, then between words — only cutting mid-word as an absolute last resort.

**Technical answer:** The recursive version tries `["\n\n", "\n", " ", ""]` in order. This guarantees chunks never exceed `chunk_size` while preserving as much semantic boundary as possible. CharacterTextSplitter on a single separator can produce oversized chunks if the separator is never found.

### Why 1000 Characters With 150 Overlap

**On chunk size:** 1000 characters ≈ 150-200 words ≈ one paragraph of prose. This is the natural granularity of a "fact" in a document. Small enough to be specific when retrieved; large enough that the retrieved text makes sense in isolation.

**On overlap:** Like having the last sentence of one flashcard repeated as the first sentence of the next. If a question spans the boundary between two chunks, at least one chunk will contain both halves of the connection. 150 characters ≈ one full sentence — exactly the right amount to prevent boundary cut-offs without wasting storage.

### What Embeddings Are and Why They Enable Semantic Search

**Analogy 1 (map coordinates):** GPS assigns coordinates (lat, lon) to physical locations. Two nearby cities have similar coordinates. Embeddings assign coordinates (1536 numbers) to meanings. Two similar meanings have similar coordinates. Semantic search = "find coordinates close to my question's coordinates."

**Analogy 2 (filing cabinet):** A keyword search filing cabinet organizes by exact word — "car" and "automobile" are in different drawers. An embedding filing cabinet organizes by meaning — "car" and "automobile" are in the same drawer because they mean the same thing.

**Why 1536 dimensions:** The number is determined by the model's training. You can't interpret individual dimensions — the model learned to encode meaning into this specific format. All that matters is: same input always produces the same output, and similar meanings produce similar vectors.

### How PGVector.from_documents() Works

**What the one call does:**
1. For each chunk: calls OpenAI API → gets 1536 floats back
2. Constructs SQL INSERT with (text, vector, metadata) as columns
3. PostgreSQL stores the vector in a `vector(1536)` column type (provided by the pgVector extension)
4. Later, similarity_search() will compare your question's vector against all stored vectors using the `<=>` cosine distance operator

**Why PostgreSQL and not a file:** The HNSW index enables fast approximate nearest-neighbor search. Without it, searching 10,000 chunks would mean 10,000 distance calculations per query. The HNSW index reduces this to O(log n) lookups.

---

## Open Questions

1. **PDF placement — `pdf/` subdirectory vs. project root**
   - What we know: PDF is in `pdf/Fechamento de estoque.pdf`; spec says `document.pdf` at root
   - What's unclear: Should we move it, copy it, or just use the correct path in the script?
   - Recommendation: Use `pdf/Fechamento de estoque.pdf` as the path in ingest.py, and document in LEARNING-ingestion.md that this is the sample PDF and how to replace it with a different one. DELIVER-03 (Phase 5) covers placing `document.pdf` at root for the final submission.

2. **HNSW index creation — does LangChain create it automatically?**
   - What we know: langchain-postgres creates the `langchain_pg_embedding` table but (per prior research) does NOT create a vector index by default
   - What's unclear: Whether v0.0.17 changed this behavior
   - Recommendation: Verify in Phase 2 execution. If no index is created, add a post-ingestion note in the script. For 10 chunks (current PDF), performance is not affected — but this matters for search.py docs.

3. **`gpt-5-nano` model verification**
   - Out of scope for Phase 2 (Phase 4 concern) but noted — `openai` 2.28.0 is installed; verify at Phase 4.

---

## Validation Architecture

`workflow.nyquist_validation` key is absent from `.planning/config.json`, so this section is included.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | None detected in project (no pytest.ini, no tests/ directory) |
| Config file | None — Wave 0 must create it if needed |
| Quick run command | `python -c "from src.ingest import *"` (import smoke test only) |
| Full suite command | N/A — no automated tests exist yet |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INGEST-01 | PyPDFLoader loads PDF, returns Document list | smoke | `python -c "from langchain_community.document_loaders import PyPDFLoader; d=PyPDFLoader('pdf/Fechamento de estoque.pdf').load(); assert len(d)==5, f'Expected 5 pages, got {len(d)}'"; echo OK` | ❌ Wave 0 |
| INGEST-02 | Splitter produces correct chunk count | smoke | `python -c "..."` (run full load+split, assert len(chunks)==10) | ❌ Wave 0 |
| INGEST-03 | OpenAI embeddings callable (requires live API key) | manual-only | Requires `OPENAI_API_KEY` — cannot automate without credentials | — |
| INGEST-04 | Vectors stored — table has rows | manual-only | Requires running Docker + OpenAI API | — |
| INGEST-05 | Re-run is idempotent — no duplicate rows | manual-only | Run `python src/ingest.py` twice, check `SELECT COUNT(*)` remains the same | — |
| INGEST-06 | Print output matches expected format | smoke | Visual inspection during execution | — |
| LEARN-01 | Comments explain WHY, not just WHAT | manual-only | Evaluator reads the file | — |
| LEARN-04 | LEARNING-ingestion.md exists and is complete | smoke | `python -c "import os; assert os.path.exists('docs/LEARNING-ingestion.md')"` | ❌ Wave 0 |

### Sampling Rate

- **Per task:** Run the smoke test commands above manually after each file is created
- **Per wave:** `python src/ingest.py` with live database confirms end-to-end execution
- **Phase gate:** `python src/ingest.py` must run without errors and print correct counts

### Wave 0 Gaps

- [ ] No formal test infrastructure exists — acceptable for this assignment; inline smoke-test commands above are sufficient
- [ ] `docs/LEARNING-ingestion.md` does not exist yet — created in this phase

*(No pytest setup is required; the assignment does not specify automated tests. The smoke tests above are Python one-liners that can be run manually.)*

---

## Sources

### Primary (HIGH confidence)

- Direct inspection of installed `langchain-postgres` 0.0.17 in project venv — `PGVector.__init__` signature, `from_documents()` signature, `delete_collection()` implementation
- Direct inspection of installed `langchain-community` 0.4.1 — `PyPDFLoader.__init__` signature, metadata structure
- Direct test run against `pdf/Fechamento de estoque.pdf` — confirmed: 5 pages, 10 chunks with 1000/150 params
- `.env.example` — confirmed env var names: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`
- `docker-compose.yml` — confirmed: service name `db`, port `5432`, uses `${POSTGRES_USER:-user}` defaults

### Secondary (MEDIUM confidence)

- `.planning/research/01-langchain-ingestion.md` — LangChain conceptual explanations (training knowledge, covers through Aug 2025)
- `.planning/research/02-pgvector.md` — pgVector architecture, HNSW vs IVFFlat, similarity metrics (training knowledge)
- `.planning/research/SUMMARY.md` — decision rationale cross-reference

### Tertiary (LOW confidence)

- None — all critical facts were verified against installed packages or project files

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified against project venv (all packages installed and importable)
- Architecture patterns: HIGH — code signatures verified by direct inspection and test runs
- Pitfalls: HIGH — pitfalls 1-4 verified by direct API inspection; pitfalls 5-6 verified by runtime test
- Learning content: HIGH — analogies are stable conceptual explanations

**Research date:** 2026-03-16
**Valid until:** 2026-06-16 (90 days — langchain-postgres changes rapidly but package is pinned in requirements.txt; research is valid as long as the venv is unchanged)
