# Audit of UTN-PEDLAB exploratory simulation (CEDIA SLURM 38070)

Audit date: 2026-11-25 (America/Guayaquil) / 2026-11-26 UTC.
Source: `reports/synthetic_pilot_v0.1/`, pushed as commit `33cf3fd6dd13467d109ef01a897aef618ed833dc`.
Simulator source commit: `0f08ca27076002f31ba5c2d842a1c981242f602e`.
Job ID: `38070`. Python: `3.10.20`.

## What is verified
- All three synthetic simulator unit tests passed in the user-supplied HPC log.
- 250 Monte Carlo replicates, 5 policies, 9 sensitivity scenarios with 100 replicates each, 45 rows of scenario-policy outputs.
- Manifest includes seed, Git commit, configuration hash, job ID and Python version.
- The aggregate report is available in the private repo.
- This audit is *not* an independent reproduction on another compute node.

## Reported means (all synthetic)
| Policy | Illustrative benefit index | Assumed cost USD | Covered instructors | Curriculum hours |
|---|---:|---:|---:|---:|
| P0 status quo | 0.0000000 | 0 | 0 | 0 |
| P1 general workshop | 0.0157412 | 22500 | 300 | 0 |
| P2 targeted mentoring | 0.0170542 | 22740 | 87 | 0 |
| P3 integrated lab | 0.0227159 | 29940 | 87 | 120 |
| P4 reassessed lab | 0.0220403 | 29880 | 87 | 69 |

P3 has a larger simulated mean than P4 but allocates more curriculum redesign hours. This is a *model artifact under chosen assumptions*, not evidence that P3 is better in a real university. Reassessment costs reduce remaining redesign budget. The p025 and p975 columns are scenario distributions, not intervals for empirical UTN effects.

## Scientific blockers (must fix before manuscript results)
1. P3/P4 curriculum assignments use a true latent `syllabus_need` for sorting: **oracle leakage**. Replace with noisy, measured curricular diagnostics.
2. P4 is only a second noisy measurement and not a genuine adaptive, longitudinal feedback system.
3. All policy-varying outcome shocks are drawn separately. Use common random numbers and paired contrasts for credible uncertainty comparisons.
4. The displayed Pareto flags compare five heuristic mean outcomes. No feasible-set optimization or robust multiobjective search has been completed.
5. Gap in *coverage between synthetic teaching contexts* is not distributive equity in actual student outcomes; P0 zero coverage generates zero gap by construction.
6. All illustrative effect sizes and unit costs were invented to test the pipeline; there is no literature-based causal calibration or real UTN valuation.
7. P0 is an incremental, zero-benefit baseline, not a measured representation of current UTN practice.
8. Need tests for source integrity, assumption provenance, alternative benefit formulations and calibration before substantive claims.

## Immediate next phase
1. OpenAlex preliminary retrieval with `hpc/02_openalex_interactive.sh`, keeping raw metadata local on CEDIA.
2. Publish only aggregate query/year/completeness QC to GitHub after review.
3. Perform expert title/abstract screening; log exclusion criteria and two-reader agreement.
4. Prepare a versioned assumption register with uncertainty distributions and source IDs.
5. Correct simulator leakage, implement shared stochastic shocks, add defensible budget and fairness constraints, and rerun independently.

**Status: engineering smoke test passed; scientific validation NOT passed.**
