# UTN-PEDLAB — Validation pilot v0.6 (protocol draft)

**Scope:** exploratory bibliographic work discovery and ranking, NOT an
exhaustive PRISMA review, not a verified intervention-effect meta-analysis.

## Why human labeling now
- E5 chunked experiment: 381 OpenAlex works, of which 323 have indexed
  abstracts, 58 are title-only, and 17 required token-safe windows.
- The corrected rank overlaps first ranking top 25 on 24 works, but
  long abstracts shifted by 42.59 ranks on average, max 172.
- A high cosine similarity is NOT evidence of study eligibility, scientific
  quality, causal intervention effect or educational impact at UTN.
- The 13 possible same-title groups remain unadjudicated.

## Eligibility framework (two independent reviewers)

Population: teachers/lecturers/faculty of **higher education**.
Interventions: faculty pedagogical professional development, induction,
peer teaching observation, instructional coaching/mentoring, course
or syllabus redesign, faculty-support analytics/governance.

Read title AND abstract and verify the source when uncertain. Four choices:

- include_impact_candidate: an empirical faculty-targeted development
  intervention with pedagogical practice/student outcomes. Eligible for
  later full-text screening; not yet extracted causal effect.
- include_context_candidate: review, methodological/governance framework,
  qualitative inquiry or policy rationale relevant to PEDLAB but not
  directly eligible to supply causal intervention coefficients.
- exclude: source clearly fails population or focus criteria, or is a
  verified duplicate/non-research report.
- uncertain: not enough primary-source information to decide.

Reason codes (for exclude or uncertain):
P_WRONG_POPULATION, I_UNRELATED_INTERVENTION, O_IRRELEVANT_OUTCOME,
N_NONRESEARCH, V_CONFIRMED_DUPLICATE, T_ABSTRACT_MISSING,
T_FULL_TEXT_NEEDED, OTHER.

For each decision record population, intervention, comparator, outcome
availability and notes when possible. Use "uncertain" rather than
guess from incomplete metadata. Never treat a scoping review or
systematic review as an independent outcome-bearing intervention trial.

## Probability-based pilot design

Master 381-work E5 v0.5 order is a *sampling frame*, not a truth label.

- Census top 50 (ranks 1–50): inclusion probability 1.0.
- Simple random sample of 50 among ranks 51–200: probability 50/150.
- Simple random sample of 50 among ranks 201–381: probability 50/181.

Total: 150 unique works. Random seed: 20261126. The 17 records with
long input have a separate *complete sensitivity-case appendix* with
rank changes; that list is NOT an independently selected probability
sample. Treat it separately.

The top-50 census allows empirical Precision@50 after both reviewers
finish and adjudicate labels, provided a documented definition of
relevance. The stratified sample can estimate corpus-wide prevalence
only if appropriate inverse probability or stratum weights are used.
Unlabeled ranks prohibit naive Precision@100 and nDCG@100.
Do not use the 150 unweighted proportion as a corpus prevalence.

## Generated files, privacy, source rights

PUBLIC (GitHub allowed; public bibliographic metadata only):
- reports/human_validation_design_v0.6/sample_manifest.csv
- reports/human_validation_design_v0.6/chunking_sensitivity_cases.csv
- reports/human_validation_design_v0.6/audit.json, README.md

LOCAL PRIVATE, NOT GitHub (contains reconstructed abstracts):
- results/human_validation_v0.6/reviewer_A_PRIVATE.csv
- results/human_validation_v0.6/reviewer_B_PRIVATE.csv

Reviewer packets have independently shuffled row order; they contain
no E5 scores/rank, no automated exclusion, and NO prefilled decision.
Reviewers must work without seeing one another's annotations.
Only the review team can share privately and appropriately license
the content; do not post publisher full texts or private institutional data.

## Command in authorized SLURM interactive allocation

    cd "$HOME/UTN-PEDLAB-v0.1"
    git status --short
    git pull --ff-only
    bash hpc/15_human_validation_packet.sh

Check report and private outputs:
    cat reports/human_validation_design_v0.6/audit.json
    wc -l reports/human_validation_design_v0.6/*.csv
    wc -l results/human_validation_v0.6/*.csv
    head -n 5 reports/human_validation_design_v0.6/sample_manifest.csv
    git status --short

ONLY public output:
    git add reports/human_validation_design_v0.6/
    git -c core.pager=cat diff --cached --stat
    git commit -m "Add blinded dual-reviewer validation sample and E5 sensitivity cases"
    git push origin main

Do NOT add results, data/raw, abstracts, full-text PDFs, model cache
or reviewer answers to GitHub. Do not modify reviewer source
packets; each reviewer should save their own completed copy locally.

## Next scientific step

Two reviewers independently label the 150 works, then reconcile
disagreements. Before calculating Cohen's kappa or Precision@50,
check labels, missing abstracts and confirmed publication versions.
Extract methodological details/effect estimates only after evaluating
primary studies' full texts and risk of bias. There are no validated
effect sizes at this stage.
