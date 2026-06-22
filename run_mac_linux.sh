#!/bin/bash
echo "============================================"
echo "  NewsFlash - Live Google News App"
echo "============================================"
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt
echo ""
echo "Starting server..."
echo "Open your browser at: http://localhost:5000"
echo "Press Ctrl+C to stop."
echo ""
python app.py
