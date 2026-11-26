#!/usr/bin/env bash
# UTN-PEDLAB · CEDIA shell diagnostics (safe, read-only).
# No workloads are launched by this script. No tokens or environment dumps.
set -u

printf '\n=== UTN-PEDLAB / CEDIA environment diagnostics ===\n'
printf 'UTC date: '; date -u +'%Y-%m-%dT%H:%M:%SZ'
printf 'Hostname: '; hostname 2>/dev/null || echo unavailable
printf 'Current directory: %s\n' "$PWD"
printf 'Shell: %s\n' "${SHELL:-unknown}"
printf 'Singularity container: %s\n' "${SINGULARITY_NAME:-${APPTAINER_NAME:-unknown}}"
printf '\n--- Job allocation markers (no secrets) ---\n'
printf 'SLURM_JOB_ID=%s\n' "${SLURM_JOB_ID:-not_set}"
printf 'SLURM_JOB_PARTITION=%s\n' "${SLURM_JOB_PARTITION:-not_set}"
printf 'SLURM_CPUS_PER_TASK=%s\n' "${SLURM_CPUS_PER_TASK:-not_set}"
printf 'PBS_JOBID=%s\n' "${PBS_JOBID:-not_set}"
printf 'SGE_JOB_ID=%s\n' "${JOB_ID:-not_set}"
printf '\n--- Scheduler and runtime commands ---\n'
for app in sbatch squeue sinfo srun qsub qstat bsub bjobs python3 python git; do
    if command -v "$app" >/dev/null 2>&1; then
        printf '%-10s %s\n' "$app" "$(command -v "$app")"
    else
        printf '%-10s %s\n' "$app" "not_found"
    fi
done
printf '\n--- Python ---\n'
if command -v python3 >/dev/null 2>&1; then
    python3 --version 2>&1
elif command -v python >/dev/null 2>&1; then
    python --version 2>&1
fi
printf '\n--- Repository state (if in repository) ---\n'
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    printf 'Commit: '; git rev-parse --short HEAD
    printf 'Working tree status:\n'
    git status --short
fi
printf '\nInterpretation:\n'
if command -v sbatch >/dev/null 2>&1; then
    printf 'SLURM client visible. Submit batch jobs only from the proper access/login environment.\n'
elif [ -n "${SLURM_JOB_ID:-}" ] || [ -n "${PBS_JOBID:-}" ] || [ -n "${JOB_ID:-}" ]; then
    printf 'Existing job allocation marker found. Verify that this job permits interactive computing before launching a pilot.\n'
else
    printf 'No scheduler client and no job-allocation marker found. DO NOT run the full simulator here until the allocation/access method is confirmed.\n'
fi
printf '=== End diagnostics ===\n'
