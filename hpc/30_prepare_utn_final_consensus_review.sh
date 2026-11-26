#!/usr/bin/env bash
# UTN-PEDLAB phase 30: 107 preliminary agreements require human final source verification.
# CPU only. Do not create final labels automatically or upload reviewer data to GitHub.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
ROOT="$PWD/results/utn_document_validation_v1.6"
test -s "$ROOT/UTN_PEDLAB_ADJUDICACION_199_IMPORTAR_CEDIA_v1.9.zip" || {
    echo "ERROR: private phase-29 ZIP absent" >&2
    exit 2
}
test -s "$ROOT/MASTER_CANDIDATOS_PRIVADO.csv" || {
    echo "ERROR: verified phase-27 private master absent" >&2
    exit 2
}
echo "UTN–PEDLAB 107 consensus verification | $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.prepare_utn_final_consensus_review_v20
echo
cat reports/utn_document_validation_v2.0/audit.json
echo
ls -lh "$HOME/PEDLAB_PARA_DESCARGAR_UTN_FASE30/UTN_PEDLAB_107_ACUERDOS_PENDIENTES_VERIFICACION_FINAL.zip"
echo
git check-ignore "$ROOT/ADJUDICACION_199_IMPORTADA_PRIVADA.csv" || {
    echo "STOP: private decisions not ignored!" >&2
    exit 3
}
git status --short
echo "SUCCESS: verification packet has BLANK final decisions. Share it privately with an adjudicator."
