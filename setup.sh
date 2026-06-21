#!/usr/bin/env bash
# ============================================================
# setup.sh — One-command setup for BookExpert RAG Pipeline
#
# Usage:
#   chmod +x setup.sh
#   ./setup.sh
#
# What it does:
#   1. Checks Python 3.11+ is available
#   2. Creates and activates a virtual environment
#   3. Installs all dependencies from requirements.txt
#   4. Creates .env from .env.example if not already present
#   5. Runs the unit test suite (non-integration tests only)
#   6. Prompts user to run ingest and then the bot
# ============================================================

set -e  # Exit immediately on any error

# ── Colours ──────────────────────────────────────────────────
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
RED="\033[0;31m"
CYAN="\033[0;36m"
RESET="\033[0m"

info()    { echo -e "${CYAN}[INFO]${RESET} $1"; }
success() { echo -e "${GREEN}[OK]${RESET}   $1"; }
warn()    { echo -e "${YELLOW}[WARN]${RESET} $1"; }
error()   { echo -e "${RED}[ERROR]${RESET} $1"; exit 1; }

echo ""
echo "============================================================"
echo "   📚  BookExpert RAG — Automated Setup"
echo "============================================================"
echo ""

# ── Step 1: Check Python version ─────────────────────────────
info "Checking Python version..."
PYTHON_CMD=""
for cmd in python3.12 python3.11 python3 python; do
    if command -v "$cmd" &>/dev/null; then
        VERSION=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
        MAJOR=$(echo "$VERSION" | cut -d. -f1)
        MINOR=$(echo "$VERSION" | cut -d. -f2)
        if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 11 ]; then
            PYTHON_CMD="$cmd"
            success "Found Python $VERSION at $(command -v $cmd)"
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    error "Python 3.11 or higher is required but was not found.\nInstall from https://www.python.org/downloads/"
fi

# ── Step 2: Virtual environment ───────────────────────────────
info "Setting up virtual environment..."
if [ ! -d "venv" ]; then
    "$PYTHON_CMD" -m venv venv
    success "Created virtual environment at ./venv"
else
    warn "Virtual environment already exists — skipping creation."
fi

# Activate
if [ -f "venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source venv/bin/activate
    success "Activated venv ($(python --version))"
elif [ -f "venv/Scripts/activate" ]; then
    # Windows Git Bash
    # shellcheck disable=SC1091
    source venv/Scripts/activate
    success "Activated venv (Windows)"
else
    error "Could not activate virtual environment."
fi

# ── Step 3: Install dependencies ─────────────────────────────
info "Installing dependencies from requirements.txt..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
success "All dependencies installed."

# ── Step 4: Environment file ──────────────────────────────────
info "Checking for .env file..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    warn ".env created from template. IMPORTANT: Open .env and add your GEMINI_API_KEY before continuing."
    echo ""
    echo "  Edit .env now:"
    echo "    nano .env          (Linux/macOS)"
    echo "    notepad .env       (Windows)"
    echo ""
    read -p "  Press ENTER once you have added your API key, or Ctrl+C to exit: " _
else
    success ".env already exists."
fi

# ── Step 5: Verify API key is set ────────────────────────────
info "Checking GEMINI_API_KEY..."
# shellcheck disable=SC1091
source .env 2>/dev/null || true
if [ -z "$GEMINI_API_KEY" ] || [ "$GEMINI_API_KEY" = "your_gemini_api_key_here" ]; then
    warn "GEMINI_API_KEY does not appear to be set in .env."
    warn "You will need to set it before running ingest or query steps."
else
    success "GEMINI_API_KEY detected (not shown for security)."
fi

# ── Step 6: Run unit tests ────────────────────────────────────
info "Running unit test suite..."
python -m pytest tests/ -v -q --tb=short 2>&1
success "Unit tests complete."

# ── Step 7: Check data directory ─────────────────────────────
info "Checking /data directory..."
PDF_COUNT=$(find data/ -name "*.pdf" 2>/dev/null | wc -l)
DOC_COUNT=$(find data/ -name "*.docx" -o -name "*.txt" 2>/dev/null | wc -l)
TOTAL=$((PDF_COUNT + DOC_COUNT))
if [ "$TOTAL" -ge 4 ]; then
    success "Found $TOTAL document(s) in /data — ready to ingest."
else
    warn "Only $TOTAL document(s) found. The assignment requires 4–5."
    warn "Run: python generate_docs.py  to create sample documents."
fi

# ── Done ──────────────────────────────────────────────────────
echo ""
echo "============================================================"
echo -e "${GREEN}   ✅  Setup complete!${RESET}"
echo "============================================================"
echo ""
echo "  Next steps:"
echo ""
echo "  1️⃣   Index your documents (run once):"
echo "        python -m src.ingest"
echo ""
echo "  2️⃣   Start the CLI bot:"
echo "        python -m src.main"
echo ""
echo "  3️⃣   (Optional) Start the Streamlit web UI:"
echo "        streamlit run src/main.py"
echo ""
echo "  4️⃣   Run integration tests (needs API key + indexed db):"
echo "        RUN_INTEGRATION_TESTS=true python -m pytest tests/ -v"
echo ""
