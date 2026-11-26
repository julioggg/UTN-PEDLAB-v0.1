#!/usr/bin/env bash
# UTN-PEDLAB phase 33: CPU-only. Public code; input/output remain private.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"

ROOT="$PWD/results/utn_document_validation_v1.6"
mkdir -p "$ROOT/phase33_review_import_private"
chmod 700 "$ROOT/phase33_review_import_private"

echo "UTN-PEDLAB phase 33 | Git $(git rev-parse --short HEAD)"
echo "PRIVATE REVIEW IMPORT DIRECTORY:"
echo "$ROOT/phase33_review_import_private"

for name in FASE32_REVISOR_A_39_CASOS_COMPLETADO.csv FASE32_REVISOR_B_39_CASOS_PRIVADO.csv; do
    if [[ ! -s "$ROOT/phase33_review_import_private/$name" ]]; then
        echo "MISSING: $ROOT/phase33_review_import_private/$name" >&2
        echo "Upload the two completed phase-32 CSV files here using JupyterLab." >&2
        exit 2
    fi
done

python3 -m unittest discover -s tests -p "test_phase33_entity_reconciliation.py" -v
python3 -m pedlab.phase33_entity_reconciliation

for path in "$ROOT/phase33_review_import_private" "$ROOT/phase33_consensus_private"; do
    git check-ignore -q "$path/" || {
        echo "STOP: private folder is not gitignored: $path" >&2
        exit 3
    }
done
echo "SUCCESS: private reconciliation packet ready; no public case records."
echo "Do NOT git add results/, source excerpts, review forms, or adjudicator notes."
