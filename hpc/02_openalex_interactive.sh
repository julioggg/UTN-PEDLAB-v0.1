#!/usr/bin/env bash
# OpenAlex preliminary discovery in an authorized allocated interactive session.
# Do not launch on a login node.  No GPU necessary, outbound HTTPS required.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -z "${SLURM_JOB_ID:-}" || "${SLURM_JOB_PARTITION:-}" != "interactive" ]]; then
    echo "ERROR: CEDIA interactive SLURM allocation required. No job launched." >&2
    exit 2
fi
if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: python3 not found" >&2
    exit 2
fi
export PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1
mkdir -p results/logs data/raw
LOG="results/logs/openalex_${SLURM_JOB_ID}_$(date -u +%Y%m%dT%H%M%SZ).log"
{
    echo "===== CEDIA OpenAlex UNSCREENED bibliographic pilot ====="
    echo "Git SHA: $(git rev-parse HEAD)"
    echo "SLURM ID: $SLURM_JOB_ID"
    echo "Python: $(python3 --version)"
    echo "Using external OpenAlex works API; no confidential data sent."
    python3 -m unittest discover -s tests -v
    python3 -m pedlab.openalex --pages 1 --per-page 25 \
        --start-date 2016-01-01 --end-date 2026-11-25 \
        --out data/raw/openalex_pilot.jsonl
    python3 -m pedlab.evidence_qc --raw data/raw/openalex_pilot.jsonl \
        --out reports/bibliographic_discovery_v0.1
    echo "SUCCESS: metadata discovery and QC. Review before publishing."
    echo "DO NOT git add data/raw/, results/, or credential files."
} 2>&1 | tee "$LOG"
