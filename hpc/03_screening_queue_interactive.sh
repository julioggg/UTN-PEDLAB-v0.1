#!/usr/bin/env bash
# Create a bibliographic review index from the locally stored OpenAlex pilot.
set -euo pipefail
cd "$(dirname "$0")/.."
ALLOCATED_JOB="$(printenv SLURM_JOB_ID || true)"
ALLOCATED_PARTITION="$(printenv SLURM_JOB_PARTITION || true)"
if [[ -z "$ALLOCATED_JOB" || "$ALLOCATED_PARTITION" != "interactive" ]]; then
    echo "ERROR: run in an authorized interactive SLURM allocation." >&2
    exit 2
fi
if [[ ! -f data/raw/openalex_pilot.jsonl || ! -f data/raw/openalex_pilot.manifest.json ]]; then
    echo "ERROR: OpenAlex pilot and manifest are missing locally." >&2
    exit 2
fi
export PYTHONPATH="$PWD/src"
echo "CEDIA job: $ALLOCATED_JOB, commit: $(git rev-parse HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.screen_candidates \
  --raw data/raw/openalex_pilot.jsonl \
  --out reports/screening_queue_v0.1
wc -l reports/screening_queue_v0.1/screening_queue.csv
cat reports/screening_queue_v0.1/queue_audit.json
echo "Review report, then stage ONLY reports/screening_queue_v0.1/"
