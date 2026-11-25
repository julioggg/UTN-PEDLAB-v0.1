#!/bin/bash
#SBATCH --job-name=utn_pedlab_gpu_probe
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:05:00
#SBATCH --output=pedlab_gpu_%j.out
#SBATCH --error=pedlab_gpu_%j.err
# TEMPLATE ONLY: do not submit until actual CEDIA GPU partition, account, and MIG GRES are verified.
set -euo pipefail
command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi || echo "nvidia-smi not available"
python3 - <<'PY'
try:
    import torch
    print("torch", torch.__version__, "CUDA available:", torch.cuda.is_available())
except ImportError:
    print("PyTorch not installed in this environment")
PY
