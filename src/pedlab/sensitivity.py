"""Parameterized scenario stress-test; all assumptions synthetic."""
import argparse
import copy
import csv
import json
from pathlib import Path
from .simulation import run, summarize


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/pilot.json")
    p.add_argument("--out", default="results/sensitivity.csv")
    p.add_argument("--replicates", type=int, default=100)
    args = p.parse_args()
    base = json.loads(Path(args.config).read_text(encoding="utf-8"))
    rows = []
    for budget_factor in (0.5, 1.0, 1.5):
        for diagnostic_noise in (0.10, 0.20, 0.40):
            cfg = copy.deepcopy(base)
            cfg["institution"]["budget_usd"] = round(base["institution"]["budget_usd"] * budget_factor, 2)
            cfg["simulation"]["diagnostic_noise_sd"] = diagnostic_noise
            cfg["simulation"]["replicates"] = args.replicates
            for summary in summarize(run(cfg)):
                rows.append({"budget_factor": budget_factor, "diagnostic_noise_sd": diagnostic_noise, **summary})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("Completed synthetic sensitivity grid:", len(rows), "rows ->", out)

if __name__ == "__main__":
    main()
