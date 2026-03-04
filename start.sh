#!/usr/bin/env bash
set -e

# Legal Intake & Triage System — One-command startup
# Usage: ./start.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

API_PORT=${API_PORT:-8000}
FRONTEND_PORT=${FRONTEND_PORT:-8501}

cleanup() {
    echo ""
    echo "Shutting down services..."
    [ -n "$API_PID" ] && kill "$API_PID" 2>/dev/null
    [ -n "$FRONTEND_PID" ] && kill "$FRONTEND_PID" 2>/dev/null
    wait 2>/dev/null
    echo "Done."
}
trap cleanup EXIT INT TERM

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "ERROR: Python 3 is required but not installed."
    echo "Install it from https://www.python.org/downloads/"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Using Python $PYTHON_VERSION"

# Set up virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

# Install dependencies (only if needed)
if ! python -c "import fastapi" 2>/dev/null; then
    echo "Installing dependencies (first run)..."
    pip install -e ".[dev]" --quiet
fi

# Start API server
echo "Starting API server on port $API_PORT..."
uvicorn legal_intake.main:app --host 0.0.0.0 --port "$API_PORT" &
API_PID=$!

# Wait for API to be ready
echo "Waiting for API server..."
for i in $(seq 1 30); do
    if curl -s "http://localhost:$API_PORT/api/health" >/dev/null 2>&1; then
        echo "API server is ready."
        break
    fi
    sleep 1
done

# Start Streamlit frontend
echo "Starting frontend on port $FRONTEND_PORT..."
streamlit run lit_frontend/app.py \
    --server.port "$FRONTEND_PORT" \
    --server.headless true \
    --browser.gatherUsageStats false &
FRONTEND_PID=$!

# Open browser
sleep 2
URL="http://localhost:$FRONTEND_PORT"
echo ""
echo "============================================"
echo "  Legal Intake & Triage System is running!"
echo "  Frontend: $URL"
echo "  API docs: http://localhost:$API_PORT/docs"
echo "  Press Ctrl+C to stop"
echo "============================================"
echo ""

# Try to open browser
if command -v open &>/dev/null; then
    open "$URL"
elif command -v xdg-open &>/dev/null; then
    xdg-open "$URL"
fi

# Wait for processes
wait
