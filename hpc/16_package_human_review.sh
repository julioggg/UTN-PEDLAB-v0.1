#!/usr/bin/env bash
# Produce two private download bundles (forms + Spanish instructions) from already validated CEDIA private CSVs.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
if [[ ! -f results/human_validation_v0.6/reviewer_A_PRIVATE.csv ||
      ! -f results/human_validation_v0.6/reviewer_B_PRIVATE.csv ]]; then
    echo "ERROR: private reviewer forms missing; run hpc/15_human_validation_packet.sh first." >&2
    exit 2
fi
export PYTHONPATH="$PWD/src"
python3 -m unittest tests/test_package_human_review.py -v
python3 -m pedlab.package_human_review \
  --inputs results/human_validation_v0.6 \
  --output "$HOME/PEDLAB_PARA_DESCARGAR"
echo ""
echo "PACKAGES (private, download through JupyterLab file browser):"
ls -lh "$HOME/PEDLAB_PARA_DESCARGAR"/*.zip
echo "CAUTION: Send only A to reviewer A and B to reviewer B; do NOT push these ZIP files to GitHub."
