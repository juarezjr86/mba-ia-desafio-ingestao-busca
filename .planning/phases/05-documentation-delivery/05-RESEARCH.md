# Phase 5: Documentation & Delivery - Research

**Researched:** 2026-03-19
**Domain:** Technical README writing, PT-BR documentation, GitHub public repo delivery
**Confidence:** HIGH

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DELIVER-01 | `README.md` contains clear execution instructions: setup venv, configure .env, start Docker, run ingest, run chat | README structure patterns, exact commands, known pitfalls documented below |
| DELIVER-02 | Project is in a public GitHub repository | GitHub public repo checklist documented below |
| DELIVER-03 | `document.pdf` is included (or README documents where to place it) | PDF is git-ignored — README must give explicit placement instructions with correct path |
| DELIVER-04 | Project works end-to-end from a clean environment following only the README instructions | Clean-environment smoke test checklist documented below |
</phase_requirements>

---

## Summary

Phase 5 is a documentation and delivery phase — no new code is written. The primary deliverable is `README.md`, which must take a complete stranger from a fresh clone to a working chat session in under 10 minutes. The evaluator will follow ONLY the README, so every command must be exact, every prerequisite stated, and every pitfall pre-empted.

The project uses Google Gemini for both embeddings and LLM generation (a single `GOOGLE_API_KEY`), but the current `.env.example` still mentions `OPENAI_API_KEY` (a legacy artifact). The README must reflect the actual implementation. The PDF lives at `pdf/Fechamento de estoque.pdf`, not at `document.pdf` in the root — the assignment spec shows `document.pdf` but the actual code uses a `pdf/` subdirectory. This discrepancy must be clearly handled in the README.

The three LEARNING docs are complete and in PT-BR with the correct analogy-first structure. They need only a light review pass for factual consistency (e.g., `LEARNING-ingestion.md` should reference 768 dimensions, not 1536, since the project uses `gemini-embedding-001`).

**Primary recommendation:** Write one focused README.md in PT-BR, then do a single consistency pass over the three LEARNING docs. Treat DELIVER-04 (end-to-end smoke test) as a planner task for the human, not a code task.

---

## Standard Stack

### Core (what the README will document)
| Tool | Version/Value | Purpose |
|------|--------------|---------|
| Python | 3.10+ | Language runtime |
| venv | stdlib | Isolated dependency environment |
| pip | bundled | Package installation |
| Docker Desktop | any recent | Runs PostgreSQL + pgVector container |
| GOOGLE_API_KEY | — | Authenticates Gemini embeddings + LLM |
| `pdf/` subdirectory | — | Actual PDF location used by `ingest.py` |

### Exact commands the README must contain (verified from source code)
```bash
# 1. Clone and enter
git clone <url>
cd <repo-name>

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Configure environment variables
cp .env.example .env
# Edit .env: set GOOGLE_API_KEY

# 6. Start database
docker compose up -d

# 7. Place PDF
# Copy your PDF to: pdf/Fechamento de estoque.pdf

# 8. Run ingestion
python src/ingest.py

# 9. Run chat
python src/chat.py
```

### Environment variables (verified from .env.example and src/ files)
| Variable | Required by | Value |
|----------|------------|-------|
| `GOOGLE_API_KEY` | `src/ingest.py`, `src/search.py`, `src/chat.py` | Google AI Studio key |
| `POSTGRES_USER` | all src/ files | `user` (default) |
| `POSTGRES_PASSWORD` | all src/ files | `password` (default) |
| `POSTGRES_DB` | all src/ files | `vectordb` (default) |
| `POSTGRES_HOST` | all src/ files | `localhost` (default) |
| `POSTGRES_PORT` | all src/ files | `5432` (default) |

Note: `OPENAI_API_KEY` appears in `.env.example` but is NOT used by any src/ file. The README must NOT mention it as a requirement. A cleanup task for `.env.example` is needed.

---

## Architecture Patterns

### README Structure (Recommended Sections)
```
README.md
├── # [título do projeto]        — 2-3 lines, what it does
├── ## Pré-requisitos            — Docker, Python 3.10+, GOOGLE_API_KEY
├── ## Configuração              — clone, venv, pip install, .env setup
├── ## Executando o projeto      — ordered numbered steps (docker, ingest, chat)
├── ## Como funciona             — brief RAG pipeline description for evaluator
├── ## Estrutura do projeto      — directory tree
├── ## Documentação de aprendizado — links to docs/LEARNING-*.md
└── ## Resetando o banco         — docker compose down -v procedure
```

### Pattern: Numbered steps, not prose
Technical READMEs for evaluated projects use numbered ordered lists for execution steps. This prevents evaluators from missing a step. Each step = one command block.

### Pattern: Exact output shown after key commands
After `python src/ingest.py`, show expected terminal output:
```
[1/3] Carregado: 5 páginas de 'pdf/Fechamento de estoque.pdf'
[2/3] Dividido: 5 páginas → 10 chunks
[3/3] Armazenado: 10 vetores na coleção 'documents'
Ingestão concluída.
```
After `python src/chat.py`, show the prompt and an example exchange (from instrucoes.md).

### Pattern: Separate prerequisites from steps
Prerequisites (Docker installed, Python installed, API key obtained) belong in a dedicated section before setup instructions — not mixed into the steps.

### Anti-Patterns to Avoid
- **Prose instructions without code blocks:** evaluators copy-paste commands; prose forces them to interpret
- **Mixing Windows/Linux/Mac commands on the same line:** present each OS clearly
- **Omitting the venv activation step for Windows users:** `source venv/bin/activate` fails on Windows CMD
- **Not mentioning Docker Desktop must be RUNNING:** `docker compose up -d` fails silently if Docker daemon is not running
- **Saying "configure your .env"** without naming the exact variable: evaluator won't know what value to put

---

## Critical Facts the README Must Get Right

### Fact 1: PDF location
- **ingest.py line 32:** `PDF_PATH = "pdf/Fechamento de estoque.pdf"`
- The assignment spec says `document.pdf` at root, but the actual code uses `pdf/` subdirectory
- README must say: "Coloque seu PDF em `pdf/Fechamento de estoque.pdf`"
- DELIVER-03 interpretation: README must document exact placement, not include a binary in git (PDF is git-ignored via `*.pdf` in .gitignore)

### Fact 2: Only GOOGLE_API_KEY is needed
- `chat.py` uses `ChatGoogleGenerativeAI` — no OpenAI key needed
- `ingest.py` uses `GoogleGenerativeAIEmbeddings` — no OpenAI key needed
- `search.py` uses `GoogleGenerativeAIEmbeddings` — no OpenAI key needed
- `.env.example` still has `OPENAI_API_KEY` — this is a stale artifact from early planning
- README must say only: "Você precisa de uma GOOGLE_API_KEY" with link to https://aistudio.google.com/apikey

### Fact 3: Models used
- Embeddings: `gemini-embedding-001` (768-dimension vectors)
- LLM: `gemini-2.5-flash-lite`
- These are on the Gemini route from the assignment spec (instrucoes.md lines 54-58)

### Fact 4: docker-compose container name
- Container: `pgvector_db` (set in docker-compose.yml)
- Verification command: `docker exec pgvector_db psql -U user -d vectordb -c "SELECT COUNT(*) FROM langchain_pg_embedding;"`
- Reset command: `docker compose down -v` (removes pgdata volume, forcing clean re-ingest)

### Fact 5: .env.example needs cleanup
The `.env.example` currently contains `OPENAI_API_KEY` with a comment saying it's used for LLM generation. This is now false — `chat.py` uses `ChatGoogleGenerativeAI`. The `.env.example` must be updated to remove `OPENAI_API_KEY` before publishing publicly. This is part of DELIVER-02 hygiene.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| README structure | Custom format | Established PT-BR README conventions | Evaluators know the convention; deviating creates friction |
| CLI example output | Made-up output | Copy actual output from running the system | Incorrect expected output causes confusion when evaluator sees something different |
| API key instructions | Generic text | Link to https://aistudio.google.com/apikey directly | Direct link removes one step of confusion |

---

## Common Pitfalls

### Pitfall 1: README says `document.pdf` but code says `pdf/Fechamento de estoque.pdf`
**What goes wrong:** Evaluator places PDF at `document.pdf` (as shown in assignment spec). `ingest.py` raises `FileNotFoundError` because it looks for `pdf/Fechamento de estoque.pdf`.
**Why it happens:** The assignment template specifies `document.pdf` at root, but our implementation uses a `pdf/` subdirectory to keep PDFs organized.
**How to avoid:** README must state the exact path: "Coloque o arquivo PDF em `pdf/Fechamento de estoque.pdf` (o diretório `pdf/` já existe no repositório)."
**Warning signs:** `FileNotFoundError: pdf/Fechamento de estoque.pdf` in terminal during `python src/ingest.py`

### Pitfall 2: Evaluator looks for OPENAI_API_KEY
**What goes wrong:** `.env.example` mentions `OPENAI_API_KEY`. Evaluator tries to get an OpenAI key (paid service), wasting time.
**Why it happens:** Stale `.env.example` from early planning when OpenAI was the planned provider.
**How to avoid:** Update `.env.example` to remove `OPENAI_API_KEY` entry. README mentions only `GOOGLE_API_KEY` (free via Google AI Studio).

### Pitfall 3: Docker not running when `docker compose up -d` is called
**What goes wrong:** `Cannot connect to the Docker daemon at unix:///var/run/docker.sock` error.
**Why it happens:** Docker Desktop must be started before using CLI commands.
**How to avoid:** README prerequisites section: "Docker Desktop instalado e **em execução**"

### Pitfall 4: Port 5432 conflict
**What goes wrong:** `docker compose up -d` starts but Python can't connect, or Docker fails with bind error.
**Why it happens:** Local PostgreSQL installation on port 5432 blocks the container.
**How to avoid:** README troubleshooting note: "Se você já tem PostgreSQL instalado localmente, pare o serviço antes de rodar o Docker."

### Pitfall 5: Running ingest.py before `docker compose up -d`
**What goes wrong:** `Connection refused` on `localhost:5432`. No meaningful error message.
**Why it happens:** Evaluator skips or forgets the Docker step.
**How to avoid:** Number the steps clearly (1. docker, 2. ingest, 3. chat) and add a note: "O banco precisa estar rodando antes de executar qualquer script Python."

### Pitfall 6: Re-running ingest.py creating duplicate vectors
**What goes wrong:** Vectors are doubled, tripled etc. on each run. Search returns duplicate results.
**Why it happens:** User re-runs `python src/ingest.py` to "fix" something.
**How to avoid:** README reset section: "Para reiniciar do zero, execute: `docker compose down -v && docker compose up -d && python src/ingest.py`"
**Note:** `pre_delete_collection=True` in ingest.py handles this automatically — re-running is actually safe. README can reassure: "Re-executar `ingest.py` é seguro — o script limpa a coleção antes de reinserir."

### Pitfall 7: venv not activated when running pip install
**What goes wrong:** Packages install globally or in wrong environment. Scripts fail with `ModuleNotFoundError`.
**Why it happens:** User forgets to run `source venv/bin/activate` / `venv\Scripts\activate` before `pip install`.
**How to avoid:** Show the activation command immediately before `pip install`, with both Linux/Mac and Windows variants.

---

## LEARNING Doc Review Checklist

All three LEARNING docs exist and are in PT-BR with the correct analogy-first structure. The review needed is factual accuracy, not major rewriting.

### LEARNING-infrastructure.md
- Confirm: docs should not reference `OPENAI_API_KEY` as the secret to protect (it now should say `GOOGLE_API_KEY`)
- Confirm: no references to OpenAI embeddings in the infrastructure doc
- Status: Likely clean (this doc predates the provider switch decisions)

### LEARNING-ingestion.md
- **Known issue (from DECISIONS.md 2026-03-18):** Document should reference 768 dimensions (gemini-embedding-001), not 1536 (OpenAI text-embedding-3-small)
- Check: `ingest.py` comment on line 109 still says "vetor de 1536 números" and references `text-embedding-3-small` — this is wrong for our implementation but it's an inline comment in the source code (not in LEARNING-ingestion.md). The LEARNING doc may be correct already.
- Verify: The phrase "text-embedding-3-small" does not appear in LEARNING-ingestion.md

### LEARNING-rag.md
- This is the most recently written doc (2026-03-18, 26KB)
- Confirm: References `gemini-2.5-flash-lite` for LLM, not `gpt-5-nano` or `gpt-4o-mini`
- Confirm: References `gemini-embedding-001` for embeddings
- Confirm: No `OPENAI_API_KEY` references

### ingest.py inline comment inconsistency (KNOWN)
Line 109 of `ingest.py` says: "vetor de 1536 números (para o modelo text-embedding-3-small)" — this is factually wrong for the current Gemini implementation (768 dimensions, `gemini-embedding-001`). This is a code comment, not a LEARNING doc issue, but should be flagged for the planner as a task to fix before public submission.

---

## GitHub Public Repo Checklist

For DELIVER-02, the evaluator needs to clone a public repo. Key items:

| Item | Action Required | Status |
|------|----------------|--------|
| Repo visibility | Set to Public in GitHub settings | Unknown — planner task |
| `.env` not committed | Already in .gitignore | Safe |
| `venv/` not committed | Already in .gitignore | Safe |
| `*.pdf` not committed | Already in .gitignore | Safe — but README must explain placement |
| `.planning/` directory | Consider whether to include or ignore | Discretion: planner decision |
| `Tasks.md` | Development artifact — consider ignoring | Planner decision |
| `docs/instrucoes.md` | Assignment spec — fine to include | Keep |

---

## Code Examples

### Expected output after `python src/ingest.py` (exact, from source)
```
[1/3] Carregado: 5 páginas de 'pdf/Fechamento de estoque.pdf'
[2/3] Dividido: 5 páginas → 10 chunks
[3/3] Armazenado: 10 vetores na coleção 'documents'
Ingestão concluída.
```
Source: `src/ingest.py` lines 67, 99, 142-143 (print statements)

### Expected CLI interaction (from docs/instrucoes.md)
```
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

---

PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```
Note: The actual PERGUNTA/RESPOSTA format matches `src/chat.py` lines 114 and 182.

### Database verification command (from ingest.py comment line 146)
```bash
docker exec pgvector_db psql -U user -d vectordb -c "SELECT COUNT(*) FROM langchain_pg_embedding;"
```
Expected result: `10` rows (for the 5-page PDF generating 10 chunks)

### Reset procedure (full clean restart)
```bash
docker compose down -v
docker compose up -d
python src/ingest.py
```

---

## State of the Art

| Old Approach | Current Approach | Impact on README |
|--------------|------------------|-----------------|
| `OPENAI_API_KEY` required | `GOOGLE_API_KEY` only | README must not mention OpenAI key |
| `document.pdf` at root | `pdf/Fechamento de estoque.pdf` | README must specify subdirectory path |
| OpenAI embeddings (1536 dims) | Gemini embeddings (768 dims) | LEARNING-ingestion.md must reference 768 |
| `gpt-5-nano` / `gpt-4o-mini` | `gemini-2.5-flash-lite` | README tech stack section must say Gemini |

---

## Open Questions

1. **Should `.planning/` be committed to the public repo?**
   - What we know: `.planning/` is not in `.gitignore`; it contains internal planning artifacts
   - What's unclear: Whether the evaluator expects to see it; whether it adds or subtracts from the submission
   - Recommendation: Add `.planning/` to `.gitignore` before making repo public, or leave it as evidence of structured development. Planner should decide.

2. **Should `Tasks.md` be committed?**
   - What we know: `Tasks.md` is in the project root, not gitignored
   - What's unclear: It's a development artifact that could confuse evaluators
   - Recommendation: Add to `.gitignore` or delete before public submission. Planner decision.

3. **Should the README demonstrate `src/search.py` usage?**
   - What we know: `search.py` exists and is functional; assignment spec does not explicitly require demonstrating it separately
   - What's unclear: Whether evaluators expect to see it mentioned in the README
   - Recommendation: Include a brief "Busca diagnóstica" section showing `python src/search.py "sua query"` — shows mastery of the retrieval step independently.

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | None — no test framework configured in this project |
| Config file | None |
| Quick run command | Manual: `python src/ingest.py` and `python src/chat.py` |
| Full suite command | Manual end-to-end: clone → venv → pip → docker up → ingest → chat |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DELIVER-01 | README.md exists with all required sections | manual | n/a — human reads README | ❌ Wave 0 |
| DELIVER-02 | Repo is public on GitHub | manual | n/a — GitHub visibility check | ❌ Wave 0 |
| DELIVER-03 | PDF placement instructions in README | manual | n/a — human reads README | ❌ Wave 0 |
| DELIVER-04 | End-to-end works from clean environment | smoke | manual clean-clone test | ❌ Wave 0 |

**Note:** This phase has no automated tests. All verification is by human review or manual execution. The "test" for DELIVER-04 is: on a machine with Docker and Python but WITHOUT the project cloned, follow only the README and verify chat responds correctly.

### Wave 0 Gaps
- All DELIVER-0X requirements are manual/human-verified — no automated test files needed.
- The smoke test procedure for DELIVER-04 should be documented in the README itself as a "Como verificar" section, enabling the evaluator to self-verify.

---

## Sources

### Primary (HIGH confidence)
- `src/ingest.py` — exact PDF path, print statements, embedding model, collection name
- `src/search.py` — exact COLLECTION_NAME, K, EMBEDDING_MODEL values
- `src/chat.py` — LLM model (`gemini-2.5-flash-lite`), REPL prompt format
- `docs/instrucoes.md` — exact expected CLI interaction format, mandatory project structure
- `.env.example` — environment variable names (and the stale `OPENAI_API_KEY` artifact)
- `.gitignore` — confirms `*.pdf` is excluded, meaning PDF placement instructions are required

### Secondary (MEDIUM confidence)
- `.planning/REQUIREMENTS.md` — DELIVER-01..04 definitions
- `.planning/STATE.md` — decisions log confirming Gemini provider choice (2026-03-18 entries)
- `.planning/ROADMAP.md` — Phase 5 success criteria

### Tertiary (LOW confidence)
- None — all findings are from first-party project files

---

## Metadata

**Confidence breakdown:**
- README structure needed: HIGH — directly derived from instrucoes.md and src/ file behavior
- Known pitfalls: HIGH — derived from actual code paths and .gitignore state
- LEARNING doc review scope: HIGH — specific issues identified from decisions log
- GitHub steps: MEDIUM — standard GitHub operations, project-specific visibility unknown

**Research date:** 2026-03-19
**Valid until:** Until public submission — no external dependencies that change
