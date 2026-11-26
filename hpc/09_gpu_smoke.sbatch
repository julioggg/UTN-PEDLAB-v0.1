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
python3 - <<'PY'
import importlib.util
import os
import platform
print("Job ID:", os.environ.get("SLURM_JOB_ID"))
print("Partition:", os.environ.get("SLURM_JOB_PARTITION"))
print("Python:", platform.python_version())
for name in ("numpy", "torch", "transformers", "sentence_transformers", "sklearn"):
    print("Package", name, ":", importlib.util.find_spec(name) is not None)
if importlib.util.find_spec("torch"):
    import torch
    print("Torch:", torch.__version__)
    print("CUDA available:", torch.cuda.is_available())
    print("CUDA visible devices:", torch.cuda.device_count())
    if torch.cuda.is_available():
        print("CUDA device:", torch.cuda.get_device_name(0))
        print("CUDA visible memory GiB:",
              round(torch.cuda.get_device_properties(0).total_memory/2**30,2))
        x = torch.rand((512,512),device="cuda")
        y = x@x
        torch.cuda.synchronize()
        print("GPU matrix multiplication SUCCESS:",list(y.shape))
else:
    print("Torch missing; configure an authorized CUDA environment.")
PY
