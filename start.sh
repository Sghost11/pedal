#!/bin/bash
# start.sh - Iniciar Pedalera Bot

cd "$(dirname "$0")"
source venv/bin/activate
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
python bot/main.py
