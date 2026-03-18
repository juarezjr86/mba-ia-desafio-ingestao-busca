---
phase: 3
slug: semantic-search
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-18
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | None — manual smoke tests (no pytest required for v1) |
| **Config file** | none — Wave 0 creates `src/search.py` itself |
| **Quick run command** | `python src/search.py "fechamento de estoque"` |
| **Full suite command** | `python src/search.py "fechamento de estoque"` (same — manual inspection) |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python src/search.py "fechamento de estoque"`
- **After every plan wave:** Run `python src/search.py "fechamento de estoque"` and visually verify 10 results with scores
- **Before `/gsd:verify-work`:** Smoke test must pass — 10 results displayed with distance scores
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 3-01-01 | 01 | 1 | SEARCH-01 | smoke | `python src/search.py "test"` — no crash = pass | ❌ Wave 0 | ⬜ pending |
| 3-01-02 | 01 | 1 | SEARCH-02 | smoke | count output lines — expect 10 | ❌ Wave 0 | ⬜ pending |
| 3-01-03 | 01 | 1 | SEARCH-03 | smoke | `python src/search.py "test"` — inspect score display | ❌ Wave 0 | ⬜ pending |
| 3-01-04 | 01 | 1 | SEARCH-04 | smoke | `python src/search.py "busca"` and `echo "busca" \| python src/search.py` | ❌ Wave 0 | ⬜ pending |
| 3-01-05 | 01 | 1 | LEARN-02 | manual | Code review — verify inline comments explain cosine distance, k rationale | ❌ Wave 0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `src/search.py` — primary deliverable (the file being created IS the Wave 0 artifact)
- [ ] Docker running + `src/ingest.py` previously executed (prerequisite for any test to pass)

*Existing infrastructure covers all phase requirements — no separate test framework needed.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Inline comments explain cosine distance | LEARN-02 | Comment quality requires human judgment | Open `src/search.py`, read section comments — verify: angle-between-vectors analogy, lower=better explanation, k=10 rationale |
| Scores are correctly labeled as distance (not similarity) | SEARCH-03 | Output label correctness requires reading | Run search, verify output says "Distância" or "distância coseno", not "similaridade" or "score" |
| Results are semantically relevant | SEARCH-03 | Relevance is subjective / domain-specific | Run `python src/search.py "custos variáveis"` — verify top results discuss costs, not unrelated topics |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
