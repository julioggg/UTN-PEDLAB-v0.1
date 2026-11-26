#!/usr/bin/env bash
# Stage 18: No GPU and no external web services required.
# Uses unchanged SHA256-verified private ZIP from stage 17.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ARCHIVE="data/private/human_validation_v0.7/PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip"
if [[ ! -f "$ARCHIVE" ]]; then
    echo "ERROR: Original validated private ZIP missing. Do not download from GitHub." >&2
    exit 2
fi
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "UTN-PEDLAB Stage 18 | commit $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.prepare_evidence_extraction
echo
cat reports/evidence_extraction_design_v0.8/audit.json
echo
ls -lh "$HOME/PEDLAB_FASE18_PARA_DESCARGAR"/*.zip
echo "IMPORTANT: the 28 candidate workbook contains EMPTY empirical methods and effect fields."
echo "Download PRIVATE ZIP using JupyterLab File Browser, NOT GitHub."
echo "If expected results look correct, ONLY commit reports/evidence_extraction_design_v0.8/"
