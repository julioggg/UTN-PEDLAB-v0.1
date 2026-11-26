# UTN-PEDLAB phase 36b — eight editable scientific figures

Four advanced SVG figures supplement the first four visualizations.

Figure 5: Three-field alluvial from actual JOINT counts of 1,024 synthetic
scenarios: budget quartile -> benefit-only winning policy -> diagnostic-noise
quartile. Each scenario is represented by exactly one joint triple. The
figure does not assert institutional priority/action/indicator relations
or bibliometric author/keyword/source relations.

Figure 6: Heatmap of grades A/B/C across six policy domains, conditional
on the 199 selected documentary cases, not an institutional census.

Figure 7: Three-variable bubble landscape of 4,096 simulated policy/scenario
points, combining hypothetical cost, assumed benefit and modeled coverage.

Figure 8: Exploratory literature sampling pipeline from 381 records to
150 rank-stratified screened records, 28 impact candidates and 23 audited
source documents. The first transition is sampling, NOT exclusion.
Not a PRISMA review, nor empirical effect meta-analysis.

All figures are SVG vector source with audit hashes, captions and CSV
tables. No proprietary plotting libraries or GPU are required.

Execute ONCE on CEDIA:
cd "$HOME/UTN-PEDLAB-v0.1"
git pull --ff-only origin main
bash hpc/36c_regenerate_and_package_eight_figures.sh

This preserves prior figures under gitignored results/ and creates one ZIP:
$HOME/PEDLAB_PARA_DESCARGAR_FASE36/UTN_PEDLAB_FASE36_OCHO_FIGURAS_EDITABLES.zip

Review the eight SVGs before committing them to GitHub. Never publish
results/, private PDF sources, raw OCR or individual adjudication forms.
