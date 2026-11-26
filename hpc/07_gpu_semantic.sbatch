#!/bin/bash
#SBATCH --job-name=pedlab-e5-semantic
#SBATCH --partition=gpu-dev
#SBATCH --gres=gpu:a100_2g.10gb:1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=20G
#SBATCH --time=02:00:00
#SBATCH --output=pedlab_gpu_%j.out
#SBATCH --error=pedlab_gpu_%j.err

# GPU TEMPLATE: submit ONLY from CEDIA login node after confirming MIG availability.
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export PYTHONPATH="$PWD/src"
export TOKENIZERS_PARALLELISM=false
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
if command -v module >/dev/null 2>&1; then
    module load pytorch/2.2 || echo "Warning: CEDIA PyTorch module unavailable; checking current Python"
fi
if [[ -d "/work/$USER" && -w "/work/$USER" ]]; then
    export HF_HOME="/work/$USER/.cache/huggingface"
    mkdir -p "$HF_HOME"
fi
python3 -m pedlab.resource_probe --out results/semantic_v0.4/hardware_probe.json
python3 -m pedlab.semantic_gpu \
    --model intfloat/multilingual-e5-base \
    --batch 8 \
    --out results/semantic_v0.4 \
    --report reports/semantic_triage_v0.4
echo "GPU semantic triage succeeded. Inspect reports/semantic_triage_v0.4 before Git commit."
