# UTN-PEDLAB 22: repair PDF extraction in CEDIA Singularity

The first run downloaded all 7 officially registered PDFs but extracted
**zero** pages/chunks. Unit tests passed; source ingestion worked. The
initial extractor may be missing from the Singularity container, or the
PDF backend failed to parse document bytes. The GPU script was correctly
blocked because there was no usable pages.jsonl.

The updated extractor prints *per-document* status and errors to stdout.
PDF files are neither deleted nor downloaded again. Physical PDF page
positions are preserved, including blank pages. It attempts pdftotext,
PyMuPDF, pypdf, PyPDF2 and pdfplumber if available.

### CEDIA command

    cd "$HOME/UTN-PEDLAB-v0.1"
    git pull --ff-only
    bash hpc/22_repair_public_utn_pdf_extraction.sh

The new script first attempts extraction using existing system packages.
Only if that fails, it tries installing the pinned pure-Python library
pypdf==7.1.1 **locally** under
results/utn_public_alignment_v1.2/vendor/ (gitignored).
No changes to the global Python, Singularity or CUDA environments.

If HPC cannot access PyPI, request permission for the pypdf wheel or
poppler's pdftotext from CEDIA IT; do not attempt unapproved global
installs. If the original PDFs are scans, text extraction may remain
empty: this must be reported, not guessed or replaced with OCR output.

A successful run prints nonzero chunks and generates
reports/utn_public_alignment_v1.2/audit_lexical.json, plus the
private candidate review file
results/utn_public_alignment_v1.2/link_candidates_lexical.csv.

Only after the CPU phase succeeds, run the GPU phase (optional)
under an authorized GPU/MIG allocation:

    bash hpc/23_map_utn_policy_action_indicator_gpu.sh

Before publishing, inspect the aggregate report. Only stage:
reports/utn_public_alignment_v1.2/.
DO NOT stage PDFs, results/, page chunks, or unverified link rows.
