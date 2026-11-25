"""Reproducible synthetic policy experiment; NO observed causal treatment effects.

CRITICAL: Scores are hypothetical 'learning-benefit indices' generated from
illustrative parameters. They are NOT percent-point gains, predicted real
student outcomes, or empirical estimates for UTN.
"""
from __future__ import annotations

import argparse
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

POLICIES = (
    "P0_status_quo", "P1_general_workshop", "P2_targeted_mentoring",
    "P3_integrated_lab", "P4_reassessed_lab",
)

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def make_population(cfg, rng):
    n = cfg["institution"]["instructors"]
    pop = []
    for i in range(n):
        group = "STEM_context" if rng.random() < 0.50 else "Other_context"
        need = clamp(rng.betavariate(2.0, 3.0) + (0.08 if group == "STEM_context" else 0.0))
        syllabus_need = clamp(0.35 * need + 0.65 * rng.betavariate(2.0, 3.0))
        students = rng.randint(25, 110)
        pop.append({"id": i, "group": group, "need": need,
                    "syllabus_need": syllabus_need, "students": students})
    return pop


def allocate(pop, cfg, policy, rng):
    n = len(pop)
    c = cfg["costs"]
    h = cfg["hours"]
    budget = float(cfg["institution"]["budget_usd"])
    mentor_left = float(cfg["institution"]["mentor_hours_available"])
    curriculum_left = float(cfg["institution"]["curriculum_hours_available"])
    spent = 0.0
    assigned = [{"workshop": False, "mentor": False, "redesign": False} for _ in pop]
    if policy == "P0_status_quo":
        return assigned, spent, 0.0, 0.0
    if policy == "P1_general_workshop":
        order = list(range(n))
        rng.shuffle(order)
        for i in order:
            if spent + c["workshop_per_instructor_usd"] > budget:
                break
            assigned[i]["workshop"] = True
            spent += c["workshop_per_instructor_usd"]
        return assigned, spent, 0.0, 0.0

    diagnostic_cost = n * c["diagnostic_per_instructor_usd"]
    reassessment_cost = n * c["reassessment_per_instructor_usd"] if policy == "P4_reassessed_lab" else 0
    if diagnostic_cost + reassessment_cost > budget:
        return assigned, 0.0, 0.0, 0.0
    spent = diagnostic_cost + reassessment_cost
    noise = cfg["simulation"]["diagnostic_noise_sd"]
    observed = [clamp(p["need"] + rng.gauss(0, noise)) for p in pop]
    if policy == "P4_reassessed_lab":
        observed2 = [clamp(p["need"] + rng.gauss(0, noise)) for p in pop]
        observed = [(a + b) / 2 for a, b in zip(observed, observed2)]
    order = sorted(range(n), key=lambda i: (observed[i], -i), reverse=True)
    for i in order:
        if (spent + c["mentoring_per_instructor_usd"] > budget
                or mentor_left < h["mentoring_per_instructor"]):
            break
        assigned[i]["mentor"] = True
        spent += c["mentoring_per_instructor_usd"]
        mentor_left -= h["mentoring_per_instructor"]
    if policy in ("P3_integrated_lab", "P4_reassessed_lab"):
        eligible = [i for i in range(n) if assigned[i]["mentor"]]
        for i in sorted(eligible, key=lambda i: (pop[i]["syllabus_need"], -i), reverse=True):
            if (spent + c["curriculum_redesign_per_course_usd"] > budget
                    or curriculum_left < h["curriculum_redesign_per_course"]):
                break
            assigned[i]["redesign"] = True
            spent += c["curriculum_redesign_per_course_usd"]
            curriculum_left -= h["curriculum_redesign_per_course"]
    used_mentor = cfg["institution"]["mentor_hours_available"] - mentor_left
    used_curriculum = cfg["institution"]["curriculum_hours_available"] - curriculum_left
    return assigned, spent, used_mentor, used_curriculum


def evaluate(pop, assigned, cfg, policy, spent, mentor_hours, curriculum_hours, rng):
    coeffs = cfg["illustrative_effects"]
    uncertainty = cfg["simulation"]["effect_uncertainty_sd"]
    shocks = {k: math.exp(rng.gauss(-0.5 * uncertainty**2, uncertainty)) for k in coeffs}
    numerator = 0.0
    denom = 0
    treated = 0
    by_group = {}
    for p, a in zip(pop, assigned):
        g = p["group"]
        by_group.setdefault(g, {"n": 0, "treated": 0})
        by_group[g]["n"] += 1
        if any(a.values()):
            treated += 1
            by_group[g]["treated"] += 1
        gain = 0.0
        if a["workshop"]:
            gain += coeffs["workshop"] * p["need"] * shocks["workshop"]
        if a["mentor"]:
            gain += coeffs["mentoring"] * p["need"] * shocks["mentoring"]
        if a["redesign"]:
            gain += coeffs["curriculum_redesign"] * p["syllabus_need"] * shocks["curriculum_redesign"]
        numerator += gain * p["students"]
        denom += p["students"]
    rates = [v["treated"] / v["n"] if v["n"] else 0 for v in by_group.values()]
    return {
        "policy": policy,
        "illustrative_benefit_index": numerator / denom if denom else 0.0,
        "cost_usd": round(spent, 2),
        "coverage_fraction": treated / len(pop),
        "context_coverage_gap": abs(rates[0] - rates[1]) if len(rates) == 2 else 0.0,
        "mentor_hours": mentor_hours,
        "curriculum_hours": curriculum_hours,
        "treated_instructors": treated,
    }


def run(cfg):
    root = random.Random(cfg["simulation"]["seed"])
    rows = []
    for r in range(cfg["simulation"]["replicates"]):
        replicate_seed = root.randrange(2**63)
        pop = make_population(cfg, random.Random(replicate_seed))
        for idx, policy in enumerate(POLICIES):
            policy_rng = random.Random(replicate_seed + 100003 * (idx + 1))
            assignments, spent, mh, ch = allocate(pop, cfg, policy, policy_rng)
            m = evaluate(pop, assignments, cfg, policy, spent, mh, ch, policy_rng)
            m["replicate"] = r
            rows.append(m)
    return rows


def summarize(rows):
    metrics = ["illustrative_benefit_index", "cost_usd", "coverage_fraction",
               "context_coverage_gap", "mentor_hours", "curriculum_hours", "treated_instructors"]
    out = []
    for policy in POLICIES:
        subset = [r for r in rows if r["policy"] == policy]
        row = {"policy": policy, "replicates": len(subset),
               "interpretation": "synthetic scenario distribution; not an empirical confidence interval"}
        for metric in metrics:
            vals = sorted(float(r[metric]) for r in subset)
            row[metric + "_mean"] = round(statistics.fmean(vals), 7)
            row[metric + "_p025"] = round(vals[int((len(vals) - 1) * 0.025)], 7)
            row[metric + "_p975"] = round(vals[int((len(vals) - 1) * 0.975)], 7)
        out.append(row)
    for row in out:
        dominated = any(
            other["policy"] != row["policy"]
            and other["cost_usd_mean"] <= row["cost_usd_mean"]
            and other["context_coverage_gap_mean"] <= row["context_coverage_gap_mean"]
            and other["illustrative_benefit_index_mean"] >= row["illustrative_benefit_index_mean"]
            and (other["cost_usd_mean"] < row["cost_usd_mean"]
                 or other["context_coverage_gap_mean"] < row["context_coverage_gap_mean"]
                 or other["illustrative_benefit_index_mean"] > row["illustrative_benefit_index_mean"])
            for other in out)
        row["pareto_nondominated"] = not dominated
    return out


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return None


def main():
    p = argparse.ArgumentParser(description="Exploratory synthetic UTN-PEDLAB policy simulation")
    p.add_argument("--config", default="configs/pilot.json")
    p.add_argument("--out", default="results/pilot")
    args = p.parse_args()
    cfgpath = Path(args.config)
    cfgbytes = cfgpath.read_bytes()
    cfg = json.loads(cfgbytes)
    assert cfg["study_stage"] == "SYNTHETIC_EXPLORATORY_NOT_EMPIRICAL", "Do not use for empirical claims"
    assert cfg["simulation"]["replicates"] >= 1
    assert cfg["institution"]["instructors"] >= 2
    rows = run(cfg)
    summaries = summarize(rows)
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "replicates.csv", rows)
    write_csv(output / "policy_summary.csv", summaries)
    manifest = {
        "warning": "SYNTHETIC DATA ONLY: NO ESTIMATED REAL-WORLD EDUCATIONAL EFFECT",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "config": str(cfgpath),
        "config_sha256": hashlib.sha256(cfgbytes).hexdigest(),
        "git_commit": git_commit(),
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "python": platform.python_version(),
        "replicate_count": cfg["simulation"]["replicates"],
        "seed": cfg["simulation"]["seed"],
        "policies": list(POLICIES),
    }
    (output / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("OK: synthetic simulation complete")
    print("Summary:", output / "policy_summary.csv")
    print("Manifest:", output / "run_manifest.json")
    for x in summaries:
        print(f"  {x['policy']}: index={x['illustrative_benefit_index_mean']:.5f}, "
              f"cost=$ {x['cost_usd_mean']:.0f}, Pareto={x['pareto_nondominated']}")

if __name__ == "__main__":
    main()
