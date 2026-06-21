"""
ingest.py — Document ingestion pipeline for BookExpert RAG.

This script is the ONE-TIME indexing step. It:
  1. Scans the /data folder for supported documents (PDF, DOCX, TXT).
  2. Extracts clean text page-by-page (with source + page metadata).
  3. Splits the text into overlapping chunks using recursive character splitting.
  4. Embeds ALL chunks in batches (never one at a time) via Google text-embedding-004.
  5. Persists the embedded chunks to a local ChromaDB vector store on disk.

Run once:
    python -m src.ingest

After running, the ./db folder contains the persisted vector index.
The querying step (query.py / main.py) loads from disk without re-embedding.
"""

import os
import sys
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from tqdm import tqdm

# Load environment variables from .env before importing google SDK
load_dotenv()

import chromadb
from chromadb.utils.embedding_functions import GoogleGenaiEmbeddingFunction

from src.config import (
    DATA_DIR,
    DB_DIR,
    SUPPORTED_EXTENSIONS,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    SPLIT_SEPARATORS,
    EMBEDDING_MODEL,
    COLLECTION_NAME,
    DISTANCE_METRIC,
    EMBED_BATCH_SIZE,
)


# ============================================================
# 1. Document Loading & Text Extraction
# ============================================================

def extract_pdf(file_path: Path) -> list[dict]:
    """
    Extract text page-by-page from a PDF file using pypdf.
    Returns a list of page dicts: {"text": str, "metadata": {"source": str, "page": int}}
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        print("ERROR: pypdf not installed. Run: pip install pypdf")
        return []

    pages = []
    file_name = file_path.name

    try:
        reader = PdfReader(str(file_path))
        for idx, page in enumerate(reader.pages):
            raw_text = page.extract_text()
            if not raw_text or not raw_text.strip():
                continue
            # Clean: collapse whitespace, strip leading/trailing spaces
            clean_text = " ".join(raw_text.split())
            pages.append({
                "text": clean_text,
                "metadata": {
                    "source": file_name,
                    "page": idx + 1,          # 1-indexed for human readability
                    "file_type": "pdf",
                }
            })
    except Exception as e:
        print(f"  [WARNING] Could not read PDF '{file_name}': {e}")

    return pages


def extract_docx(file_path: Path) -> list[dict]:
    """
    Extract text paragraph-by-paragraph from a DOCX file using python-docx.
    Treats the whole document as a single logical page; sections delimited by
    heading styles are tagged with a synthetic 'section' metadata field.
    Returns a list of section dicts.
    """
    try:
        from docx import Document
    except ImportError:
        print("ERROR: python-docx not installed. Run: pip install python-docx")
        return []

    pages = []
    file_name = file_path.name

    try:
        doc = Document(str(file_path))
        current_section = 1
        buffer: list[str] = []

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue

            # Start a new logical section at each top-level heading
            if para.style.name.startswith("Heading 1") and buffer:
                pages.append({
                    "text": " ".join(buffer),
                    "metadata": {
                        "source": file_name,
                        "page": current_section,
                        "file_type": "docx",
                    }
                })
                buffer = []
                current_section += 1

            buffer.append(text)

        # Flush any remaining text
        if buffer:
            pages.append({
                "text": " ".join(buffer),
                "metadata": {
                    "source": file_name,
                    "page": current_section,
                    "file_type": "docx",
                }
            })

    except Exception as e:
        print(f"  [WARNING] Could not read DOCX '{file_name}': {e}")

    return pages


def extract_txt(file_path: Path) -> list[dict]:
    """
    Read a plain-text file. Splits into logical 'pages' by double-newline
    paragraph boundaries (every ~50 paragraphs = 1 page unit).
    """
    pages = []
    file_name = file_path.name

    try:
        content = file_path.read_text(encoding="utf-8", errors="replace")
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

        # Group paragraphs into logical pages of ~50 each
        page_size = 50
        for page_idx in range(0, len(paragraphs), page_size):
            chunk_paragraphs = paragraphs[page_idx: page_idx + page_size]
            pages.append({
                "text": "\n\n".join(chunk_paragraphs),
                "metadata": {
                    "source": file_name,
                    "page": (page_idx // page_size) + 1,
                    "file_type": "txt",
                }
            })
    except Exception as e:
        print(f"  [WARNING] Could not read TXT '{file_name}': {e}")

    return pages


def load_documents(data_dir: Path) -> list[dict]:
    """
    Scan the data directory for supported files and extract all text.
    Returns a flat list of page-level dicts ready for chunking.
    """
    all_pages: list[dict] = []
    files = sorted(data_dir.iterdir())
    supported_files = [f for f in files if f.suffix.lower() in SUPPORTED_EXTENSIONS]

    if not supported_files:
        print(f"ERROR: No supported files found in {data_dir}")
        print(f"       Supported extensions: {SUPPORTED_EXTENSIONS}")
        sys.exit(1)

    print(f"\n📂  Found {len(supported_files)} document(s) in {data_dir}:\n")
    for f in supported_files:
        print(f"    • {f.name}")
    print()

    for file_path in tqdm(supported_files, desc="Loading documents", unit="file"):
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            pages = extract_pdf(file_path)
        elif ext == ".docx":
            pages = extract_docx(file_path)
        elif ext == ".txt":
            pages = extract_txt(file_path)
        else:
            continue

        print(f"  ✓  {file_path.name}: {len(pages)} page(s) extracted")
        all_pages.extend(pages)

    print(f"\n  Total pages extracted: {len(all_pages)}\n")
    return all_pages


# ============================================================
# 2. Text Chunking (Recursive Character Splitting)
# ============================================================

def _recursive_split(text: str, separators: list[str], chunk_size: int) -> list[str]:
    """
    Recursively split `text` using `separators` in order of preference.
    Falls back to the next separator if the current one produces pieces
    that are still larger than `chunk_size`.
    """
    if not separators:
        # Last resort: hard-cut at chunk_size
        return [text[i: i + chunk_size] for i in range(0, len(text), chunk_size)]

    sep = separators[0]
    remaining_seps = separators[1:]
    splits = text.split(sep) if sep else list(text)

    final: list[str] = []
    for piece in splits:
        piece = piece.strip()
        if not piece:
            continue
        if len(piece) <= chunk_size:
            final.append(piece)
        else:
            # Piece still too large — recurse with next separator
            final.extend(_recursive_split(piece, remaining_seps, chunk_size))

    return final


def chunk_pages(
    pages: list[dict],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> list[dict]:
    """
    Split page-level documents into overlapping chunks.

    Strategy: Recursive Character Splitting
      - Prefers paragraph → line → sentence → word boundaries over hard cuts.
      - Applies a sliding window with `chunk_overlap` characters so that
        information at chunk boundaries is not lost.
      - Every chunk carries the original metadata (source, page) so
        citations are always traceable back to the source document.

    Returns a list of chunk dicts ready for embedding.
    """
    chunks: list[dict] = []

    for page in pages:
        text = page["text"]
        metadata = page["metadata"]

        # 1. Recursively split into atomic pieces ≤ chunk_size
        atomic_pieces = _recursive_split(text, SPLIT_SEPARATORS, chunk_size)

        # 2. Re-assemble pieces into sliding-window chunks with overlap
        current_chunk: list[str] = []
        current_len = 0

        for piece in atomic_pieces:
            piece_len = len(piece)

            if current_len + piece_len > chunk_size and current_chunk:
                # Emit the current chunk
                chunk_text = " ".join(current_chunk).strip()
                if chunk_text:
                    chunks.append({
                        "text": chunk_text,
                        "metadata": {
                            **metadata,
                            "chunk_start_char": max(0, current_len - chunk_overlap),
                        }
                    })

                # Slide the window: keep the last `overlap` characters worth of pieces
                overlap_pieces: list[str] = []
                overlap_len = 0
                for p in reversed(current_chunk):
                    if overlap_len + len(p) > chunk_overlap:
                        break
                    overlap_pieces.insert(0, p)
                    overlap_len += len(p)

                current_chunk = overlap_pieces
                current_len = overlap_len

            current_chunk.append(piece)
            current_len += piece_len

        # Emit any remaining text
        if current_chunk:
            chunk_text = " ".join(current_chunk).strip()
            if chunk_text:
                chunks.append({
                    "text": chunk_text,
                    "metadata": {
                        **metadata,
                        "chunk_start_char": 0,
                    }
                })

    return chunks


# ============================================================
# 3. Vector Database: Embed & Persist
# ============================================================

def build_vector_store(chunks: list[dict], db_path: Path = DB_DIR) -> None:
    """
    Embed all chunks in BATCHES and persist them to a ChromaDB vector store.

    Key design decisions:
      • Batched embedding: chunks are sent to the API in groups of EMBED_BATCH_SIZE
        rather than one-at-a-time, reducing latency and API overhead.
      • PersistentClient: ChromaDB writes the index to disk automatically.
        Subsequent runs of query.py load from disk without any re-embedding.
      • Cosine distance: direction-based similarity is more robust for text than
        Euclidean distance (magnitude can confuse long vs. short passages).
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found.")
        print("       Copy .env.example to .env and add your key.")
        sys.exit(1)

    # Ensure DB directory exists
    db_path.mkdir(parents=True, exist_ok=True)

    # Create persistent ChromaDB client (writes to ./db/)
    client = chromadb.PersistentClient(path=str(db_path))

    # Google Gemini embedding function
    embedding_fn = GoogleGenaiEmbeddingFunction(
        api_key_env_var="GEMINI_API_KEY",
        model_name=EMBEDDING_MODEL,
    )

    # Delete existing collection if re-ingesting (clean slate)
    try:
        client.delete_collection(name=COLLECTION_NAME)
        print("  ♻️   Deleted existing collection for clean re-index.")
    except Exception:
        pass  # Collection didn't exist yet — fine

    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
        metadata={"hnsw:space": DISTANCE_METRIC},
    )

    # Prepare flat lists for ChromaDB batch insert
    total = len(chunks)
    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict] = []

    for i, chunk in enumerate(chunks):
        ids.append(f"chunk_{i:06d}")
        documents.append(chunk["text"])
        # ChromaDB metadata values must be str/int/float — stringify any Path
        safe_meta = {k: str(v) for k, v in chunk["metadata"].items()}
        metadatas.append(safe_meta)

    # Batched insertion with progress bar
    print(f"\n🔢  Embedding and indexing {total} chunks in batches of {EMBED_BATCH_SIZE}...\n")
    for batch_start in tqdm(range(0, total, EMBED_BATCH_SIZE), desc="Indexing batches", unit="batch"):
        batch_end = min(batch_start + EMBED_BATCH_SIZE, total)
        collection.add(
            ids=ids[batch_start:batch_end],
            documents=documents[batch_start:batch_end],
            metadatas=metadatas[batch_start:batch_end],
        )

    print(f"\n✅  Successfully indexed {total} chunks into ChromaDB at '{db_path}'.")
    print(f"    Collection: '{COLLECTION_NAME}'")
    print(f"    Distance metric: {DISTANCE_METRIC}")


# ============================================================
# Entry Point
# ============================================================

def run_ingestion() -> None:
    """Full ingestion pipeline: load → chunk → embed → persist."""
    print("=" * 60)
    print("  BookExpert RAG — Document Ingestion Pipeline")
    print("=" * 60)

    # Step 1: Load and extract text from all documents
    pages = load_documents(DATA_DIR)

    # Step 2: Chunk using recursive character splitting
    print("✂️   Chunking pages with recursive character splitting...")
    chunks = chunk_pages(pages)
    print(f"    Produced {len(chunks)} chunks "
          f"(size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP})\n")

    # Step 3: Embed batches and persist to ChromaDB
    build_vector_store(chunks)

    print("\n🎉  Ingestion complete. Run main.py or query.py to start querying.\n")


if __name__ == "__main__":
    run_ingestion()
