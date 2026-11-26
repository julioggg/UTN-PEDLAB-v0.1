#!/usr/bin/env bash
# Token-aware E5 analysis with a pinned model revision in a real CEDIA MIG GPU allocation.
set -euo pipefail
cd "$(dirname "$0")/.."
JOB="$(printenv SLURM_JOB_ID || true)"
if [[ -z "$JOB" ]]; then
  echo "ERROR: requires an allocated SLURM GPU job." >&2
  exit 2
fi
CUSTOM="$(printenv PEDLAB_ENV_BASE || true)"
if [[ -n "$CUSTOM" ]]; then
  BASE="$CUSTOM"
elif [[ -d "/work/$USER/utn-pedlab-gpu" ]]; then
  BASE="/work/$USER/utn-pedlab-gpu"
else
  BASE="$HOME/.local/share/utn-pedlab-gpu"
fi
PY="$BASE/venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "ERROR: CUDA environment missing. Configure the private environment first." >&2
  exit 2
fi
if [[ ! -f data/raw/openalex_pilot.jsonl || ! -f data/raw/openalex_targeted_v0.2.jsonl ]]; then
  echo "ERROR: raw OpenAlex corpus is absent; only use locally checksummed inputs." >&2
  exit 2
fi
if [[ ! -f reports/semantic_triage_v0.4/audit.json ]]; then
  echo "ERROR: v0.4 baseline report required for rank comparison." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
export HF_HOME="$BASE/huggingface"
export TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=1
echo "CEDIA JOB=$JOB Git SHA=$(git rev-parse HEAD)"
echo "Comparing pinned E5 against earlier UNVALIDATED semantic queue."
"$PY" -m unittest discover -s tests -v
"$PY" -m pedlab.gpu_smoke --out "results/gpu_preflight/chunked_before_$JOB.json"
"$PY" -m pedlab.semantic_chunked_gpu \
  --model intfloat/multilingual-e5-base \
  --revision d128750597153bb5987e10b1c3493a34e5a4502a \
  --expected-works 381 \
  --batch 8 \
  --out results/semantic_chunked_v0.5 \
  --report reports/semantic_chunked_v0.5
echo "SUCCESS: Full abstract-window coverage for long inputs, no auto-screening."
echo "Review audit in reports/semantic_chunked_v0.5. Do not git add results/, data/raw/ or model cache."
