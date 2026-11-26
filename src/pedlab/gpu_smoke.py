"""CUDA/MIG smoke-test requiring an actual GPU allocation and PyTorch CUDA.

The test is intentionally strict: missing torch, no CUDA, or a failed GPU
calculation cause a non-zero exit status. GPU device UUIDs and secrets are not
written. No models are downloaded.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
import platform
from datetime import datetime, timezone
from pathlib import Path


def status_without_cuda():
    packages = {}
    for name in ("numpy", "torch", "transformers", "sentence_transformers", "sklearn"):
        try:
            packages[name] = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            packages[name] = False
    return {
        "utc": datetime.now(timezone.utc).isoformat(),
        "slurm_job_present": bool(os.getenv("SLURM_JOB_ID")),
        "slurm_partition": os.getenv("SLURM_JOB_PARTITION") or "unavailable",
        "python_version": platform.python_version(),
        "packages": packages,
        "torch_version": None,
        "cuda_available": None,
        "cuda_devices_visible": None,
        "allocated_cuda_gib": [],
        "gpu_matrix_test": "not_attempted",
        "interpretation": "CUDA status is UNKNOWN until PyTorch can be imported",
        "result": "incomplete",
        "warning": "NVIDIA tools visible do NOT prove an allocated CUDA device",
    }


def run_cuda_test(report):
    if not report["slurm_job_present"]:
        report["result"] = "fail_missing_slurm_allocation"
        return 2
    if not report["packages"].get("torch"):
        report["result"] = "fail_missing_pytorch"
        return 3
    try:
        import torch
        report["torch_version"] = str(torch.__version__)
        report["cuda_available"] = bool(torch.cuda.is_available())
        report["cuda_devices_visible"] = int(torch.cuda.device_count())
        if not report["cuda_available"] or not report["cuda_devices_visible"]:
            report["result"] = "fail_no_cuda_device_allocated"
            return 4
        for i in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(i)
            report["allocated_cuda_gib"].append(round(props.total_memory / 2**30, 2))
        tensor = torch.rand((512, 512), device="cuda")
        value = tensor @ tensor
        torch.cuda.synchronize()
        if not bool(torch.isfinite(value).all().item()):
            report["result"] = "fail_nonfinite_gpu_calculation"
            return 5
        report["gpu_matrix_test"] = "passed"
        report["result"] = "passed"
        report["interpretation"] = "Real CUDA operation passed on allocated NVIDIA device"
        report["warning"] = "CUDA verified for this allocation; not a guarantee of model compatibility"
        return 0
    except Exception as exc:
        # Print error type only, never environment values or credentials.
        report["result"] = "failed_gpu_runtime"
        report["error_type"] = type(exc).__name__
        return 6


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="results/gpu_preflight/gpu_status.json")
    args = parser.parse_args()
    report = status_without_cuda()
    code = run_cuda_test(report)
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if code:
        print("GPU smoke FAILED. Use authorized CEDIA GPU session and compatible CUDA PyTorch.")
    else:
        print("GPU smoke PASSED. Check sentence_transformers separately for the E5 workflow.")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
