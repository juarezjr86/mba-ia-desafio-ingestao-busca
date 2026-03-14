# pgVector & Vector Databases Research

**Project:** Semantic Search System (MBA IA Assignment)
**Researched:** 2026-03-14
**Confidence:** HIGH for core concepts (stable, well-documented). MEDIUM for version-specific details (external tools unavailable; based on training data through mid-2025).
**Note on sources:** WebSearch and WebFetch were unavailable in this environment. All findings are from training data. Core pgVector concepts, SQL syntax, and architecture are stable and unlikely to have changed materially.

---

## Key Findings

1. **pgVector is the right choice for this project** — not a compromise. For a single-service educational stack where you already have PostgreSQL, pgVector eliminates infrastructure complexity with no meaningful performance penalty at the scale of an MBA assignment (hundreds to low thousands of document chunks).

2. **Cosine similarity is the correct distance metric for this project** — text-embedding-3-small produces normalized vectors, making cosine similarity and inner product mathematically equivalent. Use cosine for clarity, since the concept maps directly to "angle between meanings."

3. **HNSW index is better than IVFFlat for this use case** — HNSW is built once and queries faster with no training step. For a beginner project with no need to tune `nlist`, HNSW is strictly easier and performs better out of the box.

4. **The pgvector/pgvector Docker image is the canonical way to run this** — `ankane/pgvector` was the old community image; `pgvector/pgvector` is the official image maintained by the pgvector project itself. Use `pgvector/pgvector:pg16`.

5. **LangChain's PGVector integration manages the schema automatically** — it creates the `langchain_pg_embedding` and `langchain_pg_collection` tables on first use. You do NOT write SQL to set up the schema. This is important to understand so beginners know what's happening under the hood.

---

## What Are Vectors/Embeddings? (Intuitive Explanation)

### The Map Analogy

Imagine a map where every city has coordinates: Paris is at (48.8, 2.3), London is at (51.5, -0.1). These coordinates capture something real — their position in the world. Two cities with similar coordinates are geographically close.

An embedding does the same thing, but for **meaning**. Every piece of text gets coordinates in a high-dimensional space (1536 dimensions for text-embedding-3-small). Text that means similar things ends up with similar coordinates.

```
"The dog chased the ball"     → [0.02, -0.31, 0.88, 0.14, ...]  # 1536 numbers
"A puppy ran after the toy"   → [0.03, -0.29, 0.91, 0.12, ...]  # Very similar coordinates!
"The quarterly revenue grew"  → [0.71,  0.55, -0.23, 0.09, ...]  # Completely different
```

### What "Similar Coordinates" Actually Means

The coordinates are not human-interpretable. You can't look at dimension 847 and say "this axis represents dogs." The model learned the coordinates from training on billions of text examples. The result is that **semantically similar texts end up geometrically close** — even if they use completely different words.

This is why semantic search beats keyword search:
- Keyword search for "automobile" won't find documents about "cars"
- Semantic search knows "automobile" and "car" are near each other in embedding space

### The High-Dimensional Space

1536 dimensions is hard to visualize. Think of it like this: a point in 2D space needs 2 numbers (x, y). A point in 3D space needs 3 numbers (x, y, z). A point in 1536D space needs 1536 numbers. The "distance" between two points is the same idea — it's just calculated across all 1536 axes at once.

### What the Embedding Model Does

The OpenAI API call `embeddings.create(model="text-embedding-3-small", input="your text")` runs your text through a neural network that has learned to compress the meaning of text into a fixed-size vector. The 1536 numbers come out the other side. The same input always produces the same output — it's a deterministic function.

### Why Store Them in a Database?

At query time, you:
1. Embed the user's question (API call → 1536 numbers)
2. Compare those 1536 numbers against every stored chunk's 1536 numbers
3. Return the chunks whose numbers are most similar

Without an index, step 2 is an O(n) scan — checking every row. With an HNSW index, it's O(log n) approximate nearest neighbor search. The database does the geometry for you.

---

## pgVector Architecture

### What PostgreSQL Is Without pgVector

Standard PostgreSQL is a relational database. Its native data types are: integers, text, timestamps, JSON, arrays, etc. It has no concept of a "vector" data type or any way to compute distance between high-dimensional points efficiently.

### What pgVector Adds

pgVector is a PostgreSQL **extension** — a loadable module that teaches PostgreSQL new tricks without modifying PostgreSQL itself. Installing pgVector gives you:

**New Data Type:**
```sql
-- A column that holds 1536-dimensional vectors
embedding vector(1536)
```

**New Distance Operators:**
```sql
embedding <-> other_vector   -- L2 (Euclidean) distance
embedding <=> other_vector   -- Cosine distance
embedding <#> other_vector   -- Negative inner product
```

**New Index Types:**
```sql
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON chunks USING ivfflat (embedding vector_l2_ops) WITH (lists = 100);
```

**New Functions:**
```sql
-- Cosine similarity (as opposed to cosine distance)
1 - (embedding <=> query_vector)

-- Convert array to vector
'[0.1, 0.2, 0.3]'::vector
```

### How It Extends PostgreSQL Internally

pgVector hooks into PostgreSQL's extension API. It registers:
- A new base type (`vector`) with serialization/deserialization
- Operator classes for B-tree (for equality), HNSW, and IVFFlat access methods
- Aggregate functions (`avg`, `sum` for vectors)
- The access methods themselves (HNSW graph and IVFFlat inverted index)

From PostgreSQL's perspective, a vector column is just another column. You can `JOIN`, `WHERE`, `ORDER BY`, and `LIMIT` on it using normal SQL. The distance operators slot into ORDER BY naturally:

```sql
SELECT content, metadata
FROM document_chunks
ORDER BY embedding <=> $1   -- $1 is your query vector
LIMIT 10;
```

### The Schema pgVector Requires From You

Minimum schema for raw pgVector (without LangChain):

```sql
-- Enable the extension (once per database)
CREATE EXTENSION IF NOT EXISTS vector;

-- Your table
CREATE TABLE document_chunks (
    id          BIGSERIAL PRIMARY KEY,
    content     TEXT NOT NULL,
    embedding   vector(1536),        -- dimension must match your model
    metadata    JSONB DEFAULT '{}'   -- source file, page number, etc.
);

-- Index for fast similarity search
CREATE INDEX ON document_chunks
    USING hnsw (embedding vector_cosine_ops);
```

### What LangChain Creates Automatically

LangChain's `PGVector` class creates its own schema — you don't write the SQL above. It creates:

```
langchain_pg_collection   -- named collections (like namespaces)
langchain_pg_embedding    -- the actual chunks: id, collection_id, embedding, document, cmetadata
```

The `cmetadata` column is JSONB and stores your document metadata (filename, page, etc.).

**Important for understanding:** LangChain wraps all the raw SQL shown above. When you call `vectorstore.similarity_search("question", k=10)`, it internally runs something like:
```sql
SELECT document, cmetadata
FROM langchain_pg_embedding
WHERE collection_id = $1
ORDER BY embedding <=> $2
LIMIT 10;
```

---

## pgVector vs Dedicated Vector DBs

### Trade-off Table

| Criterion | pgVector | Pinecone | Weaviate | Qdrant | Chroma |
|-----------|----------|----------|----------|--------|--------|
| **Infrastructure** | PostgreSQL only — no new service | Managed cloud — no infra | Self-hosted or cloud | Self-hosted or cloud | In-memory or local file |
| **SQL familiarity** | Full SQL — JOIN, WHERE, transactions | No SQL | GraphQL-like | REST/gRPC API | Python API only |
| **Metadata filtering** | Native SQL WHERE clauses | Metadata filters | Complex filter objects | Rich filter DSL | Basic filters |
| **Scale ceiling** | ~1M vectors well; >10M needs tuning | Essentially unlimited | Scales well | Scales well | Not production-scale |
| **ACID transactions** | Full ACID — vector + relational in one TX | No | No | No | No |
| **Setup complexity** | Low (Docker image exists) | Very low (managed) | Medium | Medium | Very low (pip install) |
| **Learning curve** | Low for SQL users | Low (SDK only) | High (own query language) | Medium | Low |
| **Cost at scale** | Hosting cost only | Expensive per vector at scale | Hosting cost | Hosting cost | Free (local) |
| **Hybrid search** | Natural with SQL full-text search | Separate service needed | Built-in | Built-in | Not built-in |
| **Production maturity** | Excellent (PostgreSQL is 30+ years old) | Excellent | Good | Good | Experimental |

### When to Choose pgVector

- You already have PostgreSQL in your stack
- You need to JOIN vectors with relational data (e.g., filter by user_id, date, category)
- You want ACID transactions spanning both vector and relational operations
- Your scale is under 1–5 million vectors
- You're building a learning project and want one less service to manage
- The team knows SQL

### When to Choose a Dedicated Vector DB

- You're storing tens of millions of vectors and need maximum throughput
- You need vector-specific features: multi-vector queries, named vectors per document, built-in re-ranking
- Your team has no SQL background and prefers a purpose-built API
- You're building a pure vector retrieval service with no relational data
- You need managed cloud with zero infra work (Pinecone)

### The Verdict for This Project

pgVector is the correct choice, not a fallback. The assignment uses PostgreSQL — that's the only database you need. Adding Pinecone or Qdrant would mean managing two databases, two connection pools, two sets of credentials, two Docker services — for no benefit at this scale. pgVector handles millions of vectors efficiently with the right index.

---

## Similarity Search Algorithms

### The Three Distance Metrics in pgVector

#### 1. L2 Distance (Euclidean) — `<->`

**What it measures:** The straight-line distance between two points in N-dimensional space. The same formula as distance on a map, extended to 1536 dimensions.

```
L2(A, B) = sqrt( sum( (A_i - B_i)^2 ) )
```

**Intuition:** Two vectors are similar if their coordinates are close in absolute terms.

**Problem for text:** L2 distance is sensitive to vector magnitude (length). A long document and a short document covering the same topic will have different vector magnitudes but similar directions. L2 penalizes the magnitude difference even when the meaning is identical.

**When to use:** When the magnitude of vectors carries meaningful information (e.g., recommendation systems where higher values mean stronger preferences).

#### 2. Cosine Distance (Cosine Similarity) — `<=>`

**What it measures:** The angle between two vectors, ignoring their lengths.

```
cosine_distance(A, B) = 1 - (A · B) / (|A| × |B|)
cosine_similarity(A, B) = (A · B) / (|A| × |B|)
```

**Intuition:** Two vectors pointing in the same direction are similar, regardless of how long they are. Think of it as "do these two arrows point the same way?"

**Why this is right for text:** Text embeddings encode meaning in the direction of the vector, not its magnitude. Two documents about the same topic will have embeddings pointing in the same direction even if one is much longer.

**pgVector operator:** `<=>` returns cosine distance (0 = identical, 2 = opposite). Lower is more similar.

**When to use:** Whenever you're comparing text meaning. This is the default choice for NLP and RAG.

#### 3. Inner Product (Dot Product) — `<#>`

**What it measures:** The product of magnitudes times the cosine of the angle between them.

```
inner_product(A, B) = A · B = sum(A_i × B_i)
```

**pgVector quirk:** The `<#>` operator returns the **negative** inner product, so ORDER BY `<#>` finds maximum inner product (most similar) despite ordering ascending.

**Relationship to cosine:** If vectors are normalized (unit length, magnitude = 1), then inner product equals cosine similarity. They're mathematically identical.

**text-embedding-3-small vectors:** OpenAI normalizes these to unit length. This means cosine similarity and inner product give identical results.

**When to use:** When you know vectors are normalized (like OpenAI embeddings) and want slightly faster computation. In practice, the performance difference is negligible — use cosine for clarity.

### Recommendation for This Project

**Use cosine distance (`<=>`) throughout.**

Rationale:
- text-embedding-3-small vectors are normalized — cosine is designed for this
- Cosine maps intuitively to "similarity of meaning"
- The concept is teachable: "are these two texts pointing in the same semantic direction?"
- pgVector's cosine operator is well-tested and the most common choice in NLP applications

---

## How HNSW and IVFFlat Indexes Work

### Why You Need an Index at All

Without an index, finding the 10 most similar vectors requires comparing your query vector against every row in the table. With 50,000 chunks, that's 50,000 distance calculations per query. Slow, but not terrible at small scale. With 5 million chunks, it's 5 million calculations — too slow for interactive use.

Vector indexes solve this with **Approximate Nearest Neighbor (ANN)** search. "Approximate" means results are very close to the true top-k, but not guaranteed to be exact. For RAG, this tradeoff is perfectly acceptable — the difference between the 3rd and 4th most similar chunk is rarely meaningful.

### IVFFlat (Inverted File Flat)

**Analogy:** A library organized by topic sections. When you search for a book about "machine learning," you don't search every shelf — you go to the Science section. You might miss a relevant book misplaced in Engineering, but you find most of them quickly.

**How it works:**
1. **Training phase:** During index creation, k-means clustering divides all vectors into `lists` groups (clusters). Each vector is assigned to its nearest cluster center (centroid).
2. **Search phase:** Your query vector finds its nearest `probes` cluster centers, then searches only within those clusters.
3. **Tradeoff:** More `lists` = faster search but less accurate. Higher `probes` = more accurate but slower search.

**Limitation:** Requires a training step during index creation. If you add vectors after building the index, accuracy degrades until you rebuild. Not great for systems that continuously add data.

**pgVector syntax:**
```sql
-- Create index with 100 lists (cluster count)
CREATE INDEX ON document_chunks
    USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- At query time, set probes (number of clusters to search)
SET ivfflat.probes = 10;
```

**Rule of thumb for lists:** Use `sqrt(number_of_rows)` for datasets under 1M vectors. So 10,000 rows → lists=100.

### HNSW (Hierarchical Navigable Small World)

**Analogy:** A social network with "super-connectors." To find people who know about a topic, you start with a few highly-connected experts, who point you to specialists, who point you to the most relevant person. Each hop narrows your search efficiently.

**How it works:**
1. During index construction, a multi-layer graph is built. Higher layers have fewer nodes with long-range connections. Lower layers have all nodes with short-range connections.
2. During search, the algorithm enters at the top layer and greedily navigates toward the query point, descending layers until it reaches the bottom, then refines candidates.
3. No training phase. New vectors are inserted by connecting them into the existing graph.

**Why HNSW is better for this project:**
- No training step — works correctly as you add documents
- Better recall (accuracy) than IVFFlat at equivalent speed
- Query performance is consistently good without tuning `probes`
- The main cost is memory (stores the graph edges) and slower index build time — neither matters for an MBA project

**pgVector syntax:**
```sql
-- m = max connections per node (default 16, higher = better recall + more memory)
-- ef_construction = search width during build (default 64, higher = better index + slower build)
CREATE INDEX ON document_chunks
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- At query time, ef_search controls recall vs speed
SET hnsw.ef_search = 100;
```

**Recommendation:** Use defaults (`m=16, ef_construction=64`) for this project. The defaults are well-tuned for typical use cases.

### HNSW vs IVFFlat — Decision Table

| Factor | HNSW | IVFFlat |
|--------|------|---------|
| Index build speed | Slower | Faster |
| Query speed | Fast | Very fast |
| Recall accuracy | Higher | Lower (depends on probes) |
| Memory usage | Higher (graph edges) | Lower |
| Incremental inserts | Excellent — no rebuild needed | Degrades — rebuild periodically |
| Tuning required | Minimal (defaults work) | Moderate (must set lists + probes) |
| Best for | Most cases, especially learning | Very large datasets, memory-constrained |

**Verdict for this project: HNSW.** Always. No tuning needed, better accuracy, works correctly with incremental inserts as you add PDFs.

---

## Docker Setup Best Practices

### The Correct Docker Image

Use the official pgvector image, not a community one:

```yaml
image: pgvector/pgvector:pg16
```

This image is based on the official `postgres:16` image with pgvector pre-installed. The extension is available but must be activated per-database with `CREATE EXTENSION vector`.

**Why pg16 and not pg17?** PostgreSQL 16 is the current LTS-equivalent with the widest tooling support. pg17 is newer and also fine — pick either, just be consistent.

### Recommended Docker Compose

```yaml
version: "3.9"

services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: pgvector_db
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-semantic}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-secretpassword}
      POSTGRES_DB: ${POSTGRES_DB:-semantic_search}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql  # optional init script
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-semantic}"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

volumes:
  pgdata:
```

### The init.sql Pattern

Place an `init.sql` in your project root to run on first container creation:

```sql
-- init.sql
-- This runs automatically when the container first starts
-- (only on fresh volume — not on restarts)
CREATE EXTENSION IF NOT EXISTS vector;
```

**Why this matters:** The `pgvector/pgvector` image has pgvector compiled in, but the extension must be activated with `CREATE EXTENSION`. Doing it in `init.sql` means LangChain can connect and immediately use vectors without a manual setup step.

**Alternative:** Let LangChain create the extension. The `PGVector` class in recent LangChain versions accepts `create_extension=True` to handle this automatically. Use whichever approach you can verify in your LangChain version.

### Environment Variables

Your `.env` file:
```bash
# PostgreSQL
POSTGRES_USER=semantic
POSTGRES_PASSWORD=your_secure_password_here
POSTGRES_DB=semantic_search
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# OpenAI
OPENAI_API_KEY=sk-...
```

### Connection String Format

Standard PostgreSQL connection string format:
```
postgresql+psycopg://user:password@host:port/dbname
```

Note the `postgresql+psycopg` driver prefix — LangChain's PGVector uses psycopg (version 3) by default in recent releases. Older examples show `psycopg2` — check your LangChain version.

```python
# The connection string LangChain expects
CONNECTION_STRING = (
    f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:"
    f"{os.getenv('POSTGRES_PASSWORD')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB')}"
)
```

### Data Persistence

The `pgdata` named volume ensures your data survives container restarts. Without this, every `docker compose down` destroys all your ingested documents.

**Development workflow:**
- `docker compose up -d` — start database (persists data)
- `docker compose down` — stop but preserve data
- `docker compose down -v` — stop AND delete all data (useful for fresh start during development)

---

## LangChain PGVector Integration

### What the Abstraction Does

LangChain's `PGVector` class is a wrapper that:
1. Manages the database schema (creates tables if they don't exist)
2. Handles embedding → vector conversion automatically
3. Translates `similarity_search()` calls into SQL with ORDER BY distance
4. Serializes/deserializes metadata to/from JSONB
5. Groups vectors into "collections" so multiple projects can share one database

**You never write SQL directly.** LangChain handles all of it.

### How to Initialize

```python
from langchain_community.vectorstores import PGVector
from langchain_openai import OpenAIEmbeddings

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

vectorstore = PGVector(
    connection_string=CONNECTION_STRING,
    embedding_function=embeddings,
    collection_name="my_documents",   # logical namespace
    # distance_strategy=DistanceStrategy.COSINE  # default is cosine
)
```

### How to Add Documents

```python
# From a list of LangChain Document objects
vectorstore.add_documents(documents)

# Or create from scratch with documents in one call
vectorstore = PGVector.from_documents(
    documents=docs,
    embedding=embeddings,
    connection_string=CONNECTION_STRING,
    collection_name="my_documents",
)
```

### How to Search

```python
# Basic similarity search — returns list of Document objects
results = vectorstore.similarity_search("your question", k=10)

# With scores — returns list of (Document, score) tuples
results = vectorstore.similarity_search_with_score("your question", k=10)

# As a retriever (for use in LangChain chains)
retriever = vectorstore.as_retriever(search_kwargs={"k": 10})
```

### What Happens Internally During Search

```
1. LangChain calls OpenAI API: embeddings.embed_query("your question")
   → Returns [0.02, -0.31, 0.88, ...] (1536 floats)

2. LangChain sends to PostgreSQL:
   SELECT document, cmetadata
   FROM langchain_pg_embedding
   WHERE collection_id = '<uuid>'
   ORDER BY embedding <=> '[0.02, -0.31, 0.88, ...]'::vector
   LIMIT 10;

3. PostgreSQL uses the HNSW index to find approximate nearest neighbors
   → Returns 10 rows

4. LangChain deserializes each row into a Document(page_content=..., metadata=...)

5. You receive a Python list of Document objects
```

### The Collection Concept

Collections are logical namespaces — multiple projects or document sets can share one PostgreSQL database by using different `collection_name` values. The `langchain_pg_collection` table tracks these. For your project, use a single meaningful collection name like `"mba_documents"`.

### Important: psycopg vs psycopg2

LangChain has been migrating from `psycopg2` to `psycopg` (v3). The driver prefix in your connection string matters:
- `psycopg2`: `postgresql+psycopg2://...` — older, widely used
- `psycopg` (v3): `postgresql+psycopg://...` — newer, async-capable

Check which version your `requirements.txt` installs. The LangChain import path also matters:
- Older: `from langchain.vectorstores import PGVector`
- Current: `from langchain_community.vectorstores import PGVector`

Pin your dependencies to avoid breaking changes:
```
langchain==0.2.x
langchain-community==0.2.x
langchain-openai==0.1.x
psycopg[binary]==3.x.x   # or psycopg2-binary==2.9.x
```

---

## Pitfalls & How to Avoid Them

### Critical Pitfalls

#### Pitfall 1: Missing `CREATE EXTENSION vector`

**What goes wrong:** You spin up the pgvector/pgvector Docker container, connect, and try to create a vector column. Error: `type "vector" does not exist`.

**Why it happens:** The Docker image compiles pgvector into PostgreSQL but doesn't activate it. The extension must be enabled per-database.

**Prevention:** Always run `CREATE EXTENSION IF NOT EXISTS vector;` before any other commands. Put it in `init.sql` or let LangChain handle it (see `pre_delete_collection` and `create_extension` options).

**Detection:** Any error mentioning `type "vector" does not exist` or `operator does not exist: ... <=>`.

---

#### Pitfall 2: Creating Index BEFORE Inserting Data (IVFFlat)

**What goes wrong:** You create an IVFFlat index on an empty table, then insert all your documents. The index is now inaccurate because it was "trained" on zero vectors.

**Why it happens:** IVFFlat's k-means clustering trains during index creation. An index built on no data has meaningless clusters.

**Prevention for IVFFlat:** Always insert all (or most) data first, THEN create the index.

**This does NOT apply to HNSW** — HNSW inserts each vector into the graph incrementally. You can create the HNSW index before or after inserting data.

**For this project:** Use HNSW and this pitfall is irrelevant. Noted for completeness.

---

#### Pitfall 3: Dimension Mismatch

**What goes wrong:** You change embedding models or try to insert a vector of the wrong size. Error: `expected 1536 dimensions, not 3072`.

**Why it happens:** The `vector(1536)` column type enforces exact dimension. text-embedding-3-small produces 1536-dimensional vectors. text-embedding-3-large produces 3072. ada-002 produces 1536.

**Prevention:** Lock your embedding model in configuration and never change it without re-ingesting all documents. The collection_name in your schema is associated with a specific dimension — changing models requires wiping and re-ingesting.

**Detection:** `ERROR: expected 1536 dimensions, not X` during insert.

---

#### Pitfall 4: No Index = Silent Performance Degradation

**What goes wrong:** Your searches work correctly but take progressively longer as you add more documents. With 100 chunks it's instant. With 100,000 chunks it takes 5 seconds.

**Why it happens:** Without an index, PostgreSQL does a sequential scan of every row to compute distances.

**Prevention:** Always create the HNSW index. LangChain does NOT create indexes automatically — you must do it explicitly.

**How to create it after LangChain creates the table:**
```sql
CREATE INDEX ON langchain_pg_embedding
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
```

**Detection:** `EXPLAIN ANALYZE` your similarity search query. If you see `Seq Scan` instead of `Index Scan`, you have no index.

---

#### Pitfall 5: Mixing Distance Strategies

**What goes wrong:** You create an index with `vector_cosine_ops` but query with L2 distance (`<->`). The index is not used, and you get a sequential scan.

**Why it happens:** Each index is built for a specific distance operator. `vector_cosine_ops` index only accelerates `<=>` queries. `vector_l2_ops` index only accelerates `<->` queries.

**Prevention:** Pick ONE distance metric, build ONE index for it, and use that metric everywhere. For this project: cosine everywhere.

**Detection:** `EXPLAIN ANALYZE` shows `Seq Scan` despite an index existing.

---

### Moderate Pitfalls

#### Pitfall 6: LangChain Driver Version Mismatch

**What goes wrong:** `ImportError`, `ModuleNotFoundError`, or connection errors when LangChain can't connect to PostgreSQL.

**Why it happens:** LangChain has been transitioning from psycopg2 to psycopg (v3). Different LangChain versions expect different drivers and different connection string prefixes.

**Prevention:**
- Pin all LangChain packages to compatible versions
- Use the connection string format that matches your LangChain version: `postgresql+psycopg://` for psycopg v3, `postgresql+psycopg2://` for psycopg2
- Test the connection independently before running the full pipeline

---

#### Pitfall 7: Re-ingesting Without Cleanup

**What goes wrong:** You run the ingestion script twice on the same PDF. Now you have duplicate chunks. Searches return the same content twice, and your embeddings table grows.

**Why it happens:** LangChain's `add_documents()` always appends — it does not check for duplicates.

**Prevention:** Before re-ingesting, either:
- Delete the collection: `vectorstore.delete_collection()`
- Filter documents by source metadata before inserting
- Use a content hash as the document ID to enforce uniqueness

For a learning project, the simplest approach: add a CLI flag `--clear` that drops and recreates the collection before ingesting.

---

#### Pitfall 8: Docker Volume Not Persisted

**What goes wrong:** You ingest all your PDFs, stop the container (`docker compose down`), restart, and all your vectors are gone.

**Why it happens:** Without a named volume or bind mount for `/var/lib/postgresql/data`, Docker uses an anonymous volume that's destroyed on container removal.

**Prevention:** Always declare a named volume in `docker-compose.yml` as shown in the Docker section above.

---

### Minor Pitfalls

#### Pitfall 9: ef_search Not Set for Large Recalls

**What goes wrong:** HNSW recall drops below expected quality for large k values (k > 50).

**Prevention:** For k=10 (your spec), the default `ef_search=40` is fine. If you ever increase k significantly, also increase `ef_search`. The rule: `ef_search` should be >= `k`.

---

#### Pitfall 10: Forgetting the healthcheck Before Connecting

**What goes wrong:** Your Python app starts immediately, tries to connect to PostgreSQL, fails because the container is still initializing, and crashes.

**Prevention:** Add a healthcheck to your Docker Compose (as shown above) and implement a retry loop in your connection code:
```python
import time
import psycopg

for attempt in range(10):
    try:
        conn = psycopg.connect(connection_string)
        break
    except Exception:
        time.sleep(2)
```

Or use `docker compose up --wait` which blocks until all healthchecks pass.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Database setup | Missing CREATE EXTENSION | Use init.sql in Docker volume mount |
| First ingestion | No index created after load | Create HNSW index explicitly after first ingest |
| Re-running ingestion | Duplicate chunks | Add `--clear` flag to wipe collection first |
| Switching computers / environments | Connection string driver mismatch | Pin requirements.txt versions |
| Scaling up with many PDFs | Index not being used | Verify with EXPLAIN ANALYZE |

---

## Sources

All findings are based on training data (knowledge cutoff ~mid-2025). External search tools were unavailable during this research session.

**Official sources to verify against:**
- pgvector GitHub README: https://github.com/pgvector/pgvector
- pgvector releases/changelog: https://github.com/pgvector/pgvector/releases
- LangChain PGVector docs: https://python.langchain.com/docs/integrations/vectorstores/pgvector/
- LangChain API reference for PGVector: https://api.python.langchain.com/en/latest/vectorstores/langchain_community.vectorstores.pgvector.PGVector.html
- OpenAI embeddings guide: https://platform.openai.com/docs/guides/embeddings
- pgvector Docker image: https://hub.docker.com/r/pgvector/pgvector
- PostgreSQL extension docs: https://www.postgresql.org/docs/current/sql-createextension.html

**Confidence by section:**
- Vector/embedding concepts: HIGH — stable mathematical concepts
- pgVector SQL API (operators, index syntax): HIGH — documented and stable
- HNSW vs IVFFlat comparison: HIGH — well-established in the literature
- LangChain API (class names, methods): MEDIUM — LangChain changes rapidly; verify import paths against your installed version
- Docker image name: MEDIUM — `pgvector/pgvector:pg16` was official as of mid-2025; verify on Docker Hub
- LangChain driver (psycopg vs psycopg2): MEDIUM — was in transition; check your LangChain release notes
