---
phase: 4
slug: cli-chat-interface
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-18
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | None — manual end-to-end CLI testing (no pytest required for v1) |
| **Config file** | none — no automated test framework needed |
| **Quick run command** | `python src/chat.py` → ask one in-context question |
| **Full suite command** | `python src/chat.py` → ask in-context + out-of-context questions manually |
| **Estimated runtime** | ~30 seconds (LLM call latency) |

---

## Sampling Rate

- **After every task commit:** Run `python src/chat.py` and ask one test question
- **After every plan wave:** Full manual test — in-context and out-of-context questions
- **Before `/gsd:verify-work`:** Both question types must produce correct output
- **Max feedback latency:** ~30 seconds (LLM API call)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 4-01-01 | 01 | 1 | CHAT-01,02,03,04,05,06,07,LEARN-03 | manual | `python src/chat.py` — ask in-context + out-of-context | ❌ Wave 0 | ⬜ pending |
| 4-01-02 | 01 | 1 | LEARN-05 | manual | Open `docs/LEARNING-rag.md` — verify sections 7-10 present | ❌ Wave 0 | ⬜ pending |
| 4-01-03 | 01 | 1 | INFRA-05 | smoke | `grep OPENAI_API_KEY .env.example` | ❌ Wave 0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `src/chat.py` — primary deliverable
- [ ] Docker running + `src/ingest.py` previously executed (prerequisite for vector store)
- [ ] `OPENAI_API_KEY` set in `.env` (for LLM calls)
- [ ] `GOOGLE_API_KEY` set in `.env` (for query vectorization)

*All Phase 4 requirements require a live database and API keys — no offline automated testing feasible.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| REPL loop runs and accepts input | CHAT-01 | Requires interactive terminal session | Run `python src/chat.py`, type a question, verify answer printed, type another question |
| Out-of-context question returns exact fallback | CHAT-06 | LLM response is non-deterministic; exact string check needs human judgment | Ask "Qual é a capital da França?" — verify response is exactly "Não tenho informações necessárias para responder sua pergunta." |
| Prompt template matches spec exactly | CHAT-04 | String comparison requires reading source and spec side-by-side | Open `src/chat.py` and `docs/instrucoes.md`, compare CONTEXTO/REGRAS/PERGUNTA blocks character-by-character |
| CLI exits gracefully on Ctrl+C | CHAT-07 | Requires interactive terminal, signal handling | Run `python src/chat.py`, press Ctrl+C — verify clean exit with no traceback |
| Inline comments explain RAG pattern | LEARN-03 | Comment quality requires human judgment | Read `src/chat.py` comments — verify WHY retrieval before generation, WHY prompt grounding, WHY each REGRAS rule |
| LEARNING-rag.md generation sections complete | LEARN-05 | Document quality requires human judgment | Read `docs/LEARNING-rag.md` sections 7-10 — verify: RAG pattern, prompt engineering, hallucination prevention, RAG vs fine-tuning |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
