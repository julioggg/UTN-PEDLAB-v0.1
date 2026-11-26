#!/usr/bin/env bash
# UTN-PEDLAB phase 29: SHA256-verified import of 199 independent review/adjudication cases.
# 92 are adjudicated; 107 are preliminary reviewer agreements, NOT final.
# CPU only. No PDF or OCR reprocessing. No upload of individual labels to GitHub.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
DIR="$PWD/results/utn_document_validation_v1.6"
INPUT="$DIR/UTN_PEDLAB_ADJUDICACION_199_IMPORTAR_CEDIA_v1.9.zip"
MASTER="$DIR/MASTER_CANDIDATOS_PRIVADO.csv"
test -s "$INPUT" || {
  echo "ERROR: Upload the provided v1.9 private ZIP into $DIR via JupyterLab." >&2
  exit 2
}
test -s "$MASTER" || {
  echo "ERROR: Private phase-27 master missing. Do NOT replace it with a fabricated CSV." >&2
  exit 2
}
echo "UTN-PEDLAB source-matched review adjudication | Git $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.import_utn_adjudication_v19
echo
echo "PUBLIC AGGREGATE REPORT:"
cat reports/utn_document_validation_v1.9/audit.json
echo
git check-ignore "$INPUT" || { echo "CRITICAL: source data ZIP is not gitignored" >&2; exit 3; }
git check-ignore "$MASTER" || { echo "CRITICAL: source case master is not gitignored" >&2; exit 3; }
git check-ignore "$DIR/ADJUDICACION_199_IMPORTADA_PRIVADA.csv" || {
  echo "CRITICAL: row-level adjudication is not gitignored" >&2
  exit 3
}
git status --short
echo "SUCCESS: 92 final individual adjudications and 107 preliminary agreements kept separate."
echo "Review and stage ONLY reports/utn_document_validation_v1.9/ after checking the aggregate."
