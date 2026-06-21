"""
main.py — User interface for BookExpert RAG.

Provides TWO interface modes:
  1. Interactive CLI loop (default) — runs in any terminal.
     Usage: python -m src.main
  2. Streamlit web UI (bonus) — provides a browser-based chat experience.
     Usage: streamlit run src/main.py

Both modes:
  • Display the grounded answer from the LLM.
  • Show the source citations (filename + page number).
  • Show the raw retrieved chunks used as context (optional toggle).
  • Handle the "question not in documents" case gracefully.
"""

import sys
import os

# ============================================================
# Mode Detection: CLI vs. Streamlit
# ============================================================

def _is_streamlit() -> bool:
    """Detect whether we are running inside a Streamlit server."""
    try:
        import streamlit as _st
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        return False


# ============================================================
# CLI Interactive Loop
# ============================================================

BANNER = """
╔══════════════════════════════════════════════════════════╗
║           📚  BookExpert RAG — Document Q&A Bot          ║
║                                                          ║
║  Ask any question about the indexed documents.           ║
║  Type 'quit' or 'exit' to stop.                          ║
║  Type 'help' to see example queries.                     ║
╚══════════════════════════════════════════════════════════╝
"""

EXAMPLE_QUERIES = """
📝  Example queries to try:
  1. What are the key findings of the research paper?
  2. Summarise the main business objectives described in the report.
  3. What does the document say about climate change impacts?
  4. List the technical requirements mentioned in the specification.
  5. Who are the main authors or contributors cited?
  6. What are the conclusions or recommendations?
  7. Explain the methodology used in the study.
"""

DIVIDER = "─" * 62


def run_cli() -> None:
    """
    Interactive command-line Q&A loop.
    Separates the indexing step (ingest.py) from the querying step (this file).
    """
    from dotenv import load_dotenv
    load_dotenv()

    from src.query import query_rag
    from src.config import DEFAULT_TOP_K

    print(BANNER)

    # Verify vector store exists before entering the loop
    from src.config import DB_DIR
    if not DB_DIR.exists():
        print("❌  Vector store not found. Please run the ingestion step first:\n")
        print("       python -m src.ingest\n")
        sys.exit(1)

    print("✅  Vector store loaded. Ready to answer questions.\n")
    print(DIVIDER)

    while True:
        try:
            user_input = input("\n🔍  Your question: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋  Goodbye!\n")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "q"}:
            print("\n👋  Goodbye!\n")
            break

        if user_input.lower() == "help":
            print(EXAMPLE_QUERIES)
            continue

        print(f"\n⏳  Searching documents and generating answer...\n")

        result = query_rag(user_input, top_k=DEFAULT_TOP_K)

        # ── Answer ──────────────────────────────────────────
        print(DIVIDER)
        print("💬  ANSWER:\n")
        print(result["answer"])

        # ── Citations ────────────────────────────────────────
        if result["citations"]:
            print(f"\n📌  SOURCES CITED:")
            for citation in result["citations"]:
                print(f"    • {citation}")

        # ── Retrieved chunks (optional verbose view) ─────────
        show_chunks = os.getenv("SHOW_CHUNKS", "false").lower() == "true"
        if show_chunks and result["chunks"]:
            print(f"\n📄  RETRIEVED CONTEXT CHUNKS:")
            for i, (chunk, meta) in enumerate(
                zip(result["chunks"], result["metadatas"]), start=1
            ):
                src = meta.get("source", "?")
                pg = meta.get("page", "?")
                print(f"\n  — Chunk {i} [{src}, Page {pg}]:")
                print(f"    {chunk[:300]}{'...' if len(chunk) > 300 else ''}")

        if result.get("error"):
            print(f"\n⚠️   Error: {result['error']}")

        print(DIVIDER)


# ============================================================
# Streamlit Web UI (Bonus)
# ============================================================

def run_streamlit() -> None:
    """
    Streamlit-based web UI for BookExpert RAG.
    Launch with: streamlit run src/main.py

    Uses the google-genai SDK (google.genai) — NOT the deprecated
    google.generativeai package.
    """
    import streamlit as st
    from dotenv import load_dotenv
    load_dotenv()

    from src.query import query_rag
    from src.config import DEFAULT_TOP_K, DB_DIR

    # ── Page config ─────────────────────────────────────────
    st.set_page_config(
        page_title="BookExpert — Document Q&A Bot",
        page_icon="📚",
        layout="wide",
    )

    # ── Header ──────────────────────────────────────────────
    st.title("📚 BookExpert RAG — Document Q&A Bot")
    st.markdown(
        "Ask natural-language questions about your indexed documents. "
        "Answers are grounded strictly in the source material with citations."
    )
    st.divider()

    # ── Sidebar: Settings ────────────────────────────────────
    with st.sidebar:
        st.header("⚙️ Settings")
        top_k = st.slider(
            "Top-K retrieved chunks",
            min_value=1,
            max_value=10,
            value=DEFAULT_TOP_K,
            help="Number of document chunks to retrieve per query."
        )
        show_chunks = st.toggle("Show retrieved chunks", value=False)
        st.divider()

        # Vector store status
        if DB_DIR.exists():
            st.success("✅ Vector store: Ready")
        else:
            st.error("❌ Vector store not found. Run `python -m src.ingest` first.")

        st.divider()
        st.markdown("**Example queries:**")
        examples = [
            "What are the key findings?",
            "Summarise the main objectives.",
            "What methodology was used?",
            "List the technical requirements.",
            "What are the conclusions?",
        ]
        for ex in examples:
            if st.button(ex, use_container_width=True):
                st.session_state["prefill"] = ex

    # ── Pre-fill if example button clicked ──────────────────
    prefill = st.session_state.pop("prefill", "")

    # ── Query Input ─────────────────────────────────────────
    user_question = st.text_input(
        "🔍 Your question:",
        value=prefill,
        placeholder="e.g. What are the main conclusions of the report?",
    )

    col1, col2 = st.columns([1, 5])
    with col1:
        ask_button = st.button("Ask", type="primary", use_container_width=True)
    with col2:
        clear_button = st.button("Clear", use_container_width=True)

    if clear_button:
        st.rerun()

    # ── Run Query ────────────────────────────────────────────
    if ask_button and user_question.strip():
        if not DB_DIR.exists():
            st.error(
                "Vector store not found. Please run the ingestion step first:\n"
                "```\npython -m src.ingest\n```"
            )
        else:
            with st.spinner("Searching documents and generating answer..."):
                result = query_rag(user_question.strip(), top_k=top_k)

            # ── Answer ──────────────────────────────────────
            st.subheader("💬 Answer")
            st.markdown(result["answer"])

            # ── Citations ────────────────────────────────────
            if result["citations"]:
                st.subheader("📌 Sources Cited")
                for citation in result["citations"]:
                    st.markdown(f"- {citation}")

            # ── Retrieved chunks ─────────────────────────────
            if show_chunks and result["chunks"]:
                st.subheader("📄 Retrieved Context Chunks")
                for i, (chunk, meta) in enumerate(
                    zip(result["chunks"], result["metadatas"]), start=1
                ):
                    src = meta.get("source", "?")
                    pg = meta.get("page", "?")
                    with st.expander(f"Chunk {i} — {src}, Page {pg}"):
                        st.text(chunk)

            # ── Error ────────────────────────────────────────
            if result.get("error"):
                st.warning(f"⚠️ {result['error']}")

    elif ask_button:
        st.warning("Please enter a question.")

    # ── Footer ───────────────────────────────────────────────
    st.divider()
    st.caption(
        "BookExpert RAG · Powered by Google Gemini · "
        "Answers grounded strictly in indexed documents."
    )


# ============================================================
# Entry Point
# ============================================================

if __name__ == "__main__":
    if _is_streamlit():
        run_streamlit()
    else:
        run_cli()
