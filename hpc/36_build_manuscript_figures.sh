#!/usr/bin/env bash
# Phase 36: manuscript-ready vector figures, public aggregates only.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

echo "UTN-PEDLAB phase 36 | Git $(git rev-parse --short HEAD)"
echo "Checking published numeric phase-35 scenario contrasts..."
python3 -m unittest discover -s tests -p "test_integrate_public_evidence_v35.py" -v
python3 -m unittest discover -s tests -p "test_publication_figures_v36.py" -v

echo "Creating vector figures and data tables"
python3 -m pedlab.publication_figures_v36

DIR="$PWD/reports/manuscript_figures_v0.1"
echo "=== ALL PUBLIC FIGURE ARTIFACTS ==="
ls -lh "$DIR"
echo "=== CHECK FOR UNEXPECTED PRIVATE IDS ==="
if grep -E 'UTN-[a-f0-9]{18}' "$DIR"/*; then
    echo "ERROR: private case ID found" >&2
    exit 3
fi
echo "=== VERIFY GIT STATUS ==="
git status --short
echo "Do not git add private results/. Review figures/captions before committing."
