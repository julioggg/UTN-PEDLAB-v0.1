#!/usr/bin/env bash
# CPU-intensive exploratory scenarios; only inside an ALLOCATED interactive CEDIA job.
set -euo pipefail
cd "$(dirname "$0")/.."
JOB="$(printenv SLURM_JOB_ID || true)"
PART="$(printenv SLURM_JOB_PARTITION || true)"
if [[ -z "$JOB" || "$PART" != "interactive" ]]; then
    echo "ERROR: authorized interactive SLURM allocation required." >&2
    exit 2
fi
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
SCENARIOS="${SCENARIOS:-1024}"
REPLICATES="${REPLICATES:-32}"
WORKERS="${WORKERS:-28}"
OUT="results/robust_v0.4"
mkdir -p "$OUT"
echo "SLURM JOB=$JOB, Git commit=$(git rev-parse HEAD)"
echo "PLAN: $SCENARIOS scenarios x $REPLICATES replicates x 5 policies, $WORKERS requested workers"
echo "All intervention effect-size coefficients are HYPOTHETICAL."
python3 -m unittest discover -s tests -v
python3 -m pedlab.resource_probe --out "$OUT/hardware_probe.json"
python3 -m pedlab.robust_policies \
  --config configs/pilot.json --scenarios "$SCENARIOS" --replicates "$REPLICATES" \
  --workers "$WORKERS" --seed 20261126 --out "$OUT"
python3 -m pedlab.export_robust --source "$OUT" --out reports/hpc_robustness_v0.4
echo "SUCCESS: HPC robustness and allowlisted report generated."
echo "Review reports/hpc_robustness_v0.4/; hardware probe retained locally in $OUT"
