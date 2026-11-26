#!/usr/bin/env bash
# UTN-PEDLAB · CPU pilot within an ALREADY ALLOCATED interactive SLURM job.
# This file must never request an allocation, submit jobs, or run on a login node.
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -z "${SLURM_JOB_ID:-}" ]]; then
    echo "ERROR: SLURM_JOB_ID is absent. Do NOT run this on a login node." >&2
    echo "Open a CEDIA allocated interactive compute session and retry." >&2
    exit 2
fi

if [[ "${SLURM_JOB_PARTITION:-}" != "interactive" ]]; then
    echo "ERROR: SLURM_JOB_PARTITION is not interactive (got: ${SLURM_JOB_PARTITION:-unset})." >&2
    echo "Do not use this script for a non-interactive job allocation." >&2
    exit 2
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: python3 unavailable." >&2
    exit 2
fi

if [[ ! -f configs/pilot.json || ! -f src/pedlab/simulation.py ]]; then
    echo "ERROR: Run inside the expected UTN-PEDLAB checkout." >&2
    exit 2
fi

export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1

mkdir -p results/pilot results/logs

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG="results/logs/interactive_${SLURM_JOB_ID}_${STAMP}.log"

{
    printf '\n=== UTN-PEDLAB synthetic pilot on allocated compute node ===\n'
    printf 'UTC start: %s\n' "$(date -u +%FT%TZ)"
    printf 'SLURM_JOB_ID=%s\n' "$SLURM_JOB_ID"
    printf 'SLURM_JOB_PARTITION=%s\n' "$SLURM_JOB_PARTITION"
    printf 'SLURM_CPUS_PER_TASK=%s\n' "${SLURM_CPUS_PER_TASK:-unknown}"
    printf 'HOST=%s\n' "$(hostname)"
    printf 'GIT_COMMIT=%s\n' "$(git rev-parse HEAD)"
    python3 --version

    printf '\n[1/3] Unit tests\n'
    python3 -m unittest discover -s tests -v

    printf '\n[2/3] Synthetic 5-policy pilot\n'
    python3 -m pedlab.simulation --config configs/pilot.json --out results/pilot

    printf '\n[3/3] Synthetic sensitivity analysis\n'
    python3 -m pedlab.sensitivity --config configs/pilot.json --out results/sensitivity.csv --replicates 100

    printf '\nUTC end: %s\n' "$(date -u +%FT%TZ)"
    printf 'SUCCESS: synthetic pilot completed in interactive allocation.\n'
    printf 'Next: bash hpc/03_prepare_public_results.sh\n'
} 2>&1 | tee "$LOG"
