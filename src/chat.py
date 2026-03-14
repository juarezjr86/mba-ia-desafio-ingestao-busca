# src/chat.py
# TODO: Implemented in Phase 4 — CLI Chat Interface
# This script will:
#   1. Run a REPL loop (question → answer → repeat)
#   2. Vectorize each question and retrieve top-10 relevant chunks
#   3. Inject chunks into the PT-BR prompt template
#   4. Call gpt-5-nano (fallback: gpt-4o-mini) and return the answer
#
# Run with: python src/chat.py
