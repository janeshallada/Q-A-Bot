"""
config.py — Centralised configuration and constants for the BookExpert RAG pipeline.

All tuneable parameters live here so that ingest.py, query.py, and main.py
import from one single source of truth. Changing a value here propagates
everywhere automatically.
"""

import os
from pathlib import Path

# ============================================================
# Paths
# ============================================================
# Project root is one directory above this file (src/)
ROOT_DIR = Path(__file__).resolve().parent.parent

# Folder containing the 4–5 knowledge-base documents
DATA_DIR = ROOT_DIR / "data"

# Folder where ChromaDB persists the vector index to disk
DB_DIR = ROOT_DIR / "db"

# ============================================================
# Document Ingestion
# ============================================================
# File extensions the ingestion pipeline will process
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}

# ============================================================
# Chunking Strategy
# ============================================================
# Strategy: Recursive character splitting
#
# Rationale (documented per assignment README requirement):
#   We use a sliding-window approach that first tries to split on paragraph
#   boundaries (\n\n), then on single newlines (\n), then on spaces.
#   This preserves sentence and paragraph coherence far better than
#   naive fixed-size slicing, which can sever a sentence mid-word.
#
#   CHUNK_SIZE of 1000 characters balances context richness vs. token cost.
#   CHUNK_OVERLAP of 200 characters (20 %) ensures that a key sentence
#   sitting on a chunk boundary is captured by BOTH neighbouring chunks,
#   so retrieval never misses edge-case evidence.

CHUNK_SIZE = 1000          # Maximum characters per chunk
CHUNK_OVERLAP = 200        # Overlap between consecutive chunks (characters)

# Natural split points, tried left-to-right (most preferred → least preferred)
SPLIT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

# ============================================================
# Embedding Model
# ============================================================
# Model choice: Google text-embedding-004
#
# Rationale:
#   • 768-dimensional dense vectors — compact yet highly expressive.
#   • Free tier generous enough for a 4–5 document knowledge base.
#   • Natively supported by the google-generativeai SDK, keeping the
#     dependency graph minimal (no separate sentence-transformers install).

EMBEDDING_MODEL = "text-embedding-004"

# ChromaDB collection name (internal identifier for the vector index)
COLLECTION_NAME = "bookexpert_knowledge_base"

# ============================================================
# Vector Database
# ============================================================
# Database choice: ChromaDB (PersistentClient)
#
# Rationale:
#   • Disk-persistent out of the box — no re-indexing on every run.
#   • Zero infrastructure: runs as a local library, no Docker/server needed.
#   • Native Python API with first-class support for custom embedding functions.
#   • Cosine similarity is ideal for text embeddings (direction > magnitude).

DISTANCE_METRIC = "cosine"

# Batch size for embedding API calls (avoids per-chunk round-trips)
EMBED_BATCH_SIZE = 50

# ============================================================
# Retrieval
# ============================================================
# Number of top-k chunks to retrieve for each query (configurable)
DEFAULT_TOP_K = 4

# ============================================================
# Language Model
# ============================================================
# LLM choice: Google Gemini 2.5 Flash
#
# Rationale:
#   • Same API key as the embedding model — single credential to manage.
#   • Instruction-following quality suitable for strict grounding prompts.
#   • Flash variant offers low latency for an interactive CLI/web loop.

GENERATION_MODEL = "gemini-2.5-flash"

# Safety: max output tokens for the answer
MAX_OUTPUT_TOKENS = 1024

# ============================================================
# Grounding System Prompt
# ============================================================
SYSTEM_PROMPT = (
    "You are BookExpert, a precise and professional document Q&A assistant. "
    "Your ONLY source of knowledge is the CONTEXT INFORMATION provided below. "
    "Rules you must follow strictly:\n"
    "1. Answer using ONLY the facts present in the provided context. "
    "2. After every fact you state, cite the source in parentheses, e.g. (annual_report.pdf, Page 3). "
    "3. If the context does not contain enough information to answer the question, "
    "   respond with exactly: 'I am sorry, but the provided documents do not contain "
    "   the answer to your question.' — do not guess or use external knowledge. "
    "4. Never make up citations, page numbers, or facts. "
    "5. Be concise and clear."
)
