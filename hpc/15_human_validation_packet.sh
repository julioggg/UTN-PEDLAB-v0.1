#!/usr/bin/env bash
# Generates a public reproducible sampling manifest and LOCAL PRIVATE reviewer sheets.
# No AI auto-screening, no new internet requests, no CUDA or GPU needed.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z "${SLURM_JOB_ID:-}" || "${SLURM_JOB_PARTITION:-}" != "interactive" ]]; then
  echo "ERROR: requires an authorized CEDIA interactive SLURM allocation." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "CEDIA JOB=$SLURM_JOB_ID GIT=$(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.human_validation_design \
  --seed 20261126 \
  --report reports/human_validation_design_v0.6 \
  --private results/human_validation_v0.6
cat reports/human_validation_design_v0.6/audit.json
echo
echo "PUBLIC reports/human_validation_design_v0.6/ is safe to inspect and upload."
echo "PRIVATE results/human_validation_v0.6/ has abstract text. DO NOT upload or git add."
