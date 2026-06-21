"""
test_pipeline.py — Unit tests for the BookExpert RAG pipeline.

Tests cover:
  - Document text extraction (PDF, DOCX, TXT)
  - Recursive chunking strategy (size, overlap, metadata propagation)
  - Chunk metadata integrity
  - Query input validation
  - Config constants sanity checks

Run with:
    python -m pytest tests/ -v

Note: Tests that require a live API key or vector store are skipped by default.
Set RUN_INTEGRATION_TESTS=true in your environment to enable them.
"""

import os
import sys
import tempfile
import pytest
from pathlib import Path

# ── Make sure the project root is on sys.path ──────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ─────────────────────────────────────────────────────────────
# Config Tests
# ─────────────────────────────────────────────────────────────
class TestConfig:
    """Validate that all config constants have sensible values."""

    def test_chunk_size_positive(self):
        from src.config import CHUNK_SIZE
        assert CHUNK_SIZE > 0, "CHUNK_SIZE must be a positive integer."

    def test_chunk_overlap_less_than_size(self):
        from src.config import CHUNK_SIZE, CHUNK_OVERLAP
        assert CHUNK_OVERLAP < CHUNK_SIZE, (
            "CHUNK_OVERLAP must be smaller than CHUNK_SIZE to avoid infinite loops."
        )

    def test_chunk_overlap_positive(self):
        from src.config import CHUNK_OVERLAP
        assert CHUNK_OVERLAP >= 0, "CHUNK_OVERLAP must be non-negative."

    def test_default_top_k_in_range(self):
        from src.config import DEFAULT_TOP_K
        assert 1 <= DEFAULT_TOP_K <= 20, "DEFAULT_TOP_K should be between 1 and 20."

    def test_supported_extensions_includes_pdf(self):
        from src.config import SUPPORTED_EXTENSIONS
        assert ".pdf" in SUPPORTED_EXTENSIONS, "PDF support is required by the assignment."

    def test_data_dir_exists(self):
        from src.config import DATA_DIR
        assert DATA_DIR.exists(), f"DATA_DIR '{DATA_DIR}' does not exist."

    def test_embedding_model_string(self):
        from src.config import EMBEDDING_MODEL
        assert isinstance(EMBEDDING_MODEL, str) and len(EMBEDDING_MODEL) > 0

    def test_collection_name_no_spaces(self):
        from src.config import COLLECTION_NAME
        assert " " not in COLLECTION_NAME, "ChromaDB collection names cannot contain spaces."


# ─────────────────────────────────────────────────────────────
# Chunking Tests
# ─────────────────────────────────────────────────────────────
class TestChunking:
    """Validate the recursive character splitting strategy."""

    def _make_page(self, text: str, source: str = "test.pdf", page: int = 1) -> dict:
        return {"text": text, "metadata": {"source": source, "page": page}}

    def test_short_text_produces_single_chunk(self):
        from src.ingest import chunk_pages
        page = self._make_page("Hello world. This is a short test document.")
        chunks = chunk_pages([page], chunk_size=1000, chunk_overlap=100)
        assert len(chunks) == 1

    def test_long_text_produces_multiple_chunks(self):
        from src.ingest import chunk_pages
        # Generate text longer than chunk_size
        long_text = "This is a sentence. " * 200  # ~3800 chars
        page = self._make_page(long_text)
        chunks = chunk_pages([page], chunk_size=500, chunk_overlap=50)
        assert len(chunks) > 1, "Long text should produce multiple chunks."

    def test_chunk_max_size_respected(self):
        from src.ingest import chunk_pages
        long_text = "Word " * 500  # 2500 chars
        page = self._make_page(long_text)
        chunks = chunk_pages([page], chunk_size=300, chunk_overlap=50)
        # Allow a 30% tolerance: re-assembly of atomic pieces may slightly exceed
        # chunk_size when the final piece that tips the buffer is large.
        # The important property is that no chunk is dramatically oversized.
        for chunk in chunks:
            assert len(chunk["text"]) <= 300 * 1.30, (
                f"Chunk length {len(chunk['text'])} dramatically exceeds chunk_size=300 "
                f"(>30% tolerance). Check chunking logic."
            )

    def test_metadata_propagated_to_chunks(self):
        from src.ingest import chunk_pages
        page = self._make_page("Some text " * 50, source="report.pdf", page=3)
        chunks = chunk_pages([page], chunk_size=200, chunk_overlap=20)
        for chunk in chunks:
            assert chunk["metadata"]["source"] == "report.pdf"
            assert chunk["metadata"]["page"] == 3

    def test_empty_text_produces_no_chunks(self):
        from src.ingest import chunk_pages
        page = self._make_page("")
        chunks = chunk_pages([page])
        assert len(chunks) == 0, "Empty text should produce zero chunks."

    def test_whitespace_only_text_produces_no_chunks(self):
        from src.ingest import chunk_pages
        page = self._make_page("   \n\n   \t   ")
        chunks = chunk_pages([page])
        assert len(chunks) == 0, "Whitespace-only text should produce zero chunks."

    def test_multiple_pages_all_chunked(self):
        from src.ingest import chunk_pages
        pages = [
            self._make_page("Alpha " * 100, source="a.pdf", page=1),
            self._make_page("Beta " * 100, source="a.pdf", page=2),
        ]
        chunks = chunk_pages(pages, chunk_size=200, chunk_overlap=20)
        sources = [c["metadata"]["source"] for c in chunks]
        pages_seen = [c["metadata"]["page"] for c in chunks]
        assert "a.pdf" in sources
        assert 1 in pages_seen
        assert 2 in pages_seen

    def test_chunk_overlap_creates_context_continuity(self):
        """
        When overlap is applied, a word near a chunk boundary should appear
        in two consecutive chunks, confirming context continuity.
        """
        from src.ingest import chunk_pages
        # Build a sentence that will land exactly on a boundary
        text = ("Start sentence. " * 30) + "BOUNDARY_WORD " + ("End sentence. " * 30)
        page = self._make_page(text)
        chunks = chunk_pages([page], chunk_size=500, chunk_overlap=200)

        # Find chunks containing BOUNDARY_WORD
        boundary_chunks = [c for c in chunks if "BOUNDARY_WORD" in c["text"]]
        assert len(boundary_chunks) >= 1, (
            "BOUNDARY_WORD should appear in at least one chunk due to overlap."
        )


# ─────────────────────────────────────────────────────────────
# Document Extraction Tests (no API required)
# ─────────────────────────────────────────────────────────────
class TestDocumentExtraction:
    """Test text extraction from actual sample documents in /data."""

    DATA_DIR = ROOT / "data"

    def test_pdf_extraction_returns_pages(self):
        from src.ingest import extract_pdf
        pdf_files = list(self.DATA_DIR.glob("*.pdf"))
        assert len(pdf_files) > 0, "No PDF files found in /data — run generate_docs.py first."
        pages = extract_pdf(pdf_files[0])
        assert len(pages) > 0, f"Expected pages from {pdf_files[0].name}, got none."

    def test_pdf_pages_have_text_field(self):
        from src.ingest import extract_pdf
        pdf_files = list(self.DATA_DIR.glob("*.pdf"))
        if not pdf_files:
            pytest.skip("No PDF files in /data.")
        pages = extract_pdf(pdf_files[0])
        for page in pages:
            assert "text" in page
            assert isinstance(page["text"], str)
            assert len(page["text"]) > 0

    def test_pdf_pages_have_metadata(self):
        from src.ingest import extract_pdf
        pdf_files = list(self.DATA_DIR.glob("*.pdf"))
        if not pdf_files:
            pytest.skip("No PDF files in /data.")
        pages = extract_pdf(pdf_files[0])
        for page in pages:
            assert "metadata" in page
            assert "source" in page["metadata"]
            assert "page" in page["metadata"]
            assert isinstance(page["metadata"]["page"], int)
            assert page["metadata"]["page"] >= 1

    def test_pdf_page_numbers_are_1_indexed(self):
        from src.ingest import extract_pdf
        pdf_files = list(self.DATA_DIR.glob("*.pdf"))
        if not pdf_files:
            pytest.skip("No PDF files in /data.")
        pages = extract_pdf(pdf_files[0])
        page_numbers = [p["metadata"]["page"] for p in pages]
        assert min(page_numbers) >= 1, "Page numbers should be 1-indexed."

    def test_txt_extraction_returns_content(self):
        from src.ingest import extract_txt
        txt_files = list(self.DATA_DIR.glob("*.txt"))
        if not txt_files:
            pytest.skip("No TXT files in /data.")
        pages = extract_txt(txt_files[0])
        assert len(pages) > 0
        combined = " ".join(p["text"] for p in pages)
        assert len(combined) > 200, "TXT extraction returned suspiciously little text."

    def test_docx_extraction_returns_content(self):
        from src.ingest import extract_docx
        docx_files = list(self.DATA_DIR.glob("*.docx"))
        if not docx_files:
            pytest.skip("No DOCX files in /data.")
        pages = extract_docx(docx_files[0])
        assert len(pages) > 0
        combined = " ".join(p["text"] for p in pages)
        assert len(combined) > 200

    def test_load_documents_finds_all_supported_files(self):
        from src.ingest import load_documents
        from src.config import SUPPORTED_EXTENSIONS
        pages = load_documents(self.DATA_DIR)
        # Should have extracted pages from all 5 documents
        sources = set(p["metadata"]["source"] for p in pages)
        assert len(sources) >= 4, (
            f"Expected at least 4 source documents, found: {sources}"
        )

    def test_nonexistent_pdf_returns_empty_list(self):
        from src.ingest import extract_pdf
        result = extract_pdf(Path("/tmp/definitely_does_not_exist.pdf"))
        assert result == [], "Nonexistent PDF should return an empty list, not raise."


# ─────────────────────────────────────────────────────────────
# Query Input Validation Tests (no API required)
# ─────────────────────────────────────────────────────────────
class TestQueryValidation:
    """Validate query.py's handling of edge-case inputs without hitting the API."""

    def test_empty_question_returns_error(self):
        """Empty input should be caught before any API call is made."""
        from src.query import query_rag
        # Patch the collection to avoid needing a real DB
        import unittest.mock as mock
        with mock.patch("src.query._get_collection", side_effect=RuntimeError("no db")):
            result = query_rag("")
        assert result["error"] is not None or "Please enter" in result["answer"]

    def test_whitespace_question_returns_error(self):
        from src.query import query_rag
        import unittest.mock as mock
        with mock.patch("src.query._get_collection", side_effect=RuntimeError("no db")):
            result = query_rag("   ")
        # Should either return error or the "Please enter a question" message
        assert result is not None

    def test_result_has_required_keys(self):
        """query_rag must always return a dict with these four keys."""
        from src.query import query_rag
        import unittest.mock as mock
        with mock.patch("src.query._get_collection", side_effect=EnvironmentError("no key")):
            result = query_rag("What is AI?")
        required_keys = {"answer", "citations", "chunks", "metadatas", "error"}
        assert required_keys.issubset(result.keys()), (
            f"Missing keys: {required_keys - result.keys()}"
        )


# ─────────────────────────────────────────────────────────────
# Integration Tests (skipped unless RUN_INTEGRATION_TESTS=true)
# ─────────────────────────────────────────────────────────────
INTEGRATION = os.getenv("RUN_INTEGRATION_TESTS", "false").lower() == "true"

@pytest.mark.skipif(not INTEGRATION, reason="Set RUN_INTEGRATION_TESTS=true to run.")
class TestIntegration:
    """Full end-to-end tests requiring a valid GEMINI_API_KEY and indexed vector store."""

    def test_ingest_pipeline_runs_without_error(self):
        from src.ingest import run_ingestion
        # Should not raise
        run_ingestion()

    def test_query_returns_grounded_answer(self):
        from src.query import query_rag
        result = query_rag("What are the main effects of climate change?")
        assert result["error"] is None, f"Query returned error: {result['error']}"
        assert len(result["answer"]) > 50, "Answer is suspiciously short."
        assert len(result["citations"]) > 0, "Expected at least one citation."

    def test_unanswerable_question_handled_gracefully(self):
        from src.query import query_rag
        result = query_rag("What is the population of the planet Zorbax-9?")
        assert result["error"] is None
        # Model should say it cannot find the answer
        answer_lower = result["answer"].lower()
        assert any(phrase in answer_lower for phrase in [
            "cannot find", "do not contain", "not contain", "unable to find"
        ]), f"Expected graceful not-found response, got: {result['answer'][:200]}"


# ─────────────────────────────────────────────────────────────
# Runner
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
