#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
ROOT="$PWD/results/utn_document_validation_v1.6"
ZIP="$ROOT/UTN_PEDLAB_FASE34_4_FORMULARIOS_COMPLETADOS_PRIVADO.zip"
mkdir -p "$ROOT"
chmod 700 "$ROOT"
echo "UTN-PEDLAB phase 34 | Git $(git rev-parse --short HEAD)"
if [[ ! -s "$ZIP" ]]; then
    echo "ERROR: upload the private adjudication ZIP through JupyterLab to: $ZIP" >&2
    exit 2
fi
if [[ ! -f "$ROOT/phase33_consensus_private/AUDITORIA_PRELIMINAR_PRIVADA.json" ]]; then
    echo "ERROR: original phase-33 baseline missing; don't regenerate it." >&2
    exit 2
fi
git check-ignore -q "$ZIP" || { echo "STOP: ZIP not gitignored" >&2; exit 3; }
python3 -m unittest discover -s tests -p test_phase34_import_final_adjudication.py -v
python3 -m pedlab.phase34_import_final_adjudication
echo "PUBLIC AGGREGATE TO REVIEW:"
cat reports/utn_entity_reconciliation_v2.2/audit.json
echo "Never stage results/; stage ONLY reviewed aggregate reports."
