"""HPC resource and CUDA capability probe; no new resource allocation."""
import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

def memory_limit_gib():
    for filename in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            value = Path(filename).read_text().strip()
            if value.isdigit() and int(value) < 1 << 60:
                return round(int(value) / 2**30, 2)
        except (ValueError, OSError):
            pass
    return None

def probe():
    affinity = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    result = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "status": "Visible resource probe; no GPU reservation inferred",
        "slurm_job_id": os.getenv("SLURM_JOB_ID"),
        "partition": os.getenv("SLURM_JOB_PARTITION"),
        "slurm_cpus_per_task": os.getenv("SLURM_CPUS_PER_TASK"),
        "python": platform.python_version(),
        "logical_cpus_visible": os.cpu_count(),
        "cpu_affinity_count": affinity,
        "cgroup_memory_limit_gib": memory_limit_gib(),
        "packages": {},
        "nvidia_smi_available": bool(shutil.which("nvidia-smi")),
        "torch_cuda_available": None,
        "torch_cuda_device_count": None,
        "cuda_devices": [],
    }
    for package in ("numpy", "scipy", "torch", "transformers", "sentence_transformers", "sklearn", "faiss"):
        try:
            result["packages"][package] = importlib.util.find_spec(package) is not None
        except (ImportError, ValueError):
            result["packages"][package] = False
    if result["packages"]["torch"]:
        try:
            import torch
            result["torch_version"] = torch.__version__
            result["torch_cuda_available"] = bool(torch.cuda.is_available())
            result["torch_cuda_device_count"] = torch.cuda.device_count()
            for i in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(i)
                result["cuda_devices"].append({
                    "name": str(props.name),
                    "visible_memory_gib": round(props.total_memory / 2**30, 2),
                })
        except Exception as exc:
            result["torch_probe_error_type"] = type(exc).__name__
    if result["nvidia_smi_available"]:
        try:
            out = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=5)
            result["nvidia_smi_status"] = "ok" if out.returncode == 0 else "unavailable"
            # Device names/UUIDs from nvidia-smi are deliberately not retained.
        except (OSError, subprocess.TimeoutExpired):
            result["nvidia_smi_status"] = "failed"
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="results/robust_v0.4/hardware_probe.json")
    args = parser.parse_args()
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    result = probe()
    dest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
