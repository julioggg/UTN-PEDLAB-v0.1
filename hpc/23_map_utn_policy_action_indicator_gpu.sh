#!/usr/bin/env bash
# Must run under an allocated CEDIA GPU/MIG resource with the established E5 environment.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
export TOKENIZERS_PARALLELISM=false
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
if [[ ! -s results/utn_public_alignment_v1.2/pages.jsonl ]]; then
    echo "ERROR: Complete CPU collection/extraction first (hpc/22)." >&2
    exit 2
fi
python3 - <<'PY'
import torch
if not torch.cuda.is_available():
    raise SystemExit("CUDA/MIG unavailable. Request authorized allocation; no CPU fallback.")
print("CUDA visible:",torch.cuda.get_device_name(0))
PY
python3 -m pedlab.public_utn_alignment_v12 e5 --batch 8 --k 5
echo
cat reports/utn_public_alignment_v1.2/audit_e5.json
echo
echo "PRIVATE queue: results/utn_public_alignment_v1.2/link_candidates_e5.csv"
echo "PUBLIC safe aggregate: reports/utn_public_alignment_v1.2/"
