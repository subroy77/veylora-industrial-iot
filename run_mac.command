#!/bin/bash
set -e
cd "$(dirname "$0")"
PYTHON_BIN="python3"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "Python 3 is not installed. Install Python 3.9+ and retry."
  read -r -p "Press Enter to close..."
  exit 1
fi
"$PYTHON_BIN" -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
