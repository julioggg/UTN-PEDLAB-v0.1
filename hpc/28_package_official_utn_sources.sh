#!/usr/bin/env bash
# Five unchanged official UTN PDFs shared identically with validator A and B.
# Reuses original PDFs downloaded in phase 22. No Internet, GPU, OCR, or installs.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ROOT="$PWD/results/utn_public_alignment_v1.2"
export PYTHONPATH="$PWD/src:$ROOT/vendor"
echo "UTN-PEDLAB official sources for validators | git $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.package_utn_official_sources_v17
OUT="$HOME/PEDLAB_PARA_DESCARGAR_UTN_FASE27/FUENTES_OFICIALES_UTN_PARA_VALIDADORES.zip"
test -s "$OUT"
ls -lh "$OUT"
echo "SUCCESS: download this ZIP from JupyterLab; send the same original-document ZIP to both validators."
echo "Send each reviewer their own phase-27 review form separately."
