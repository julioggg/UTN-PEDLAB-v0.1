#!/usr/bin/env bash
# Merge public bibliographic records within an authorized interactive job.
set -euo pipefail
cd "$(dirname "$0")/.."
JOB="$(printenv SLURM_JOB_ID || true)"
PART="$(printenv SLURM_JOB_PARTITION || true)"
if [[ -z "$JOB" || "$PART" != "interactive" ]]; then
  echo "ERROR: requires an authorized CEDIA interactive allocation." >&2
  exit 2
fi
export PYTHONPATH="$PWD/src"
echo "CEDIA JOB=$JOB GIT=$(git rev-parse --short HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.merge_screening --out reports/master_screening_v0.3
cat reports/master_screening_v0.3/audit.json
wc -l reports/master_screening_v0.3/*.csv
echo "Review report, then stage ONLY reports/master_screening_v0.3/"
