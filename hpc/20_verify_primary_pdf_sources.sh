#!/usr/bin/env bash
# Verify private primary full-text PDFs and published sample candidate identities
# then publish aggregate-only audit. No CUDA or network access required.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ARCHIVE="data/private/primary_sources_v1.0/PEDLAB_HPC_TRES_PDF_AUDITADOS_PRIVADO_v1.0.zip"
if [[ ! -f "$ARCHIVE" ]]; then
 echo "ERROR: Upload PDF evidence ZIP through CEDIA JupyterLab into:" >&2
 echo "$HOME/UTN-PEDLAB-v0.1/data/private/primary_sources_v1.0/" >&2
 exit 2
fi
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 -m unittest discover -s tests -v
python3 -m pedlab.verify_primary_pdf_sources_v10
cat reports/primary_source_verification_v1.0/audit.json
git status --short
git check-ignore "$ARCHIVE" || {
 echo "CRITICAL: private ZIP is not gitignored. STOP." >&2
 exit 3
}
echo "Publish ONLY reports/primary_source_verification_v1.0/ and no private ZIP/PDF/CSV."
