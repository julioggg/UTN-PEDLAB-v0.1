#!/usr/bin/env bash
# Read-only scientific sensitivity diagnostics from exported synthetic scenarios.
set -euo pipefail
cd "$(dirname "$0")/.."
JOB="$(printenv SLURM_JOB_ID || true)"
PART="$(printenv SLURM_JOB_PARTITION || true)"
if [[ -z "$JOB" || "$PART" != "interactive" ]]; then
    echo "ERROR: requires authorized CEDIA interactive allocation." >&2
    exit 2
fi
export PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "CEDIA SLURM ID=$JOB GIT=$(git rev-parse HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.decision_audit \
  --source reports/hpc_robustness_v0.4 \
  --out reports/decision_audit_v0.5 \
  --workers 8 \
  --seed 20261126
cat reports/decision_audit_v0.5/audit.json
echo "Review reports/decision_audit_v0.5 before git push."
