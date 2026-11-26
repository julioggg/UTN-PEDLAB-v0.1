#!/usr/bin/env bash
# Imports user-annotated 28+62+22 evidence CSVs through a checksummed, private ZIP.
# No GPU or new model downloads. No row-level data leave the ignored private folder.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
PRIVATE="data/private/evidence_extraction_v0.9/PEDLAB_HPC_EXTRACCION_COMPLETADA_PRIVADA_v0.9.zip"
if [[ ! -f "$PRIVATE" ]]; then
  echo "ERROR: Upload the exact stage-v0.9 private ZIP from JupyterLab into:" >&2
  echo "$HOME/UTN-PEDLAB-v0.1/data/private/evidence_extraction_v0.9/" >&2
  exit 2
fi
if [[ ! -f data/private/human_validation_v0.7/PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip ]]; then
  echo "ERROR: Original adjudication evidence v0.7 is missing. Do not infer baseline labels." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 -m unittest discover -s tests -v
python3 -m pedlab.import_extraction_v09
echo
cat reports/evidence_extraction_import_v0.9/audit.json
echo
git status --short
git check-ignore "$PRIVATE" || {
  echo "CRITICAL: input ZIP is not ignored by Git. STOP." >&2
  exit 3
}
echo "If the audit is correct, ONLY commit reports/evidence_extraction_import_v0.9/"
echo "Do not git add -A or stage any data/private/, results/, ZIP or article PDF."
