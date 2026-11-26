#!/usr/bin/env bash
# Incorporate ONE privately uploaded evidence ZIP into the reproducible PEDLAB analysis.
# No GPU needed. No XLSX/CSV source or row-level reviewer data are sent to GitHub.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ARCHIVE="data/private/human_validation_v0.7/PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip"
if [[ ! -f "$ARCHIVE" ]]; then
  echo "ERROR: Missing uploaded evidence package." >&2
  echo "Upload the ZIP using CEDIA JupyterLab File Browser into:" >&2
  echo "$HOME/UTN-PEDLAB-v0.1/data/private/human_validation_v0.7/" >&2
  echo "Do NOT upload it to GitHub." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
python3 -m unittest discover -s tests -v
python3 -m pedlab.import_adjudication --archive "$ARCHIVE" \
  --report reports/human_validation_v0.7

echo
echo "PUBLIC AGGREGATE REPORT:"
cat reports/human_validation_v0.7/audit.json
echo
echo "SAFE WORKTREE CHECK:"
git status --short
git check-ignore "$ARCHIVE" || {
  echo "CRITICAL: archive is not gitignored. STOP: do not git add files." >&2
  exit 3
}
echo
echo "If the report is accurate, ONLY stage: reports/human_validation_v0.7/"
echo "Never stage data/private/, results/, reviewer CSVs or the source XLSX files."
