#!/usr/bin/env bash
set -e

echo "=========================================================="
echo "         AgroIntel Production System Bootstrap           "
echo "=========================================================="

if [ "$1" == "--docker" ]; then
    echo "[+] Launching full container stack with Docker Compose..."
    docker-compose -f AgroIntel/docker-compose.yml up --build -d
    echo "[✓] Services started successfully:"
    echo "    - API Gateway:        http://localhost:8000/docs"
    echo "    - Streamlit Dashboard: http://localhost:8501"
    echo "    - React 18 Web UI:    http://localhost:3000"
    exit 0
fi

echo "[+] Step 1: Running Automated Test Suite..."
python -m pytest --rootdir=AgroIntel AgroIntel/tests/ -v

echo "[+] Step 2: Starting FastAPI Background Service on port 8000..."
uvicorn AgroIntel.src.api.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!

echo "[+] Step 3: Starting Streamlit Research Dashboard on port 8501..."
streamlit run AgroIntel/frontend/app.py --server.port 8501 --server.headless true &
STREAMLIT_PID=$!

trap "kill $API_PID $STREAMLIT_PID" EXIT

echo "=========================================================="
echo "   AgroIntel System is LIVE and ready for research!     "
echo "   - API Swagger Docs:   http://localhost:8000/docs      "
echo "   - Research Dashboard: http://localhost:8501           "
echo "=========================================================="
wait
