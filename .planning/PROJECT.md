# Semantic Search System with PDF Ingestion

## What This Is

A production-ready educational project that builds a semantic search system: ingest PDF documents,
generate vector embeddings via OpenAI, store them in PostgreSQL with pgVector, and answer natural
language questions via a CLI using the RAG (Retrieval-Augmented Generation) pattern.

The PRIMARY goal is deep understanding of every component — not just getting it working. This is
an MBA IA assignment where each technology choice must be explainable, trade-offs understood, and
learning documented alongside the working code.

## Core Value

A working CLI where a user asks a question and gets an answer grounded ONLY in the ingested PDFs —
demonstrating mastery of the full pipeline: load → split → embed → store → retrieve → generate.

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

(None yet — ship to validate)

### Active

<!-- Current scope. Building toward these. -->

#### Ingestion Pipeline
- [ ] Load PDF documents using LangChain's document loaders
- [ ] Split text into 1000-character chunks with 150-character overlap
- [ ] Generate embeddings using OpenAI text-embedding-3-small
- [ ] Store embeddings + metadata in PostgreSQL with pgVector extension

#### Search & Retrieval
- [ ] Perform semantic similarity search (k=10 nearest neighbors)
- [ ] Apply RAG pattern: retrieve relevant chunks, then generate answer
- [ ] Answers must be grounded ONLY in PDF content — no hallucination

#### Interface
- [ ] CLI interface for asking questions
- [ ] Clear output showing answer + source references

#### Infrastructure
- [ ] Docker + Docker Compose for PostgreSQL + pgVector
- [ ] Environment variable management for API keys and DB config
- [ ] Requirements.txt / pyproject.toml for reproducible installs

#### Learning Documentation
- [ ] Rich inline comments explaining WHY each decision was made
- [ ] Companion LEARNING.md docs per major component with concepts, trade-offs, alternatives
- [ ] Explanation of: chunk size rationale, k value effects, embedding model choice, RAG vs fine-tuning

### Out of Scope

- Web UI or REST API — CLI is sufficient for learning the core pipeline; UI adds complexity without learning value
- Multiple embedding models / model switching — text-embedding-3-small is the right choice for learning; comparison is a v2 concern
- Authentication / multi-user — single-user local system; security hardening is out of scope for this learning project
- Real-time ingestion / watching folders — batch ingestion is sufficient for the MBA deliverable
- Fine-tuning — explicitly contrasted with RAG in docs, but not implemented; RAG is the demonstrated approach

## Context

- **Assignment:** MBA IA course — graded deliverable requiring working system + demonstrable understanding
- **Learner level:** Beginner Python; new to LangChain, pgVector, embeddings, and Docker
- **Explanation depth:** Every significant concept needs analogies, not just technical definitions
- **Documentation style:** Both inline comments (WHY, trade-offs) AND companion LEARNING.md files
- **Test data:** Generic PDFs — system must work with any well-formed PDF input
- **Parameters locked by spec:** chunk=1000, overlap=150, model=text-embedding-3-small, k=10

## Constraints

- **Tech Stack:** Python + LangChain + PostgreSQL/pgVector + OpenAI API — specified by assignment
- **Embedding Model:** text-embedding-3-small — specified; not to be swapped for another model
- **Chunk Parameters:** 1000 chars, 150 overlap — specified; rationale must be documented but values are fixed
- **k Value:** k=10 — specified; effects and trade-offs must be documented
- **Infrastructure:** Docker for PostgreSQL — required for reproducibility and assignment grading
- **No Hallucination:** LLM must answer ONLY from retrieved context — critical grading criterion

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| pgVector over dedicated vector DB (Pinecone, Weaviate) | Simpler stack, single infrastructure dependency, SQL familiarity | — Pending |
| RAG over fine-tuning | Lower cost, no GPU needed, easy to update knowledge base, interpretable results | — Pending |
| text-embedding-3-small over ada-002 | Better quality per dollar, faster, OpenAI's current recommended model | — Pending |
| LangChain over raw API calls | Abstractions reduce boilerplate, teaches industry patterns, good for learning pipeline structure | — Pending |
| 1000 char chunks / 150 overlap | Balance between context preservation and retrieval precision; overlap prevents boundary cut-offs | — Pending |
| k=10 nearest neighbors | Returns enough context for complex questions without overwhelming the LLM context window | — Pending |

---
*Last updated: 2026-03-14 — project initialized*
