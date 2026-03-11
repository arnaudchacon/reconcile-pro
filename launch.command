#!/bin/bash
# ReconcilePro — double-click this file in Finder to launch the app
cd "$(dirname "$0")"

# Use Homebrew Python 3.11 (has all required packages)
PYTHON=/opt/homebrew/bin/python3.11

echo "============================================"
echo "  ReconcilePro — Bank Reconciliation Tool  "
echo "============================================"
echo ""
echo "Starting app... your browser will open automatically."
echo "Press Ctrl+C in this window to stop the server."
echo ""

$PYTHON -m streamlit run app.py
