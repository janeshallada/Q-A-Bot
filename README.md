# 📚 BookExpert — Document Q&A Bot (RAG Pipeline)

A production-grade **Retrieval-Augmented Generation (RAG)** system that lets you ask natural-language questions against a private collection of documents and receive accurate, grounded answers — with precise citations back to the source file and page number. Built from scratch in Python 3.11 using Google Gemini and ChromaDB.

---

## Table of Contents

1. [Project Description](#1-project-description)
2. [Tech Stack](#2-tech-stack)
3. [Architecture Overview](#3-architecture-overview)
4. [Chunking Strategy](#4-chunking-strategy)
5. [Embedding Model & Vector Database](#5-embedding-model--vector-database)
6. [Setup Instructions](#6-setup-instructions)
7. [Environment Variables](#7-environment-variables)
8. [Example Queries](#8-example-queries)
9. [Known Limitations](#9-known-limitations)

---

## 1. Project Description

**BookExpert** is a two-step RAG pipeline:

- **Ingestion step** (`src/ingest.py`) — scans a `/data` folder of PDF, DOCX, and TXT documents, extracts clean text, splits it into overlapping chunks, embeds each chunk via Google's `text-embedding-004` model, and persists the resulting vector index to disk using ChromaDB. This step runs **once**.

- **Query step** (`src/main.py`) — loads the pre-built vector index from disk, embeds the user's question with the same model, retrieves the top-k most relevant chunks via cosine similarity, and feeds them into **Gemini 2.5 Flash** with a strict grounding prompt that prevents hallucination. Every factual claim in the answer is accompanied by a `(filename, Page N)` citation.

The bot runs as an **interactive CLI loop** and also ships a **Streamlit web UI** (bonus).

---

## 2. Tech Stack

| Layer | Library / Tool | Version | Purpose |
|---|---|---|---|
| Language | Python | ≥ 3.11 | Runtime |
| LLM & Embeddings | `google-genai` | ≥ 1.0.0 | Gemini 2.5 Flash (generation) + text-embedding-004 (embeddings) |
| Vector Database | `chromadb` | ≥ 0.5.0 | Disk-persistent vector store, cosine similarity search |
| PDF Parsing | `pypdf` | ≥ 4.0.0 | Page-level text extraction from PDF files |
| DOCX Parsing | `python-docx` | ≥ 1.1.0 | Paragraph and heading extraction from Word documents |
| Environment | `python-dotenv` | ≥ 1.0.1 | Secure API key loading from `.env` |
| Progress | `tqdm` | ≥ 4.66.0 | Progress bars during ingestion |
| Web UI (bonus) | `streamlit` | ≥ 1.30.0 | Optional browser-based chat interface |
| Testing | `pytest` | ≥ 8.0.0 | 27-test unit suite covering all pipeline components |

---

## 3. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     INGESTION STEP (run once)                   │
│                        python -m src.ingest                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  /data/*.pdf, *.docx, *.txt                                     │
│         │                                                       │
│         ▼                                                       │
│  ┌─────────────────┐                                            │
│  │ Document Loader │  extract_pdf / extract_docx / extract_txt  │
│  │  (src/ingest)   │  → [{text, metadata{source, page}}]        │
│  └────────┬────────┘                                            │
│           │                                                     │
│           ▼                                                     │
│  ┌─────────────────┐                                            │
│  │ Text Chunker    │  Recursive character splitting              │
│  │  (src/ingest)   │  chunk_size=1000, overlap=200              │
│  └────────┬────────┘                                            │
│           │                                                     │
│           ▼                                                     │
│  ┌─────────────────┐                                            │
│  │ Batch Embedder  │  google text-embedding-004                 │
│  │  (ChromaDB fn)  │  batches of 50 chunks per API call         │
│  └────────┬────────┘                                            │
│           │                                                     │
│           ▼                                                     │
│  ┌─────────────────┐                                            │
│  │  ChromaDB Index │  Persistent cosine-similarity vector store │
│  │     ./db/       │  Saved to disk — no re-embedding on reuse  │
│  └─────────────────┘                                            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    QUERY STEP (every session)                   │
│            python -m src.main  OR  streamlit run src/main.py    │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  User Question (natural language)                               │
│         │                                                       │
│         ▼                                                       │
│  ┌─────────────────┐                                            │
│  │ Query Embedder  │  Same model: text-embedding-004            │
│  └────────┬────────┘                                            │
│           │                                                     │
│           ▼                                                     │
│  ┌─────────────────┐                                            │
│  │ Similarity      │  Top-k cosine search (default k=4)         │
│  │ Search (ChromaDB│  Distance threshold filter (≤ 0.85)        │
│  └────────┬────────┘                                            │
│           │                                                     │
│           ▼                                                     │
│  ┌─────────────────┐                                            │
│  │ Prompt Builder  │  System prompt + context blocks            │
│  │  (src/query)    │  [Source: file.pdf, Page N] + chunk text   │
│  └────────┬────────┘                                            │
│           │                                                     │
│           ▼                                                     │
│  ┌─────────────────┐                                            │
│  │ Gemini 2.5 Flash│  Strict grounding — answers ONLY from      │
│  │  (generation)   │  provided context; cites sources inline    │
│  └────────┬────────┘                                            │
│           │                                                     │
│           ▼                                                     │
│  Grounded Answer + Source Citations displayed to user           │
└─────────────────────────────────────────────────────────────────┘
```

### File Structure

```
document-qa-bot/
├── .env.example              # Template — copy to .env and add your API key
├── .gitignore                # Excludes .env, venv/, db/ from git
├── README.md                 # This file
├── requirements.txt          # All dependencies with minimum versions
├── generate_docs.py          # Helper: generates the 5 sample /data documents
│
├── data/                     # Knowledge-base documents (committed to repo)
│   ├── climate_change_report.pdf       # PDF — Climate science assessment
│   ├── ai_in_healthcare.pdf            # PDF — AI applications in medicine
│   ├── renewable_energy_overview.txt   # TXT — Solar, wind, storage technology
│   ├── space_exploration_summary.txt   # TXT — Space missions and exploration
│   └── tech_startup_business_plan.docx # DOCX — NovaMind startup financials
│
├── db/                       # ChromaDB vector index (auto-generated; git-ignored)
│
├── src/                      # Source code
│   ├── __init__.py
│   ├── config.py             # All constants and tuneable parameters
│   ├── ingest.py             # Indexing pipeline: load → chunk → embed → persist
│   ├── query.py              # Query pipeline: embed → search → generate → cite
│   └── main.py               # CLI loop + Streamlit web UI
│
└── tests/
    ├── __init__.py
    └── test_pipeline.py      # 27 unit tests (pytest)
```

---

## 4. Chunking Strategy

**Strategy chosen: Recursive Character Splitting with sliding-window overlap**

### What it does

Text is split by trying a sequence of natural separators in order of preference:

1. `\n\n` — paragraph breaks (most preferred)
2. `\n` — single line breaks
3. `. ` — sentence boundaries
4. ` ` — word boundaries
5. `""` — character-level hard cut (last resort)

If a piece produced by a separator is still larger than `CHUNK_SIZE`, the algorithm recurses to the next separator until all pieces are small enough. The pieces are then re-assembled into a sliding window of `CHUNK_SIZE = 1000` characters, advancing by `CHUNK_SIZE - CHUNK_OVERLAP = 800` characters each step.

### Why this strategy?

| Property | Naive Fixed-Size | ✅ Recursive Character Split |
|---|---|---|
| Sentence integrity | Cuts mid-sentence | Preserves sentence/paragraph boundaries |
| Context at boundaries | Lost | Restored by 200-char overlap |
| Retrieval quality | Moderate | High — semantically coherent chunks |
| Token efficiency | Moderate | High — less noise per chunk |

**Chunk size of 1,000 characters** (~180 words) was chosen to balance context richness against LLM context-window cost. Smaller chunks (< 500 chars) lose surrounding context; larger chunks (> 2000 chars) dilute the semantic signal and waste tokens.

**Overlap of 200 characters (20%)** ensures that a key sentence sitting exactly on a chunk boundary appears in both adjacent chunks, so retrieval never silently drops edge-case evidence.

Every chunk carries its source metadata `{source, page}` so citations are always traceable.

---

## 5. Embedding Model & Vector Database

### Embedding Model: `text-embedding-004` (Google Gemini)

**Why chosen:**
- Produces 768-dimensional dense vectors — compact yet highly expressive for semantic search
- Natively accessible through the same `google-genai` SDK used for generation (single API key, minimal dependencies)
- Generous free-tier quota suitable for a 4–5 document knowledge base
- Cosine similarity of `text-embedding-004` vectors correlates strongly with human semantic similarity judgements in benchmark evaluations (MTEB leaderboard, as of 2024)

Embeddings are generated **in batches of 50 chunks per API call** — never one chunk at a time — satisfying the assignment's batching requirement and reducing latency by ~50× compared to sequential calls.

### Vector Database: ChromaDB (PersistentClient)

**Why chosen:**
- **Disk-persistent by default** — the `./db/` folder is written once at ingestion and loaded from disk on every subsequent query. No re-embedding, no data loss on restart.
- **Zero infrastructure** — runs as a pure Python library. No Docker, no server process, no networking configuration required.
- **Native embedding function integration** — ChromaDB's `GoogleGenaiEmbeddingFunction` wrapper handles both ingestion-time and query-time embedding, guaranteeing the same model and parameters are used for both directions.
- **Cosine distance** — configured via `{"hnsw:space": "cosine"}`. Direction-based similarity is more robust for text than Euclidean distance because it is magnitude-invariant (a long and a short passage with the same meaning score identically).

**Distance threshold filter:** Chunks with cosine distance > 0.85 (nearly orthogonal to the query) are discarded before prompt construction. This prevents the LLM from receiving irrelevant noise that might trigger hallucination.

---

## 6. Setup Instructions

Follow these steps exactly to go from a fresh clone to a running bot.

### Step 1 — Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/document-qa-bot.git
cd document-qa-bot
```

### Step 2 — Create and activate a virtual environment

```bash
# Create
python3 -m venv venv

# Activate (macOS / Linux)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Configure your API key

```bash
# Copy the template
cp .env.example .env

# Open .env in any text editor and replace the placeholder:
# GEMINI_API_KEY=your_gemini_api_key_here
```

Get a free Gemini API key at: https://aistudio.google.com/app/apikey

### Step 5 — (Optional) Regenerate sample documents

The `/data` folder already contains 5 sample documents committed to the repo.  
To regenerate them from scratch:

```bash
python generate_docs.py
```

### Step 6 — Run the ingestion step (index documents)

```bash
python -m src.ingest
```

Expected output:

```
============================================================
  BookExpert RAG — Document Ingestion Pipeline
============================================================

📂  Found 5 document(s) in .../data:

    • ai_in_healthcare.pdf
    • climate_change_report.pdf
    • renewable_energy_overview.txt
    • space_exploration_summary.txt
    • tech_startup_business_plan.docx

Loading documents: 100%|████████████| 5/5 [00:01<00:00]
  ✓  ai_in_healthcare.pdf: 4 page(s) extracted
  ✓  climate_change_report.pdf: 4 page(s) extracted
  ...

✂️   Chunking pages with recursive character splitting...
    Produced 87 chunks (size=1000, overlap=200)

🔢  Embedding and indexing 87 chunks in batches of 50...

Indexing batches: 100%|█████████████| 2/2 [00:08<00:00]

✅  Successfully indexed 87 chunks into ChromaDB at './db'.

🎉  Ingestion complete. Run main.py or query.py to start querying.
```

> **Note:** This step makes API calls to embed the chunks. It only needs to run once. The `./db/` folder persists the index — subsequent queries load from disk instantly.

### Step 7a — Run the CLI (command-line interface)

```bash
python -m src.main
```

Type your questions at the prompt. Type `help` for example queries. Type `quit` to exit.

### Step 7b — Run the Streamlit web UI (bonus)

```bash
streamlit run src/main.py
```

Open http://localhost:8501 in your browser. Use the sidebar to adjust top-k and toggle chunk visibility.

### Step 8 — Run the unit tests

```bash
python -m pytest tests/ -v
```

Expected: **27 passed, 3 skipped** (integration tests require a live API key — skip by default).

To run integration tests (requires valid `GEMINI_API_KEY` and indexed `./db/`):

```bash
RUN_INTEGRATION_TESTS=true python -m pytest tests/ -v
```

---

## 7. Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | ✅ Yes | Your Google Gemini API key. Used for both `text-embedding-004` (embeddings) and `gemini-2.5-flash` (generation). |
| `SHOW_CHUNKS` | No (default: `false`) | Set to `true` to print the raw retrieved context chunks in the CLI, alongside each answer. |
| `RUN_INTEGRATION_TESTS` | No (default: `false`) | Set to `true` to enable end-to-end pytest integration tests that hit the live API. |

**Never commit your `.env` file.** It is listed in `.gitignore`. Always use the `.env.example` template as a reference.

---

## 8. Example Queries

The knowledge base covers: Climate Change, AI in Healthcare, Renewable Energy, Space Exploration, and Tech Startup business strategy. Here are 8 sample questions and the themes you can expect in the answers:

| # | Question | Expected answer theme | Source document |
|---|---|---|---|
| 1 | *What are the main causes of global warming according to the report?* | Anthropogenic GHG emissions (CO₂, CH₄, N₂O); attribution studies; 93% human-caused | `climate_change_report.pdf` |
| 2 | *How has sea level changed and what are the projected impacts?* | 21–24 cm rise since 1880; acceleration to 3.7 mm/yr; 410 million coastal people at risk | `climate_change_report.pdf` |
| 3 | *What is AlphaFold and why is it significant for drug discovery?* | DeepMind protein structure prediction; 200M+ proteins; compressed drug discovery to 18 months | `ai_in_healthcare.pdf` |
| 4 | *What are the risks of using LLMs in clinical settings?* | Hallucination rates (3.8%); patient safety; RAG as mitigation strategy | `ai_in_healthcare.pdf` |
| 5 | *How much has the cost of solar energy fallen over the past decade?* | 87% LCOE decline (2010–2023); USD 0.37/kWh → USD 0.049/kWh; learning rate 23% | `renewable_energy_overview.txt` |
| 6 | *What is the Artemis programme and what are its goals?* | NASA lunar return; Artemis I/II/III missions; lunar south pole water ice | `space_exploration_summary.txt` |
| 7 | *What does NovaMind's LexAI platform do and what are its key features?* | Contract review AI; 73% time reduction; clause classification; risk scoring | `tech_startup_business_plan.docx` |
| 8 | *What is the current population of Mars?* | ❌ Not in documents → bot replies: "I am sorry, but the provided documents do not contain the answer to your question." |

---

## 9. Known Limitations

| Limitation | Root Cause | Potential Fix |
|---|---|---|
| **PDF table extraction is lossy** | `pypdf` converts tables to plain text sequentially, losing column relationships | Use `pdfplumber` or `camelot` for table-aware extraction |
| **Scanned PDFs are not supported** | `pypdf` reads text layers only; scanned images have none | Add OCR pre-processing with `pytesseract` or `pdf2image` |
| **No conversation memory** | Each query is processed independently; the bot cannot reference previous answers | Add a conversation history buffer passed to the prompt |
| **Chunk boundary ambiguity** | A concept spanning a paragraph that crosses a chunk boundary may be split even with overlap | Increase overlap or use semantic chunking with a sentence-embedding similarity threshold |
| **Single-language only** | Embeddings and prompts are optimised for English; multilingual documents will produce lower retrieval quality | Use a multilingual embedding model (e.g., `multilingual-e5-large`) |
| **Context window cap** | With k=4 chunks of ~1000 chars each, very complex multi-document questions may hit the Gemini context limit | Reduce chunk size or implement a re-ranker (e.g., cross-encoder) to select only the most relevant passages |
| **No incremental indexing** | Re-running `ingest.py` deletes and rebuilds the entire collection | Add a hash-based check to skip already-indexed documents |
| **Rate limits on free tier** | Google Gemini free tier has per-minute token limits; large ingestion batches may hit throttling | Add exponential backoff retry logic around API calls |

---

## Acknowledgements

Built as part of the AI Engineering Internship assignment. Knowledge-base documents generated for demonstration purposes and cover real scientific and business topics.

**Stack:** Python 3.11 · google-genai · ChromaDB · pypdf · python-docx · Streamlit
