#!/usr/bin/env bash
# Stage 21: check 23 private user PDFs, 28 candidate IDs, 16 extracted descriptive rows
# and 27 method alerts. Produces ONLY aggregate report safe for GitHub.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ZIP="data/private/primary_sources_v1.1/UTN_PEDLAB_HPC_EVIDENCIA_23_PDF_v1.1.zip"
if [[ ! -f "$ZIP" ]]; then
  echo "ERROR: Upload the source ZIP through CEDIA JupyterLab File Browser to:" >&2
  echo "$HOME/UTN-PEDLAB-v0.1/data/private/primary_sources_v1.1/" >&2
  echo "Do not extract/source-copy article PDFs into GitHub." >&2
  exit 2
fi
if [[ ! -f data/private/evidence_extraction_v0.9/PEDLAB_HPC_EXTRACCION_COMPLETADA_PRIVADA_v0.9.zip ]]; then
  echo "ERROR: private v0.9 baseline extraction ZIP missing; cannot verify article identities." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "Stage 21 | git $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.verify_all_pdf_sources_v11
echo
cat reports/primary_source_verification_v1.1/audit.json
echo
echo "PRIVATE INPUT CHECK:"
git check-ignore "$ZIP" || {
  echo "CRITICAL: ZIP not in .gitignore, STOP!" >&2
  exit 3
}
git status --short
echo
echo "After SUCCESS, stage ONLY reports/primary_source_verification_v1.1/"
echo "NEVER stage data/private, PDFs, individual outcome CSVs, or the private Excel"
