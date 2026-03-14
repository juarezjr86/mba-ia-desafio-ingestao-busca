# src/ingest.py
# TODO: Implemented in Phase 2 — PDF Ingestion Pipeline
# This script will:
#   1. Load document.pdf using PyPDFLoader
#   2. Split text into 1000-char chunks with 150-char overlap
#   3. Generate embeddings with OpenAI text-embedding-3-small
#   4. Store vectors in PostgreSQL via langchain-postgres PGVector
#
# Run with: python src/ingest.py
