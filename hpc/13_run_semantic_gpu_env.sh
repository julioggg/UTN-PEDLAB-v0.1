#!/usr/bin/env bash
# Execute OpenAlex multilingual E5 only after a private CUDA environment passes GPU smoke.
set -euo pipefail
cd "$(dirname "$0")/.."
JOB="$(printenv SLURM_JOB_ID || true)"
if [[ -z "$JOB" ]]; then
  echo "ERROR: not inside an allocated SLURM job." >&2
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
  echo "ERROR: private CUDA environment missing; first run hpc/12_prepare_gpu_env.sh install." >&2
  exit 2
fi
if [[ ! -f data/raw/openalex_pilot.jsonl || ! -f data/raw/openalex_targeted_v0.2.jsonl ]]; then
  echo "ERROR: OpenAlex raw local inputs missing; do not substitute GitHub reports." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
export HF_HOME="$BASE/huggingface"
export TOKENIZERS_PARALLELISM=false
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
mkdir -p "$HF_HOME"
echo "Hugging Face model cache: $HF_HOME (requires quota and network access)"
df -h "$HF_HOME" || true
"$PY" -m pedlab.gpu_smoke --out "results/gpu_preflight/semantic_before_$JOB.json"
echo "CUDA passed; starting multilingual-e5-base semantic triage."
echo "The public Hugging Face encoder may be downloaded into your private cache."
"$PY" -m pedlab.semantic_gpu \
  --model intfloat/multilingual-e5-base \
  --batch 8 \
  --expected-works 381 \
  --out results/semantic_v0.4 \
  --report reports/semantic_triage_v0.4
echo "SUCCESS: semantic triage. Review the aggregate report before Git commit."
echo "Never stage results/, data/raw/, model weights, or HF_HOME."
