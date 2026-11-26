#!/usr/bin/env bash
# Prepare a local ZIP containing ONLY the two public UTN image-based PDFs.
# Do not commit or push this ZIP to GitHub.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ROOT="$PWD/results/utn_public_alignment_v1.2"
export PYTHONPATH="$PWD/src:$ROOT/vendor"
python3 -m pedlab.export_scanned_public_utn_pdfs_v14
ZIP="$ROOT/UTN_PEDLAB_2_PDF_ESCANEADOS_PARA_OCR.zip"
git check-ignore "$ZIP" || {
    echo "STOP: OCR transfer ZIP is not ignored by git." >&2
    exit 3
}
ls -lh "$ZIP"
echo "ZIP remains local. In JupyterLab, download it and attach it directly to the conversation for OCR."
