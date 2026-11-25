# UTN-PEDLAB · Reproducible Computational Research

**Study:** Governing Pedagogical Transformation in the Digital University: An Evidence-Driven Computational Framework for Faculty Development and Equitable Educational Policy.

**Status: SYNTHETIC / EXPLORATORY — no UTN teacher data and no empirical intervention effects.**

This repository contains a policy-simulation pilot for the Universidad Técnica del Norte, prepared for CEDIA HPC and a proposed original research submission to *Societies*. Scenario benefits are hypothetical indices, never observed educational effects.

## First HPC run

```bash
git clone https://github.com/julioggg/UTN-PEDLAB-v0.1.git
cd UTN-PEDLAB-v0.1
sbatch hpc/01_pilot.sbatch
squeue -u "$USER"
```

After the SLURM job has completed, use `bash hpc/03_prepare_public_results.sh` to create a curated, NON-SENSITIVE report from generated summaries, then review and commit the reports to GitHub. **Never publish raw records or personal data.**

Read `docs/HPC_GUIDE_ES.md` for step-by-step commands. GPU allocation is intentionally deferred until a validated language model component exists.

## Scope

- Five competing policies (status quo, general training, targeting, integrated lab, reassessment).
- Common synthetic teaching-context populations.
- Budget, mentoring and curriculum-design constraints.
- Scenario sensitivity and transparent provenance manifests.
- Exploratory bibliographic discovery from OpenAlex (not a systematic review).

## Research safeguards

1. Synthetic assumptions must not be reported as UTN findings.
2. No claim of causal improvement without empirical evidence.
3. Validate literature inclusion and extracted effects with humans.
4. No individual teacher profiling, identifiable student records or tokens in GitHub.
5. Report the actual Git commit, configuration, seeds and SLURM job ID.
6. Reassess editorial deadlines and scope before submission.

## Related links

- Special Issue: https://www.mdpi.com/journal/societies/special_issues/8J4W080D63
- OpenAlex API: https://docs.openalex.org/
