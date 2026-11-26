#!/bin/bash
#SBATCH --job-name=pedlab-gpu-smoke
#SBATCH --partition=gpu-dev
#SBATCH --gres=gpu:a100_2g.10gb:1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=pedlab_gpu_smoke_%j.out
#SBATCH --error=pedlab_gpu_smoke_%j.err
# Submit only from official CEDIA login shell, in allocated gpu-dev.
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
if command -v module >/dev/null 2>&1; then
    module load pytorch/2.2 || echo "WARNING: pytorch module unavailable"
fi
export PYTHONPATH="$PWD/src"
mkdir -p results/gpu_preflight
python3 -m pedlab.gpu_smoke --out "results/gpu_preflight/gpu_status_${SLURM_JOB_ID}.json"
