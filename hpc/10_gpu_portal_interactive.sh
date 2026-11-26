#!/usr/bin/env bash
# GPU test inside an already allocated Open OnDemand JupyterLab/desktop GPU session.
set -euo pipefail
cd "$(dirname "$0")/.."
JOB="$(printenv SLURM_JOB_ID || true)"
if [[ -z "$JOB" ]]; then
  echo "ERROR: no SLURM job allocation; start an approved CEDIA GPU app." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
echo "CEDIA GPU portal preflight: SLURM JOB=$JOB, SHA=$(git rev-parse --short HEAD)"
python3 -m pedlab.gpu_smoke --out results/gpu_preflight/portal_gpu_status.json
