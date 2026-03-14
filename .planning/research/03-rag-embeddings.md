# RAG Patterns & Embeddings Research

**Project:** MBA IA — Semantic Search System
**Researched:** 2026-03-14
**Overall confidence:** MEDIUM-HIGH
**Note on sources:** Web search and fetch tools were unavailable in this environment.
All findings are drawn from training data (cutoff August 2025) with high coverage of
LangChain, OpenAI, and RAG literature published through mid-2025. Confidence levels
are assigned per section. Validate pricing figures at platform.openai.com before
making cost decisions.

---

## Key Findings

1. **RAG is a "just-in-time knowledge injection" pattern** — it solves the LLM's
   static knowledge problem by retrieving relevant facts at query time, rather than
   baking knowledge into model weights. For an MBA project, the analogy is: the LLM
   is an expert consultant, and RAG gives it a curated reading list right before
   the meeting.

2. **text-embedding-3-small is the right choice for this project** — it outperforms
   ada-002 on MTEB benchmarks while costing roughly 5x less per token. The large
   model is only justified when highest-precision retrieval is a hard requirement.

3. **k=10 is a deliberate balance** — too low (k=1) and you miss relevant context;
   too high (k=50) and you flood the LLM context window with noise, degrading
   generation quality and increasing cost. k=10 is the community-standard starting
   point for general RAG.

4. **Hallucination prevention requires explicit prompt engineering** — the LLM does
   not automatically know to restrict itself to context. A well-written system prompt
   with the phrase "only from the provided context" plus an explicit instruction for
   "I don't know" responses is the minimum viable guard.

5. **The most common RAG failure mode is a retrieval problem, not a generation
   problem** — if the answer is not in the top-k chunks, no prompt engineering can
   fix it. Getting chunking and retrieval right is more important than getting the
   generation prompt perfect.

---

## The RAG Pattern Explained

### What Problem Does RAG Solve?

A Large Language Model is trained on a fixed dataset. After training, its knowledge
is frozen. If you ask GPT-4 about a document it has never seen — your company's
internal PDF, a recent research paper, a custom knowledge base — it cannot answer
accurately. It will either say "I don't know" or, worse, hallucinate a plausible-
sounding but fabricated answer.

RAG solves this by separating KNOWLEDGE from REASONING:
- The LLM provides reasoning capability (reading comprehension, synthesis, language)
- The vector database provides dynamic, updatable knowledge

### The Cheat Sheet Analogy

Imagine you are taking a closed-book exam on a subject you have never studied. You
will fail or guess wildly. Now imagine the same exam, but before answering each
question, a librarian hands you the three most relevant pages from the textbook.
Suddenly you can answer accurately — you are not smarter, you just have the right
information at the right moment.

RAG is that librarian. The PDF chunks are the textbook pages. The vector similarity
search is what determines which pages are most relevant to each question.

### Step-by-Step: The Full Pipeline

**PHASE 1 — INGESTION (runs once, offline)**

```
Step 1: LOAD
  PDF file → LangChain PyPDFLoader → List of Document objects
  Each Document has: page_content (raw text) + metadata (filename, page number)

Step 2: SPLIT
  Long documents → RecursiveCharacterTextSplitter → Chunks of ~1000 chars
  Overlap of 150 chars ensures sentences cut at chunk boundaries are preserved
  in both the ending chunk and the beginning of the next chunk.

  Example: A 10-page PDF (~25,000 chars) becomes roughly 25 chunks.

Step 3: EMBED
  Each chunk text → OpenAI text-embedding-3-small API → 1536-dimensional vector
  This vector encodes the MEANING of the text as a point in high-dimensional space.
  Semantically similar texts produce vectors that are geometrically close.

Step 4: STORE
  (vector, chunk_text, metadata) → pgVector table in PostgreSQL
  The vector enables fast approximate nearest-neighbor search (ANN search).
```

**PHASE 2 — RETRIEVAL + GENERATION (runs on every query)**

```
Step 5: EMBED THE QUESTION
  User's question → same OpenAI embedding model → query vector (1536 dims)
  CRITICAL: must use the same model as ingestion. Vectors from different models
  are not comparable — they live in different "meaning spaces."

Step 6: SIMILARITY SEARCH
  Query vector → pgVector cosine similarity search → top-k=10 chunks
  Cosine similarity measures the angle between vectors, not their magnitude.
  Score range: 0.0 (no similarity) to 1.0 (identical meaning).

Step 7: BUILD CONTEXT
  Top-10 chunks → concatenated into a single "context" string
  This is injected into the LLM prompt alongside the question.

Step 8: GENERATE
  System prompt (rules) + Context (retrieved chunks) + Question → GPT API → Answer
  The LLM reads the context and synthesizes an answer grounded in those chunks.

Step 9: RETURN
  Answer + source references (which chunks, which pages) → user
```

### Why This Works

Embeddings transform text into geometry. "What are the admission requirements?" and
"How do I apply to the program?" are worded completely differently but mean similar
things — their embedding vectors will be close in the 1536-dimensional space. This
semantic closeness enables retrieval that keyword search cannot achieve.

---

## RAG vs Fine-tuning vs Prompt Stuffing

### Option 1: RAG (this project)

**How it works:** Keep the base LLM unchanged. At query time, retrieve relevant
documents and inject them into the prompt.

**Best for:**
- Domain-specific knowledge that changes frequently (new documents, updated policies)
- When you need TRACEABLE answers (you can show which chunk the answer came from)
- When hallucination prevention is a hard requirement
- When you do not have a GPU or ML training budget
- When the knowledge base is large (millions of documents)

**Costs:**
- Embedding cost: ~$0.00002 per 1K tokens (text-embedding-3-small)
- Storage: modest PostgreSQL instance
- Generation cost: standard GPT API calls
- No training cost, no fine-tuning infrastructure

**Weaknesses:**
- Answer quality is bounded by retrieval quality — if the right chunk is not found,
  the answer will be wrong or "I don't know"
- Does not teach the LLM NEW SKILLS or reasoning styles — only provides knowledge
- Adds latency (embedding query + database round-trip before generation)

### Option 2: Fine-tuning

**How it works:** Continue training the model on your domain data, adjusting the
model weights to encode the knowledge.

**Best for:**
- Teaching the model a new FORMAT or STYLE (specific tone, structured outputs)
- Teaching the model NEW REASONING PATTERNS it does not have
- High-volume inference where per-query retrieval cost is prohibitive
- When knowledge is stable and rarely changes

**Costs (HIGH):**
- GPU compute for training runs (hundreds to thousands of dollars)
- Labeled training data creation (often thousands of examples)
- Re-training every time knowledge changes
- More complex MLOps pipeline

**Weaknesses:**
- Knowledge is baked into weights — updating requires full re-training
- Catastrophic forgetting: fine-tuning can degrade capabilities not in training set
- Harder to audit: cannot easily trace which training example produced an output
- Not practical for most projects without ML engineering resources

**When fine-tuning BEATS RAG:**
- You need the model to always respond in a very specific format
- The task requires reasoning patterns not present in the base model
- You have >100K stable, labeled examples and production inference at scale

### Option 3: Prompt Stuffing (Context Window Loading)

**How it works:** Put ALL relevant documents directly in the prompt context on every
single request. No retrieval step — everything is always available.

**Why it sounds appealing:** Simpler. No vector database. No embedding infrastructure.
Modern models have 128K-200K token context windows, which seems like a lot.

**Why it fails at scale:**

| Problem | Details |
|---------|---------|
| Cost | GPT-4 context costs scale linearly with tokens. 100 pages = ~75K tokens = ~$2.25 per query at gpt-4 rates. Multiply by 1000 daily queries = $2,250/day. |
| Latency | Models are slower to process 75K tokens than 2K tokens. Time-to-first-token scales with context. |
| "Lost in the Middle" | Research (Liu et al., 2023) shows LLMs are less reliable at using information in the middle of very long contexts. They attend better to beginning and end. |
| Not actually scalable | A real knowledge base has millions of documents. Even 1M token context windows cannot hold everything. |
| Retrieval is still necessary | For any serious knowledge base, you cannot stuff everything. Retrieval is unavoidable. |

**Verdict:** Prompt stuffing is reasonable for 1-5 short documents in a prototype.
It becomes impractical and expensive at scale. RAG is the production pattern.

### Decision Matrix

```
Knowledge changes frequently?     → RAG
Need to trace answers to sources? → RAG
Budget is limited?                → RAG
Knowledge base > 50 pages?        → RAG
Need new reasoning/format skills? → Fine-tuning
Stable knowledge, high volume?    → Fine-tuning
Prototype with 2-3 docs?          → Prompt stuffing OK
Production system?                → RAG
```

---

## OpenAI Embedding Models

**Confidence: MEDIUM** — Model capabilities are from training data through Aug 2025.
Pricing MUST be verified at https://platform.openai.com/docs/pricing before use,
as OpenAI frequently updates rates.

### Comparison Table

| Model | Dimensions | Max Tokens | Relative Cost | MTEB Score | Status |
|-------|-----------|-----------|---------------|------------|--------|
| text-embedding-ada-002 | 1536 | 8,191 | 1x (baseline) | ~61% | Legacy |
| text-embedding-3-small | 1536 | 8,191 | ~0.2x (5x cheaper) | ~62.3% | Current — Recommended |
| text-embedding-3-large | 3072 | 8,191 | ~1.3x | ~64.6% | Current — Premium |

MTEB = Massive Text Embedding Benchmark, a standard evaluation suite across 56 tasks
including retrieval, classification, clustering, and semantic similarity.

### text-embedding-ada-002 (Legacy)

The previous generation model. Widely used in tutorials and existing projects from
2022-2023. Still functional and reliable.

**Why not to choose it for new projects:**
- text-embedding-3-small is both CHEAPER and HIGHER QUALITY
- ada-002 exists mainly for backward compatibility with existing vector databases
- If you already have ada-002 embeddings stored, switching requires re-embedding
  your entire corpus (vectors from different models are incompatible)

### text-embedding-3-small (THIS PROJECT — CORRECT CHOICE)

Released by OpenAI in January 2024. Became the recommended default.

**Why it is right for this project:**
- Best cost/quality ratio in the lineup
- 5x cheaper than ada-002 for equivalent or better quality
- Supports "Matryoshka" dimensionality reduction — you CAN reduce from 1536 to smaller
  dimensions (e.g., 512) with minor quality loss, for storage savings. Not needed here.
- pgVector handles 1536 dimensions efficiently
- For an MBA project with limited API budget, cost matters

**Approximate cost:** ~$0.00002 per 1K tokens
A 100-page PDF (~50,000 words, ~75,000 tokens) costs roughly $0.0015 to embed.
Essentially free for a learning project.

### text-embedding-3-large (Premium)

**When to choose it:**
- You need maximum retrieval precision and budget is not a concern
- Your knowledge base contains highly technical, nuanced content where fine-grained
  semantic distinctions matter
- You are building a production system where retrieval accuracy directly impacts
  business outcomes

**When NOT to choose it:**
- Learning projects (quality difference not noticeable at small scale)
- Cost-sensitive applications
- When 3-small already gives you >0.85 cosine similarity on relevant matches

### What "Dimensions" Means

Each embedding model maps text to a vector with N dimensions. More dimensions CAN
capture more nuance, but with diminishing returns. The 3-small model at 1536 dims
already captures extremely fine-grained semantic relationships.

Think of it this way: 3 dimensions can represent a point in a room (x, y, z). 1536
dimensions can represent a point in a space with 1536 axes of "meaning" — things like
topic, sentiment, formality, domain, entity relationships, etc. The LLM does not
explicitly define these axes; they emerge from training.

### Matryoshka Representation Learning (MRL)

text-embedding-3-small and 3-large support dimension reduction without re-embedding.
You can request fewer dimensions (e.g., 512) via the API's `dimensions` parameter.

```python
# Full dimensions (default, best quality)
response = client.embeddings.create(
    model="text-embedding-3-small",
    input="your text here"
)
# → 1536-dimensional vector

# Reduced dimensions (smaller storage, minor quality loss)
response = client.embeddings.create(
    model="text-embedding-3-small",
    input="your text here",
    dimensions=512
)
# → 512-dimensional vector, truncated via MRL
```

For this project: use the default 1536 dimensions. Storage is not a bottleneck at
MBA-project scale, and max quality is desirable.

---

## How Embeddings Capture Semantic Meaning

### The Core Intuition

Embeddings are the result of a model learning to predict text. During training, the
model sees millions of sentences and learns: "words that appear in similar contexts
have similar meanings." This is the distributional hypothesis — words are defined by
their neighbors.

After training, the model can map any text to a point in a high-dimensional space
where proximity = semantic similarity.

### A Geometric Analogy

Imagine a 2D map where:
- Cities close together are geographically similar
- Cities far apart are geographically different

Embeddings create the same kind of map, but for MEANING instead of geography, and
in 1536 dimensions instead of 2.

On this meaning map:
- "dog" and "puppy" are very close
- "dog" and "cat" are nearby (both animals)
- "dog" and "bank interest rate" are far apart
- "How do I apply to the MBA?" and "What are the admission requirements?" are very
  close, even though they share no words

### What Makes Cosine Similarity the Right Metric

Cosine similarity measures the ANGLE between two vectors, not their distance.
This is important because:
- A long text and a short text saying the same thing will have vectors pointing in
  the same direction but with different magnitudes
- Cosine similarity is 1.0 if they point in the same direction (same meaning),
  regardless of magnitude
- L2 distance would penalize different-length texts unfairly

Formula: `cosine_similarity(A, B) = (A · B) / (|A| × |B|)`

In pgVector: `1 - (embedding <=> query_embedding)` gives cosine similarity.
The `<=>` operator is cosine distance; subtract from 1 to get similarity.

### What Embeddings Cannot Capture

- **Exact facts:** "The price is $42.50" — a number is embedded as part of semantic
  meaning, but the model might retrieve a chunk about pricing even if the exact number
  differs. Exact keyword matching (BM25) is better for precise fact retrieval.
- **Negation:** "NOT recommended" and "recommended" can be semantically close because
  the word "recommended" dominates. Negation is a known weakness of embeddings.
- **Temporal order:** Embeddings encode meaning, not sequence. "A then B" and "B then A"
  might have similar embeddings if A and B are similar concepts.

---

## The k Parameter: How Many Neighbors to Retrieve

### What k=10 Means

When you run a similarity search with k=10, pgVector returns the 10 chunks whose
embedding vectors are most similar (smallest cosine distance) to your query vector.
These 10 chunks become the "context" injected into the LLM prompt.

### The k Trade-off Spectrum

```
k=1    ←————————————————————————————————→    k=50
PRECISION                              RECALL
High precision, low recall             Low precision, high recall
Fast, cheap                           Slow, expensive
Misses related context                Overwhelms LLM with noise
Best for: single-document Q&A         Best for: broad topic summaries
```

### k=1: Too Low for General Questions

If the answer spans multiple chunks — or if the most relevant chunk is ranked #2
due to a slight similarity imprecision — k=1 will fail silently. The LLM receives
only one chunk and may say "I don't know" when the answer was in chunk #2.

**Concrete failure:** User asks "What is the refund policy and how does it compare
to the cancellation policy?" This requires at least 2 chunks. With k=1, you get
one policy but not the other.

### k=10: The Balanced Default

- Covers enough context for multi-part questions
- Handles the case where relevant information is spread across 2-3 chunks
- Provides some redundancy (if chunk A and chunk B both contain the answer,
  the LLM gets confirmation from multiple sources)
- Stays within reasonable token budget: 10 chunks × 1000 chars ≈ 10,000 chars
  ≈ ~2,500 tokens, well within GPT-4's context window

**Why it is the assignment specification:** This is the RAG community's empirically
tested default. It works well across most document types and question complexities.

### k=50: Too High for Precise Questions

- Injects ~50,000 characters (~12,500 tokens) of context per query
- Much of it will be marginally relevant or irrelevant
- LLM attention is diluted across 50 chunks — "lost in the middle" effect
- Generation cost increases with context length
- For highly specific questions, the noise from irrelevant chunks can actively
  confuse the LLM and reduce answer quality

**Concrete failure:** User asks "What is the enrollment deadline?" With k=50, the
context includes the deadline chunk PLUS 49 chunks about course content, fees,
faculty bios, etc. The LLM may conflate information or hedge unnecessarily.

### Dynamic k (Advanced)

Some production RAG systems use adaptive k:
- Retrieve more candidates, then apply a SIMILARITY THRESHOLD filter
  (e.g., only keep chunks with cosine similarity > 0.75)
- This handles variable query complexity automatically
- LangChain supports this via `score_threshold` parameter in similarity search

For this project: static k=10 is correct. The threshold approach is a v2 concern.

### Token Budget Calculation for k=10

```
k=10 chunks × 1000 chars per chunk = 10,000 chars
10,000 chars ÷ 4 (rough chars/token ratio) = ~2,500 tokens

GPT-3.5-turbo context: 16K tokens → plenty of room
GPT-4 context:         128K tokens → trivial
GPT-4o context:        128K tokens → trivial

Remaining budget after context for system prompt + answer: ample
```

---

## Preventing Hallucination: Prompt Engineering

**Confidence: HIGH** — These patterns are well-documented across LangChain docs,
OpenAI cookbook, and community benchmarks.

### Why LLMs Hallucinate in RAG Systems

The LLM does not automatically know it should restrict itself to the provided
context. Without explicit instruction, it will blend retrieved facts with its
training-time knowledge, fill gaps with plausible fabrications, and answer
confidently even when the context is insufficient.

Hallucination in RAG has three root causes:
1. **Context gap:** The answer is not in the retrieved chunks (retrieval failure)
2. **Instruction gap:** The prompt does not tell the model to use ONLY the context
3. **Confidence calibration:** The model generates fluently even when uncertain

Prompt engineering can fix cause #2 and partially fix #3. It cannot fix cause #1
(that requires better chunking and retrieval).

### The Minimal Reliable System Prompt

```python
SYSTEM_PROMPT = """You are a helpful assistant that answers questions about documents.

RULES:
1. Answer ONLY based on the context provided below.
2. If the answer is not found in the context, say exactly:
   "I could not find information about that in the provided documents."
3. Do NOT use knowledge from your training data to supplement the answer.
4. Do NOT guess, infer, or extrapolate beyond what the context explicitly states.
5. When you answer, mention which part of the context supports your answer.

Context:
{context}

Question: {question}

Answer:"""
```

### Why Each Rule Matters

**Rule 1 ("Answer ONLY based on context"):** Without this explicit gate, GPT will
blend context with training knowledge. The word "ONLY" has been empirically shown
to be more effective than "primarily" or "mainly."

**Rule 2 (exact fallback phrase):** If you just say "say you don't know," the model
may say it AND then continue with a hallucinated answer. Providing the exact phrase
limits this behavior. Some teams use: "The provided documents do not contain
sufficient information to answer this question."

**Rule 3 ("do NOT use training data"):** This directly addresses the LLM's default
behavior. It is redundant with Rule 1 but reinforces the constraint from a different
angle. Redundancy in safety rules is intentional.

**Rule 4 ("do NOT extrapolate"):** Prevents soft hallucinations where the model says
"While the document doesn't explicitly state X, it implies Y..." — this is still
hallucination, just hedged.

**Rule 5 (cite sources):** Forces the model to actively verify its answer against
the context before writing. Acts as an internal consistency check.

### Stronger Patterns for High-Stakes Applications

```python
# Chain-of-thought verification pattern
SYSTEM_PROMPT_COT = """Before answering, you must:
1. List which sentences in the context directly answer the question
2. If no sentences directly answer it, output only the cannot-answer phrase
3. Construct your answer ONLY from those sentences

Cannot-answer phrase: "The provided documents do not contain this information."
"""
```

```python
# Two-step verification (separate calls)
# Call 1: Retrieve and check relevance
CHECK_PROMPT = """Does the following context contain information to answer
the question '{question}'? Answer YES or NO only.

Context: {context}"""

# Call 2: Only if YES, generate answer
ANSWER_PROMPT = """Using ONLY the context below, answer the question.
Context: {context}
Question: {question}"""
```

### LangChain's Built-in Prompt for RetrievalQA

LangChain's `RetrievalQA` chain uses a default prompt that already includes
context-grounding instructions, but it is NOT strict enough for production
hallucination prevention. Always override it with a custom prompt:

```python
from langchain.prompts import PromptTemplate

custom_prompt = PromptTemplate(
    input_variables=["context", "question"],
    template=SYSTEM_PROMPT  # your strict template
)

qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    retriever=retriever,
    chain_type_kwargs={"prompt": custom_prompt}
)
```

### What "Answer Only From Context" Cannot Fix

- If the answer is genuinely not in any chunk, no prompt prevents the model from
  occasionally hedging toward fabrication on complex questions
- Very long contexts (k=50) increase hallucination risk even with strict prompts
- Some LLM versions follow these instructions better than others — GPT-4 is more
  reliable than GPT-3.5 for strict context adherence

---

## LangChain RAG Chains

**Confidence: MEDIUM** — LangChain API evolves rapidly. These patterns are correct
as of LangChain ~0.1.x through 0.2.x. The project should pin LangChain version and
verify chain availability in the installed version.

### RetrievalQA (Classic Chain — Simple, Direct)

```python
from langchain.chains import RetrievalQA
from langchain_openai import ChatOpenAI
from langchain_community.vectorstores import PGVector

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
retriever = vectorstore.as_retriever(search_kwargs={"k": 10})

qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    chain_type="stuff",          # "stuff" = concatenate all chunks
    retriever=retriever,
    return_source_documents=True # expose which chunks were used
)

result = qa_chain.invoke({"query": "What is the refund policy?"})
print(result["result"])          # the answer
print(result["source_documents"]) # the chunks used
```

**When to use RetrievalQA:**
- Single-turn Q&A (each question is independent)
- When you do not need conversation history
- Simpler to configure, debug, and explain (ideal for learning)
- This project's use case — all questions are stateless

**chain_type options:**
- `"stuff"` — Concatenates all k chunks into a single prompt. USE THIS. Works well
  when k×chunk_size fits comfortably in context window (always true at k=10).
- `"map_reduce"` — Sends each chunk to the LLM separately, then combines answers.
  Used when total context exceeds context window. Not needed here; adds API cost.
- `"refine"` — Iteratively builds answer by passing through each chunk. Slow, expensive.
  Use only for highly complex synthesis tasks.
- `"map_rerank"` — Scores each chunk separately, takes highest-scored answer. Unusual.

**Recommendation for this project:** `stuff` chain type. It is the simplest, cheapest,
and most transparent approach. k=10 at 1000 chars per chunk = ~2,500 tokens, easily
within any context window.

### ConversationalRetrievalChain (Multi-turn Q&A)

```python
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory

memory = ConversationBufferMemory(
    memory_key="chat_history",
    return_messages=True
)

chain = ConversationalRetrievalChain.from_llm(
    llm=llm,
    retriever=retriever,
    memory=memory
)

# Turn 1
result = chain.invoke({"question": "What is the refund policy?"})

# Turn 2 — knows about previous question
result = chain.invoke({"question": "How does that compare to cancellations?"})
```

**When to use ConversationalRetrievalChain:**
- Multi-turn conversation where follow-up questions reference previous answers
- "What about that last point?" requires knowing what "that" refers to
- When building a chatbot over documents (not just one-shot Q&A)

**How it works differently:**
Under the hood, it first runs a "question condensation" step: it sends the full
chat history + new question to the LLM asking "rephrase this question as standalone."
This standalone question is then used for retrieval. The condensation adds one extra
LLM call per turn.

**When NOT to use it:**
- Simple one-shot Q&A (this project's primary use case)
- When each question is truly independent
- When minimizing API calls matters (it uses 2 calls per turn instead of 1)

### LCEL (LangChain Expression Language) — Modern Approach

LangChain introduced LCEL as a more composable, explicit alternative to the chain
classes. As of LangChain 0.2.x, LCEL is the recommended approach for new code.

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

prompt = ChatPromptTemplate.from_template("""
Answer the question based only on the following context:
{context}

Question: {question}
""")

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

answer = rag_chain.invoke("What is the refund policy?")
```

**Pros of LCEL:** Explicit, composable, easier to customize, supports streaming.
**Cons of LCEL:** More verbose, requires understanding the `|` pipe operator.

**Recommendation for this project:** Start with `RetrievalQA` for simplicity and
learnability. LCEL is the "right way" but adds cognitive load for a beginner.
Document both in LEARNING.md as "starter" vs "production" patterns.

---

## RAG Failure Modes

**Confidence: HIGH** — These failure modes are well-documented in RAG literature
and community experience.

### Failure Mode 1: Retrieval Miss (Most Common)

**What goes wrong:** The answer exists in the documents but is NOT in the top-k
retrieved chunks.

**Why it happens:**
- The question uses different vocabulary than the document text
  ("cost" vs "price" vs "fee" — embeddings handle this well, but only to a point)
- The answer is in a dense table or list where the embedding captures the overall
  topic but not the specific row
- The chunk boundary cuts a relevant sentence (150-char overlap mitigates this)
- k is too low — the answer is at rank 11, k=10 misses it

**Consequences:** LLM says "I don't know" or hallucinates.

**Mitigation:**
- Increase k (with cost tradeoff)
- Improve chunking strategy (table-aware splitting, semantic splitting)
- Use hybrid search (embeddings + BM25 keyword search)
- Check cosine similarity scores — a score below 0.60 on the best match suggests
  the question is about something not in the corpus

### Failure Mode 2: Chunk Boundary Cuts Key Information

**What goes wrong:** A critical piece of information (e.g., "the price is $500 per
semester, payable in August") is split across two chunks. One chunk has "payable in
August" and the other has "the price is $500 per semester." Neither chunk alone
answers "How much does the semester cost and when is it due?"

**Why it happens:** RecursiveCharacterTextSplitter splits on character count, not
sentence or paragraph boundaries.

**Mitigation:** The 150-char overlap (specified in this project) is specifically
designed to handle this. It ensures the end of chunk N is repeated at the start of
chunk N+1.

**Why 150 chars specifically:** 150 characters is roughly 1-3 sentences. Enough to
preserve the context of a thought carried across a boundary, without duplicating too
much content (which would inflate the corpus size and add noise).

### Failure Mode 3: Context Overload / Lost in the Middle

**What goes wrong:** The correct answer IS in the retrieved chunks, but it is chunk
#7 of 10. The LLM attends more strongly to information at the beginning and end of
the context (positions 1-2 and 9-10). Information in the middle is underweighted.

**Research reference:** "Lost in the Middle: How Language Models Use Long Contexts"
(Liu et al., 2023) demonstrated this phenomenon empirically across multiple LLMs.

**Mitigation:**
- Rerank retrieved chunks by relevance BEFORE injection (Advanced RAG pattern)
- Put highest-similarity chunks first in the context string
- Reduce k if precision is valued over recall
- Use smaller, more precise chunks

### Failure Mode 4: Contradictory Chunks

**What goes wrong:** The corpus contains two documents with conflicting information
(e.g., version 1.0 of a policy and version 2.0). Both are retrieved. The LLM may
average the contradiction, pick the wrong one, or hedge confusingly.

**Mitigation:**
- Include document metadata (date, version) in chunk text during ingestion
- Instruct the LLM to prefer more recent sources if metadata indicates date
- Maintain document versioning in the database — delete old embeddings when
  documents are updated

### Failure Mode 5: Out-of-Domain Questions

**What goes wrong:** User asks about something completely absent from the corpus.
With a strictly-grounded system prompt, the LLM correctly says "I don't know."
But some models will still hallucinate despite the prompt instruction.

**Mitigation:**
- Add a similarity threshold guard: if max cosine similarity < 0.60, skip generation
  and return "No relevant documents found" directly
- This is a simple but effective hallucination firewall

```python
docs_with_scores = vectorstore.similarity_search_with_score(query, k=10)
max_score = max(score for _, score in docs_with_scores)

if max_score < 0.60:  # pgVector: lower = more similar for cosine distance
    return "I could not find relevant information in the documents."

# Otherwise, proceed with generation
docs = [doc for doc, _ in docs_with_scores]
```

Note: pgVector's `<=>` operator returns cosine DISTANCE (0=identical, 2=opposite).
Adjust threshold accordingly: distance < 0.40 is roughly equivalent to similarity > 0.60.

### Failure Mode 6: Embedding Model Mismatch

**What goes wrong:** Ingestion was done with model A. At query time, model B is used.
Vectors are incomparable — they live in different semantic spaces. Similarity scores
will be meaningless garbage.

**Prevention:** This is a hard failure that requires re-embedding the entire corpus.
Always store which model was used to create embeddings. In this project, lock the
model to text-embedding-3-small and never change it without a full re-ingestion.

### Failure Mode Summary

| Mode | Frequency | Severity | Prevention |
|------|-----------|----------|------------|
| Retrieval miss | Very Common | High | Higher k, hybrid search |
| Chunk boundary cut | Common | Medium | Overlap (150 chars) |
| Lost in the middle | Moderate | Medium | Reranking, smaller k |
| Contradictory chunks | Situational | High | Version metadata |
| Out-of-domain question | Common | Medium | Similarity threshold guard |
| Embedding model mismatch | Rare but catastrophic | Critical | Lock model, track in metadata |

---

## Advanced RAG (Conceptual)

These patterns are NOT implemented in this project but are important conceptual
knowledge for the LEARNING.md documentation. They explain WHERE the basic RAG
pipeline can be improved and HOW production systems do it.

### HyDE: Hypothetical Document Embeddings

**The problem it solves:** Query-document asymmetry. A user's short question
("What is the refund policy?") is semantically very different from the long
paragraph in a document that answers it. The question's embedding vector may not
be close to the answer's embedding vector, even though one answers the other.

**How it works:**
1. Send the query to the LLM WITHOUT any context
2. Ask it: "Write a hypothetical answer to this question as if you were an expert"
3. Embed the HYPOTHETICAL ANSWER (not the original question)
4. Use the hypothetical answer's embedding for similarity search

**Why it works:** A hypothetical paragraph about refund policies will be semantically
much closer to the actual refund policy paragraph than the short question "What is
the refund policy?" was. The LLM generates the bridge.

**Trade-off:** One extra LLM call per query (before retrieval). Doubles query cost.
Significantly improves recall for complex questions.

```python
# Conceptual (not for this project)
hypothesis = llm.invoke(f"Write a detailed hypothetical answer to: {query}")
retrieval_vector = embeddings.embed_query(hypothesis)
docs = vectorstore.similarity_search_by_vector(retrieval_vector, k=10)
```

### Re-ranking

**The problem it solves:** Embedding similarity is a FAST but COARSE measure of
relevance. It finds approximately right documents quickly. A slower, more precise
model can re-score the top-k results and reorder them.

**How it works:**
1. Retrieve top-k×2 candidates (e.g., k=20) with fast embedding search
2. Send each (query, chunk) pair to a cross-encoder reranker model
3. The reranker scores true semantic relevance (not just vector proximity)
4. Re-sort chunks by reranker score, take top-k=10

**Why it works better:** Cross-encoders see BOTH the query and document simultaneously,
enabling more nuanced relevance judgments. They are too slow to run on the entire
corpus, but fast enough for 20-50 candidates.

**Available rerankers:** Cohere Rerank API, ms-marco models from HuggingFace,
LLM-based reranking (expensive).

**Trade-off:** Extra latency and cost (second model call). Typically improves
precision by 5-15% on benchmarks.

### Multi-Query Retrieval

**The problem it solves:** A single query may not capture all the angles of a
complex question. "What are the pros and cons of RAG?" might miss chunks about
"RAG advantages," "RAG limitations," "RAG weaknesses," etc.

**How it works:**
1. Use the LLM to generate N variations of the original query
2. Run retrieval for each variation independently
3. Take the UNION of all results (deduplicate by chunk ID)
4. Pass merged, deduplicated chunks to generation

**Example:**
- Original: "What are the admission requirements for the MBA program?"
- Generated variation 1: "How do I qualify to apply for the MBA?"
- Generated variation 2: "What documents are needed for MBA application?"
- Generated variation 3: "Prerequisites for MBA enrollment"

Each retrieval finds slightly different chunks. The union has better recall.

**LangChain support:** `MultiQueryRetriever` class implements this pattern.

**Trade-off:** N extra LLM calls for query generation + N separate retrievals.
Typically N=3. Increases query cost and latency significantly.

### Hybrid Search (BM25 + Embeddings)

**The problem it solves:** Embeddings excel at semantic similarity but can miss
EXACT term matches. If a user asks about "Amendment 14B of the 2024 contract,"
the exact string "Amendment 14B" should match, but embeddings may not reliably
find it (they embed meaning, not exact tokens).

**How it works:** Run both keyword search (BM25/TF-IDF) AND semantic search in
parallel. Merge results using Reciprocal Rank Fusion (RRF) or weighted combination.

**When it matters most:**
- Knowledge bases with product codes, serial numbers, specific names
- Legal or medical documents where exact term matching is critical
- Any corpus with highly specific identifiers

**For this project:** Pure embedding search (k=10) is appropriate. Hybrid search
is a production optimization for large, mixed-vocabulary corpora.

### RAPTOR: Recursive Abstractive Processing Tree

**Conceptual:** For very long documents, recursively summarize chunks, embed the
summaries, and build a hierarchy. Queries can be answered at multiple granularity
levels (detailed vs. high-level). Complex but powerful for book-length documents.

### Self-RAG

**Conceptual:** The LLM itself decides WHEN to retrieve (not every query needs
retrieval). It also critiques its own answers and decides whether to retrieve more.
Requires a specially fine-tuned model. Very cutting-edge, not production-ready for
most use cases.

### Advanced RAG Decision Tree

```
Basic RAG failing?
  ├── Retrieval missing answers → Try HyDE or Multi-Query
  ├── Retrieved answers ranked poorly → Try Re-ranking
  ├── Exact terms not found → Try Hybrid Search (BM25 + embeddings)
  ├── Documents too long → Try hierarchical chunking or RAPTOR
  └── Simple questions don't need retrieval → Try Self-RAG (advanced)
```

---

## The Retrieve-Then-Generate Loop: Deep Dive

Understanding the interaction between the two phases reveals why each design
decision matters.

### Phase Interaction Diagram

```
[User Question]
      │
      ▼
[Embedding Phase] ─── text-embedding-3-small API call
      │                  ~100-200ms latency
      │                  ~50-100 tokens input
      ▼
[Vector Search Phase] ─── pgVector cosine distance
      │                    ~10-50ms (indexed table)
      │                    returns top-10 chunks + scores
      ▼
[Context Assembly Phase] ─── Python string concatenation
      │                       chunk1 + "\n\n" + chunk2 + ... + chunk10
      │                       ~0ms (pure Python)
      ▼
[Generation Phase] ─── GPT API call
      │                  ~500-2000ms latency
      │                  Input: system prompt + context + question
      │                  Output: grounded answer
      ▼
[Response]
```

### Why Embedding BOTH Query and Documents Is Essential

The same model must embed both because embeddings are model-specific coordinate
systems. If you embed documents with model A and queries with model B, you get two
vectors that live in completely different geometric spaces. Similarity scores would
be random noise.

This is why the project locks to text-embedding-3-small for both ingestion and
query time. Changing the model later requires re-embedding every document.

### Temperature=0 for Generation

When generating RAG answers, temperature should be 0 (or near 0):
- Temperature controls randomness in generation
- Temperature=0 means the model always picks the highest-probability token
- For fact-based Q&A, you want the most likely (most factual) answer
- Higher temperatures introduce creative variation — fine for writing, bad for facts

```python
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0  # deterministic, factual responses
)
```

---

## Sources

**Note:** Web search and WebFetch tools were unavailable during this research session.
All content is derived from training data (knowledge cutoff: August 2025) covering:

- OpenAI documentation: platform.openai.com/docs/guides/embeddings
- LangChain documentation: python.langchain.com (versions 0.1.x through 0.2.x)
- "Lost in the Middle: How Language Models Use Long Contexts" — Liu et al., 2023
  (referenced from training data; verify at arxiv.org/abs/2307.03172)
- "MTEB: Massive Text Embedding Benchmark" — Muennighoff et al., 2022
  (referenced from training data; verify at arxiv.org/abs/2210.07316)
- HyDE paper: "Precise Zero-Shot Dense Retrieval without Relevance Labels"
  — Gao et al., 2022 (referenced from training data; verify at arxiv.org/abs/2212.10496)
- LangChain RetrievalQA / ConversationalRetrievalChain source code and documentation
- OpenAI cookbook RAG examples (github.com/openai/openai-cookbook)
- Community resources: LangChain Discord, Simon Willison's blog on RAG patterns

**Verify before coding:**
- Current OpenAI embedding pricing: https://platform.openai.com/docs/pricing
- LangChain chain API (changes frequently): https://python.langchain.com/docs/
- pgVector cosine distance operator behavior: https://github.com/pgvector/pgvector

**Confidence summary:**
| Section | Confidence | Reason |
|---------|------------|--------|
| RAG Pattern | HIGH | Stable, well-documented concept |
| RAG vs Fine-tuning vs Stuffing | HIGH | Stable conceptual comparison |
| Embedding model capabilities | MEDIUM-HIGH | Stable; prices need verification |
| Embedding model pricing | MEDIUM | Verify at platform.openai.com |
| k parameter effects | HIGH | Empirically stable community knowledge |
| Hallucination prevention prompts | HIGH | Well-tested patterns |
| LangChain chain APIs | MEDIUM | LangChain evolves rapidly; pin version |
| RAG failure modes | HIGH | Community-validated over many projects |
| Advanced RAG concepts | HIGH | Academic papers + community adoption |
