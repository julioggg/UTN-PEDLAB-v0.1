#!/usr/bin/env bash
# Reuse existing 7 official UTN PDFs; repair only their text extraction.
# Optional pypdf is installed to a private, Git-ignored results/vendor folder.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
ROOT="results/utn_public_alignment_v1.2"
VENDOR="$PWD/$ROOT/vendor"
export PYTHONPATH="$PWD/src:$VENDOR"
echo "UTN PEDLAB PDF extraction repair | git $(git rev-parse --short HEAD)"
echo "Downloaded PDFs:"
ls -lh "$ROOT"/pdf/*.pdf
echo "Python and PDF backends:"
python3 - <<'PY'
import sys,shutil,importlib.util
print(sys.version)
print("pdftotext:",shutil.which("pdftotext"))
for name in ("fitz","pypdf","PyPDF2","pdfplumber"):
    try: print(name+":",bool(importlib.util.find_spec(name)))
    except Exception as e: print(name+": detection issue:",str(e))
PY
echo "Attempting extraction with existing tools..."
if ! python3 -m pedlab.public_utn_alignment_v12 extract; then
    echo "Existing backends failed. Trying isolated, pinned pypdf==7.1.1 ..."
    mkdir -p "$VENDOR"
    if ! python3 -m pip install --disable-pip-version-check --no-input \
        --no-deps --target "$VENDOR" "pypdf==7.1.1"; then
        echo "ERROR: pip unavailable or cannot reach PyPI. No global packages were modified." >&2
        echo "Ask CEDIA for pypdf/pdftotext or copy the verified pypdf==7.1.1 wheel offline." >&2
        exit 2
    fi
    python3 -m pedlab.public_utn_alignment_v12 extract
fi
echo "Rebuilding candidate retrieval on extracted page text..."
python3 -m pedlab.public_utn_alignment_v12 lexical --k 5
cat reports/utn_public_alignment_v1.2/audit_lexical.json
git check-ignore "$ROOT/pages.jsonl" || {
    echo "CRITICAL: page-level text not ignored by Git. STOP." >&2
    exit 3
}
git status --short
echo "SUCCESS: PDF extraction and lexical retrieval finished. Do not publish private pages or PDFs."
echo "With active CUDA allocation, GPU phase 23 may now run."
