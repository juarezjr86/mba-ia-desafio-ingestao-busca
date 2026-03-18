# Phase 3: Semantic Search - Research

**Researched:** 2026-03-18
**Domain:** LangChain PGVector similarity search + cosine distance pedagogy
**Confidence:** HIGH

---

## Summary

Phase 3 builds `src/search.py` — a script that connects to the already-populated vector store from Phase 2, vectorizes a user query using the same Gemini embedding model, and retrieves the 10 most similar chunks. The script is intentionally simple (fewer than 80 lines) because the hard work — chunking, embedding, storage — was done in Phase 2.

The critical technical finding is that `PGVector.similarity_search_with_score()` in `langchain_postgres` returns raw **cosine distance**, not cosine similarity. The score range is 0–2 where **lower = more similar** (0 = identical). This is counterintuitive and must be explained clearly in inline comments and the LEARNING.md doc, because evaluators will expect a "similarity score" to be higher = better.

The secondary focus is pedagogy: the MBA assignment requires the student to demonstrate understanding of WHY semantic search works differently from SQL keyword search, what cosine distance means, and why k=10 is a deliberate design choice.

**Primary recommendation:** Use `PGVector(embeddings=..., collection_name=..., connection=...)` (no `from_documents`) to connect read-only to the existing store, then call `similarity_search_with_score(query, k=10)`. Display results with a note that lower distance = better match.

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SEARCH-01 | `src/search.py` connects to the vector store and performs similarity search | PGVector constructor for read-only connection; same connection string and collection_name as ingest.py |
| SEARCH-02 | Similarity search uses `similarity_search_with_score(query, k=10)` returning 10 nearest neighbors | Verified API: method exists in `langchain_postgres.PGVector`, k parameter defaults to 4, must pass k=10 |
| SEARCH-03 | Results are displayed with similarity scores for diagnostic/learning purposes | Scores are cosine distances (lower=better, range 0–2); display must include score + explanation |
| SEARCH-04 | Script accepts a query as input (argument or prompt) and returns formatted results | Use `sys.argv[1]` with fallback to `input()` for interactive use |
| LEARN-02 | `src/search.py` contains inline comments explaining similarity search, cosine distance, and k value effects | Document: angle-between-vectors analogy, distance vs similarity distinction, k=10 rationale |
</phase_requirements>

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `langchain_postgres` | 0.0.17 (pinned in requirements.txt) | Connect to PGVector store, run similarity search | Same package as ingest.py — must match or connection fails |
| `langchain_google_genai` | 4.2.1 (pinned) | `GoogleGenerativeAIEmbeddings` — vectorize the query | MUST use same model as ingestion (`gemini-embedding-001`), or vectors are incomparable |
| `python-dotenv` | 1.2.2 (pinned) | Load `.env` for DB credentials | Same pattern as ingest.py |
| `psycopg[binary]` | 3.3.3 (pinned) | PostgreSQL driver | Required by `langchain_postgres`; already in environment |

### Not Needed (vs. ingest.py)
| Omitted | Reason |
|---------|--------|
| `langchain_community.document_loaders.PyPDFLoader` | No PDF loading in search.py |
| `langchain_text_splitters.RecursiveCharacterTextSplitter` | No splitting; chunks already in DB |
| `pre_delete_collection=True` | Search is read-only; do NOT delete collection |

**No new packages needed.** All dependencies are already in `requirements.txt`.

---

## Architecture Patterns

### Recommended Project Structure

`src/search.py` is a single-file script, consistent with `src/ingest.py` pattern:

```
src/
├── ingest.py    # DONE — populates the vector store
├── search.py    # THIS PHASE — queries the vector store
└── chat.py      # Phase 4 — full RAG pipeline
```

### Pattern 1: Connect to Existing Store (Read-Only)

**What:** Instantiate `PGVector` without loading documents — just connect and search.
**When to use:** Any time you search without inserting. `from_documents()` would delete and re-insert the collection (because of `pre_delete_collection`); do NOT use it in search.py.

```python
# Source: https://docs.langchain.com/oss/python/integrations/vectorstores/pgvector
from langchain_postgres import PGVector
from langchain_google_genai import GoogleGenerativeAIEmbeddings

embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")

vector_store = PGVector(
    embeddings=embeddings,
    collection_name="documents",   # MUST match COLLECTION_NAME in ingest.py
    connection=CONNECTION_STRING,  # MUST use postgresql+psycopg:// prefix
)
```

### Pattern 2: Similarity Search with Score

**What:** Retrieve k nearest-neighbor chunks by cosine distance.
**When to use:** Every search query. This is the core of search.py.

```python
# Source: https://docs.langchain.com/oss/python/integrations/vectorstores/pgvector
results = vector_store.similarity_search_with_score(query, k=10)

for doc, score in results:
    print(f"Score: {score:.4f} | {doc.page_content[:200]}")
```

### Pattern 3: CLI Argument with Interactive Fallback

**What:** Accept query via `sys.argv[1]`; fall back to `input()` if no argument.
**When to use:** Satisfies SEARCH-04 — enables both `python search.py "query"` and interactive use.

```python
import sys

if len(sys.argv) > 1:
    query = sys.argv[1]
else:
    query = input("Digite sua busca: ")
```

### Pattern 4: Sectioned Structure (matches ingest.py style)

For consistency and beginner readability, organize search.py with the same section comment blocks as ingest.py:

```python
# =============================================================================
# SEÇÃO 1 — IMPORTAÇÕES E CONFIGURAÇÃO INICIAL
# =============================================================================

# =============================================================================
# SEÇÃO 2 — CONSTANTES DE CONFIGURAÇÃO
# =============================================================================

# =============================================================================
# SEÇÃO 3 — CAPTURAR A QUERY DO USUÁRIO
# =============================================================================

# =============================================================================
# SEÇÃO 4 — CONECTAR AO VECTOR STORE EXISTENTE
# =============================================================================

# =============================================================================
# SEÇÃO 5 — EXECUTAR A BUSCA SEMÂNTICA
# =============================================================================

# =============================================================================
# SEÇÃO 6 — EXIBIR RESULTADOS
# =============================================================================
```

### Anti-Patterns to Avoid

- **Using `PGVector.from_documents()` in search.py:** This deletes and re-inserts the collection. It would wipe all vectors every time someone runs a search.
- **Using `from_existing_index()` method:** This is not a method in `langchain_postgres` 0.0.17 (it was in the deprecated `langchain_community` version). The direct `PGVector()` constructor is the correct approach.
- **Using `OpenAIEmbeddings` or a different embedding model:** Vectors from different models are NOT comparable. The search would return garbage results silently.
- **Presenting cosine distance as "similarity score":** The score from `similarity_search_with_score` is a **distance** (lower = better). Displaying it as-is without explanation confuses evaluators who expect higher = better.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Vector comparison math | Custom cosine similarity function | `similarity_search_with_score()` | pgvector's HNSW index does approximate nearest-neighbor in milliseconds; manual comparison iterates every row |
| Query vectorization | Custom API call to Gemini | `GoogleGenerativeAIEmbeddings` (same instance) | Model choice, batching, error handling already implemented |
| DB connection pooling | Manual psycopg connection | PGVector constructor | langchain_postgres manages connection lifecycle |
| Result ranking | Manual sorting | Built into `similarity_search_with_score` | Results already ordered by distance ascending |

**Key insight:** In a 10-chunk database (MBA assignment scale), manual comparison would work fine. But the point of using pgvector + LangChain is to demonstrate the pattern that scales to millions of vectors — the same code runs on 10 or 10 million chunks.

---

## Common Pitfalls

### Pitfall 1: Score Interpretation — Distance vs. Similarity

**What goes wrong:** Developer displays the score and says "score = 0.91 means 91% similar." Actually, score = 0.91 is a cosine **distance** — the query and chunk are somewhat dissimilar. A score of 0.05 would mean nearly identical.

**Why it happens:** The method is named `similarity_search_with_score` which implies higher = more similar. But `langchain_postgres` returns the raw pgvector cosine **distance** (0 = identical, 2 = opposite). Confirmed via source code analysis: `result.distance` is returned without any `1 - distance` conversion.

**How to avoid:** In comments and output, always say "distância coseno" (cosine distance) not "pontuação de similaridade" (similarity score). Add a note: "menor distância = mais similar."

**Warning signs:** Scores consistently above 0.5 but results still look relevant — this means you're seeing distances, not similarities.

### Pitfall 2: Collection Name Mismatch

**What goes wrong:** `vector_store = PGVector(..., collection_name="my_docs")` but ingest.py used `COLLECTION_NAME = "documents"`. Search returns zero results silently.

**Why it happens:** PGVector stores data per collection. Using a different collection name creates/queries an empty collection rather than the ingested data.

**How to avoid:** Define `COLLECTION_NAME = "documents"` as a constant in search.py matching ingest.py. Better: extract to a shared config or `.env` variable (acceptable for Phase 4; use constant for Phase 3).

**Warning signs:** Search runs without errors but returns empty list, or returns apparently random documents.

### Pitfall 3: Wrong Embedding Model for Queries

**What goes wrong:** Using `OpenAIEmbeddings` in search.py while ingest.py used `GoogleGenerativeAIEmbeddings`. The query vector has 1536 dimensions; stored vectors have 768 dimensions. pgvector raises a dimension mismatch error.

**Why it happens:** Phase 2 switched to Gemini mid-project (see STATE.md decisions log 2026-03-18). Any code written from the original plan template may still reference OpenAI embeddings.

**How to avoid:** Use `GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")` — same model, same dimensionality (768) as stored vectors.

**Warning signs:** `psycopg.errors.DataException: different vector dimensions` on search execution.

### Pitfall 4: Missing GOOGLE_API_KEY in .env

**What goes wrong:** `GoogleGenerativeAIEmbeddings` raises `google.auth.exceptions.DefaultCredentialsError` or similar authentication error.

**Why it happens:** The `.env` file may have `OPENAI_API_KEY` from the original project template. The Gemini migration requires `GOOGLE_API_KEY`.

**How to avoid:** Verify `.env` and `.env.example` have `GOOGLE_API_KEY`. Call `load_dotenv()` before instantiating embeddings.

**Warning signs:** Authentication error on the first embedding call.

### Pitfall 5: `similarity_search_with_score` k Parameter

**What goes wrong:** Calling `vector_store.similarity_search_with_score(query)` without k defaults to k=4, returning only 4 results instead of the required 10.

**Why it happens:** The default k in the LangChain API is 4, not 10. The assignment spec explicitly requires k=10.

**How to avoid:** Always pass k explicitly: `similarity_search_with_score(query, k=10)` or define `K = 10` as a constant.

---

## Code Examples

Verified patterns from official sources and source code inspection:

### Complete search.py Skeleton

```python
# Source: langchain_postgres constructor + official pgvector integration docs
import os
import sys
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector

load_dotenv()

# --- Constants (must match ingest.py) ---
COLLECTION_NAME = "documents"
K = 10
EMBEDDING_MODEL = "gemini-embedding-001"

CONNECTION_STRING = (
    f"postgresql+psycopg://"
    f"{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('POSTGRES_PORT', '5432')}"
    f"/{os.getenv('POSTGRES_DB')}"
)

# --- Get query ---
if len(sys.argv) > 1:
    query = sys.argv[1]
else:
    query = input("Digite sua busca: ")

# --- Connect (read-only — no from_documents, no pre_delete_collection) ---
embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)
vector_store = PGVector(
    embeddings=embeddings,
    collection_name=COLLECTION_NAME,
    connection=CONNECTION_STRING,
)

# --- Search ---
results = vector_store.similarity_search_with_score(query, k=K)

# --- Display ---
print(f"\nTop {K} resultados para: '{query}'\n")
for i, (doc, score) in enumerate(results, 1):
    print(f"[{i}] Distância: {score:.4f} (menor = mais similar)")
    print(f"    {doc.page_content[:300]}")
    print()
```

### Score Interpretation Comment Block (for inline docs)

```python
# O que é "score" aqui?
# similarity_search_with_score retorna a DISTÂNCIA COSENO, não a similaridade.
#
# Distância coseno mede o ângulo entre dois vetores no espaço de embeddings:
#   - Distância 0.00 = vetores idênticos (mesma direção, mesmo ângulo = 0°)
#   - Distância 1.00 = vetores perpendiculares (sem relação semântica = 90°)
#   - Distância 2.00 = vetores opostos (significados contrários = 180°)
#
# IMPORTANTE: menor distância = maior similaridade.
# Não confundir com "pontuação de similaridade" onde maior seria melhor.
#
# Por que coseno e não distância euclidiana (L2)?
# Vetores de embeddings de texto têm magnitudes diferentes dependendo do
# comprimento do texto. O coseno mede apenas a DIREÇÃO (significado), ignorando
# a magnitude (comprimento). Isso torna a comparação mais justa entre um
# chunk de 200 caracteres e um de 1000 caracteres.
```

### k=10 Rationale Comment Block (for inline docs)

```python
# Por que k=10?
# k define quantos chunks recuperamos do banco para cada pergunta.
#
# k muito pequeno (ex: k=1 ou k=3):
#   - Risco de perder informações relevantes que estão em chunks adjacentes
#   - Uma resposta pode estar espalhada por 3-5 chunks diferentes
#
# k muito grande (ex: k=50):
#   - Envia muito texto para a LLM — aumenta custo e latência
#   - A LLM pode se "distrair" com chunks pouco relevantes
#   - Contexto máximo de tokens da LLM pode ser excedido
#
# k=10 ≈ 10 × 1000 chars ≈ 10.000 caracteres de contexto
# Isso é suficiente para cobrir respostas multi-parte sem sobrecarregar a LLM.
# É o padrão recomendado para documentos de tamanho MBA (< 100 páginas).
```

---

## Critical Design Facts

### Score Behavior Summary

| Metric | Method | Range | Lower is... | Returned by |
|--------|--------|-------|-------------|-------------|
| Cosine distance | `similarity_search_with_score` | 0–2 | Better (more similar) | `langchain_postgres` 0.0.17 |
| Relevance score | `similarity_search_with_relevance_scores` | 0–1 | Worse (less relevant) | Same package, different method |

**Use `similarity_search_with_score` as required by SEARCH-02.** Just document the distance interpretation clearly.

### Embedding Consistency Rule

Every call that touches vectors must use the exact same model and instance type:

| Step | Model | Dimensions | File |
|------|-------|-----------|------|
| Ingest (Phase 2) | `gemini-embedding-001` | 768 | `src/ingest.py` |
| Search query (Phase 3) | `gemini-embedding-001` | 768 | `src/search.py` |
| Chat query (Phase 4) | `gemini-embedding-001` | 768 | `src/chat.py` |

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `langchain_community.vectorstores.PGVector` | `langchain_postgres.PGVector` | LangChain v0.3 (2024) | `from_existing_index()` no longer exists; use direct constructor |
| OpenAI embeddings | Google Gemini embeddings (`gemini-embedding-001`) | 2026-03-18 (this project) | 768 dims (not 1536); Google auth required |
| `embedding_function=` param | `embeddings=` param | langchain-postgres 0.0.17 | Old param name passes None silently — causes authentication failure |
| `connection_string=` param | `connection=` param | langchain-postgres 0.0.17 | Same silent failure risk |

**Deprecated/outdated:**
- `PGVector.from_existing_index()` — was in `langchain_community`, not in `langchain_postgres`
- `similarity_search_with_relevance_scores()` — exists but not required by SEARCH-02; use `similarity_search_with_score()`

---

## Open Questions

1. **GOOGLE_API_KEY vs GOOGLE_GENAI_API_KEY environment variable name**
   - What we know: `langchain_google_genai` works with `GOOGLE_API_KEY` in `.env` (Phase 2 verified end-to-end)
   - What's unclear: Whether `.env.example` currently documents `GOOGLE_API_KEY` or still shows `OPENAI_API_KEY` from Phase 1 template
   - Recommendation: Planner should include a task to verify/update `.env.example` in Phase 3 or Phase 5

2. **Output format language (PT-BR vs EN)**
   - What we know: Assignment language is PT-BR; `ingest.py` prints progress in PT-BR
   - What's unclear: Whether search result output should be fully PT-BR or mixed (field labels in PT-BR, content in original language)
   - Recommendation: Use PT-BR for all labels and explanations (`Distância`, `Resultados`, `Digite sua busca`); document content stays in original PDF language

---

## Validation Architecture

The config.json does not set `workflow.nyquist_validation` to `false`, so this section is included.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | None detected — no pytest.ini, no tests/ directory |
| Config file | None — Wave 0 must create |
| Quick run command | `python src/search.py "test query"` (manual smoke test) |
| Full suite command | N/A — no automated test suite in v1 |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SEARCH-01 | Connects to vector store without error | smoke | `python src/search.py "test"` — no crash = pass | ❌ Wave 0 |
| SEARCH-02 | Returns exactly 10 results | smoke | Count output lines manually | ❌ Wave 0 |
| SEARCH-03 | Displays score for each result | smoke | `python src/search.py "test"` — inspect output | ❌ Wave 0 |
| SEARCH-04 | Accepts CLI arg and interactive input | smoke | `python src/search.py "busca"` and `echo "busca" \| python src/search.py` | ❌ Wave 0 |
| LEARN-02 | Inline comments exist and explain concepts | manual | Code review | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `python src/search.py "fechamento de estoque"` — visually verify 10 results with scores
- **Per wave merge:** Same manual smoke test
- **Phase gate:** Smoke test passes before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] Docker must be running and `src/ingest.py` must have been executed before any test can pass
- [ ] No automated test framework required for v1 — manual smoke test is the verification method
- [ ] `src/search.py` — the primary deliverable of this phase

*(Note: For this assignment-scale project, manual smoke testing is sufficient. Automated pytest would add complexity without pedagogical value.)*

---

## Sources

### Primary (HIGH confidence)
- GitHub source code analysis of `langchain-postgres/langchain_postgres/vectorstores.py` — confirmed `similarity_search_with_score` returns raw cosine distance (0–2), lower = better
- `https://docs.langchain.com/oss/python/integrations/vectorstores/pgvector` — PGVector constructor parameters, `similarity_search_with_score` usage pattern
- `requirements.txt` (this project) — exact package versions: langchain-postgres==0.0.17, langchain-google-genai==4.2.1
- `src/ingest.py` (this project) — established code patterns: section structure, PT-BR comments, constant naming, connection string format

### Secondary (MEDIUM confidence)
- `https://github.com/langchain-ai/langchain/issues/13437` — confirmed score/distance ambiguity issue; closed "not planned" in Feb 2024, behavior unchanged in langchain_postgres
- `https://api.python.langchain.com/en/latest/vectorstores/langchain_postgres.vectorstores.PGVector.html` — method signature for `similarity_search_with_score`

### Tertiary (LOW confidence)
- WebSearch results on `from_existing_index()` availability — contradicted by source code; do NOT use this method in langchain_postgres 0.0.17

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all packages already pinned in requirements.txt; verified working in Phase 2
- Architecture: HIGH — PGVector constructor and similarity_search_with_score confirmed via source code
- Score interpretation: HIGH — confirmed via langchain_postgres vectorstores.py source code analysis (returns `result.distance`)
- Pitfalls: HIGH — pitfall 1 (score confusion) and pitfall 3 (embedding model mismatch) confirmed from source; pitfalls 2, 4, 5 from project history and API knowledge

**Research date:** 2026-03-18
**Valid until:** 2026-06-18 (langchain-postgres is pinned to 0.0.17; findings are version-specific)
