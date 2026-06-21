"""
query.py — Retrieval and answer-generation pipeline for BookExpert RAG.

This module is the QUERYING step — fully separated from the ingestion step.
It loads the pre-built ChromaDB vector store from disk (no re-embedding),
then for every user question:
  1. Embeds the query via Google text-embedding-004 (same model used at ingest).
  2. Runs cosine similarity search → retrieves top-k most relevant chunks.
  3. Filters out low-relevance chunks (distance threshold guard).
  4. Builds a strict grounding prompt with inline citations.
  5. Sends the prompt to Google Gemini 2.5 Flash for generation.
  6. Returns structured output: answer, citations, raw chunks, metadata.

Separation of concerns
  ingest.py  → run once, writes ./db/
  query.py   → run every session, reads ./db/ (no re-embedding)
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

import chromadb
from chromadb.utils.embedding_functions import GoogleGenaiEmbeddingFunction
from google import genai
from google.genai import types as genai_types

from src.config import (
    DB_DIR,
    EMBEDDING_MODEL,
    COLLECTION_NAME,
    GENERATION_MODEL,
    MAX_OUTPUT_TOKENS,
    DEFAULT_TOP_K,
    SYSTEM_PROMPT,
)

# ─────────────────────────────────────────────────────────────────────────────
# ChromaDB client — lazy singleton (initialised once, reused across queries)
# ─────────────────────────────────────────────────────────────────────────────

_collection = None
_genai_client = None


def _get_collection():
    """Load and cache the ChromaDB collection handle."""
    global _collection
    if _collection is not None:
        return _collection

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY not found in environment.\n"
            "  → Copy .env.example to .env and add your key."
        )

    if not DB_DIR.exists():
        raise FileNotFoundError(
            f"Vector store not found at '{DB_DIR}'.\n"
            "  → Run the ingestion step first:  python -m src.ingest"
        )

    client = chromadb.PersistentClient(path=str(DB_DIR))

    embedding_fn = GoogleGenaiEmbeddingFunction(
        api_key_env_var="GEMINI_API_KEY",
        model_name=EMBEDDING_MODEL,   # "text-embedding-004" — same as ingest step
    )

    try:
        _collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_fn,
        )
    except Exception:
        raise RuntimeError(
            f"Collection '{COLLECTION_NAME}' not found.\n"
            "  → Re-run:  python -m src.ingest"
        )

    return _collection


def _get_genai_client():
    """Lazy-initialise and cache the Gemini generation client."""
    global _genai_client
    if _genai_client is not None:
        return _genai_client

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY not set.")

    _genai_client = genai.Client(api_key=api_key)
    return _genai_client


# ─────────────────────────────────────────────────────────────────────────────
# Core RAG query function
# ─────────────────────────────────────────────────────────────────────────────

# Cosine distance threshold: 1.0 = completely different vectors (irrelevant).
# Chunks beyond 0.85 are discarded to avoid passing noise to the LLM.
DISTANCE_THRESHOLD = 0.85


def query_rag(user_question: str, top_k: int = DEFAULT_TOP_K) -> dict:
    """
    Run the full RAG pipeline for one user question.

    Parameters
    ----------
    user_question : str   Natural language question from the user.
    top_k         : int   Number of chunks to retrieve (configurable, default 4).

    Returns
    -------
    dict
        answer    : str        — Grounded answer from Gemini.
        citations : list[str]  — Deduplicated 'filename, Page N' strings.
        chunks    : list[str]  — Raw text of retrieved context chunks.
        metadatas : list[dict] — Per-chunk metadata (source, page).
        error     : str|None   — Error message, or None on success.
    """
    # ── Guard: empty input ────────────────────────────────────────────────────
    if not user_question or not user_question.strip():
        return {
            "answer": "Please enter a question.",
            "citations": [],
            "chunks": [],
            "metadatas": [],
            "error": "Empty question.",
        }

    # ── Step 1: Load collection ───────────────────────────────────────────────
    try:
        collection = _get_collection()
    except (EnvironmentError, FileNotFoundError, RuntimeError) as exc:
        return {
            "answer": str(exc),
            "citations": [], "chunks": [], "metadatas": [],
            "error": str(exc),
        }

    # ── Step 2: Similarity search — retrieve top-k chunks ────────────────────
    try:
        results = collection.query(
            query_texts=[user_question.strip()],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        return {
            "answer": f"Retrieval error: {exc}",
            "citations": [], "chunks": [], "metadatas": [],
            "error": str(exc),
        }

    raw_docs      = results["documents"][0]
    raw_metas     = results["metadatas"][0]
    raw_distances = results["distances"][0]

    # ── Step 3: Filter low-relevance chunks ───────────────────────────────────
    filtered = [
        (doc, meta, dist)
        for doc, meta, dist in zip(raw_docs, raw_metas, raw_distances)
        if dist <= DISTANCE_THRESHOLD
    ]

    if not filtered:
        return {
            "answer": (
                "I am sorry, but the provided documents do not contain "
                "the answer to your question."
            ),
            "citations": [], "chunks": [], "metadatas": [],
            "error": None,
        }

    # ── Step 4: Build grounded context blocks with inline citations ───────────
    context_blocks: list[str] = []
    citation_strings: list[str] = []
    retrieved_chunks: list[str] = []
    retrieved_metas: list[dict] = []

    for doc, meta, dist in filtered:
        source   = meta.get("source", "unknown")
        page     = meta.get("page", "?")
        citation = f"{source}, Page {page}"

        context_blocks.append(f"[Source: {citation}]\n{doc}")
        citation_strings.append(citation)
        retrieved_chunks.append(doc)
        retrieved_metas.append(meta)

    context_payload = "\n\n---\n\n".join(context_blocks)

    # ── Step 5: Build grounding prompt ────────────────────────────────────────
    full_prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"CONTEXT INFORMATION (use ONLY this — do not use your own knowledge):\n\n"
        f"{context_payload}\n\n"
        f"USER QUESTION: {user_question.strip()}\n\n"
        f"GROUNDED ANSWER:"
    )

    # ── Step 6: Generate answer via Gemini 2.5 Flash ─────────────────────────
    try:
        client = _get_genai_client()
        response = client.models.generate_content(
            model=GENERATION_MODEL,
            contents=full_prompt,
            config=genai_types.GenerateContentConfig(
                max_output_tokens=MAX_OUTPUT_TOKENS,
                temperature=0.1,          # Low temp → factual, less creative drift
            ),
        )
        answer_text = response.text
    except Exception as exc:
        answer_text = f"LLM generation error: {exc}"

    # ── Deduplicate citations (preserve order) ────────────────────────────────
    seen: set[str] = set()
    deduped: list[str] = []
    for c in citation_strings:
        if c not in seen:
            deduped.append(c)
            seen.add(c)

    return {
        "answer":    answer_text,
        "citations": deduped,
        "chunks":    retrieved_chunks,
        "metadatas": retrieved_metas,
        "error":     None,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Quick standalone smoke-test
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    q = input("Test question: ").strip()
    out = query_rag(q)
    print("\n" + "=" * 60)
    print("ANSWER:\n", out["answer"])
    print("\nCITATIONS:")
    for c in out["citations"]:
        print("  •", c)
    print("=" * 60)
