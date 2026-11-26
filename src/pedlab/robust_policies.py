"""High-throughput synthetic uncertainty test with common random numbers.

Five policies share each synthetic population, noisy measurements, and scenario
effect shocks. No instructor-level data or empirical/causal effect estimates.
"""
from __future__ import annotations
import argparse
import collections
import concurrent.futures
import copy
import csv
import hashlib
import json
import math
import os
import platform
import random
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from .simulation import make_population, clamp

POLICIES = (
    "P0_status_quo", "P1_general_workshop", "P2_targeted_mentoring",
    "P3_integrated_lab", "P4_reassessed_lab",
)
DIMS = {
    "budget_mult": (0.5, 1.5),
    "mentor_hours_mult": (0.5, 1.5),
    "curriculum_hours_mult": (0.5, 1.5),
    "diagnostic_noise_sd": (0.05, 0.50),
    "syllabus_diagnostic_noise_sd": (0.05, 0.50),
    "workshop_effect_mult": (0.4, 1.6),
    "mentoring_effect_mult": (0.4, 1.6),
    "redesign_effect_mult": (0.4, 1.6),
}


def latin_hypercube(n, seed):
    if n < 1:
        raise ValueError("n must be positive")
    rng = random.Random(seed)
    columns = {}
    for name, (lo, hi) in DIMS.items():
        order = list(range(n))
        rng.shuffle(order)
        columns[name] = [
            lo + (hi - lo) * (order[i] + rng.random()) / n
            for i in range(n)
        ]
    return [
        {"scenario_id": i, **{name: columns[name][i] for name in DIMS}}
        for i in range(n)
    ]


def scenario_config(base, scenario):
    cfg = copy.deepcopy(base)
    inst = cfg["institution"]
    inst["budget_usd"] *= scenario["budget_mult"]
    inst["mentor_hours_available"] *= scenario["mentor_hours_mult"]
    inst["curriculum_hours_available"] *= scenario["curriculum_hours_mult"]
    cfg["simulation"]["diagnostic_noise_sd"] = scenario["diagnostic_noise_sd"]
    cfg["simulation"]["syllabus_diagnostic_noise_sd"] = scenario["syllabus_diagnostic_noise_sd"]
    eff = cfg["illustrative_effects"]
    eff["workshop"] *= scenario["workshop_effect_mult"]
    eff["mentoring"] *= scenario["mentoring_effect_mult"]
    eff["curriculum_redesign"] *= scenario["redesign_effect_mult"]
    return cfg


def allocate(pop, cfg, policy, scores, second_scores, syllabus_scores, seed):
    """Allocate using noisy measurements, never latent true competence/need."""
    n = len(pop)
    inst = cfg["institution"]
    costs = cfg["costs"]
    hours = cfg["hours"]
    budget = float(inst["budget_usd"])
    mentor_capacity = float(inst["mentor_hours_available"])
    curriculum_capacity = float(inst["curriculum_hours_available"])
    assigned = [
        {"workshop": False, "mentor": False, "redesign": False}
        for _ in pop
    ]
    spent = used_mentor = used_curriculum = 0.0
    if policy == "P0_status_quo":
        return assigned, spent, used_mentor, used_curriculum
    if policy == "P1_general_workshop":
        order = list(range(n))
        random.Random(seed + 1001).shuffle(order)
        for i in order:
            if spent + costs["workshop_per_instructor_usd"] > budget + 1e-9:
                break
            assigned[i]["workshop"] = True
            spent += costs["workshop_per_instructor_usd"]
        return assigned, spent, used_mentor, used_curriculum
    if policy not in POLICIES:
        raise ValueError("Unknown policy " + str(policy))
    overhead = n * costs["diagnostic_per_instructor_usd"]
    if policy == "P4_reassessed_lab":
        overhead += n * costs["reassessment_per_instructor_usd"]
    if overhead > budget:
        return assigned, 0.0, 0.0, 0.0
    spent = overhead
    measured = (
        [(a + b) / 2 for a, b in zip(scores, second_scores)]
        if policy == "P4_reassessed_lab" else scores
    )
    order = sorted(range(n), key=lambda i: (-measured[i] * pop[i]["students"], i))
    for i in order:
        if (spent + costs["mentoring_per_instructor_usd"] > budget + 1e-9
                or used_mentor + hours["mentoring_per_instructor"] > mentor_capacity + 1e-9):
            break
        assigned[i]["mentor"] = True
        spent += costs["mentoring_per_instructor_usd"]
        used_mentor += hours["mentoring_per_instructor"]
    if policy in ("P3_integrated_lab", "P4_reassessed_lab"):
        eligible = [i for i in range(n) if assigned[i]["mentor"]]
        # Syllabus diagnosis is noisy. Do NOT use the true latent syllabus_need.
        order = sorted(
            eligible, key=lambda i: (-syllabus_scores[i] * pop[i]["students"], i)
        )
        for i in order:
            if (spent + costs["curriculum_redesign_per_course_usd"] > budget + 1e-9
                    or used_curriculum + hours["curriculum_redesign_per_course"] > curriculum_capacity + 1e-9):
                break
            assigned[i]["redesign"] = True
            spent += costs["curriculum_redesign_per_course_usd"]
            used_curriculum += hours["curriculum_redesign_per_course"]
    return assigned, spent, used_mentor, used_curriculum


def evaluate(pop, assigned, cfg, shocks, spent, mentor_hours, curriculum_hours):
    """Latent needs may be used only to evaluate the synthetic scenario."""
    effects = cfg["illustrative_effects"]
    total_students = sum(p["students"] for p in pop)
    group_sizes = collections.Counter(p["group"] for p in pop)
    treated = collections.Counter()
    treated_total = 0
    gain_sum = 0.0
    for p, a in zip(pop, assigned):
        if any(a.values()):
            treated[p["group"]] += 1
            treated_total += 1
        gain = (
            int(a["workshop"]) * effects["workshop"] * p["need"] * shocks["workshop"]
            + int(a["mentor"]) * effects["mentoring"] * p["need"] * shocks["mentoring"]
            + int(a["redesign"]) * effects["curriculum_redesign"]
            * p["syllabus_need"] * shocks["curriculum_redesign"]
        )
        gain_sum += p["students"] * gain
    group_rates = [treated[g] / count for g, count in group_sizes.items()]
    return {
        "benefit_index": gain_sum / total_students,
        "cost_usd": spent,
        "covered": treated_total / len(pop),
        "coverage_context_gap": max(group_rates) - min(group_rates),
        "mentor_hours": mentor_hours,
        "curriculum_hours": curriculum_hours,
    }


def simulate_replicate(cfg, seed):
    rng = random.Random(seed)
    pop = make_population(cfg, rng)
    diagnostic_sd = cfg["simulation"]["diagnostic_noise_sd"]
    syllabus_sd = cfg["simulation"].get("syllabus_diagnostic_noise_sd", 0.20)
    scores = [clamp(p["need"] + rng.gauss(0, diagnostic_sd)) for p in pop]
    scores2 = [clamp(p["need"] + rng.gauss(0, diagnostic_sd)) for p in pop]
    syllabus = [clamp(p["syllabus_need"] + rng.gauss(0, syllabus_sd)) for p in pop]
    sigma = cfg["simulation"]["effect_uncertainty_sd"]
    shocks = {
        key: math.exp(rng.gauss(-0.5 * sigma ** 2, sigma))
        for key in cfg["illustrative_effects"]
    }
    result = {}
    for policy in POLICIES:
        acts, spent, mh, ch = allocate(pop, cfg, policy, scores, scores2, syllabus, seed)
        result[policy] = evaluate(pop, acts, cfg, shocks, spent, mh, ch)
    return result


def scenario_worker(job):
    base, scenario, replicates, master_seed = job
    cfg = scenario_config(base, scenario)
    measures = {policy: [] for policy in POLICIES}
    for rep in range(replicates):
        raw = hashlib.sha256(
            f"pedlabv04|{master_seed}|{scenario['scenario_id']}|{rep}".encode()
        ).digest()
        seed = int.from_bytes(raw[:8], "little")
        result = simulate_replicate(cfg, seed)
        for policy in POLICIES:
            measures[policy].append(result[policy])
    row = dict(scenario)
    metrics = (
        "benefit_index", "cost_usd", "covered",
        "coverage_context_gap", "mentor_hours", "curriculum_hours",
    )
    for policy in POLICIES:
        prefix = policy.split("_")[0]
        for metric in metrics:
            row[f"{prefix}_{metric}"] = statistics.fmean(
                measurement[metric] for measurement in measures[policy]
            )
    row["P3_minus_P1_paired"] = row["P3_benefit_index"] - row["P1_benefit_index"]
    row["P3_minus_P4_paired"] = row["P3_benefit_index"] - row["P4_benefit_index"]
    row["highest_mean_policy"] = max(
        POLICIES, key=lambda p: row[p.split("_")[0] + "_benefit_index"]
    )
    return row


def summarize(rows, n_reps, seed, workers, config_data):
    winners = collections.Counter(r["highest_mean_policy"] for r in rows)
    def quantile(values, q):
        values = sorted(values)
        pos = (len(values) - 1) * q
        low, high = math.floor(pos), math.ceil(pos)
        return values[low] + (values[high] - values[low]) * (pos - low)
    contrasts = {}
    for field in ("P3_minus_P1_paired", "P3_minus_P4_paired"):
        vals = [float(r[field]) for r in rows]
        contrasts[field] = {
            "mean": statistics.fmean(vals),
            "median": quantile(vals, 0.5),
            "p025": quantile(vals, 0.025),
            "p975": quantile(vals, 0.975),
            "share_above_zero": sum(v > 0 for v in vals) / len(vals),
        }
    return {
        "warning": "SYNTHETIC MODEL ROBUSTNESS ONLY: assumed costs/effects, NOT validated UTN outcomes",
        "design": "Eight-dimensional Latin hypercube; common random numbers within each replicate across policies",
        "scenarios": len(rows),
        "replicates_per_scenario": n_reps,
        "total_policy_evaluations": len(rows) * n_reps * len(POLICIES),
        "worker_processes_requested": workers,
        "scenario_seed": seed,
        "baseline_config_sha256": hashlib.sha256(config_data).hexdigest(),
        "wins_by_mean_policy": dict(winners),
        "paired_policy_contrasts": contrasts,
        "claimed_real_world_impact": False,
        "limitations": [
            "No verified empirical effect-size priors",
            "Uncertainty percentiles describe simulated assumptions, not empirical confidence intervals",
            "No formal mixed-integer optimization performed",
            "Synthetic context-coverage gap is not a validated equity outcome",
            "No institutional instructor or student records",
        ],
    }


def allowed_workers(requested):
    affinity = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    alloc = os.environ.get("SLURM_CPUS_PER_TASK")
    allowed = min(affinity, int(alloc)) if alloc and alloc.isdigit() else affinity
    return max(1, min(requested, allowed))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/pilot.json")
    parser.add_argument("--scenarios", type=int, default=1024)
    parser.add_argument("--replicates", type=int, default=32)
    parser.add_argument("--workers", type=int, default=28)
    parser.add_argument("--seed", type=int, default=20261126)
    parser.add_argument("--out", default="results/robust_v0.4")
    args = parser.parse_args()
    if not (1 <= args.scenarios <= 10000 and 1 <= args.replicates <= 500 and 1 <= args.workers <= 128):
        parser.error("scenarios 1..10000, replicates 1..500, workers 1..128")
    cfg_bytes = Path(args.config).read_bytes()
    base = json.loads(cfg_bytes)
    if base.get("study_stage") != "SYNTHETIC_EXPLORATORY_NOT_EMPIRICAL":
        raise SystemExit("Only synthetic, non-empirical configurations accepted")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    plan = latin_hypercube(args.scenarios, args.seed)
    workers = allowed_workers(args.workers)
    print(f"HPC plan: {args.scenarios} scenarios x {args.replicates} replicates x 5 policies, {workers} processes", flush=True)
    jobs = ((base, scenario, args.replicates, args.seed) for scenario in plan)
    if workers == 1:
        rows = [scenario_worker(job) for job in jobs]
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as executor:
            rows = list(executor.map(scenario_worker, jobs, chunksize=1))
    rows.sort(key=lambda x: x["scenario_id"])
    output = out / "scenario_summary.csv"
    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    audit = summarize(rows, args.replicates, args.seed, workers, cfg_bytes)
    audit["scenario_summary_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
    audit["python_version"] = platform.python_version()
    audit["slurm_job_id"] = os.getenv("SLURM_JOB_ID")
    audit["created_utc"] = datetime.now(timezone.utc).isoformat()
    try:
        audit["git_commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        audit["git_commit"] = None
    (out / "audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"SUCCESS: {audit['total_policy_evaluations']} synthetic policy evaluations")
    print("Scenario matrix:", output)
    print("Audit:", out / "audit.json")


if __name__ == "__main__":
    main()
