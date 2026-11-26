#!/usr/bin/env bash
# Phase 31: source-matched final adjudication of all 199 UTN documentary cases.
# CPU only, no OCR, no GPU, no re-download. Never publish individual reviews.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
ROOT="$PWD/results/utn_document_validation_v1.6"
for file in \
    UTN_PEDLAB_FASE31_107_DECISIONES_FINALES_PRIVADO.zip \
    UTN_PEDLAB_ADJUDICACION_199_IMPORTAR_CEDIA_v1.9.zip \
    MASTER_CANDIDATOS_PRIVADO.csv
do
    if [[ ! -s "$ROOT/$file" ]]; then
        echo "ERROR: missing private phase-31/29/27 file: $ROOT/$file" >&2
        exit 2
    fi
done
echo "UTN-PEDLAB phase 31 | Git $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.import_utn_final_107_v21
echo
echo "PUBLIC AGGREGATE ONLY:"
cat reports/utn_document_validation_v2.1/audit.json
echo
for f in \
 "$ROOT/UTN_PEDLAB_FASE31_107_DECISIONES_FINALES_PRIVADO.zip" \
 "$ROOT/ADJUDICACION_FINAL_199_PRIVADO.csv"
do
  git check-ignore "$f" || { echo "STOP: private file not gitignored: $f" >&2; exit 3; }
done
git status --short
echo "SUCCESS: all 199 documentary case-level decisions recorded."
echo "NOTE: 41 OCR case excerpts are not separately certified as literal quotations."
echo "NOTE: Policy-action-indicator chains and institution-wide teaching effects remain unproven."
echo "Stage ONLY reports/utn_document_validation_v2.1/ after checking its aggregate content."
