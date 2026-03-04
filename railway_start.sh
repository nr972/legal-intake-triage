#!/usr/bin/env bash
set -e

# Start API server in background
uvicorn legal_intake.main:app --host 0.0.0.0 --port "${PORT:-8000}" &

# Start Streamlit frontend
exec streamlit run lit_frontend/app.py \
    --server.port 8501 \
    --server.headless true \
    --browser.gatherUsageStats false
