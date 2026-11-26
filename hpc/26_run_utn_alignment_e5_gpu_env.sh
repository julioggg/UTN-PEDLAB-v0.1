#!/usr/bin/env bash
# Reuse existing private CEDIA Torch/CUDA env, never install on the system Python.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
ROOT="$PWD/results/utn_public_alignment_v1.2"
[[ -s "$ROOT/pages.jsonl" ]] || { echo "ERROR: phase 25 page index missing" >&2; exit 2; }
JOB="$(printenv SLURM_JOB_ID || true)"
[[ -n "$JOB" ]] || { echo "ERROR: no authorized SLURM allocation; use CEDIA GPU JupyterLab/terminal" >&2; exit 2; }
CUSTOM="$(printenv PEDLAB_ENV_BASE || true)"
if [[ -n "$CUSTOM" ]]; then
  BASE="$CUSTOM"
elif [[ -x "/work/$USER/utn-pedlab-gpu/venv/bin/python" ]]; then
  BASE="/work/$USER/utn-pedlab-gpu"
else
  BASE="$HOME/.local/share/utn-pedlab-gpu"
fi
PY="$BASE/venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "ERROR: no private CUDA Python environment at $PY" >&2
  echo "Read-only diagnostics: bash hpc/11_gpu_allocation_probe.sh" >&2
  echo "Private env check: bash hpc/12_prepare_gpu_env.sh check" >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
export HF_HOME="$BASE/huggingface"
export TOKENIZERS_PARALLELISM=false
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
echo "CEDIA public UTN E5 | git $(git rev-parse --short HEAD) | SLURM job $JOB"
echo "Private interpreter: $PY"
"$PY" - <<'PY'
import importlib
import sys
print("Python:",sys.version.split()[0])
for name in ("torch","numpy","transformers","sentence_transformers"):
    try:
        module=importlib.import_module(name)
        print(name+":",getattr(module,"__version__","installed"))
    except Exception as exc:
        raise SystemExit("ERROR: "+name+" unavailable/incompatible in private venv: "+str(exc))
import torch
if not torch.cuda.is_available():
    raise SystemExit("ERROR: torch is available but no CUDA/MIG device is visible. Request a GPU allocation.")
print("CUDA GPU:",torch.cuda.get_device_name(0))
PY
"$PY" -m pedlab.public_utn_alignment_v12 lexical --k 5
"$PY" -m pedlab.public_utn_alignment_v12 e5 --batch 4 --k 5
echo
cat reports/utn_public_alignment_v1.2/audit_e5.json
git check-ignore "$ROOT/pages.jsonl" || {
 echo "CRITICAL: source text is not ignored by Git" >&2; exit 3;
}
echo "SUCCESS: E5 retrieval only, NOT human-verified alignment."
echo "PRIVATE candidate rows: $ROOT/link_candidates_e5.csv"
echo "PUBLIC aggregate: reports/utn_public_alignment_v1.2/audit_e5.json"
