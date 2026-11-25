#!/bin/bash
# Execute on a login node after the HPC job ends, not as a heavy compute job.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
"$PY" -m pedlab.export_results --summary results/pilot/policy_summary.csv --manifest results/pilot/run_manifest.json --sensitivity results/sensitivity.csv --out reports/synthetic_pilot_v0.1
echo "Check reports/synthetic_pilot_v0.1 before publishing to the private repository."
echo "Use: git status --short"
git status --short || true
