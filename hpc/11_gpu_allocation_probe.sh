#!/usr/bin/env bash
# CEDIA MIG GPU diagnostics from an ALLOCATED Open OnDemand Singularity shell.
# Read-only: does not load modules, install software, request or release resources.
# Redacts NVIDIA UUIDs; shares no tokens or personal information.
set -u

cd "$(dirname "$0")/.."

printf '\n=== UTN-PEDLAB GPU allocation/environment diagnostics ===\n'
printf 'Git commit: '; git rev-parse --short HEAD || true
printf 'Node: '; hostname || true
printf 'SLURM_JOB_ID=%s\n' "${SLURM_JOB_ID:-NOT_SET}"
printf 'SLURM_JOB_PARTITION=%s\n' "${SLURM_JOB_PARTITION:-NOT_SET}"
printf 'SLURM_CPUS_PER_TASK=%s\n' "${SLURM_CPUS_PER_TASK:-NOT_SET}"
if [[ -n "${SLURM_JOB_GPUS:-}" || -n "${SLURM_GPUS_ON_NODE:-}" ]]; then
  echo "SLURM GPU marker: present (value withheld)"
else
  echo "SLURM GPU marker: not visible in this container (not conclusive)"
fi
if [[ -n "${CUDA_VISIBLE_DEVICES:-}" || -n "${NVIDIA_VISIBLE_DEVICES:-}" ]]; then
  echo "CUDA/NVIDIA visible-device environment marker: present (value withheld)"
else
  echo "CUDA/NVIDIA visible-device environment marker: not set (not conclusive)"
fi
printf 'Singularity container: %s\n' "${SINGULARITY_NAME:-${SINGULARITY_CONTAINER:-unknown}}"

printf '\n--- NVIDIA driver and MIG devices (UUID redacted) ---\n'
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi -L 2>&1 | sed -E 's/(UUID: )[^)]+/\1REDACTED/g' || true
  printf '\nNVIDIA-SMI GPU table (may show PHYSICAL GPU RAM, not MIG allocation):\n'
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader 2>&1 || true
else
  echo "nvidia-smi: unavailable"
fi

printf '\n--- GPU device nodes visible in container ---\n'
for f in /dev/nvidiactl /dev/nvidia0 /dev/nvidia-uvm /dev/nvidia-caps/nvidia-cap1; do
  [[ ! -e "$f" ]] || ls -l "$f"
done
if compgen -G '/dev/nvidia*' >/dev/null; then
  echo "Some NVIDIA device paths are visible."
else
  echo "No /dev/nvidia* paths visible."
fi

printf '\n--- Python and packages ---\n'
command -v python3 || true
python3 - <<'PY'
import importlib.util
import platform
import sys
print("Python:", platform.python_version())
print("Python executable:", sys.executable)
for pkg in ("torch", "numpy", "transformers", "sentence_transformers", "sklearn"):
    try:
        value = importlib.util.find_spec(pkg) is not None
    except (ImportError, ValueError):
        value = False
    print("{}: {}".format(pkg, "installed" if value else "not installed in this interpreter"))
try:
    import ctypes
    ctypes.CDLL("libcuda.so.1")
    print("CUDA driver library: loadable")
except OSError:
    print("CUDA driver library: not loadable from this container")
PY

printf '\n--- Environment modules ---\n'
if type module >/dev/null 2>&1; then
  echo "module command: available"
  (module avail pytorch 2>&1 || true) | head -n 25
else
  echo "module command: unavailable INSIDE this container"
  echo "CEDIA host may provide pytorch/2.2; modules are not necessarily inherited by Singularity."
fi

printf '\n--- Writable work storage ---\n'
if [[ -d "/work/$USER" && -w "/work/$USER" ]]; then
  echo "/work/<user>: present and writable"
elif [[ -d "/work/$USER" ]]; then
  echo "/work/<user>: present but not writable"
else
  echo "/work/<user>: not visible in this container"
fi

echo
echo "DIAGNOSTIC COMPLETE. No packages installed or GPU calculations attempted."
echo "If NVIDIA/MIG is visible but torch is missing, fix the Python environment, NOT the GPU allocation."
