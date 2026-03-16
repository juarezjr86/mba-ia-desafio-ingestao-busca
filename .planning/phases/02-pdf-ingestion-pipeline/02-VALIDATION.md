---
phase: 2
slug: pdf-ingestion-pipeline
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-14
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Manual verification (no pytest for this phase — learning-focused MBA assignment) |
| **Config file** | none |
| **Quick run command** | `python src/ingest.py` |
| **Full suite command** | `python src/ingest.py && docker exec pgvector_db psql -U user -d vectordb -c "SELECT COUNT(*) FROM langchain_pg_embedding;"` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Verify file created and Python imports are valid
- **After every plan wave:** Run full suite — ingest.py executes + DB has rows
- **Before `/gsd:verify-work`:** Full pipeline must be green
- **Max feedback latency:** ~30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | Status |
|---------|------|------|-------------|-----------|-------------------|--------|
| 2-01-01 | 01 | 1 | INGEST-01 | manual | `python -c "from langchain_community.document_loaders import PyPDFLoader; print('OK')"` | ⬜ pending |
| 2-01-02 | 01 | 1 | INGEST-02 | manual | `python -c "from langchain_text_splitters import RecursiveCharacterTextSplitter; print('OK')"` | ⬜ pending |
| 2-01-03 | 01 | 1 | INGEST-03 | manual | `python -c "from langchain_openai import OpenAIEmbeddings; print('OK')"` | ⬜ pending |
| 2-01-04 | 01 | 1 | INGEST-04 | manual | `python -c "from langchain_postgres import PGVector; print('OK')"` | ⬜ pending |
| 2-01-05 | 01 | 1 | INGEST-05,06 | manual | `python src/ingest.py` (full end-to-end) | ⬜ pending |
| 2-02-01 | 02 | 2 | LEARN-01,04 | manual | Review inline comments + LEARNING-ingestion.md | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

None — no test framework needed. All verification is via running `python src/ingest.py` and inspecting DB output.

*Existing infrastructure (Docker + venv from Phase 1) covers all phase requirements.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| PDF loads and produces Documents | INGEST-01 | Requires Docker + PDF file | Run `python src/ingest.py`, check printout shows pages loaded |
| Chunks created with correct params | INGEST-02 | Requires actual PDF content | Check printout: chunk count should be (pages × chars) / 1000 ≈ expected |
| Embeddings generated via OpenAI API | INGEST-03 | Requires OPENAI_API_KEY in .env | Watch for API call success in output |
| Vectors stored in DB | INGEST-04 | Requires Docker running | `SELECT COUNT(*) FROM langchain_pg_embedding;` returns > 0 |
| Re-run is idempotent | INGEST-05 | Requires two runs | Run twice, count stays same (pre_delete_collection=True) |
| LEARNING-ingestion.md is complete | LEARN-04 | Requires human review | Open file, verify all sections present with PT-BR analogies |

---

## Validation Sign-Off

- [ ] All tasks have verify step or manual instructions
- [ ] Wave 0 covers all MISSING references (N/A — no test framework)
- [ ] No watch-mode flags
- [ ] `nyquist_compliant: true` set in frontmatter when verified

**Approval:** pending
