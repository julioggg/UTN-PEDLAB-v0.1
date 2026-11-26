#!/usr/bin/env bash
# UTN-PEDLAB phase 22: public-only official PDFs, CPU baseline and source audit.
# No GPU needed. No fake institutional implementation claims.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "UTN PUBLIC DOCUMENT STUDY: $(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.public_utn_alignment_v12 collect
python3 -m pedlab.public_utn_alignment_v12 extract
python3 -m pedlab.public_utn_alignment_v12 lexical --k 5
echo
cat reports/utn_public_alignment_v1.2/audit_lexical.json
echo
git status --short
git check-ignore results/utn_public_alignment_v1.2/inventory.json || {
    echo "CRITICAL: raw study material is not gitignored, stop." >&2
    exit 3
}
echo "The output CSV queue is in results/ and NOT for GitHub."
echo "No policy/action/indicator relation is considered verified until human review."
