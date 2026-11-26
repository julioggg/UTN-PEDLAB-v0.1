"""Whitelist-only export of synthetic scenario-level robustness aggregates."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from .robust_policies import DIMS, POLICIES

FIELDS = (
    ["scenario_id"] + list(DIMS)
    + [f"{p.split('_')[0]}_{m}" for p in POLICIES for m in (
        "benefit_index", "cost_usd", "covered", "coverage_context_gap",
        "mentor_hours", "curriculum_hours"
    )]
    + ["P3_minus_P1_paired", "P3_minus_P4_paired", "highest_mean_policy"]
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="results/robust_v0.4")
    parser.add_argument("--out", default="reports/hpc_robustness_v0.4")
    args = parser.parse_args()
    source = Path(args.source)
    csvpath = source / "scenario_summary.csv"
    content = csvpath.read_bytes()
    audit = json.loads((source / "audit.json").read_text(encoding="utf-8"))
    if "SYNTHETIC MODEL ROBUSTNESS ONLY" not in audit.get("warning", ""):
        raise ValueError("Refusing unmarked/non-synthetic source")
    if hashlib.sha256(content).hexdigest() != audit.get("scenario_summary_sha256"):
        raise ValueError("Invalid source SHA256")
    with csvpath.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not set(FIELDS).issubset(set(reader.fieldnames or [])):
            raise ValueError("Unexpected source schema")
        rows = [{k: v[k] for k in FIELDS} for v in reader]
    if len(rows) != audit["scenarios"]:
        raise ValueError("Scenario count disagrees with audit")
    if len({row["scenario_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate scenario IDs")
    for row in rows:
        for key in FIELDS:
            if key == "highest_mean_policy":
                if row[key] not in POLICIES:
                    raise ValueError("Invalid policy code")
            else:
                float(row[key])
    dest = Path(args.out)
    dest.mkdir(parents=True, exist_ok=True)
    output = dest / "scenario_summary.csv"
    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    exported = {
        "warning": audit["warning"],
        "design": audit["design"],
        "scenarios": audit["scenarios"],
        "replicates_per_scenario": audit["replicates_per_scenario"],
        "total_policy_evaluations": audit["total_policy_evaluations"],
        "worker_processes_requested": audit["worker_processes_requested"],
        "scenario_seed": audit["scenario_seed"],
        "baseline_config_sha256": audit["baseline_config_sha256"],
        "git_commit": audit.get("git_commit"),
        "slurm_job_id": audit.get("slurm_job_id"),
        "python_version": audit.get("python_version"),
        "wins_by_mean_policy": audit["wins_by_mean_policy"],
        "paired_policy_contrasts": audit["paired_policy_contrasts"],
        "limitations": audit["limitations"],
        "exported_csv_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "individual_records": False,
        "validated_real_world_effects": False,
    }
    (dest / "audit.json").write_text(json.dumps(exported, indent=2) + "\n", encoding="utf-8")
    # Export only an allowlisted, privacy-conscious hardware summary.
    hardware_path = source / "hardware_probe.json"
    if hardware_path.exists():
        hardware = json.loads(hardware_path.read_text(encoding="utf-8"))
        hardware_fields = (
            "python", "slurm_cpus_per_task", "cpu_affinity_count",
            "logical_cpus_visible", "cgroup_memory_limit_gib",
            "packages", "torch_version", "torch_cuda_available",
            "torch_cuda_device_count", "cuda_devices", "nvidia_smi_status",
        )
        safe_hardware = {
            "warning": "Observed allocation capabilities; GPU visibility does NOT grant GPU allocation",
            "fields": {k: hardware.get(k) for k in hardware_fields},
        }
        (dest / "hardware_summary.json").write_text(
            json.dumps(safe_hardware, indent=2) + "\n", encoding="utf-8"
        )
    (dest / "README.md").write_text(
        "# Synthetic HPC robustness v0.4\n\n"
        "All results are synthetic policy-simulation scenario aggregates, "
        "not measured UTN educational outcomes or empirical effect estimates.\n",
        encoding="utf-8",
    )
    print(f"Exported {len(rows)} synthetic scenarios to {dest}; no personal records.")

if __name__ == "__main__":
    main()
