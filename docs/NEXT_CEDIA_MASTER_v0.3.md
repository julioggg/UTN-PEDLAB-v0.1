# UTN-PEDLAB — Phase 5: combined review queue v0.3

The two OpenAlex discoveries yielded 100 and 297 unique IDs respectively, with 16 IDs in both sets. Their union has 381 IDs. In an independent audit based on public titles, 13 normalized-title groups are suspected versions of the same work; these must be checked against primary sources and are NOT automatically dropped.

## Execute in an active authorized interactive CEDIA allocation

    cd "$HOME/UTN-PEDLAB-v0.1"
    git status --short
    git pull --ff-only
    bash hpc/05_master_screening_interactive.sh

This workflow does not make new API requests, use GPU, or access confidential UTN data.

## Outputs

- master_queue.csv: all distinct OpenAlex IDs, original source provenance, initial heuristic reading priorities and nonstudy-type flags
- possible_title_versions.csv: version/duplicate candidate groups requiring human verification
- reviewer_A_blank.csv and reviewer_B_blank.csv: blank, independent human screening sheets
- audit.json: validated source checksums and counts

Do not equate publication-title similarity with bibliographic duplication. There are no validated outcomes or intervention effects.

## Review and upload

    cat reports/master_screening_v0.3/audit.json
    head -n 6 reports/master_screening_v0.3/master_queue.csv
    git add reports/master_screening_v0.3/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add combined master bibliographic screening queue"
    git push origin main

No data/raw/, logs, full-text publisher PDFs, personal teacher/student data, tokens or credentials in GitHub.

## Research protocol

Eligibility classes for each independent reviewer:
- include_impact_candidate: pedagogical development intervention targeting university instructors, with evidence of processes or effects to verify
- include_context_candidate: policy, governance, curriculum or ethical framework relevant to the lab but not suitable for causal coefficient calibration
- exclude: wrong population, unrelated intervention, irrelevant outcome, nonresearch item, or verified duplicate of another record
- uncertain: unclear study setting/design, ambiguous source or insufficient information

Every exclusion requires a code and source-based reason. Record paired reviews independently, reconcile disagreements, then calculate agreement only when those reviews actually exist. The two forms in this version are EMPTY templates.

## Prior discovery issue

The inherited v0.2 QC limitation 'Only top-25 results...' is a stale text label from v0.1. Actual v0.2 retrieval fetched **50 per query** across six queries: 300 fetched / 297 unique OpenAlex IDs. This correction is documented without overwriting the historical QC artifact.
