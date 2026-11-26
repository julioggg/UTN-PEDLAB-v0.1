"""Decision audit of PREVIOUSLY COMPUTED SYNTHETIC scenario-level policy outputs.

This is scenario-analysis, not causal effect estimation, model calibration,
human study screening, or institution-specific decision policy validation.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import json
import math
import os
import statistics
from pathlib import Path
from .robust_policies import DIMS, POLICIES

POLICY_CODES = ("P0", "P1", "P2", "P3", "P4")
DIMENSIONS = tuple(DIMS)
REQUIRED = (
    "scenario_id", "budget_mult", "highest_mean_policy",
    "P3_minus_P1_paired", "P3_minus_P4_paired"
)


def read_verified(source):
    source = Path(source)
    audit = json.loads((source / "audit.json").read_text(encoding="utf-8"))
    raw = (source / "scenario_summary.csv").read_bytes()
    if "SYNTHETIC MODEL ROBUSTNESS ONLY" not in audit.get("warning", ""):
        raise ValueError("Refusing data not explicitly tagged as synthetic")
    if hashlib.sha256(raw).hexdigest() != audit.get("exported_csv_sha256"):
        raise ValueError("Source audit CSV hash mismatch")
    with (source / "scenario_summary.csv").open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns = set(reader.fieldnames or [])
        required = set(REQUIRED) | set(DIMENSIONS)
        required |= {p + "_"+m for p in POLICY_CODES for m in (
            "benefit_index", "cost_usd", "covered", "coverage_context_gap"
        )}
        if not required.issubset(columns):
            raise ValueError("Missing expected source columns")
        rows = list(reader)
    if len(rows) != audit.get("scenarios"):
        raise ValueError("Source row count mismatch")
    ids = [r["scenario_id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Nonunique scenario IDs")
    for row in rows:
        for key in required - {"highest_mean_policy"}:
            value = float(row[key])
            if not math.isfinite(value):
                raise ValueError("Nonfinite scenario metric")
        if row["highest_mean_policy"] not in POLICIES:
            raise ValueError("Unknown source policy")
    return rows, audit


def mean(x):
    return statistics.fmean(x)


def pearson(x, y):
    mx, my = mean(x), mean(y)
    numerator = sum((a-mx)*(b-my) for a,b in zip(x,y))
    denom_x = sum((a-mx)**2 for a in x)
    denom_y = sum((b-my)**2 for b in y)
    denominator = math.sqrt(denom_x*denom_y)
    return numerator/denominator if denominator else float("nan")


def objective(row, code):
    return (
        float(row[code+"_benefit_index"]),
        float(row[code+"_covered"]),
        float(row[code+"_cost_usd"]),
        float(row[code+"_coverage_context_gap"]),
    )


def dominates(x, y, eps=1e-12):
    """Maximize benefit/coverage; minimize cost/coverage gap."""
    be_x, co_x, cost_x, gap_x = x
    be_y, co_y, cost_y, gap_y = y
    weakly = (be_x >= be_y-eps and co_x >= co_y-eps
              and cost_x <= cost_y+eps and gap_x <= gap_y+eps)
    strictly = (be_x > be_y+eps or co_x > co_y+eps
                or cost_x < cost_y-eps or gap_x < gap_y-eps)
    return weakly and strictly


def nondominated_codes(row):
    metrics = {p: objective(row,p) for p in POLICY_CODES}
    return [
        p for p in POLICY_CODES
        if not any(dominates(metrics[q], metrics[p]) for q in POLICY_CODES if q!=p)
    ]


def quantile(values,q):
    v=sorted(values)
    pos=(len(v)-1)*q
    floor=math.floor(pos);ceil=math.ceil(pos)
    return v[floor]+(v[ceil]-v[floor])*(pos-floor)


def analyze(rows):
    n=len(rows)
    ordered=sorted(rows,key=lambda r:float(r["budget_mult"]))
    splits=[ordered[i*n//4:(i+1)*n//4] for i in range(4)]
    budget=[]
    for i,group in enumerate(splits,1):
        counts=collections.Counter(r["highest_mean_policy"] for r in group)
        budget.append({
            "budget_quartile":i,
            "n_scenarios":len(group),
            "budget_multiplier_min":min(float(r["budget_mult"]) for r in group),
            "budget_multiplier_max":max(float(r["budget_mult"]) for r in group),
            **{p+"_winner_count":counts.get(POLICIES[j],0) for j,p in enumerate(POLICY_CODES)},
        })
    pcounts=collections.Counter(p for r in rows for p in nondominated_codes(r))
    pareto=[{
        "policy":POLICIES[j],
        "n_nondominated":pcounts.get(code,0),
        "share_nondominated":pcounts.get(code,0)/n,
    } for j,code in enumerate(POLICY_CODES)]
    contrasts={}
    correlations=[]
    for target in ("P3_minus_P1_paired","P3_minus_P4_paired"):
        values=[float(r[target]) for r in rows]
        contrasts[target]={
            "mean":mean(values), "median":quantile(values,0.5),
            "p025":quantile(values,0.025), "p975":quantile(values,0.975),
            "share_positive":sum(x>0 for x in values)/n,
        }
        for name in DIMENSIONS:
            vals=[float(r[name]) for r in rows]
            correlations.append({
                "target":target,"parameter":name,
                "pearson_r":pearson(vals,values),
                "interpretation":"Associational scenario diagnostic, NOT causal effect",
            })
    ranked=collections.Counter(r["highest_mean_policy"] for r in rows)
    return {
        "warning":"SYNTHETIC POLICY SCENARIO ANALYSIS ONLY, NO REAL-WORLD EFFECT ESTIMATES",
        "scenario_count":n,
        "win_count_benefit_only":dict(ranked),
        "paired_contrasts":contrasts,
        "budget_quartiles":budget,
        "nondominated_counts":pareto,
        "correlations":correlations,
        "scientific_limits":[
            "Pareto applies only to five given heuristic policies, NOT a global optimum",
            "Cost effects and benefit coefficients are hypothetical",
            "Budget sensitivity is observed within synthetic Latin hypercube scenarios",
            "P0 is always cheapest and has zero coverage gap by construction",
            "Ranking by benefit alone cannot support a policy decision",
            "Single Latin hypercube design, not empirical uncertainty or confidence intervals",
        ],
    }


def surrogate(rows, target, workers, seed):
    """Holdout random forest predictive surrogate, not causal importance."""
    try:
        import numpy as np
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.inspection import permutation_importance
        from sklearn.metrics import r2_score, mean_absolute_error
        from sklearn.model_selection import train_test_split
    except ImportError:
        return {"target": target, "status":"skipped_missing_scikit_learn"}, []
    X=np.asarray([[float(row[k]) for k in DIMENSIONS] for row in rows])
    y=np.asarray([float(row[target]) for row in rows])
    index=np.arange(len(rows))
    train,test=train_test_split(index,test_size=0.25,random_state=seed)
    cores=max(1,min(int(workers),os.cpu_count() or 1))
    if hasattr(os,"sched_getaffinity"):
        cores=min(cores,len(os.sched_getaffinity(0)))
    model=RandomForestRegressor(
        n_estimators=400, min_samples_leaf=5,
        max_features=0.8, random_state=seed, n_jobs=cores,
    )
    model.fit(X[train],y[train])
    pred=model.predict(X[test])
    # Avoid nested parallelism when permutation_importance runs concurrent jobs.
    model.set_params(n_jobs=1)
    perm=permutation_importance(
        model,X[test],y[test],n_repeats=5,
        random_state=seed,n_jobs=cores,scoring="r2",
    )
    entries=[{
        "target":target,
        "parameter":name,
        "permutation_importance_mean_r2":float(perm.importances_mean[i]),
        "permutation_importance_sd_r2":float(perm.importances_std[i]),
    } for i,name in enumerate(DIMENSIONS)]
    summary={
        "target":target,
        "status":"completed",
        "test_r2":float(r2_score(y[test],pred)),
        "test_mae":float(mean_absolute_error(y[test],pred)),
        "train_size":len(train),
        "holdout_size":len(test),
        "n_estimators":400,
        "num_trees_threads":cores,
        "interpretation":"Out-of-sample predictions of synthetic model behavior; not causal feature importance",
    }
    return summary,entries


def write_rows(path,rows):
    if not rows:
        return
    with path.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",default="reports/hpc_robustness_v0.4")
    ap.add_argument("--out",default="reports/decision_audit_v0.5")
    ap.add_argument("--workers",type=int,default=8)
    ap.add_argument("--seed",type=int,default=20261126)
    args=ap.parse_args()
    rows,provenance=read_verified(args.source)
    result=analyze(rows)
    result["source_sha256"]=provenance["exported_csv_sha256"]
    result["simulator_source_commit"]=provenance.get("git_commit")
    result["original_slurm_job_id"]=provenance.get("slurm_job_id")
    result["surrogate_models"]=[]
    importance=[]
    for target in ("P3_minus_P1_paired","P3_minus_P4_paired"):
        diag,imp=surrogate(rows,target,args.workers,args.seed)
        result["surrogate_models"].append(diag)
        importance.extend(imp)
    out=Path(args.out)
    out.mkdir(parents=True,exist_ok=True)
    write_rows(out/"budget_wins.csv",result.pop("budget_quartiles"))
    write_rows(out/"pareto_policy_counts.csv",result.pop("nondominated_counts"))
    write_rows(out/"input_correlations.csv",result.pop("correlations"))
    if importance:
        write_rows(out/"surrogate_importance.csv",importance)
    result["report_hashes"]={
        p.name:hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(out.glob("*.csv"))
    }
    (out/"audit.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
        "# Synthetic decision audit v0.5\n\n"
        "Reproduces budget-stratified winner counts, four-objective Pareto membership "
        "and scenario-input associations from v0.4. Optional random forest is a "
        "predictive sensitivity surrogate trained/tested on simulated outputs. "
        "None of the estimates is a validated real-world educational effect.\n",
        encoding="utf-8"
    )
    print("SUCCESS: decision audit from",len(rows),"synthetic scenarios")
    print("Source file hash verified:",provenance["exported_csv_sha256"])
    print("Budget strata / Pareto / correlations / out-of-sample surrogate output:",out)


if __name__=="__main__":
    main()
