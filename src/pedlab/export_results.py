"""Produce a strictly whitelisted, non-identifying, synthetic aggregate report.

Never reads or exports per-instructor, student, name, email, or original documents.
All output is marked exploratory. Inspect before any Git push.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path

POLICIES = {
    "P0_status_quo", "P1_general_workshop", "P2_targeted_mentoring",
    "P3_integrated_lab", "P4_reassessed_lab",
}
FIELDS = [
    "policy", "replicates", "interpretation",
    "illustrative_benefit_index_mean", "illustrative_benefit_index_p025", "illustrative_benefit_index_p975",
    "cost_usd_mean", "cost_usd_p025", "cost_usd_p975",
    "coverage_fraction_mean", "context_coverage_gap_mean",
    "mentor_hours_mean", "curriculum_hours_mean", "treated_instructors_mean",
    "pareto_nondominated",
]
SENSITIVITY_KEYS = ["budget_factor", "diagnostic_noise_sd"] + FIELDS


def read_csv(path: Path, allowed_fields):
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"No data in {path}")
    if not set(allowed_fields).issubset(rows[0]):
        raise ValueError(f"Required output fields missing: {path}")
    for row in rows:
        if row["policy"] not in POLICIES:
            raise ValueError("Unknown policy: aborting report export")
        for key in allowed_fields:
            if key in ("policy", "interpretation", "pareto_nondominated"):
                continue
            # Numeric validation and no CSV formula strings.
            float(row[key])
    return [{field: row[field] for field in allowed_fields} for row in rows]


def write_csv(path: Path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--summary", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--sensitivity", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if "SYNTHETIC DATA ONLY" not in manifest.get("warning", ""):
        raise ValueError("This exporter is ONLY for marked synthetic exploratory outputs")
    summary = read_csv(args.summary, FIELDS)
    sensitivity = read_csv(args.sensitivity, SENSITIVITY_KEYS)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "policy_summary.csv", summary, FIELDS)
    write_csv(args.out / "sensitivity.csv", sensitivity, SENSITIVITY_KEYS)
    audit = {
        "warning": "SYNTHETIC EXPLORATORY OUTPUTS ONLY: NOT VALIDATED UTN EFFECTS",
        "source_commit": manifest.get("git_commit"),
        "slurm_job_id": manifest.get("slurm_job_id"),
        "config_sha256": manifest.get("config_sha256"),
        "seed": manifest.get("seed"),
        "replicate_count": manifest.get("replicate_count"),
        "python_version": manifest.get("python"),
        "sha256_inputs": {
            "summary": sha256(args.summary),
            "manifest": sha256(args.manifest),
            "sensitivity": sha256(args.sensitivity),
        },
        "row_counts": {"summary": len(summary), "sensitivity": len(sensitivity)},
    }
    (args.out / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    (args.out / "README.md").write_text(
        "# Synthetic pilot report\n\n"
        "**These figures are simulated and exploratory, NOT observed UTN results or estimates of causal efficacy.**\n\n"
        "All exported columns are restricted to aggregated synthetic policy metrics.\n"
        "See audit.json for input checksums, config hash and Git/SLURM provenance.\n",
        encoding="utf-8")
    print("Created safe synthetic report at", args.out, "with", len(summary), "policy rows")

if __name__ == "__main__":
    main()
