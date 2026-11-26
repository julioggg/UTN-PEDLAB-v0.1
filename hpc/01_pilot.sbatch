#!/bin/bash
#SBATCH --job-name=utn_pedlab_pilot
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=pedlab_pilot_%j.out
#SBATCH --error=pedlab_pilot_%j.err
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
if command -v module >/dev/null 2>&1; then
    module load python/3.11 || echo "Warning: python/3.11 unavailable; checking system Python"
fi
PYTHON=python3
command -v "$PYTHON" >/dev/null 2>&1 || PYTHON=python
"$PYTHON" --version
export PYTHONPATH="$PWD/src"
"$PYTHON" -m unittest discover -s tests -v
"$PYTHON" -m pedlab.simulation --config configs/pilot.json --out results/pilot
"$PYTHON" -m pedlab.sensitivity --config configs/pilot.json --out results/sensitivity.csv --replicates 100
printf '\nCOMPLETED: %s | SLURM job %s\n' "$(date -u +%FT%TZ)" "$SLURM_JOB_ID"
echo "Results: results/pilot/policy_summary.csv and results/sensitivity.csv"
echo "NEXT: bash hpc/03_prepare_public_results.sh (after reviewing aggregate outputs)"
