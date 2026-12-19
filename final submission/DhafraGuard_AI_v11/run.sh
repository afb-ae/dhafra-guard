#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_CORETYPE=ARMV8
mkdir -p logs
if [ -L .venv ] || [ ! -x .venv/bin/python ]; then echo 'Run install.sh first'; exit 1; fi
.venv/bin/python -u app.py 2>&1 | tee logs/application.log
