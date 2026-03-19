---
phase: 5
slug: documentation-delivery
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-19
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Manual verification — README quality + file existence checks |
| **Config file** | none |
| **Quick run command** | `test -f README.md && echo "README exists"` |
| **Full suite command** | `python -c "import os; [print(f) for f in ['README.md','src/ingest.py','src/search.py','src/chat.py','docs/LEARNING-infrastructure.md','docs/LEARNING-ingestion.md','docs/LEARNING-rag.md'] if os.path.exists(f)]"` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Verify target file exists and contains expected sections
- **After every plan wave:** Run full existence check above
- **Before `/gsd:verify-work`:** README complete + all LEARNING docs present
- **Max feedback latency:** ~5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | Status |
|---------|------|------|-------------|-----------|-------------------|--------|
| 5-01-01 | 01 | 1 | DELIVER-01 | automated | `python -c "content=open('README.md').read(); assert 'docker compose' in content; assert 'ingest.py' in content; assert 'chat.py' in content; print('README OK')"` | ⬜ pending |
| 5-01-02 | 01 | 1 | DELIVER-03 | automated | `python -c "import os; assert os.path.exists('pdf/Fechamento de estoque.pdf') or 'pdf/' in open('README.md').read(); print('PDF path OK')"` | ⬜ pending |
| 5-01-03 | 01 | 1 | DELIVER-01,04 | automated | `python -c "content=open('.env.example').read(); assert 'GOOGLE_API_KEY' in content; assert 'OPENAI' not in content; print('.env.example OK')"` | ⬜ pending |
| 5-01-04 | 01 | 1 | DELIVER-02,04 | manual | Human: make repo public on GitHub | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

None — no test framework installation needed. All verification via file existence checks and manual README review.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| README guides fresh user end-to-end | DELIVER-04 | Requires Docker + Google API key; can't automate | Follow README from step 1 on a clean terminal; expect chat working in <10 min |
| GitHub repo is public | DELIVER-02 | Requires browser action | Go to repo Settings → Danger Zone → Make public |
| LEARNING docs are beginner-accessible | DELIVER-01 | Quality judgment | Open each doc, check analogies present, jargon explained |

---

## Validation Sign-Off

- [ ] All tasks have verify step or manual instructions
- [ ] No watch-mode flags
- [ ] `nyquist_compliant: true` set in frontmatter when verified

**Approval:** pending
