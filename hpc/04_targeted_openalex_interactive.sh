#!/usr/bin/env bash
# Metadata-only, bounded OpenAlex targeted title/abstract search.
set -euo pipefail
cd "$(dirname "$0")/.."
JOB="$(printenv SLURM_JOB_ID || true)"
PART="$(printenv SLURM_JOB_PARTITION || true)"
if [[ -z "$JOB" || "$PART" != "interactive" ]]; then
    echo "ERROR: this script requires authorized CEDIA interactive allocation." >&2
    exit 2
fi
export PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1
echo "=== UTN-PEDLAB targeted OpenAlex metadata discovery v0.2 ==="
echo "Job $JOB; Git SHA $(git rev-parse HEAD)"
python3 -m unittest discover -s tests -v
python3 -m pedlab.targeted_search \
  --spec configs/openalex_targeted_v0.2.json \
  --out data/raw/openalex_targeted_v0.2.jsonl
python3 -m pedlab.evidence_qc \
  --raw data/raw/openalex_targeted_v0.2.jsonl \
  --out reports/targeted_discovery_v0.2
python3 -m pedlab.screen_candidates \
  --raw data/raw/openalex_targeted_v0.2.jsonl \
  --out reports/targeted_screening_queue_v0.2
echo "=== QC and bibliographic queue generated; review prior to publishing ==="
cat reports/targeted_discovery_v0.2/metadata_qc.json
cat reports/targeted_screening_queue_v0.2/queue_audit.json
echo "DO NOT git add data/raw/, results/ or authentication keys."
