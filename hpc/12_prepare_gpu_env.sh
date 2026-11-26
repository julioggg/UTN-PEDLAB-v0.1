#!/usr/bin/env bash
# Prepare a PRIVATE user-owned PyTorch CUDA 12.1 environment for CEDIA A100 MIG.
# Modes: check (read-only) / install (explicit network & disk use).
# Never install into shared system Python.
set -euo pipefail
cd "$(dirname "$0")/.."

MODE="check"
if [[ $# -gt 0 ]]; then MODE="$1"; fi
if [[ "$MODE" != "check" && "$MODE" != "install" ]]; then
  echo "Usage: bash hpc/12_prepare_gpu_env.sh [check|install]" >&2
  exit 2
fi

JOB="$(printenv SLURM_JOB_ID || true)"
if [[ -z "$JOB" ]]; then
  echo "ERROR: start an authorized GPU SLURM session before using this workflow." >&2
  exit 2
fi

CUSTOM="$(printenv PEDLAB_ENV_BASE || true)"
if [[ -n "$CUSTOM" ]]; then
  BASE="$CUSTOM"
elif [[ -d "/work/$USER" && -w "/work/$USER" ]]; then
  BASE="/work/$USER/utn-pedlab-gpu"
else
  BASE="$HOME/.local/share/utn-pedlab-gpu"
fi

echo "=== CEDIA UTN-PEDLAB CUDA environment ==="
echo "Allocated SLURM job: $JOB"
echo "Interpreter: $(command -v python3)"
echo "Python version: $(python3 --version)"
echo "Private environment base: $BASE"
echo "Note: df free space is NOT the same as your USER QUOTA."
if [[ -d "$BASE" ]]; then
  df -h "$BASE" || true
else
  df -h "$HOME" || true
fi
if command -v quota >/dev/null 2>&1; then
  echo "User quota (if configured):"
  quota -s 2>&1 || true
fi
echo "Available pip: "
python3 -m pip --version || true
echo "Venv module: "
python3 -m venv --help >/dev/null 2>&1 && echo "venv module available" || echo "venv module unavailable"

if [[ "$MODE" == "check" ]]; then
  echo "CHECK ONLY: no files, packages or model caches were created."
  echo "For installation only if YOUR QUOTA permits at least ~12 GiB:"
  echo "bash hpc/12_prepare_gpu_env.sh install"
  exit 0
fi

if [[ "$BASE" == "/" || "$BASE" == "/usr" || "$BASE" == "/usr/local" || "$BASE" == "/opt" ]]; then
  echo "ERROR: refusing system location $BASE" >&2
  exit 2
fi
case "$BASE" in
  "$HOME"/*|"/work/$USER"/*) ;;
  *)
    echo "ERROR: refusing environment path outside your HOME or /work USER space." >&2
    exit 2
    ;;
esac

mkdir -p "$BASE"
if [[ ! -w "$BASE" ]]; then
  echo "ERROR: environment destination not writable." >&2
  exit 2
fi
FREE_KB="$(df -Pk "$BASE" | awk 'NR==2 {print $4}')"
# A conservative free-space check; quotas may impose stricter limits.
if [[ ! "$FREE_KB" =~ ^[0-9]+$ ]] || (( FREE_KB < 12582912 )); then
  echo "ERROR: under 12 GiB filesystem free. Choose a larger authorized workspace with PEDLAB_ENV_BASE." >&2
  exit 3
fi
echo "WARNING: check your real USER QUOTA before proceeding, even if df reports free space."
echo "Installing NVIDIA/CUDA Torch only into your private virtual environment."
export PIP_NO_CACHE_DIR=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
python3 -m venv "$BASE/venv"
PY="$BASE/venv/bin/python"
# PyTorch's CUDA index alone does NOT contain all Python build/dependency wheels.
# First resolve generic dependencies using normal PyPI, as pip 26 rejected
# some metadata mirrors and could not locate flit_core in the CUDA-only index.
"$PY" -m pip install --no-cache-dir --only-binary=:all: \
  --index-url https://pypi.org/simple \
  "numpy<2" "Jinja2>=3.1,<4" "typing-extensions>=4.8,<5" \
  "filelock" "fsspec" "networkx" "sympy==1.13.1" "flit-core>=3.11,<4"

# Pin the precise CUDA build, rather than letting PyPI select a CPU build
# or a newer CUDA release that may require a newer NVIDIA driver.
"$PY" -m pip install --no-cache-dir --only-binary=:all: \
  --index-url https://pypi.org/simple \
  --extra-index-url https://download.pytorch.org/whl/cu121 \
  "torch==2.5.1+cu121"

# Other libraries come from PyPI, not from the CUDA-only PyTorch index.
"$PY" -m pip install --no-cache-dir --only-binary=:all: \
  --index-url https://pypi.org/simple \
  "numpy<2" "transformers==4.48.3" "sentence-transformers==3.4.1"
"$PY" -m pip check
export PYTHONPATH="$PWD/src"
export HF_HOME="$BASE/huggingface"
mkdir -p "$HF_HOME"
echo "Checking the GPU using the new private interpreter."
"$PY" -m pedlab.gpu_smoke --out "results/gpu_preflight/gpu_venv_$JOB.json"
echo "SUCCESS: private PyTorch CUDA environment is operational."
echo "For semantic embeddings: bash hpc/13_run_semantic_gpu_env.sh"
