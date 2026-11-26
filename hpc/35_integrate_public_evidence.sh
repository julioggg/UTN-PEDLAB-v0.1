#!/usr/bin/env bash
# Phase 35: CPU-only integration of previously published aggregate reports.
# No PDFs, private CSVs, GPU, network access or downloads required.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

echo "UTN-PEDLAB phase 35 | Git $(git rev-parse --short HEAD)"
echo "Running 11 validation tests with public aggregate reports..."
python3 -m unittest discover -s tests -p "test_integrate_public_evidence_v35.py" -v
python3 -m pedlab.integrate_public_evidence_v35

OUTPUT="$PWD/reports/integrated_evidence_v0.1"
echo
echo "=== PUBLIC OUTPUT TO REVIEW ==="
find "$OUTPUT" -maxdepth 1 -type f -printf '%f\n' | sort
echo
echo "=== MANUSCRIPT READINESS GATES ==="
python3 - "$OUTPUT/audit.json" <<'PY'
import json, sys
a = json.load(open(sys.argv[1], encoding="utf-8"))
for key, value in a["methodological_gates"].items():
    print(f"{key}: {value}")
PY
echo
echo "NOTE: no files are committed/pushed by this script."
echo "After confirming privacy, stage ONLY reports/integrated_evidence_v0.1/."
