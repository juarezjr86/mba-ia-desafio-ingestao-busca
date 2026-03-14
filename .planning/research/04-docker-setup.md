# Docker, Python Setup & Project Structure Research

**Project:** MBA IA - Semantic Search with LangChain + pgVector
**Researched:** 2026-03-14
**Confidence:** HIGH (assignment spec is the primary authoritative source; all tool choices are confirmed by `docs/instrucoes.md`)

---

## Key Findings

1. **The assignment spec IS the authoritative source.** `docs/instrucoes.md` defines the exact project structure, package imports, execution order, and even the LLM models to use. Research should inform understanding, not override spec decisions.

2. **`langchain-postgres` replaces `langchain-community` for PGVector.** The spec explicitly imports `from langchain_postgres import PGVector` — this is the correct, current package (not the older `langchain_community.vectorstores.PGVector` which was deprecated). This is a common beginner trap.

3. **`venv` is the right choice for this project.** The spec itself says `python3 -m venv venv` — it's the standard library tool requiring no extra installation. Poetry and conda add complexity with no benefit for a single-deliverable project.

4. **`requirements.txt` is correct for this project.** The spec mandates it. For a learning project with a defined deliverable, it is simpler and more appropriate than pyproject.toml.

5. **Docker networking requires a specific connection string format.** The most common beginner failure is connecting to `localhost:5432` from inside Python — but `localhost` means "this container" not "the postgres container." The correct host when using Docker Compose is the service name (e.g., `db` or `postgres`). When running Python locally (outside Docker), `localhost` works only if the port is published.

---

## Why Docker? (Beginner Explanation)

### The Problem Docker Solves

Imagine you install PostgreSQL directly on your laptop. You configure it, set a password, install the pgVector extension, and everything works. Now your professor tries to run your project on their machine. They have a different OS, a different PostgreSQL version (or none at all), pgVector might not be installed, the password differs. It breaks.

Docker solves this with a simple idea: **ship the environment, not just the code.**

### The Container Analogy

Think of a Docker container like a **shipping container** in logistics. Before standardized containers, every ship was loaded differently — barrels here, crates there, all custom. Now every container is identical on the outside (same dimensions, same locking mechanism), so any ship, crane, or truck can handle it without knowing what's inside.

A Docker container is the same idea for software:
- It contains the OS layer, the runtime, the database, and its configuration
- It runs identically on your laptop, your professor's Mac, a Linux server, or a cloud VM
- When you delete it, it's gone — no leftover files, no registry pollution

### Docker vs Docker Compose

- **Docker** runs a single container: `docker run postgres`
- **Docker Compose** orchestrates multiple containers defined in a YAML file

For this project, Compose is ideal because you only need PostgreSQL running in the background. One command (`docker compose up -d`) starts everything; one command (`docker compose down`) tears it down cleanly.

### What `pgvector/pgvector:pg16` Is

The `pgvector/pgvector:pg16` image is an official PostgreSQL 16 image with the pgVector extension **pre-installed**. Without this image, you would need to:
1. Start a plain PostgreSQL container
2. Install build tools
3. Compile the pgVector extension from source
4. Register it

This image skips all of that. The extension exists and just needs to be enabled with `CREATE EXTENSION vector;` — which `langchain-postgres` does automatically when creating the vector store.

### Why Not Install PostgreSQL Directly?

| Approach | Problem |
|----------|---------|
| Install PostgreSQL on host | Pollutes your system, version conflicts, pgVector compile required |
| Use a cloud database | Requires internet, costs money, extra configuration |
| Docker + pgvector image | Reproducible, isolated, one command, zero cleanup needed |

---

## Docker Compose for pgVector

### Recommended `docker-compose.yml`

This pattern is derived from the assignment spec's reference repository structure and standard Docker Compose conventions:

```yaml
version: "3.8"

services:
  db:
    image: pgvector/pgvector:pg16
    container_name: pgvector_db
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-user}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-password}
      POSTGRES_DB: ${POSTGRES_DB:-vectordb}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-user} -d ${POSTGRES_DB:-vectordb}"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

### Line-by-line explanation for beginners

```
image: pgvector/pgvector:pg16
```
Use PostgreSQL 16 with pgVector pre-installed. The `:pg16` tag pins the PostgreSQL major version — if you wrote `:latest`, a future image update could break your code.

```
environment:
  POSTGRES_USER: ${POSTGRES_USER:-user}
```
The `:-user` syntax means "use the `POSTGRES_USER` environment variable if set, otherwise default to `user`." This lets you override via a `.env` file or CI environment without changing the Compose file.

```
ports:
  - "5432:5432"
```
Format is `HOST_PORT:CONTAINER_PORT`. This publishes the container's port 5432 to your machine's port 5432. Without this, the database is only reachable from inside Docker's internal network. With it, your Python script (running outside Docker) can connect via `localhost:5432`.

```
volumes:
  - pgdata:/var/lib/postgresql/data
```
Without a volume, every `docker compose down` would **delete all your data**. Named volumes (`pgdata`) persist data across container restarts. This is crucial — you don't want to re-ingest PDFs every time you restart Docker.

```
healthcheck
```
Tells Docker "the container is ready when PostgreSQL accepts connections." Without this, your Python script might try to connect before PostgreSQL has finished starting, producing a confusing "connection refused" error.

### Connection String Formats

When Python runs **outside** Docker (the normal development workflow):
```
postgresql+psycopg://user:password@localhost:5432/vectordb
```

When Python runs **inside** a Docker container (not the case here):
```
postgresql+psycopg://user:password@db:5432/vectordb
```
(`db` is the service name from docker-compose.yml — Docker's internal DNS resolves it)

### Do You Need an Init Script?

`langchain-postgres`'s `PGVector.from_documents()` or `PGVector` constructor automatically runs:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS langchain_pg_embedding ...;
```

You do NOT need a custom `init.sql` script for this project. This is a significant simplification over older LangChain approaches.

**Confidence:** HIGH — this is standard Docker Compose documentation behavior and confirmed by LangChain's langchain-postgres package design.

---

## Python Project Structure

### Mandated Structure (from `docs/instrucoes.md`)

The assignment mandates this exact structure:

```
mba-ia-desafio-ingestao-busca/
├── docker-compose.yml        # PostgreSQL + pgVector service definition
├── requirements.txt          # All Python dependencies (pinned versions)
├── .env.example              # Template showing required env vars (commit this)
├── .env                      # Actual secrets (NEVER commit — in .gitignore)
├── document.pdf              # PDF to ingest (can be gitignored if large)
├── README.md                 # Setup and execution instructions
└── src/
    ├── ingest.py             # Step 1: Load PDF, split, embed, store
    ├── search.py             # Step 2: Search the vector store
    └── chat.py               # Step 3: Full RAG loop CLI
```

### Why This Structure Is Good for Learning

The three-file split (`ingest.py`, `search.py`, `chat.py`) mirrors the three conceptual phases of RAG:
1. **Build the knowledge base** — ingestion
2. **Retrieve relevant knowledge** — search
3. **Generate an answer from knowledge** — chat

This is not just convenient — it's pedagogically correct. You can test each layer independently, which is critical for debugging.

### What Each File Does

**`ingest.py`** — run once (or when you get new PDFs)
```
Load PDF → Split into chunks → Generate embeddings → Store in pgVector
```

**`search.py`** — optional standalone test
```
Take a query string → Embed it → Find k=10 nearest neighbors → Print results
```

**`chat.py`** — the main deliverable CLI
```
Loop: Ask question → Embed → Retrieve → Build prompt → Call LLM → Print answer
```

---

## Dependency Management in 2025

### What the Assignment Specifies

The spec mandates `requirements.txt`. This is the correct choice for this project.

### requirements.txt vs pyproject.toml: Which and When

| Tool | Best For | Complexity | When to Use |
|------|----------|------------|-------------|
| `requirements.txt` + `venv` | Assignments, scripts, simple projects | Low | This project |
| `pyproject.toml` + `pip` | Modern packages, shared libraries | Medium | When publishing a package |
| `Poetry` | Complex projects with lock files | Medium-High | Teams needing deterministic installs |
| `conda` | Data science, NumPy/SciPy heavy | Medium | ML projects needing non-Python deps |

**Recommendation: `requirements.txt` + `venv` because:**
- It's what the spec requires
- Zero extra tooling to install
- Universally understood — anyone can `pip install -r requirements.txt`
- Sufficient for a single-deliverable educational project

### Virtual Environment Setup

```bash
# Create (do this once, in project root)
python3 -m venv venv

# Activate (do this every time you open a new terminal)
# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Verify activation (should show venv path)
which python   # Mac/Linux
where python   # Windows

# Deactivate when done
deactivate
```

**Why venv activation matters:** Without activating, `pip install` goes to your system Python, polluting the global environment and potentially breaking other projects. The `(venv)` prefix in your terminal prompt confirms you're in the right environment.

### Exact Package List for This Project

Based on the assignment's specified imports:

```
# requirements.txt

# LangChain core
langchain
langchain-core

# LangChain integrations
langchain-openai          # OpenAIEmbeddings + ChatOpenAI
langchain-community       # PyPDFLoader (PDF loading)
langchain-postgres        # PGVector (vector store) - REPLACES langchain-community for vectors
langchain-text-splitters  # RecursiveCharacterTextSplitter

# Database driver (required by langchain-postgres)
psycopg[binary]           # PostgreSQL adapter for Python (v3, binary = no compile needed)
# OR alternatively:
# psycopg2-binary         # Older v2 driver, also works but psycopg v3 preferred

# PDF processing (dependency of PyPDFLoader)
pypdf

# Environment variable loading
python-dotenv

# OpenAI SDK (langchain-openai dependency, but pin explicitly)
openai
```

**Critical distinction — two different PGVector imports:**

| Import | Package | Status |
|--------|---------|--------|
| `from langchain_community.vectorstores import PGVector` | `langchain-community` | DEPRECATED as of LangChain 0.2+ |
| `from langchain_postgres import PGVector` | `langchain-postgres` | CURRENT — use this |

The assignment spec confirms the correct import: `from langchain_postgres import PGVector`

**Confidence:** HIGH for package names. Version pinning (e.g., `langchain>=0.2`) should be validated against actual install — LangChain releases frequently and version compatibility between sub-packages matters.

### Pinning Versions

For reproducibility, pin your versions after a successful install:

```bash
pip install langchain langchain-openai langchain-community langchain-postgres langchain-text-splitters psycopg[binary] pypdf python-dotenv openai

# After verifying everything works:
pip freeze > requirements.txt
```

This ensures `pip install -r requirements.txt` gives the same result on any machine.

---

## Environment Variable Management

### The Security Rule

**Never commit secrets to git.** API keys committed to GitHub are automatically scanned by bots. Exposed OpenAI keys are immediately exploited — you will receive a bill for thousands of dollars within hours.

### The `.env` Pattern

```bash
# .env  (never committed — add to .gitignore)
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxx
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=vectordb
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# .env.example  (committed — shows required variables without values)
OPENAI_API_KEY=your_openai_api_key_here
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=vectordb
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

The `.env.example` file serves as documentation — when someone clones your repo, they know exactly what variables to set without seeing your secrets.

### Loading env vars with `python-dotenv`

```python
from dotenv import load_dotenv
import os

# Call this at the top of every script, before using any env vars
load_dotenv()

# Now environment variables are available
openai_api_key = os.getenv("OPENAI_API_KEY")
db_host = os.getenv("POSTGRES_HOST", "localhost")  # "localhost" is the default if not set

# Fail loudly if required keys are missing
if not openai_api_key:
    raise ValueError("OPENAI_API_KEY not set. Copy .env.example to .env and fill in your key.")
```

**How `load_dotenv()` works:** It reads the `.env` file and injects each line as an environment variable into the current process. Variables already set in the environment (e.g., from CI) take precedence by default — so `.env` values don't override real environment variables.

### Connection String Assembly

```python
import os
from dotenv import load_dotenv

load_dotenv()

CONNECTION_STRING = (
    f"postgresql+psycopg://"
    f"{os.getenv('POSTGRES_USER', 'user')}:"
    f"{os.getenv('POSTGRES_PASSWORD', 'password')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB', 'vectordb')}"
)
```

Using f-string assembly (rather than hardcoding) means the same code works in dev (localhost), CI (different host), and production without code changes.

### The `.gitignore` for This Project

```gitignore
# Python
venv/
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
*.egg-info/
dist/
build/
.pytest_cache/

# Environment secrets
.env

# Large files
*.pdf
# (remove if you want to commit document.pdf — the assignment includes it in structure)

# OS generated
.DS_Store
Thumbs.db

# IDE
.vscode/
.idea/
*.swp
```

---

## CLI Interface Design

### The Assignment's Required Pattern

The spec shows a simple interactive loop, not an argparse-based CLI:

```
Faça sua pergunta:

PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.
```

This is a **REPL (Read-Eval-Print Loop)** pattern — the script runs until the user exits.

### Recommended `chat.py` Structure

```python
#!/usr/bin/env python3
"""
chat.py — Interactive CLI for asking questions about ingested PDFs.

Usage:
    python src/chat.py

Architecture:
    User question → embed question → similarity search (k=10) →
    build RAG prompt → call LLM → print answer
"""

import os
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_postgres import PGVector

# Load environment variables from .env file
load_dotenv()


def build_connection_string() -> str:
    """Assemble the PostgreSQL connection string from environment variables."""
    return (
        f"postgresql+psycopg://"
        f"{os.getenv('POSTGRES_USER', 'user')}:"
        f"{os.getenv('POSTGRES_PASSWORD', 'password')}@"
        f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
        f"{os.getenv('POSTGRES_PORT', '5432')}/"
        f"{os.getenv('POSTGRES_DB', 'vectordb')}"
    )


def main():
    """Main loop: continuously accept questions and return answers."""

    # Initialize embeddings (same model used during ingestion — MUST match)
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

    # Connect to existing vector store (do not recreate — use existing data)
    vector_store = PGVector(
        connection=build_connection_string(),
        embeddings=embeddings,
        collection_name="pdf_documents",
    )

    # Initialize LLM for answer generation
    llm = ChatOpenAI(model="gpt-4o-mini")  # or as specified by assignment

    print("Sistema de busca semântica iniciado. Digite 'sair' para encerrar.\n")

    while True:
        question = input("PERGUNTA: ").strip()

        if question.lower() in ("sair", "exit", "quit", ""):
            print("Encerrando.")
            break

        # Retrieve k=10 most relevant chunks (as specified)
        results = vector_store.similarity_search(question, k=10)

        # Build context from retrieved documents
        context = "\n\n".join([doc.page_content for doc in results])

        # Build the RAG prompt (exact template from spec)
        prompt = f"""CONTEXTO:
{context}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.

PERGUNTA DO USUÁRIO:
{question}

RESPONDA A "PERGUNTA DO USUÁRIO\""""

        # Call LLM
        response = llm.invoke(prompt)

        print(f"RESPOSTA: {response.content}\n")
        print("---\n")


if __name__ == "__main__":
    main()
```

### Why `if __name__ == "__main__"` Matters

This guard means "only run `main()` when this script is executed directly, not when it's imported by another module." Without it, importing `chat.py` in a test would immediately launch the interactive loop. This is a Python convention every beginner should understand.

### argparse vs Input Loop

For this assignment, a simple `input()` loop is the right choice:
- The spec shows interactive REPL behavior
- argparse is designed for single-shot commands (`python script.py --flag value`), not conversational loops
- Fewer moving parts = less to debug

If you later wanted `python src/search.py "my question"` (single-shot), argparse would be appropriate:

```python
import argparse

parser = argparse.ArgumentParser(description="Search the vector database")
parser.add_argument("question", help="The question to ask")
parser.add_argument("--k", type=int, default=10, help="Number of results to return")
args = parser.parse_args()

# Use args.question and args.k
```

---

## Common Setup Pitfalls

### Pitfall 1: Wrong PGVector Import (HIGH likelihood for beginners)

**What goes wrong:**
```python
# This is OLD and deprecated
from langchain_community.vectorstores import PGVector  # WRONG

# This is CURRENT
from langchain_postgres import PGVector  # CORRECT
```

**Why it happens:** Most tutorials and Stack Overflow answers predate the migration. Search results still show the old import.

**Prevention:** The spec explicitly uses `from langchain_postgres import PGVector` — trust the spec.

---

### Pitfall 2: Connecting to `localhost` Inside Docker (HIGH likelihood)

**What goes wrong:** If you ever run your Python scripts inside a Docker container, `localhost` refers to that container, not the Postgres container. You get "connection refused" even though Postgres is running.

**Why it happens:** Docker's networking model — each container has its own localhost.

**Prevention for this project:** Run Python outside Docker (on your host machine). The Compose file publishes port 5432 to your machine's localhost, so `localhost:5432` works fine from Python running on your host.

---

### Pitfall 3: venv Not Activated (VERY HIGH likelihood for beginners)

**What goes wrong:**
```
ModuleNotFoundError: No module named 'langchain'
```
Even though you installed everything.

**Why it happens:** You installed into the venv but ran Python from the system Python.

**Detection:** Run `which python` (Mac/Linux) or `where python` (Windows). If it shows your system Python path (not the venv path), the venv is not active.

**Prevention:** Always check for `(venv)` at your terminal prompt. Add "activate venv" to your README as step 1.

---

### Pitfall 4: Package Version Conflicts (MEDIUM likelihood)

**What goes wrong:**
```
ImportError: cannot import name 'X' from 'langchain_core'
```

**Why it happens:** LangChain releases frequently. `langchain`, `langchain-core`, `langchain-openai`, and `langchain-postgres` are separate packages with cross-dependencies. Mixing latest versions of some with older versions of others breaks things.

**Prevention:** Install all packages at once in a single `pip install` command. This lets pip's resolver satisfy all constraints simultaneously rather than creating conflicts from sequential installs.

```bash
pip install langchain langchain-openai langchain-community langchain-postgres langchain-text-splitters psycopg[binary] pypdf python-dotenv openai
```

---

### Pitfall 5: Docker Port Already in Use

**What goes wrong:**
```
Error: bind: address already in use (0.0.0.0:5432)
```

**Why it happens:** You already have PostgreSQL running locally on port 5432.

**Prevention:**
- Option A: Stop the local PostgreSQL service before starting Docker
- Option B: Change the host port in `docker-compose.yml` to `5433:5432` and update your connection string to use port 5433

---

### Pitfall 6: Re-ingesting Creates Duplicates (MEDIUM likelihood)

**What goes wrong:** Running `python src/ingest.py` a second time doubles all your document chunks in the database, causing duplicate answers.

**Why it happens:** `langchain-postgres` inserts new records each time unless you tell it to check for existing content.

**Prevention options:**
1. Run `docker compose down -v` before re-ingesting (destroys volume, forces fresh start)
2. Use `PGVector` with a delete-then-insert pattern
3. Check if collection exists before ingesting

For a learning project, option 1 is simplest: restart with a clean database.

---

### Pitfall 7: PDF Not Found Error

**What goes wrong:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'document.pdf'
```

**Why it happens:** The script runs with cwd (current working directory) as the project root, but you're running it from `src/`. Path resolution depends on where you invoke the script.

**Prevention:** Either:
1. Always run from project root: `python src/ingest.py` (not `cd src && python ingest.py`)
2. Use `pathlib` to resolve paths relative to the script file:
```python
from pathlib import Path
PDF_PATH = Path(__file__).parent.parent / "document.pdf"
```

---

### Pitfall 8: psycopg2 vs psycopg (v2 vs v3)

**What goes wrong:** Installing `psycopg2-binary` when `langchain-postgres` needs `psycopg` (v3), or vice versa, causes cryptic connection errors.

**Why it happens:** Python has two major PostgreSQL drivers: `psycopg2` (old) and `psycopg` (v3, new). The `langchain-postgres` package requires `psycopg` v3. The connection string prefix `postgresql+psycopg://` indicates v3.

**Prevention:** Install `psycopg[binary]` (v3 with pre-compiled binary), not `psycopg2-binary`.

---

## Connection Pooling Note

**For this project: not needed.** Connection pooling (PgBouncer, SQLAlchemy pool settings) matters when:
- Many concurrent users make database connections simultaneously
- Connections are expensive to establish (remote databases, TLS handshakes)

This project runs a single Python process handling one question at a time. The overhead of connection establishment is negligible. Introducing pooling would add complexity with zero benefit.

**Confidence:** HIGH — this is well-established database architecture knowledge.

---

## Sources

| Source | Type | Confidence | Notes |
|--------|------|------------|-------|
| `docs/instrucoes.md` (this repo) | Assignment spec | HIGH | Primary authoritative source — defines exact structure, packages, and execution order |
| LangChain documentation (training knowledge, confirmed by spec imports) | Official docs | HIGH | Package split (`langchain-postgres` vs `langchain-community`) is confirmed by spec |
| Docker documentation (training knowledge through Aug 2025) | Official docs | HIGH | Docker Compose syntax, port mapping, volume semantics are stable |
| pgVector GitHub README (training knowledge) | Official docs | HIGH | `pgvector/pgvector:pg16` image confirmed by widespread use |
| Python docs on venv (training knowledge) | Official docs | HIGH | Standard library, stable |
| python-dotenv package (training knowledge) | Package docs | HIGH | Stable, widely used, unchanged API |

**Note on web search restriction:** WebSearch and WebFetch tools were unavailable during this research session. All findings above are based on: (1) the authoritative assignment specification in `docs/instrucoes.md`, and (2) strong training knowledge of these technologies (Docker, Python packaging, LangChain architecture, PostgreSQL) which are well-established and stable. The LangChain package split (`langchain-postgres`) is specifically confirmed by the assignment spec's import statements — not assumed from training data alone.

**Recommend verifying:** After install, run `pip show langchain-postgres langchain-openai` to confirm installed versions. If version conflicts appear, check the LangChain changelog for compatibility tables.
