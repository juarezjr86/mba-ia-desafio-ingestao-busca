# LangChain PDF Ingestion Research

**Project:** MBA Semantic Search — PDF Ingestion & Document Processing
**Researched:** 2026-03-14
**Confidence note:** WebSearch and WebFetch were unavailable during this session. All findings
are based on training knowledge covering LangChain through August 2025. Official documentation
URLs are listed in Sources for manual verification. Confidence levels are noted per section.

---

## Key Findings

1. **PyPDFLoader is the right choice for this project** — it is the standard LangChain community
   loader for PDF files, wraps the `pypdf` library, and produces one `Document` per page with
   page-number metadata automatically attached. It handles well-formed PDFs reliably.

2. **RecursiveCharacterTextSplitter is almost always preferred over CharacterTextSplitter** — it
   tries multiple separators in priority order (paragraphs → sentences → words → characters),
   which preserves semantic boundaries far better than splitting on a single delimiter. For
   general-purpose pipelines, always reach for `RecursiveCharacterTextSplitter` first.

3. **The 1000/150 chunk configuration is a proven default, not a magic number** — chunk size
   controls retrieval precision vs. context richness. At ~1000 characters, a chunk holds roughly
   150-200 words of natural prose — enough context for a fact to make sense, small enough to be
   precise in retrieval. The 150-character overlap (~15%) prevents information loss at boundaries
   where a sentence spans two adjacent chunks.

4. **LangChain's `Document` object is the universal data contract of the pipeline** — every stage
   (loader, splitter, embedder, vector store) speaks `Document`. Understanding this one object
   means understanding how the whole pipeline is glued together.

5. **LangChain underwent a major restructuring from v0.1 → v0.3** — the monolithic
   `langchain` package was split into `langchain-core`, `langchain-community`, and provider
   packages (e.g. `langchain-openai`, `langchain-postgres`). Import paths changed. As of 2025,
   v0.3 is current; the assignment's package list already reflects this structure.

---

## How Document Loaders Work

### Confidence: HIGH (core stable API, unchanged since v0.1)

### What a Loader Is

A document loader is an object with a single job: read an external source and return a list of
`Document` objects. That is literally the entire contract.

```python
from langchain_community.document_loaders import PyPDFLoader

loader = PyPDFLoader("document.pdf")
documents = loader.load()          # returns List[Document]
# or, for large files:
pages = loader.lazy_load()         # returns Iterator[Document] — loads one page at a time
```

The `load()` method returns `List[Document]`. The `lazy_load()` method returns an iterator and
is memory-efficient for large PDFs.

### What PyPDFLoader Does Under the Hood

`PyPDFLoader` is a thin wrapper around the `pypdf` library (formerly `PyPDF2`). Here is what
happens step by step when you call `loader.load()`:

1. **Opens the file** — reads the PDF binary from disk into memory.
2. **Iterates pages** — `pypdf` parses the PDF's internal binary format (a cross-reference table
   of objects, stream data, and font encoding tables).
3. **Extracts text** — for each page, `pypdf` decodes the content streams into Unicode text. This
   is the step that fails for scanned PDFs (see Pitfalls).
4. **Constructs a Document per page** — for a 30-page PDF, you get a list of 30 `Document`
   objects. Each document's `page_content` is the raw extracted text of that page. Each
   document's `metadata` dict contains at minimum:
   ```python
   {"source": "document.pdf", "page": 0}   # page is 0-indexed
   ```
5. **Returns the list** — that is the entire output of `load()`.

### Why Loaders Exist — What They Abstract Away

Without a loader, you would need to write this yourself:
- Install and import `pypdf` directly
- Handle file opening, encoding errors, and page iteration
- Normalize text extraction across PDF versions
- Attach source metadata manually
- Return data in whatever format your next step expects

LangChain loaders abstract four things:
1. **Parsing complexity** — PDF, Word, HTML, CSV, web pages, YouTube transcripts all expose the
   same `load()` interface. Your splitting code doesn't care where the text came from.
2. **Metadata injection** — source filename and page number are attached automatically, which
   becomes critical when you need to show a user "this answer came from page 7".
3. **The universal output type** — every loader returns `List[Document]`, so your splitter,
   embedder, and vector store can all be written once and work with any source.
4. **Lazy loading** — `lazy_load()` lets you process documents too large to fit in memory.

### Analogy for Beginners

Think of a document loader like a USB driver. Your operating system doesn't care whether you
plug in a flash drive, an external hard drive, or a camera — the driver translates the specific
device's format into a standard interface your programs can use. Similarly, a LangChain loader
translates PDF/Word/HTML/CSV into a standard `Document` that the rest of the pipeline understands.

---

## LangChain Architecture Concepts

### Confidence: HIGH

### The Document Object — The Universal Data Contract

Every stage of the pipeline passes `Document` objects. This is the most important object to
understand.

```python
from langchain_core.documents import Document

# A Document has exactly two fields:
doc = Document(
    page_content="This is the text content of the chunk.",
    metadata={
        "source": "document.pdf",
        "page": 3,
        # Any additional fields you want to track
    }
)

# Access them:
print(doc.page_content)   # the text
print(doc.metadata)       # the dict of context
```

**`page_content`** — the raw text. This is what gets embedded and stored in the vector database.
When you retrieve a chunk, `page_content` is what you inject into the LLM prompt as context.

**`metadata`** — a plain Python dict. You can put anything here. LangChain never looks inside
this dict — it is purely for your application. Common fields:
- `source` — the filename or URL the text came from
- `page` — the page number (set by PyPDFLoader automatically)
- `chunk_index` — which chunk this is within the document (optional, set by you)
- `author`, `title`, `date` — document-level metadata you add manually

**Why metadata matters:** When your CLI returns an answer, you can tell the user "this answer
is based on content from document.pdf, pages 4, 7, and 12." Without metadata stored alongside
the vector, you have no way to trace an answer back to its source. pgVector stores metadata
alongside each vector, so similarity_search returns the full `Document` including metadata.

### The Full Pipeline as a Chain of Document Transformations

```
PDF file on disk
    ↓
[PyPDFLoader]
    ↓
List[Document]  (one per page, full page text)
    ↓
[RecursiveCharacterTextSplitter]
    ↓
List[Document]  (many per page, chunked, metadata preserved + extended)
    ↓
[OpenAIEmbeddings]
    ↓
List[List[float]]  (one embedding vector per chunk)
    ↓
[PGVector.add_documents()]
    ↓
PostgreSQL + pgVector  (vectors + page_content + metadata stored together)
```

The critical insight: at every step except the last, we are still working with `Document`
objects. The splitter accepts `List[Document]` and returns `List[Document]`. The embedder
embeds the `page_content` field. The vector store saves everything — text, vector, metadata —
as a single row.

### LangChain Package Structure as of v0.3 (2025)

The assignment's import lines already reflect the current package structure:

```python
# langchain-text-splitters — text processing utilities
from langchain_text_splitters import RecursiveCharacterTextSplitter

# langchain-openai — OpenAI-specific integrations
from langchain_openai import OpenAIEmbeddings, ChatOpenAI

# langchain-community — third-party integrations maintained by community
from langchain_community.document_loaders import PyPDFLoader

# langchain-postgres — PostgreSQL/pgVector integration
from langchain_postgres import PGVector
```

**Why the split?** Before v0.1, everything was in one `langchain` package. This created
dependency hell — updating the OpenAI integration could break the Anthropic integration.
LangChain split into:
- `langchain-core` — base abstractions (`Document`, `BaseLoader`, `BaseChatModel`) with no
  heavy dependencies. Every other package depends on this.
- `langchain-community` — integrations maintained by contributors (PyPDFLoader lives here)
- `langchain-text-splitters` — separated so text splitting doesn't drag in model dependencies
- `langchain-openai`, `langchain-anthropic`, etc. — provider packages maintained by providers
- `langchain-postgres` — the pgVector integration

**Practical implication:** Your `requirements.txt` needs to list each package separately. The
monolithic `langchain` package still exists as a convenience meta-package but installs everything.

---

## Text Splitting Strategy

### Confidence: HIGH

### Why We Split at All

A 30-page PDF might have 60,000 characters of text. The `text-embedding-3-small` model accepts
a maximum of ~8,191 tokens (~32,000 characters) per embedding call. But more importantly,
**you do not want to embed the entire document as one vector** — that vector would represent
the "average" meaning of the whole document, making it useless for precise retrieval.

Imagine a user asks "What was the revenue in Q3?" If the entire 60,000-character document is
one vector, the similarity between that question and the document vector is diluted by all the
irrelevant content about HR policies and marketing plans. You need small, focused chunks so that
the revenue discussion chunk has a vector that is very similar to the revenue question vector.

**Chunks are precision units for retrieval.** Smaller chunks = more precise but may lack context.
Larger chunks = more context but less precise. 1000 characters is the standard balance point.

### CharacterTextSplitter — Simple, Predictable, Usually Wrong

`CharacterTextSplitter` splits on a single separator string (default: `"\n\n"`) and then
truncates to `chunk_size` characters.

```python
from langchain_text_splitters import CharacterTextSplitter

splitter = CharacterTextSplitter(
    separator="\n\n",
    chunk_size=1000,
    chunk_overlap=150,
)
```

**What it does:** Finds every occurrence of `"\n\n"` (paragraph breaks), splits there, then
groups or truncates to stay under `chunk_size`.

**When it works:** Text that is already structured with consistent double-newline paragraph
breaks (markdown, pre-processed documents).

**When it fails:**
- PDFs often have inconsistent whitespace after extraction. Single newlines, no newlines, or
  extra whitespace are common. The splitter may produce one giant chunk (no `"\n\n"` found)
  or dozens of tiny fragments (every line is a "paragraph").
- If the separator is never found in a section, the entire section becomes one chunk that
  exceeds `chunk_size` — `CharacterTextSplitter` does NOT guarantee size compliance.

### RecursiveCharacterTextSplitter — Smarter, More Robust

`RecursiveCharacterTextSplitter` tries a list of separators in order, recursively splitting
until chunks fit within `chunk_size`.

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150,
    length_function=len,          # count by characters, not tokens
    add_start_index=True,         # adds 'start_index' to metadata
)
```

**Default separator list (tried in this order):**
1. `"\n\n"` — paragraph breaks (preserves the most semantic meaning)
2. `"\n"` — line breaks (fallback if no paragraph breaks)
3. `" "` — word boundaries (fallback if no line breaks)
4. `""` — character-level (last resort, splits anywhere)

**The algorithm:**
1. Try to split on `"\n\n"`. If a piece is still larger than `chunk_size`, recurse on it.
2. On the recursive call, try `"\n"`. Still too large? Recurse again.
3. Try `" "`. Still too large? Split on individual characters.
4. Merge adjacent small chunks, respecting `chunk_overlap`, until they reach `chunk_size`.

**Why this is better for PDFs:** Even if PDF extraction produces garbled whitespace, the
recursive splitter will eventually find word boundaries and produce correctly-sized chunks.
It guarantees all chunks are at most `chunk_size` characters. It naturally preserves sentences
and paragraphs when they exist in the source text.

**The `add_start_index=True` parameter** adds a `"start_index"` key to each chunk's metadata
indicating the character offset within the original document where the chunk began. Useful
for debugging and for reconstructing document position.

### Why 1000 Characters with 150 Overlap

**The 1000-character choice:**

- 1000 characters ≈ 150-200 words of typical prose ≈ 3-5 sentences ≈ one short paragraph.
- This is the semantic granularity of a "fact" in most documents. A revenue figure, a policy
  clause, a product description — these typically fit in one paragraph.
- Too small (e.g., 200 chars): chunks lose context. "The revenue was $10M" extracted from a
  chunk that also contained the company name and year gives useful context; extracted alone,
  "$10M" retrieved without context is ambiguous.
- Too large (e.g., 5000 chars): retrieval becomes imprecise because many unrelated topics
  co-exist in one chunk, diluting the embedding vector's meaning.
- Research and community practice converge around 500-1500 characters for general document Q&A.
  1000 is the center of that range — conservative and reliable.

**The 150-character overlap (15% of chunk size):**

Overlap solves the "boundary problem." Consider this text:

```
...The company achieved record profits. [CHUNK 1 ENDS HERE]
Revenue grew 40% year-over-year driven... [CHUNK 2 STARTS HERE]
```

Without overlap, a question about "revenue growth driving record profits" would not match either
chunk cleanly — the key connection is split across the boundary. With 150-character overlap,
the end of Chunk 1 and the start of Chunk 2 both contain the boundary text, so at least one
chunk will match the question.

**Why 15% overlap (not 50%)?** Higher overlap means:
- More chunks total (storage and embedding API cost increases)
- More redundant context passed to the LLM (risk of exceeding context window)
- More duplicate content retrieved (k=10 might return the same passage multiple times)

15% overlap is enough to handle boundary cuts without these costs. For 1000-char chunks,
150 characters is roughly one full sentence — exactly what you need to preserve continuity.

### How the Splitter Preserves Metadata

When `RecursiveCharacterTextSplitter` splits a `Document`, each resulting chunk inherits the
parent document's metadata dict. If the source `Document` had `{"source": "doc.pdf", "page": 5}`,
every chunk from that page has the same `{"source": "doc.pdf", "page": 5}` plus any additional
keys the splitter adds (like `start_index`).

```python
chunks = splitter.split_documents(documents)

# Each chunk:
print(chunks[0].metadata)
# {"source": "document.pdf", "page": 0, "start_index": 0}

print(chunks[1].metadata)
# {"source": "document.pdf", "page": 0, "start_index": 850}
```

This metadata propagates all the way to pgVector storage. When similarity_search returns
chunks, you retrieve the metadata too, so you know which page each answer fragment came from.

---

## Current Best Practices (2025)

### Confidence: MEDIUM (based on training data through Aug 2025; verify against current LangChain docs)

### Package Versions That Work Together

The assignment specifies these packages. Approximate compatible versions as of 2025:

```
langchain-community>=0.3.0      # PyPDFLoader
langchain-text-splitters>=0.3.0  # RecursiveCharacterTextSplitter
langchain-openai>=0.2.0          # OpenAIEmbeddings, ChatOpenAI
langchain-postgres>=0.0.9        # PGVector (this package moved from langchain-community)
pypdf>=4.0.0                     # Required by PyPDFLoader
psycopg[binary]>=3.1.0           # Required by langchain-postgres (uses psycopg v3, NOT psycopg2)
```

**Critical dependency note:** `langchain-postgres` requires `psycopg` (v3), NOT `psycopg2`.
This is a common confusion. `pip install psycopg[binary]` is the correct install command.
The `[binary]` extra installs the compiled C extension for performance.

### The Correct Import Paths (v0.3)

```python
# CORRECT as of LangChain v0.3
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_postgres import PGVector
from langchain_core.documents import Document

# OUTDATED — will show DeprecationWarning or ImportError in v0.3
# from langchain.document_loaders import PyPDFLoader    # OLD
# from langchain.text_splitter import ...               # OLD
# from langchain.embeddings import OpenAIEmbeddings     # OLD
```

### Recommended Ingestion Pattern

```python
import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

# 1. Load
loader = PyPDFLoader("document.pdf")
documents = loader.load()
# documents is List[Document], one per page

# 2. Split
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150,
    add_start_index=True,   # optional but useful for debugging
)
chunks = splitter.split_documents(documents)
# chunks is List[Document], many per page, metadata inherited

# 3. Embed + Store (PGVector handles both in one call)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
connection_string = os.getenv("DATABASE_URL")

vector_store = PGVector.from_documents(
    documents=chunks,
    embedding=embeddings,
    connection=connection_string,
    collection_name="documents",
)
# This call: embeds each chunk, stores vector + text + metadata in PostgreSQL
```

### PGVector Connection String Format

```
postgresql+psycopg://user:password@host:port/dbname
```

Note the driver prefix `postgresql+psycopg` (not `postgresql+psycopg2`). This uses psycopg v3.

### Idempotent Ingestion

`PGVector.from_documents()` will INSERT new rows every time you run it, even if the content
is identical. For a learning project this is fine. For production, you would either:
- Clear the collection before re-ingesting: `vector_store.delete_collection()`
- Use document IDs to deduplicate

For this assignment, running `ingest.py` twice means double the rows. Simplest fix: drop and
recreate the collection at the start of each ingestion run.

### Environment Variable Management

```python
from dotenv import load_dotenv
import os

load_dotenv()   # reads .env file into os.environ

openai_api_key = os.getenv("OPENAI_API_KEY")
database_url = os.getenv("DATABASE_URL")
```

`langchain-openai` automatically reads `OPENAI_API_KEY` from environment — you do not need to
pass it explicitly to `OpenAIEmbeddings()` if it is in the environment.

---

## Pitfalls and How to Avoid Them

### Confidence: HIGH (well-documented community issues)

### Critical Pitfalls

#### Pitfall 1: Scanned PDFs Produce Empty or Garbled Text

**What goes wrong:** A scanned PDF is a sequence of images, not text. `pypdf` (and therefore
`PyPDFLoader`) extracts zero text from image-only pages. You get `Document` objects with empty
or near-empty `page_content`.

**How to detect:** After `loader.load()`, check:
```python
for doc in documents:
    if len(doc.page_content.strip()) < 50:
        print(f"Warning: Page {doc.metadata['page']} has very little text")
```

**How to fix:** Use `PyMuPDFLoader` (wraps `pymupdf`/`fitz`) which has better text extraction,
or use `pytesseract` + `pdf2image` for OCR. For this assignment, ensure the test PDF is a
"digital native" PDF (created from Word/InDesign/LaTeX, not scanned).

**Prevention for this project:** Test with `loader.load()` and print the first 200 chars of
each page. If you see empty pages, switch PDFs.

#### Pitfall 2: Wrong psycopg Version

**What goes wrong:** `langchain-postgres` requires `psycopg` (v3). If you install `psycopg2`
instead, you get import errors or connection failures. The error messages are confusing because
both packages are named similarly.

**Prevention:**
```bash
pip install "psycopg[binary]"    # CORRECT - psycopg v3
# NOT: pip install psycopg2      # WRONG for langchain-postgres
```

Verify: `import psycopg; print(psycopg.__version__)` should show 3.x.

#### Pitfall 3: Duplicate Rows from Re-Running ingest.py

**What goes wrong:** Every call to `PGVector.from_documents()` inserts all chunks again. If
you run `ingest.py` twice, you have double the rows in the database. `similarity_search` then
returns duplicate results, and the LLM receives redundant context.

**Prevention:** Add a collection reset at the start of `ingest.py`:
```python
# Option 1: Delete collection before ingesting
try:
    vector_store = PGVector(connection=conn_str, collection_name="documents", embedding=embeddings)
    vector_store.delete_collection()
except Exception:
    pass  # Collection might not exist yet on first run

# Then proceed with from_documents()
```

#### Pitfall 4: Outdated Import Paths

**What goes wrong:** Stack Overflow answers, blog posts, and even some AI assistants suggest
pre-v0.3 import paths like `from langchain.document_loaders import PyPDFLoader`. These cause
`ImportError` or `DeprecationWarning` in LangChain v0.3.

**Prevention:** Always use the package-specific import paths shown above. If you see a
`langchain.` import (no suffix), treat it as potentially outdated and verify against the
current docs.

#### Pitfall 5: PDF Text Extraction Artifacts

**What goes wrong:** PDFs store text in rendering order, not reading order. Multi-column
layouts, tables, headers/footers, and text boxes can be extracted in bizarre order —
columns interleaved, footnotes in the middle of paragraphs, page numbers scattered throughout.

**Example of garbled extraction:**
```
"LeftColumnWord RightColumnWord LeftColumnNextLine RightColumnNextLine..."
```

**Prevention for this assignment:** Use a simple, single-column PDF (a report, article, or
essay). Avoid PDFs with complex table layouts or multi-column academic papers.

**Detection:** Print `documents[0].page_content` and read it. Does the text flow logically?

#### Pitfall 6: Environment Variables Not Loaded

**What goes wrong:** Running `python src/ingest.py` without loading the `.env` file means
`OPENAI_API_KEY` is not in the environment. LangChain raises `AuthenticationError` or
`APIKeyError`. Beginners often see the error and check their key is valid without realizing
it was never loaded.

**Prevention:**
```python
from dotenv import load_dotenv
load_dotenv()  # MUST be called before any LangChain imports that use the key
```

And ensure `python-dotenv` is in `requirements.txt`.

### Moderate Pitfalls

#### Pitfall 7: chunk_size is in Characters, Not Tokens

`RecursiveCharacterTextSplitter(chunk_size=1000)` counts characters by default (`len(text)`),
not tokens. The embedding model's limit is in tokens. 1000 characters ≈ 250 tokens for English
text — well within `text-embedding-3-small`'s 8191-token limit. This is not a problem for
the specified parameters, but worth knowing if you ever increase chunk size dramatically.

To count by tokens instead, you can pass:
```python
import tiktoken
enc = tiktoken.encoding_for_model("text-embedding-3-small")
splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=50,
    length_function=lambda text: len(enc.encode(text)),
)
```
Not needed for this assignment but useful to know.

#### Pitfall 8: k=10 Retrieving Redundant Chunks

With 150-character overlap, adjacent chunks share content. If the answer is in one region
of the document, `similarity_search` with k=10 may return the same passage's overlapping
chunks multiple times. The LLM receives redundant context and may be confused.

**Prevention:** The assignment's prompt engineering handles this — the LLM is told to
synthesize from context, so mild redundancy is acceptable. For production, use
`similarity_search_with_score` and filter by minimum distance threshold.

### Minor Pitfalls

#### Pitfall 9: Metadata Keys Are Not Standardized

Different loaders attach different metadata keys. `PyPDFLoader` uses `"page"` (0-indexed).
If you switch to another loader later, the key might be `"page_number"` or `"p"`. Always
check `chunks[0].metadata` after loading to see what keys are available.

#### Pitfall 10: Missing pypdf Dependency

`PyPDFLoader` is in `langchain-community` but requires `pypdf` as a separate install.
`langchain-community` does NOT automatically install `pypdf`. Your `requirements.txt` must
include `pypdf` explicitly or the import will fail with `ImportError: pypdf is required`.

```
# requirements.txt must include:
pypdf>=4.0.0
```

---

## LangChain v0.1 → v0.2 → v0.3 API Evolution

### Confidence: MEDIUM (core facts high-confidence; exact version numbers may drift)

### Summary of Changes Relevant to This Project

| Change | Pre-v0.1 / v0.1 | v0.3 (current) |
|--------|-----------------|----------------|
| All imports | `from langchain.X import Y` | `from langchain_X import Y` |
| Document loaders | `from langchain.document_loaders` | `from langchain_community.document_loaders` |
| Text splitters | `from langchain.text_splitter` | `from langchain_text_splitters import` |
| Embeddings | `from langchain.embeddings` | `from langchain_openai import OpenAIEmbeddings` |
| PGVector | `from langchain.vectorstores import PGVector` | `from langchain_postgres import PGVector` |
| Chain API | `LLMChain`, `load_chain` | LCEL (pipe operator `\|`) preferred |
| Callbacks | Mixed | Standardized in `langchain-core` |

### What LCEL Is (and Why This Project Avoids It)

LangChain Expression Language (LCEL) is the v0.2+ way to compose chains using Python's pipe
operator:

```python
# LCEL style (modern)
chain = prompt | llm | output_parser
result = chain.invoke({"question": "...", "context": "..."})
```

For this assignment, explicit step-by-step code is clearer for learning:

```python
# Explicit style (better for beginners)
context = "\n\n".join([doc.page_content for doc in relevant_docs])
prompt_text = f"CONTEXT:\n{context}\n\nQUESTION:\n{question}"
response = llm.invoke(prompt_text)
print(response.content)
```

Both approaches work. Explicit code is recommended for a learning project because each step
is visible and debuggable.

### The `langchain` Meta-Package

`pip install langchain` still works but installs `langchain-core` + `langchain-text-splitters`
+ `langchain-community` as a convenience bundle. It does NOT include provider packages
(`langchain-openai`, `langchain-postgres`). For clarity, the assignment lists individual
packages in requirements, which is the current best practice.

---

## Sources

**Note:** WebSearch and WebFetch tools were unavailable during this research session.
The following URLs are the authoritative sources that should be manually verified to confirm
version-specific details. All conceptual explanations have HIGH confidence; version numbers
and exact API signatures should be verified.

- LangChain Document Loaders Concepts: https://python.langchain.com/docs/concepts/document_loaders/
- LangChain Text Splitters Concepts: https://python.langchain.com/docs/concepts/text_splitters/
- PyPDFLoader API Reference: https://python.langchain.com/docs/integrations/document_loaders/pypdfloader/
- RecursiveCharacterTextSplitter: https://python.langchain.com/api_reference/text_splitters/character/langchain_text_splitters.character.RecursiveCharacterTextSplitter.html
- LangChain Postgres (PGVector): https://python.langchain.com/docs/integrations/vectorstores/pgvector/
- LangChain v0.3 Migration Guide: https://python.langchain.com/docs/versions/migrating_chains/
- LangChain v0.1 → v0.2 Breaking Changes: https://python.langchain.com/docs/versions/v0_2/
- OpenAI text-embedding-3-small: https://platform.openai.com/docs/models/text-embedding-3-small
- pypdf Documentation: https://pypdf.readthedocs.io/en/stable/

---

## Confidence Assessment Summary

| Area | Confidence | Rationale |
|------|------------|-----------|
| Document loader concepts | HIGH | Stable core API since v0.1; well-established |
| RecursiveCharacterTextSplitter behavior | HIGH | Algorithm is stable and documented in source code |
| Chunk size / overlap rationale | HIGH | Grounded in information retrieval theory, widely validated |
| Document object schema | HIGH | Core abstraction, unchanged across versions |
| LangChain v0.3 package structure | MEDIUM | Confirmed through Aug 2025 training; verify exact versions |
| psycopg v3 requirement | MEDIUM | Was true as of Aug 2025; verify current langchain-postgres docs |
| Common pitfalls | HIGH | Drawn from well-documented community issues |
| LCEL vs explicit style | HIGH | Both work; explicit is pedagogically better for beginners |
