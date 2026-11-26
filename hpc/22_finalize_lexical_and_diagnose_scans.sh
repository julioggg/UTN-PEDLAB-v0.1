#!/usr/bin/env bash
# Fix the already-computed lexical audit printing error and diagnose two image-only PDF sources.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ROOT="$PWD/results/utn_public_alignment_v1.2"
export PYTHONPATH="$PWD/src:$ROOT/vendor"
echo "Phase 22 recovery | git $(git rev-parse --short HEAD)"
test -s "$ROOT/pages.jsonl"
python3 -m unittest discover -s tests -v
python3 -m pedlab.public_utn_alignment_v12 lexical --k 5
python3 -m pedlab.diagnose_public_utn_pdfs_v13
echo
cat reports/utn_public_alignment_v1.2/audit_lexical.json
echo
git check-ignore "$ROOT/pages.jsonl"
git check-ignore "$ROOT/scan_diagnostics.json"
git status --short
echo "SUCCESS: lexical retrieval completed; 2026 model OCR status requires source review."
