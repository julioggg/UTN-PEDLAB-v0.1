# UTN-PEDLAB protocol v0.1 (25 November 2026)

## Aim
Evaluate the computational feasibility, trade-offs and governance risks of evidence-informed faculty-development policies under uncertainty, constraints and heterogeneous *synthetic* university teaching contexts.

## Research questions
1. Which evidence sources could diagnose pedagogical support needs without equating student outcomes to individual teacher competence?
2. How do intervention strategies trade off illustrative benefit, cost, staffing and coverage?
3. How stable are policy rankings when diagnostic error, budgets and assumed intervention effects vary?
4. Under which conditions could an integrated university teaching laboratory be justified?

## Methods
CPU-first Monte Carlo prototype; 5 policies, 250 pilot replications, seeded synthetic populations, scenario stress-test over 3 budget levels and 3 diagnostic noise levels. Preliminary Pareto screening is descriptive and is NOT yet an optimization algorithm.

P0: zero incremental intervention; P1: general workshops; P2: one diagnostic + mentoring; P3: one diagnostic + mentoring + selective syllabus redesign; P4: reassessment + mentoring + redesign. P4 is NOT a trained dynamic reinforcement-learning policy.

## Outcome interpretation
All effects and costs from configs/pilot.json are **invented illustrative coefficients**. Report 'synthetic benefit index' and 'synthetic cost', not percent-point improvements or institutional budget forecasts. The 2.5%–97.5% simulation percentiles are uncertainty bands over scenarios, not frequentist confidence intervals for real educational effects.

## Known threats to validity
- Latent pedagogical need is not empirically observed or validated.
- Assumed coefficients are not sourced causal impacts.
- Real teacher competency cannot be inferred from OULAD alone.
- Curriculum redesign targeting currently uses an idealized synthetic syllabus-need signal; must be revised and sensitivity tested before substantive interpretation.
- Coverages grouped by *synthetic teaching context* are not demographic equity estimates.
- No real UTN teachers or classrooms are represented.
- Model-based rankings can reverse under different, reasonable assumptions.

## Required gates before a Q1 manuscript
- Document a registered literature search and screening protocol; human-check effects, samples and transferability.
- Build an assumption register with effect-size confidence and provenance.
- Introduce explicit, noisy syllabus diagnosis and alternative diagnostic mechanisms.
- Implement formal multiobjective optimization with defensible baselines.
- External validation, expert appraisal and (if authorized) institutional diagnostic pilot.
- Multiple seeds, sensitivity, ablation and robustness investigations; verify separate modules.
- Curate a non-sensitive reproducibility archive and DOI.
- Report no observed UTN effects until an appropriate empirical study is completed.

## Governance
No identifiable teacher/student data or confidential syllabi in GitHub. Institutional data require permission, ethics review where applicable, minimization, access controls and human oversight.

Target publication: *Societies* Special Issue "Digital Society in the Making: Technological Innovation, Social Change and Education"; do not assume a deadline extension.
