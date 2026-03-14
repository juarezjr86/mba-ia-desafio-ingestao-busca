---
phase: 1
slug: infrastructure-setup
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-14
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | None — Phase 1 is infrastructure only; no test runner installed yet |
| **Config file** | none — Wave 0 creates the infrastructure files |
| **Quick run command** | `docker exec pgvector_db psql -U user -d vectordb -c "SELECT extname FROM pg_extension WHERE extname = 'vector';"` |
| **Full suite command** | Same — all Phase 1 verifications are CLI smoke checks |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run the smoke command for the specific requirement just satisfied
- **After every plan wave:** Run all smoke commands in the Per-Task Verification Map
- **Before `/gsd:verify-work`:** All smoke commands must return expected output
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 1-01-01 | 01 | 1 | INFRA-01 | smoke | `docker compose up -d && docker ps \| grep pgvector_db` | ❌ W0 | ⬜ pending |
| 1-01-02 | 01 | 1 | INFRA-02 | smoke | `docker exec pgvector_db psql -U user -d vectordb -c "SELECT extname FROM pg_extension WHERE extname = 'vector';"` | ❌ W0 | ⬜ pending |
| 1-01-03 | 01 | 1 | INFRA-04 | smoke | `pip install -r requirements.txt && python -c "import langchain_postgres; import psycopg; print('OK')"` | ❌ W0 | ⬜ pending |
| 1-01-04 | 01 | 1 | INFRA-05 | manual | Visual inspection: all required variables present in `.env.example` | ❌ W0 | ⬜ pending |
| 1-01-05 | 01 | 1 | INFRA-06 | manual | `ls docker-compose.yml requirements.txt .env.example src/ingest.py src/search.py src/chat.py README.md` | ❌ W0 | ⬜ pending |
| 1-01-06 | 01 | 1 | INFRA-03 | manual | `python3 -m venv venv && source venv/bin/activate && python --version` (shows venv Python) | N/A | ⬜ pending |
| 1-01-07 | 01 | 1 | LEARN-06 | manual | `wc -l docs/LEARNING-infrastructure.md` (expect > 100 lines) | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `docker-compose.yml` — PostgreSQL + pgVector service definition (covers INFRA-01, INFRA-02)
- [ ] `docker/init.sql` — `CREATE EXTENSION IF NOT EXISTS vector;` (covers INFRA-02)
- [ ] `requirements.txt` — all pinned dependencies (covers INFRA-04)
- [ ] `.env.example` — variable template with all required keys (covers INFRA-05)
- [ ] `.gitignore` — excludes `.env`, `venv/`, `__pycache__/`, `*.pdf` (covers INFRA-06)
- [ ] `src/ingest.py`, `src/search.py`, `src/chat.py` — placeholder stubs (covers INFRA-06 structure)
- [ ] `docs/LEARNING-infrastructure.md` — infrastructure concepts doc (covers LEARN-06)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Python venv created and activated | INFRA-03 | Shell state cannot be automated; requires user action | Run `python3 -m venv venv && source venv/bin/activate`, verify `(venv)` prefix appears in prompt |
| `.env.example` has all required variables | INFRA-05 | Content inspection, not execution | Open file, verify all 5 keys present: OPENAI_API_KEY, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PORT |
| Project structure matches mandated layout | INFRA-06 | File listing, not execution | Run `ls -la` and confirm all required paths exist |
| LEARNING doc is substantive | LEARN-06 | Content quality judgement | Read through `docs/LEARNING-infrastructure.md`; confirm analogies, explanations, and pitfalls are present |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
