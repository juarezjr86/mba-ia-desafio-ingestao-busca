# Phase 1: Infrastructure Setup - Research

**Researched:** 2026-03-14
**Domain:** Docker Compose + PostgreSQL/pgVector + Python venv + dependency management
**Confidence:** HIGH

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| INFRA-01 | Docker Compose starts PostgreSQL + pgVector with `docker compose up -d` | Docker Compose pattern, `pgvector/pgvector:pg16` image, port mapping, health check |
| INFRA-02 | `CREATE EXTENSION IF NOT EXISTS vector` runs automatically on DB init (via init.sql) | `docker/init.sql` via Docker entrypoint `/docker-entrypoint-initdb.d/` mechanism |
| INFRA-03 | Python virtual environment (`venv`) created and documented | Standard `python3 -m venv venv`; activation steps for Mac/Linux/Windows |
| INFRA-04 | `requirements.txt` installs all deps correctly (`langchain-postgres`, `psycopg[binary]`, NOT psycopg2) | Exact package list confirmed; psycopg v3 required by `langchain-postgres` |
| INFRA-05 | `.env.example` documents required env vars (OPENAI_API_KEY, DB connection string) | All required vars identified; `.env` pattern and security rationale documented |
| INFRA-06 | Project directory matches mandated structure: specific files and `src/` layout | Assignment spec `docs/instrucoes.md` defines this verbatim — zero deviation allowed |
| LEARN-06 | `docs/LEARNING-infrastructure.md` covering Docker rationale, pgVector architecture, why not dedicated vector DBs | Mental models, analogies, and pitfall explanations all researched and ready |
</phase_requirements>

---

## Summary

Phase 1 creates the foundation every subsequent phase depends on: a running PostgreSQL+pgVector database in Docker, a clean Python virtual environment, pinned dependencies, and environment variable plumbing. All decisions in this phase are either mandated verbatim by the assignment spec (`docs/instrucoes.md`) or flow directly from those mandates (e.g., `psycopg[binary]` is required because the spec mandates `langchain-postgres`).

The project structure is fixed and non-negotiable: `docker-compose.yml`, `requirements.txt`, `.env.example`, `src/ingest.py`, `src/search.py`, `src/chat.py`, `document.pdf`, `README.md`. Any deviation fails the assignment. The `src/` directory and three Python scripts exist as placeholders in this phase — they get filled out in Phases 2, 3, and 4.

The most likely failure modes for a Python beginner are: (1) installing `psycopg2-binary` instead of `psycopg[binary]`, (2) forgetting to activate the venv before installing packages, and (3) not creating `docker/init.sql` to enable the vector extension. The LEARNING doc for this phase should dedicate significant space to these three pitfalls with analogies.

**Primary recommendation:** Create all infrastructure files in one wave, verify Docker is up and the extension is active, then verify `pip install -r requirements.txt` succeeds in a fresh venv. Do not proceed to Phase 2 until both verifications pass.

---

## Standard Stack

### Core

| Library / Tool | Version | Purpose | Why Standard |
|----------------|---------|---------|--------------|
| `pgvector/pgvector:pg16` | pg16 tag | Docker image with PostgreSQL 16 + pgVector pre-compiled | Official image; `:pg16` pin prevents breaking changes from `:latest` updates |
| `langchain-postgres` | latest compatible | PGVector store integration | Replaces deprecated `langchain-community` PGVector as of LangChain v0.3+ |
| `psycopg[binary]` | v3 (psycopg3) | PostgreSQL driver for Python | Required by `langchain-postgres`; `[binary]` avoids compiling from source |
| `langchain-openai` | latest compatible | `OpenAIEmbeddings` + `ChatOpenAI` | Official LangChain OpenAI integration |
| `langchain-community` | latest compatible | `PyPDFLoader` for PDF loading | Still current for document loaders (only PGVector was moved out) |
| `langchain-text-splitters` | latest compatible | `RecursiveCharacterTextSplitter` | Split from langchain-core in v0.3 — must be explicit dependency |
| `pypdf` | latest compatible | PDF parsing engine used by `PyPDFLoader` | Transitive dependency — pin explicitly to avoid surprise upgrades |
| `python-dotenv` | latest compatible | Load `.env` variables at runtime | Universally used for local dev secrets management |
| `openai` | latest compatible | OpenAI SDK (pulled by langchain-openai, pin explicitly) | Prevents version drift when langchain-openai updates its pinning |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `langchain` | latest compatible | Core LangChain package | Required for chain abstractions used in Phase 4 |
| `langchain-core` | latest compatible | Base abstractions (Document, etc.) | Indirect dep — pin to prevent version mismatch errors |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `psycopg[binary]` | `psycopg2-binary` | psycopg2 is older; `langchain-postgres` requires v3 — DO NOT substitute |
| `pgvector/pgvector:pg16` | `ankane/pgvector` | `ankane/pgvector` is the old community image; official image is `pgvector/pgvector` |
| `requirements.txt` + `venv` | `poetry`, `conda`, `pyproject.toml` | Assignment spec mandates `requirements.txt` + `venv` — do not substitute |
| `langchain-postgres.PGVector` | `langchain-community.vectorstores.PGVector` | Community version is deprecated — import fails in current LangChain |

**Installation (single command — important for dependency resolution):**
```bash
pip install langchain langchain-core langchain-openai langchain-community langchain-postgres langchain-text-splitters psycopg[binary] pypdf python-dotenv openai
```

After verifying the install works, freeze to get pinned versions:
```bash
pip freeze > requirements.txt
```

---

## Architecture Patterns

### Recommended Project Structure

This structure is **mandated verbatim** by `docs/instrucoes.md`. Zero deviation allowed.

```
mba-ia-desafio-ingestao-busca/
├── docker-compose.yml          # PostgreSQL + pgVector service
├── docker/
│   └── init.sql                # CREATE EXTENSION IF NOT EXISTS vector
├── requirements.txt            # Pinned Python dependencies
├── .env.example                # Committed — shows variable names, no secrets
├── .env                        # Never committed — contains real secrets
├── .gitignore                  # Excludes .env, venv/, __pycache__/, *.pdf
├── document.pdf                # PDF to ingest (gitignored if large)
├── README.md                   # Setup + execution instructions
├── docs/
│   └── LEARNING-infrastructure.md   # Learning companion doc
└── src/
    ├── ingest.py               # Phase 2: PDF → chunks → embeddings → DB
    ├── search.py               # Phase 3: query → similarity search → results
    └── chat.py                 # Phase 4: full RAG loop CLI
```

Note: `docker/init.sql` is an addition to the minimum spec structure — it is the clean way to satisfy INFRA-02 (`CREATE EXTENSION IF NOT EXISTS vector` on init).

### Pattern 1: Docker Compose Service with Health Check

**What:** Run PostgreSQL + pgVector as a background service with published port and data persistence.
**When to use:** Always — this is the only database setup for this project.

```yaml
# Source: docs/instrucoes.md + standard Docker Compose documentation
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
      - ./docker:/docker-entrypoint-initdb.d   # Auto-runs init.sql on first start
      - pgdata:/var/lib/postgresql/data         # Persists data across restarts
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-user} -d ${POSTGRES_DB:-vectordb}"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

### Pattern 2: Init SQL via Docker Entrypoint

**What:** Place SQL files in `/docker-entrypoint-initdb.d/` — PostgreSQL's official Docker image runs all `.sql` files there automatically on first container initialization.
**When to use:** Any time you need schema setup (extensions, tables) that must exist before the application runs.

```sql
-- Source: docker/init.sql
-- This file is executed once when the container first starts (when the volume is empty)
-- It will NOT re-run on subsequent `docker compose up` calls — only on a fresh volume

CREATE EXTENSION IF NOT EXISTS vector;
```

**Critical nuance:** The entrypoint only runs scripts on a **fresh database** (empty volume). If you already ran `docker compose up` before adding this file, you must `docker compose down -v` to destroy the volume and trigger re-initialization.

### Pattern 3: Environment Variable Loading

**What:** `.env` file for secrets + `python-dotenv` to inject them at runtime.
**When to use:** Every Python script in this project.

```python
# Source: standard python-dotenv usage (stable API)
from dotenv import load_dotenv
import os

load_dotenv()  # Must be called before any os.getenv()

CONNECTION_STRING = (
    f"postgresql+psycopg://"
    f"{os.getenv('POSTGRES_USER', 'user')}:"
    f"{os.getenv('POSTGRES_PASSWORD', 'password')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB', 'vectordb')}"
)
```

The connection string prefix `postgresql+psycopg://` (NOT `postgresql+psycopg2://`) is what tells SQLAlchemy to use the v3 psycopg driver.

### Anti-Patterns to Avoid

- **Committing `.env`:** Git bots scan public repos for API keys. Exposed OpenAI keys generate thousands of dollars in charges within hours.
- **Installing packages without activating venv:** Pollutes system Python; causes "ModuleNotFoundError" when running scripts with the wrong Python.
- **Using `psycopg2-binary` instead of `psycopg[binary]`:** `langchain-postgres` will fail with cryptic driver errors at runtime, not install time.
- **Using `ankane/pgvector` Docker image:** That image is outdated; use `pgvector/pgvector:pg16`.
- **Sequential pip installs:** Installing packages one at a time can create version conflicts pip would have resolved if given all packages simultaneously.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Secrets management | Custom config file parser | `python-dotenv` + `.env` pattern | Standard, widely understood, evaluators expect it |
| DB initialization SQL | Manual psql commands | `docker-entrypoint-initdb.d/` + `init.sql` | Automatic, reproducible, runs once on fresh volume |
| Dependency locking | Version comments in requirements | `pip freeze > requirements.txt` | Captures exact transitive versions; reproducible install |
| Port availability check | Custom socket test script | Docker health check (`pg_isready`) | Built-in, declarative, Docker waits for it |

**Key insight:** Every item in this phase has a "boring" standard solution. The goal is infrastructure that disappears — it should never be the reason something fails. Use well-established patterns and move on to the actual application logic in later phases.

---

## Common Pitfalls

### Pitfall 1: Wrong PostgreSQL Driver (`psycopg2` vs `psycopg`)
**What goes wrong:** `pip install psycopg2-binary` instead of `psycopg[binary]`. The install succeeds, but at runtime, `langchain-postgres` fails with a confusing driver error or connection string error.
**Why it happens:** `psycopg2` has been the default PostgreSQL driver for Python for a decade. Most tutorials and search results still show it. `psycopg` (v3) is the newer version with a different package name.
**How to avoid:** The connection string prefix `postgresql+psycopg://` (v3) vs `postgresql+psycopg2://` (v2) tells them apart. Use v3 for this project — it's what `langchain-postgres` requires.
**Warning signs:** "Could not load backend" or "no module named psycopg2" errors after installing psycopg[binary] suggest a stale reference somewhere.

### Pitfall 2: venv Not Activated
**What goes wrong:** `ModuleNotFoundError: No module named 'langchain'` even after running `pip install`.
**Why it happens:** `pip install` without an active venv installs to system Python. When you then run `python src/ingest.py`, it uses system Python which doesn't have those packages.
**How to avoid:** Always check for `(venv)` prefix in your terminal prompt. Run `which python` (Mac/Linux) or `where python` (Windows) — it should show the venv path.
**Warning signs:** Missing `(venv)` prefix. `pip show langchain` shows "not found" after you just installed it.

### Pitfall 3: pgVector Extension Not Enabled
**What goes wrong:** Python connects to PostgreSQL but gets an error like "type vector does not exist" when LangChain tries to create the table.
**Why it happens:** `pgvector/pgvector:pg16` compiles pgVector into PostgreSQL but does NOT auto-activate it. The `CREATE EXTENSION vector` step is mandatory. `langchain-postgres` will attempt to create it, but only if the PostgreSQL user has the right permissions AND it's the first time the collection is created.
**How to avoid:** Use `docker/init.sql` with `CREATE EXTENSION IF NOT EXISTS vector;` mounted via `docker-entrypoint-initdb.d`. This runs before any application code touches the database.
**Warning signs:** "ERROR: type vector does not exist" or "ERROR: operator does not exist: vector <=> vector".

### Pitfall 4: Port 5432 Already in Use
**What goes wrong:** `docker compose up` fails with "bind: address already in use (0.0.0.0:5432)".
**Why it happens:** A local PostgreSQL installation (common on developer machines) is already listening on 5432.
**How to avoid:** Option A — stop local PostgreSQL before `docker compose up`. Option B — change `ports:` in `docker-compose.yml` to `"5433:5432"` and update `POSTGRES_PORT=5433` in `.env`.
**Warning signs:** The error message is clear — "address already in use".

### Pitfall 5: Init SQL Not Re-Running
**What goes wrong:** You add `docker/init.sql` after already running `docker compose up`. The extension is never created.
**Why it happens:** Docker only runs `/docker-entrypoint-initdb.d/` scripts on a fresh (empty) data volume. Once the volume has data, it skips them.
**How to avoid:** If the volume already exists, run `docker compose down -v` (the `-v` flag deletes volumes) to force re-initialization. Be aware this deletes all existing data.
**Warning signs:** The `init.sql` file changes have no effect; the extension is missing from `pg_extension`.

### Pitfall 6: Version Conflicts Between LangChain Packages
**What goes wrong:** `ImportError: cannot import name 'X' from 'langchain_core'`.
**Why it happens:** LangChain releases frequently across multiple packages (`langchain`, `langchain-core`, `langchain-openai`, `langchain-postgres`). Installing them in separate `pip install` calls can resolve each independently, creating incompatible combinations.
**How to avoid:** Install all LangChain-related packages in a single `pip install` command. Pip's resolver works best when it can see all constraints at once.
**Warning signs:** Errors referencing `langchain_core` imports, even though `langchain-core` appears in `pip list`.

---

## Code Examples

### docker-compose.yml (complete)
```yaml
# Source: derived from docs/instrucoes.md spec + standard Docker Compose documentation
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
      - ./docker:/docker-entrypoint-initdb.d
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-user} -d ${POSTGRES_DB:-vectordb}"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

### docker/init.sql (complete)
```sql
-- Source: pgVector official documentation
-- Runs automatically on first container start via /docker-entrypoint-initdb.d/
-- IF NOT EXISTS = safe to include even if somehow already enabled
CREATE EXTENSION IF NOT EXISTS vector;
```

### .env.example (complete)
```bash
# Copy this file to .env and fill in your actual values
# NEVER commit .env to git — it contains secrets

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here

# PostgreSQL (must match docker-compose.yml defaults)
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=vectordb
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

### .gitignore (complete)
```gitignore
# Secrets — NEVER commit
.env

# Python virtual environment
venv/

# Python cache
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
*.egg-info/
dist/
build/

# Large binary files
*.pdf

# OS generated
.DS_Store
Thumbs.db

# IDE
.vscode/
.idea/
*.swp
```

### Verification command (run after `docker compose up -d`)
```bash
# Verify pgVector extension is active
docker exec pgvector_db psql -U user -d vectordb -c "SELECT * FROM pg_extension WHERE extname = 'vector';"
# Expected: one row with extname = vector
```

### Verification of pip install (run in fresh venv)
```python
# Quick smoke test — paste into Python REPL after pip install
import langchain_postgres
import langchain_openai
import langchain_community
import psycopg
print("All imports successful")
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `langchain_community.vectorstores.PGVector` | `langchain_postgres.PGVector` | LangChain v0.2/v0.3 | Old import still works but emits deprecation warnings; will be removed |
| `psycopg2-binary` | `psycopg[binary]` (v3) | `langchain-postgres` release | Different package name; different connection string prefix |
| `ankane/pgvector` Docker image | `pgvector/pgvector:pg16` | pgVector project moved to official repo | Old image is unmaintained; new image is the canonical source |
| `docker-compose` (v1, separate binary) | `docker compose` (v2, plugin) | Docker Desktop ~2022 | Command syntax: `docker compose` (space) not `docker-compose` (hyphen) |

**Deprecated/outdated:**
- `langchain_community.vectorstores.PGVector`: Deprecated in v0.2, expected removal in future major version. Use `langchain_postgres.PGVector`.
- `psycopg2-binary`: Not deprecated for general use, but incompatible with `langchain-postgres` which requires v3. Do not use in this project.
- `ankane/pgvector` Docker image: Unmaintained. Use `pgvector/pgvector:pg16`.

---

## Open Questions

1. **langchain-postgres exact version pin**
   - What we know: Package exists, is current, requires psycopg v3.
   - What's unclear: The exact version number compatible with latest `langchain-core` as of March 2026. LangChain moves fast.
   - Recommendation: Install all packages together (`pip install langchain langchain-postgres ...`) in one command, then `pip freeze > requirements.txt`. The resolver will find a compatible set.

2. **`gpt-5-nano` model availability**
   - What we know: This model name is specified in the assignment. It may be new or a placeholder.
   - What's unclear: Whether `ChatOpenAI(model="gpt-5-nano")` resolves correctly via the OpenAI API.
   - Recommendation: This is a Phase 4 concern. Stub the model name in `requirements.txt` and `.env.example` but do not test it in Phase 1. Note fallback `gpt-4o-mini` in `.env.example` comments.

3. **pgvector version in `pgvector/pgvector:pg16` image**
   - What we know: The image is official, maintained by the pgvector project.
   - What's unclear: Whether it's 0.7.x or 0.8.x as of March 2026 (matters for HNSW index syntax in Phase 2).
   - Recommendation: After `docker compose up`, run `SELECT extversion FROM pg_extension WHERE extname = 'vector';` to confirm the version. Document it.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | None yet — this phase bootstraps the project; no test runner installed |
| Config file | None — Wave 0 will create one if needed in a later phase |
| Quick run command | `docker exec pgvector_db psql -U user -d vectordb -c "SELECT extname FROM pg_extension WHERE extname = 'vector';"` (manual SQL check) |
| Full suite command | Same — no automated test framework exists yet |

Phase 1 validation is infrastructure verification, not code unit tests. All checks are manual CLI commands.

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INFRA-01 | `docker compose up -d` starts without errors | smoke | `docker compose -f docker-compose.yml up -d && docker ps` | ❌ Wave 0 — create `docker-compose.yml` |
| INFRA-02 | pgVector extension active in DB | smoke | `docker exec pgvector_db psql -U user -d vectordb -c "SELECT extname FROM pg_extension WHERE extname = 'vector';"` | ❌ Wave 0 — create `docker/init.sql` |
| INFRA-03 | venv creates and activates | manual-only | `python3 -m venv venv && source venv/bin/activate && python --version` | N/A — manual |
| INFRA-04 | `pip install -r requirements.txt` completes in fresh venv | smoke | `pip install -r requirements.txt && python -c "import langchain_postgres; import psycopg; print('OK')"` | ❌ Wave 0 — create `requirements.txt` |
| INFRA-05 | `.env.example` has all required vars | manual-only | Visual inspection of file contents | ❌ Wave 0 — create `.env.example` |
| INFRA-06 | Project structure matches mandated layout | manual-only | `ls -la` and confirm all required paths exist | ❌ Wave 0 — create all files |
| LEARN-06 | `docs/LEARNING-infrastructure.md` exists with substantive content | manual-only | `wc -l docs/LEARNING-infrastructure.md` (expect > 100 lines) | ❌ Wave 0 — create doc |

### Sampling Rate
- **Per task:** Run the smoke commands for the specific requirement just satisfied.
- **Phase gate:** All smoke commands green + all required files present before declaring Phase 1 complete.

### Wave 0 Gaps

- [ ] `docker-compose.yml` — covers INFRA-01, INFRA-02
- [ ] `docker/init.sql` — covers INFRA-02
- [ ] `requirements.txt` — covers INFRA-04
- [ ] `.env.example` — covers INFRA-05
- [ ] `.env` — required for runtime (gitignored, created from .env.example)
- [ ] `.gitignore` — covers INFRA-06 (ensures .env is excluded)
- [ ] `src/ingest.py`, `src/search.py`, `src/chat.py` — placeholder files (empty or stub) to satisfy INFRA-06 structure check
- [ ] `docs/LEARNING-infrastructure.md` — covers LEARN-06

---

## Sources

### Primary (HIGH confidence)
- `docs/instrucoes.md` (this repository) — mandated project structure, package imports, model names, execution order
- `.planning/research/04-docker-setup.md` — Docker Compose patterns, connection string formats, pitfall catalog
- `.planning/research/SUMMARY.md` — synthesized findings from 4 parallel research agents

### Secondary (MEDIUM confidence)
- `.planning/STATE.md` decisions log — confirmed package choices and rationale
- `.planning/REQUIREMENTS.md` — requirement definitions and phase traceability

### Tertiary (LOW confidence — verify at install time)
- Exact package versions: LangChain ecosystem versions change frequently. All version info should be verified by running `pip install` and observing what pip resolves.

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — package names confirmed by assignment spec imports + research synthesis; versions need runtime verification
- Architecture: HIGH — Docker Compose patterns and init.sql mechanism are stable and well-documented
- Pitfalls: HIGH — pitfalls confirmed from research synthesis + multiple sources; all are well-known failure modes

**Research date:** 2026-03-14
**Valid until:** 2026-04-14 (30 days — Docker and venv patterns are stable; LangChain version pinning may shift)
