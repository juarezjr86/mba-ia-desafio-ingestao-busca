# Phase 4: CLI Chat Interface - Research

**Researched:** 2026-03-18
**Domain:** RAG generation step — LangChain ChatOpenAI, prompt engineering, REPL loop
**Confidence:** HIGH

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| CHAT-01 | `src/chat.py` runs a continuous REPL loop: user types a question, system returns an answer, loop repeats | REPL pattern with `while True` + `input()`, graceful exit via `KeyboardInterrupt` and empty-string check |
| CHAT-02 | User question is vectorized and searched against the vector store (k=10) | Reuse `PGVector` constructor pattern from `search.py` (read-only, no `from_documents`) with `similarity_search_with_score(query, k=10)` |
| CHAT-03 | Retrieved chunks are assembled into a context block and injected into the specified prompt template | Concatenate `doc.page_content` with newline separators; format into the exact 6-section prompt template |
| CHAT-04 | Prompt template matches exactly the spec: CONTEXTO + REGRAS + fallback phrase + PERGUNTA DO USUÁRIO | Exact template from `docs/instrucoes.md` — mandatory word-for-word reproduction |
| CHAT-05 | LLM model is `gpt-5-nano` (verify availability; fallback to `gpt-4o-mini` if unavailable) | `ChatOpenAI(model="gpt-5-nano")` — need to verify at runtime; fallback chain documented |
| CHAT-06 | Answer is grounded ONLY in PDF content — questions outside context return fallback message | Grounding achieved by the prompt REGRAS block, not by code logic; LLM enforces the constraint |
| CHAT-07 | CLI exits gracefully (Ctrl+C or empty input) | `try/except KeyboardInterrupt` + check `if not pergunta: break` |
| LEARN-03 | `src/chat.py` contains inline comments explaining the RAG pattern and prompt engineering decisions | Rich PT-BR comments: WHY retrieval before generation, WHY prompt grounding, WHY each REGRAS rule |
| LEARN-05 | `docs/LEARNING-rag.md` — companion doc covering: RAG pattern, why k=10, prompt engineering, hallucination prevention, RAG vs fine-tuning | Extend existing file (Phase 3 covered retrieval sections 1-6); Phase 4 adds generation sections 7-10 |
</phase_requirements>

---

## Summary

Phase 4 is the generation half of the RAG pipeline. The retrieval side (vectorizing the query, fetching k=10 chunks) is already proven in `src/search.py`. Phase 4 adds three new capabilities: (1) assembling retrieved chunks into a structured prompt, (2) calling the OpenAI LLM with that prompt, and (3) wrapping the whole flow in a REPL loop that runs until the user exits.

The critical design insight is that **grounding is achieved entirely by the prompt, not by code logic**. The REGRAS block in the prompt template instructs the LLM to answer only from CONTEXTO. The code's job is to assemble that prompt correctly and faithfully. This is the core RAG teaching moment for the MBA assignment.

The implementation is straightforward: `langchain-openai` (`ChatOpenAI`) is already installed in `requirements.txt`. The `PGVector` constructor pattern from `search.py` is reused unchanged. The REPL pattern in pure Python uses `while True` + `input()` + `try/except KeyboardInterrupt`. No new packages are needed.

**Primary recommendation:** Build `chat.py` in five named sections matching `search.py`'s annotation style: imports/config, vector store setup, REPL loop, prompt assembly, LLM call + output. The LEARNING-rag.md gets a "Generation" extension block (sections 7–10) appended to the existing Phase 3 content.

---

## Standard Stack

### Core (already installed — no new packages needed)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `langchain-openai` | 1.1.11 | `ChatOpenAI` wrapper for OpenAI Chat completions API | Already in requirements.txt; official LangChain integration |
| `langchain-postgres` | 0.0.17 | `PGVector` read-only vector store connection | Same pattern as search.py; constructor does not modify data |
| `langchain-google-genai` | 4.2.1 | `GoogleGenerativeAIEmbeddings` — must use same model as ingest | Vectorizes the query before retrieval |
| `python-dotenv` | 1.2.2 | Load `.env` credentials before any API client is instantiated | Same pattern as ingest.py and search.py |
| `openai` | 2.28.0 | Underlying SDK used by `langchain-openai` | Transitively required |

### No New Installation Required

```bash
# All packages already in requirements.txt — no pip install needed for Phase 4
# Verification:
python -c "from langchain_openai import ChatOpenAI; print('OK')"
```

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `ChatOpenAI` | `langchain_google_genai.ChatGoogleGenerativeAI` | Assignment spec mandates OpenAI for LLM (CHAT-05); Gemini is used ONLY for embeddings |
| Inline f-string prompt | `ChatPromptTemplate` | PromptTemplate adds abstraction the learner doesn't need; raw f-string is more readable and matches the spec format exactly |
| LangChain LCEL chain | Manual call: `llm.invoke(prompt)` | LCEL chains obscure the RAG steps from the learner; explicit step-by-step is pedagogically correct |

---

## Architecture Patterns

### Recommended File Structure for chat.py

```
src/chat.py
├── SEÇÃO 1 — Importações e configuração inicial
│   ├── load_dotenv()  (must be FIRST, before any API client)
│   ├── Imports
│   └── Constants: COLLECTION_NAME, K, EMBEDDING_MODEL, LLM_MODEL, CONNECTION_STRING
├── SEÇÃO 2 — Conectar ao vector store existente
│   └── PGVector(embeddings=..., collection_name=..., connection=...)  [READ-ONLY]
├── SEÇÃO 3 — Instanciar a LLM
│   └── ChatOpenAI(model=LLM_MODEL, temperature=0)
└── SEÇÃO 4 — REPL loop principal
    ├── while True:
    │   ├── pergunta = input("PERGUNTA: ")
    │   ├── if not pergunta: break  (exit on empty input)
    │   ├── chunks = vector_store.similarity_search_with_score(pergunta, k=K)
    │   ├── contexto = "\n\n".join([doc.page_content for doc, _ in chunks])
    │   ├── prompt = build_prompt(contexto, pergunta)  (f-string)
    │   ├── resposta = llm.invoke(prompt)
    │   └── print(f"RESPOSTA: {resposta.content}\n---\n")
    └── except KeyboardInterrupt: exit gracefully
```

### Pattern 1: The RAG Generation Call

**What:** Assemble context, build prompt, call LLM, extract `.content`.
**When to use:** Every REPL iteration.

```python
# Source: langchain-openai official docs + assignment spec prompt template
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

llm = ChatOpenAI(model="gpt-5-nano", temperature=0)

# Step 1: retrieve
chunks = vector_store.similarity_search_with_score(pergunta, k=K)

# Step 2: assemble context
contexto = "\n\n".join([doc.page_content for doc, _ in chunks])

# Step 3: build prompt (exact spec format)
prompt = f"""CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""

# Step 4: call LLM
resposta = llm.invoke(prompt)
print(f"RESPOSTA: {resposta.content}")
```

### Pattern 2: REPL Loop with Graceful Exit

**What:** Continuous input/output loop that handles empty input and Ctrl+C.
**When to use:** The main loop of chat.py.

```python
# Source: standard Python REPL pattern
print("Sistema de perguntas e respostas ativo. Pressione Ctrl+C ou Enter em branco para sair.\n")

try:
    while True:
        pergunta = input("PERGUNTA: ").strip()
        if not pergunta:
            print("Encerrando. Até logo!")
            break
        # ... retrieval, prompt assembly, LLM call ...
        print(f"RESPOSTA: {resposta.content}\n---\n")
except KeyboardInterrupt:
    print("\nEncerrando. Até logo!")
```

### Pattern 3: LLM Model Fallback

**What:** Try `gpt-5-nano`, handle model-not-found error, fall back to `gpt-4o-mini`.
**When to use:** ChatOpenAI instantiation in SEÇÃO 3.

```python
# gpt-5-nano model string verification strategy:
# The model is specified as a constant so it can be changed in one place.
# At runtime, if the model string is invalid, OpenAI raises openai.NotFoundError.
# The recommended approach: define LLM_MODEL = "gpt-5-nano" and document
# the fallback in a comment; do NOT add try/except around every invoke() call.
# The evaluator can update the constant if gpt-5-nano is unavailable.
LLM_MODEL = "gpt-5-nano"  # fallback: "gpt-4o-mini" if model not available
```

### Anti-Patterns to Avoid

- **Using `PGVector.from_documents()` in chat.py:** This DELETES the entire collection on every run. Use the read-only `PGVector(...)` constructor exactly as in `search.py`.
- **Checking context length in code to decide whether to call LLM:** The prompt REGRAS block handles out-of-context questions. Don't add Python logic like "if score > threshold: skip". Let the LLM follow the prompt instructions.
- **Calling `llm.invoke([HumanMessage(content=prompt)])` vs `llm.invoke(prompt)`:** `ChatOpenAI.invoke()` accepts a plain string; wrapping in `HumanMessage` is optional. The plain string form is more readable for a beginner audience.
- **Using LCEL `.pipe()` or `|` chain syntax:** Hides the RAG steps from the learner. Use explicit sequential calls for pedagogical clarity.
- **Setting `temperature` above 0 for a grounded Q&A system:** Higher temperature = more creativity = more risk of hallucination. Use `temperature=0` for deterministic, grounded answers.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Calling the OpenAI chat API | Raw `requests.post()` to `api.openai.com` | `ChatOpenAI` from `langchain-openai` | Handles auth, retries, message format, streaming, response parsing |
| Vector similarity search | Custom SQL with `<->` operator | `PGVector.similarity_search_with_score()` | Handles embedding the query, SQL generation, result parsing |
| Prompt template formatting | Jinja2 or custom templating | Plain f-string | Assignment prompt has no dynamic structure beyond two variables (contexto, pergunta); f-string is sufficient and transparent |

**Key insight:** The entire LLM call chain (embed query → search → format prompt → call LLM → extract response) is 6–8 lines of code using existing LangChain abstractions. All complexity lives in the prompt design, not in custom infrastructure.

---

## Common Pitfalls

### Pitfall 1: gpt-5-nano Not Recognized by OpenAI API
**What goes wrong:** `openai.NotFoundError: The model 'gpt-5-nano' does not exist` on first REPL iteration.
**Why it happens:** Model names change; `gpt-5-nano` may not be in production yet or may have a different string identifier.
**How to avoid:** Define `LLM_MODEL` as a constant at the top of the file with a comment: `# fallback: "gpt-4o-mini" if gpt-5-nano unavailable`. This is already tracked as an open question in STATE.md.
**Warning signs:** `NotFoundError` on the first question; zero output printed.

### Pitfall 2: `resposta.content` vs `resposta`
**What goes wrong:** `print(f"RESPOSTA: {resposta}")` prints an `AIMessage` object representation, not the text.
**Why it happens:** `ChatOpenAI.invoke()` returns an `AIMessage` object (LangChain's message type), not a plain string. The text is in `.content`.
**How to avoid:** Always use `resposta.content` to extract the text string.
**Warning signs:** Output looks like `content='...' response_metadata={...}` instead of clean text.

### Pitfall 3: Same Embedding Model Mismatch
**What goes wrong:** Similarity search returns completely wrong or zero results.
**Why it happens:** `chat.py` uses a different embedding model than `ingest.py`. The stored vectors (768 dims from `gemini-embedding-001`) are incompatible with different model vectors.
**How to avoid:** `EMBEDDING_MODEL = "gemini-embedding-001"` must be identical in `ingest.py`, `search.py`, and `chat.py`.
**Warning signs:** All similarity scores are very high (close to 1.0 or 2.0); answers are generic or incorrect.

### Pitfall 4: Missing OPENAI_API_KEY in .env
**What goes wrong:** `AuthenticationError` when the LLM is called, even though Gemini embeddings work.
**Why it happens:** The project uses two separate API keys: `GOOGLE_API_KEY` for embeddings, `OPENAI_API_KEY` for the LLM. The `.env.example` must document both.
**How to avoid:** Add `OPENAI_API_KEY=your_openai_api_key_here` to `.env.example`. Verify `.env` has a real key before running `chat.py`.
**Warning signs:** Embeddings work (no error on vector_store init), but `llm.invoke()` raises `AuthenticationError`.

### Pitfall 5: PGVector Constructor Parameter Names
**What goes wrong:** `TypeError: PGVector.__init__() got an unexpected keyword argument 'embedding_function'`
**Why it happens:** `langchain-postgres` 0.0.17 renamed parameters: `embedding_function` → `embeddings`, `connection_string` → `connection`. Using old names passes `None` silently.
**How to avoid:** Use `PGVector(embeddings=..., connection=..., collection_name=...)` exactly as in `search.py`.
**Warning signs:** No explicit error but search returns empty results; or `TypeError` on instantiation.

---

## Code Examples

### Complete chat.py skeleton (verified pattern)

```python
# Source: assembly of search.py pattern + ChatOpenAI docs + assignment spec prompt

import os
from dotenv import load_dotenv
load_dotenv()  # MUST be before any API client import

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_openai import ChatOpenAI
from langchain_postgres import PGVector

COLLECTION_NAME = "documents"
K = 10
EMBEDDING_MODEL = "gemini-embedding-001"
LLM_MODEL = "gpt-5-nano"  # fallback: "gpt-4o-mini"
CONNECTION_STRING = (
    f"postgresql+psycopg://"
    f"{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
    f"@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('POSTGRES_PORT', '5432')}"
    f"/{os.getenv('POSTGRES_DB')}"
)

embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)
vector_store = PGVector(
    embeddings=embeddings,
    collection_name=COLLECTION_NAME,
    connection=CONNECTION_STRING,
)
llm = ChatOpenAI(model=LLM_MODEL, temperature=0)

print("Sistema de perguntas e respostas. Pressione Ctrl+C ou Enter em branco para sair.\n")

try:
    while True:
        pergunta = input("PERGUNTA: ").strip()
        if not pergunta:
            print("Encerrando. Até logo!")
            break

        chunks = vector_store.similarity_search_with_score(pergunta, k=K)
        contexto = "\n\n".join([doc.page_content for doc, _ in chunks])

        prompt = f"""CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""
        resposta = llm.invoke(prompt)
        print(f"RESPOSTA: {resposta.content}\n---\n")

except KeyboardInterrupt:
    print("\nEncerrando. Até logo!")
```

### ChatOpenAI instantiation (verified from langchain-openai docs)

```python
# temperature=0 → deterministic, no creativity → essential for grounded Q&A
# The LLM must follow REGRAS faithfully; temperature > 0 increases hallucination risk.
llm = ChatOpenAI(model="gpt-5-nano", temperature=0)
```

---

## Exact Prompt Template (from docs/instrucoes.md — mandatory)

The following prompt template is verbatim from the assignment specification. It MUST be reproduced character-for-character in `chat.py`:

```
CONTEXTO:
{resultados concatenados do banco de dados}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta do usuário}

RESPONDA A "PERGUNTA DO USUÁRIO"
```

**The fallback phrase is fixed and exact:** `"Não tenho informações necessárias para responder sua pergunta."` — must appear verbatim in REGRAS and in all output for out-of-context questions.

---

## LEARNING-rag.md Extension Plan

The existing `docs/LEARNING-rag.md` (created in Phase 3) covers sections 1–6 (retrieval). Phase 4 must APPEND sections 7–10 covering generation. The file already has a "Nota sobre a continuação" section at the end that explicitly states this will be done in Phase 4.

### Sections to add to LEARNING-rag.md

| Section # | Title | Content |
|-----------|-------|---------|
| 7 | A etapa de GERAÇÃO: como a LLM responde | What happens after retrieval — prompt assembly, LLM call, response extraction. Continuation of the RAG diagram from section 1. |
| 8 | O que é engenharia de prompt? | Why the REGRAS block works: LLMs follow instructions in the prompt. Why EXAMPLES help (few-shot prompting). Why "Nunca invente" is necessary. |
| 9 | O que é alucinação e como o prompt a previne | LLM hallucination definition. Why LLMs confabulate. How the CONTEXTO constraint prevents it. What happens if you remove REGRAS. |
| 10 | RAG vs Fine-tuning: quando usar cada um | Fine-tuning: retrains model weights — costs $$$, requires large dataset, static after training. RAG: retrieves at query time — cheap, updatable, document-scoped. When to use each (decision table). |

The "Nota sobre a continuação" paragraph at the end of the existing file should be replaced by the new sections, then the file footer updated.

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `from langchain.llms import OpenAI` | `from langchain_openai import ChatOpenAI` | LangChain v0.2 split | `ChatOpenAI` uses the chat completions API (gpt-3.5+, gpt-4, gpt-5-nano); old `OpenAI` class used legacy completions endpoint |
| `llm(prompt)` call syntax | `llm.invoke(prompt)` | LangChain v0.2 deprecation | `__call__` is deprecated; `.invoke()` is the standard Runnable interface |
| `AIMessage` `.text` attribute | `AIMessage` `.content` attribute | Early LangChain versions | `.content` is the correct attribute in all current LangChain versions |
| `PromptTemplate.from_template()` | Plain f-string | N/A | For simple two-variable prompts, f-strings are equally effective and more readable |

**Deprecated/outdated in this project's stack:**
- `from langchain.chat_models import ChatOpenAI`: Use `from langchain_openai import ChatOpenAI` (separate package since v0.2)
- `llm(prompt)` (direct call): Use `llm.invoke(prompt)`

---

## Open Questions

1. **Is `gpt-5-nano` a valid model string with the OpenAI API as of 2026-03-18?**
   - What we know: Listed in the assignment spec as the required model; tracked as open in STATE.md; `gpt-4o-mini` is the documented fallback
   - What's unclear: Whether `gpt-5-nano` has been released publicly or only in preview
   - Recommendation: Use `LLM_MODEL = "gpt-5-nano"` as a named constant at the top of `chat.py` with a comment `# fallback: "gpt-4o-mini" if gpt-5-nano unavailable`. The executor should verify at runtime during Phase 4 task execution.

2. **Should `OPENAI_API_KEY` be added to `.env.example`?**
   - What we know: Current `.env.example` has only `GOOGLE_API_KEY` and PostgreSQL vars; `chat.py` will need `OPENAI_API_KEY` for `ChatOpenAI`
   - What's unclear: Whether the student already has an OPENAI_API_KEY configured in their actual `.env`
   - Recommendation: Add `OPENAI_API_KEY=your_openai_api_key_here` to `.env.example` as part of the Phase 4 plan. This is a required update for INFRA-05 compliance.

---

## Validation Architecture

`workflow.nyquist_validation` is absent from `.planning/config.json` — treating as enabled.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | None detected — no pytest.ini, no tests/ directory, no test files |
| Config file | None — Wave 0 would need to create if tests are added |
| Quick run command | N/A (no tests exist) |
| Full suite command | N/A |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CHAT-01 | REPL loop runs and accepts input | manual-only | Manual: `python src/chat.py` then type a question and verify output | ❌ |
| CHAT-02 | Query is vectorized and k=10 results retrieved | manual-only | Manual: observe that answers reference PDF content | ❌ |
| CHAT-03 | Context block is assembled and injected into prompt | manual-only | Manual: inject print statement during development | ❌ |
| CHAT-04 | Prompt template exactly matches spec | smoke | `python -c "import src.chat"` would fail syntax check, but prompt content needs manual review | ❌ |
| CHAT-05 | LLM model is gpt-5-nano | smoke | `python src/chat.py` then ask question; verify no `NotFoundError` | ❌ |
| CHAT-06 | Out-of-context questions return exact fallback phrase | manual-only | Manual: ask "Qual é a capital da França?" — verify exact response string | ❌ |
| CHAT-07 | CLI exits gracefully | manual-only | Manual: press Ctrl+C or Enter on empty input | ❌ |
| LEARN-03 | Inline comments present in chat.py | manual-only | Code review | ❌ |
| LEARN-05 | LEARNING-rag.md complete with generation sections | manual-only | Document review | ❌ |

**Note:** All Phase 4 requirements are best validated manually. This is an MBA assignment CLI tool — the primary validation is end-to-end: run `python src/chat.py`, ask in-context and out-of-context questions, verify the responses. Automated testing for LLM outputs is not appropriate at this project's scale.

### Sampling Rate

- **Per task completion:** `python src/chat.py` — ask one in-context and one out-of-context question manually
- **Per phase completion:** Full end-to-end test: `python src/ingest.py && python src/chat.py`
- **Phase gate:** Both question types produce correct output before `/gsd:verify-work`

### Wave 0 Gaps

None — no automated test infrastructure is needed or expected for this phase. Validation is entirely manual end-to-end CLI testing.

---

## Sources

### Primary (HIGH confidence)
- `docs/instrucoes.md` — Exact prompt template (CONTEXTO/REGRAS/PERGUNTA DO USUÁRIO), exact CLI output format, model names
- `src/search.py` — Verified working PGVector constructor pattern, connection string format, embedding model, K constant
- `src/ingest.py` — Verified COLLECTION_NAME, EMBEDDING_MODEL, CONNECTION_STRING pattern
- `requirements.txt` — Confirmed `langchain-openai==1.1.11` and `openai==2.28.0` are installed
- `.env.example` — Confirmed GOOGLE_API_KEY present; OPENAI_API_KEY gap identified

### Secondary (MEDIUM confidence)
- LangChain documentation (knowledge to August 2025): `ChatOpenAI.invoke(prompt)` returns `AIMessage` with `.content`; `temperature=0` for deterministic output; parameter names `model=`, `temperature=`
- LangChain v0.2+ package split: `langchain_openai.ChatOpenAI` (not `langchain.chat_models.ChatOpenAI`)

### Tertiary (LOW confidence — flag for validation)
- `gpt-5-nano` model string validity: Not independently verified against live OpenAI API. Stated in assignment spec but may not be in production as of research date. **Executor must verify at runtime.**

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — packages confirmed installed in requirements.txt
- Architecture patterns: HIGH — PGVector constructor reused from verified search.py; ChatOpenAI pattern from official langchain-openai docs
- Prompt template: HIGH — verbatim from docs/instrucoes.md (assignment spec)
- `gpt-5-nano` availability: LOW — not independently verified; executor must test at runtime
- LEARNING-rag.md extension plan: HIGH — existing file has explicit "continuation" section; sections 7-10 content derived from assignment learning objectives

**Research date:** 2026-03-18
**Valid until:** 2026-04-18 (stable stack; langchain-openai API is mature)
