"""Optional exploratory plot. Requires matplotlib."""
import argparse
import csv
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--summary", default="results/pilot/policy_summary.csv")
    p.add_argument("--out", default="results/pilot/policy_tradeoff.png")
    args = p.parse_args()
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise SystemExit("For optional plots, install matplotlib") from exc
    with open(args.summary, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    fig, ax = plt.subplots(figsize=(8, 5))
    for row in rows:
        x = float(row["cost_usd_mean"])
        y = float(row["illustrative_benefit_index_mean"])
        ax.scatter(x, y, s=80)
        ax.annotate(row["policy"].split("_")[0], (x, y), xytext=(5, 5), textcoords="offset points")
    ax.set_xlabel("Illustrative cost (USD), NOT real UTN cost")
    ax.set_ylabel("Synthetic benefit index, NOT an observed effect")
    ax.set_title("EXPLORATORY SYNTHETIC SCENARIOS — NOT EMPIRICAL RESULTS")
    fig.tight_layout()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=300)
    print("Saved:", out)

if __name__ == "__main__":
    main()
