#!/usr/bin/env bash
# Phase 27: generate private human reviewer A/B packages and a private master.
# No GPU; no re-extraction. Never stage raw passages or reviewer CSV files in GitHub.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
ROOT="$PWD/results/utn_public_alignment_v1.2"
for name in pages.jsonl extraction.json link_candidates_lexical.csv link_candidates_e5.csv; do
  if [[ ! -s "$ROOT/$name" ]]; then
    echo "ERROR: missing stage-25/26 local input $ROOT/$name" >&2
    exit 2
  fi
done
echo "Phase 27: private UTN documentary review | Git: $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.prepare_utn_document_review_v16
echo
echo "PUBLIC AGGREGATES:"
cat reports/utn_document_validation_v1.6/audit.json
echo
echo "PRIVATE DOWNLOAD PACKETS:"
ls -lh "$HOME/PEDLAB_PARA_DESCARGAR_UTN_FASE27/"*.zip
echo
git check-ignore results/utn_document_validation_v1.6/MASTER_CANDIDATOS_PRIVADO.csv || {
  echo "STOP: reviewer master not ignored by Git" >&2; exit 3;
}
git status --short
echo "SUCCESS: blank independent reviewer forms ready. No manual validation has been performed."
echo "Send reviewer A only their A ZIP and reviewer B only their B ZIP."
