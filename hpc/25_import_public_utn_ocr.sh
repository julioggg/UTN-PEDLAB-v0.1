#!/usr/bin/env bash
# Phase 25: validate exact OCR source hash + merge unverified 37 pages; rerun lexical retrieval.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ROOT="$PWD/results/utn_public_alignment_v1.2"
OCR="$ROOT/UTN_PEDLAB_OCR_37_PAGINAS_PARA_CEDIA_v1.5.zip"
export PYTHONPATH="$PWD/src:$ROOT/vendor"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
test -f "$OCR" || { echo "ERROR: Upload private OCR ZIP to $ROOT via JupyterLab" >&2; exit 2; }
echo "UTN–PEDLAB phase-25 OCR import; Git SHA $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.import_public_utn_ocr_v15
python3 -m pedlab.public_utn_alignment_v12 lexical --k 5
cat reports/utn_public_alignment_v1.2/audit_ocr_v1.5.json
cat reports/utn_public_alignment_v1.2/audit_lexical.json
git check-ignore "$OCR" || { echo "STOP: OCR ZIP not ignored" >&2; exit 3; }
git check-ignore "$ROOT/pages.jsonl" || { echo "STOP: OCR text not ignored" >&2; exit 3; }
git status --short
echo "SUCCESS: OCR indexed, but no passages or institutional links have been human validated"
