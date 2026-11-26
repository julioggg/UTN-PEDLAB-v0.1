# UTN-PEDLAB — Manuscript working skeleton (v1.2, 26 November 2026)
## NOT for submission — methodological protocol and source-grounded provisional text

**Working title:** From Educational Policy to Evaluability: A Reproducible Public-Document Alignment Audit for a Proposed Pedagogical Development Laboratory in Ecuadorian Higher Education

**Alternative title:** Mapping Institutional Readiness for Faculty Development: Evidence-Traceable Alignment of University Policies, Reported Actions, and Public Indicators

### Rationale and research gap
University faculty development is widely advocated, but there is a crucial difference between a policy commitment, a documented organisational action, evidence that an action reached classrooms, and a measurable improvement in teaching or learning. A 2026 scoping review of the effect of faculty development on teaching practices in higher education (DOI: 10.3389/feduc.2026.1947549) charted 217 behavioural outcomes, 150 supported by teacher self-report, 66 by evidence external to the teacher and one not classifiable. Such methodological heterogeneity precludes assuming that faculty development produces a transferable causal benefit.

At the Universidad Técnica del Norte (UTN), the strategic plan 2025–2029 explicitly includes teacher evaluation, curricular adjustments and innovation; an update to the university educational model was formally adopted on 21 September 2026 (resolution UTN-HCU-SO-2026-0234-R). Public annual reports describe institutional activities and aggregate indicators, including digital academic systems. These different evidence layers can be systematically catalogued without accessing personal student or teacher records or claiming to observe classroom practice. However, 2024–2025 reports PRECEDE adoption of the 2026 educational model, so they cannot by themselves establish implementation of that model.

The scientific gap for this manuscript is not "the absence of faculty development at UTN", but the **documentary evaluability** of policy-to-practice transitions: are institutional priorities linked to a dated, independently checkable reported action and an operational outcome measure? What is measurable now, and what remains unobservable within the publicly available record?

### Research questions
RQ1. What pedagogical commitments are identifiable in UTN's public institutional documents, grouped into six prespecified domains?

RQ2. Which commitments have independently verified documentary counterparts in reported actions or public operational indicators, with their year and supporting page?

RQ3. What distinctions arise between operational output measures, teacher self-report, independently documented teaching practices and student learning outcomes?

RQ4. How reliable is a hybrid lexical TF–IDF / pinned multilingual-E5 retrieval approach for linking these evidence roles, measured using two independent human coders and an adjudication procedure?

### Materials and methods (draft, to be finalized after implementation)
**Setting:** Single-university institutional case. Public-document baseline censored on 26 November 2026. No observation, survey or individual student records. The PEDLAB intervention does not yet exist.

**Document registry:** Official university PDFs in the versioned source registry:
docs/public_alignment_v1.2/source_registry.json. Seed includes PEDI 2025–2029; the September 2026 updated educational model; 2024 and 2025 annual accountability reports; 2025 preliminary form; 2020 historical model; and an academic activity regulation. This is an initial *seed corpus* of seven documents, not a claim of comprehensive coverage.

**Source roles:** (1) priority/strategy, (2) reported institutional action, (3) observed or target indicator. Normative rules and historical models are not treated as evidence of operational implementation. Each PDF is associated with its original URL, date, reference year, SHA256 and extracted page location.

**Unit of analysis:** Policy-domain × public document × text passage, with document year and PDF page. Passages are segmented into overlapping token-safe windows; chunks remain in the private HPC workspace.

**Retrieval:** A deterministic IDF-weighted lexical baseline and a pinned multilingual E5 embedding model (revision d128750597153bb5987e10b1c3493a34e5a4502a). Similarity produces a *candidate retrieval queue* and never establishes that a policy has been implemented. Page references are retained. Models are compared under an identical corpus, queries, sample design and evidence rubric.

**Temporal rules:** A document whose reporting period predates a policy adoption is marked historical or antecedent, not proof of implementation of that policy. The model updated on 21 September 2026 is especially important for this constraint.

**Validation:** Two independent coders should verify text and PDF page of a stratified sample of links (high, intermediate and low retrieval score, both source roles and all six priorities). Classifications: P — policy commitment; A — action reported with sufficiently specific activity; I — publicly operationalized indicator with period/denominator; G — gap in *public documentary traceability*; U — unclear/mismatch. Verify both positive and deliberately sampled negative candidate links, adjudicate disagreements, report confusion, Cohen's kappa and coverage uncertainty. No claims of high precision until this is completed.

**Metrics (predefine before inspecting retrieval):**
- Verified documentary link precision at k per policy and evidence class.
- Share of policy domains with >=1 independently verified reported action in the inspected corpus.
- Share with >=1 independently verified measured indicator (distinct from target).
- Share with a direct teaching-practice measure and/or student learning outcome in public sources.
- Time-consistency violations prevented by explicit year gating.
- Sensitivity of findings to retrieval approach and missing documents.
Interpret all as *corpus-conditioned documentary coverage*, never institutional absence or educational effectiveness.

**Ethics:** Official open documents only. No personally identifiable records are used. Public availability does not entail unrestricted republication of third-party PDF contents. Store original PDFs and passage-level extraction in the excluded results/ folder; publish only code, aggregated figures, document URL manifest and short verifiable citations.

### Results — provisional facts, not yet final evaluation outcomes
**R1. Strategic-policy context.** The institutional strategy includes processes for teacher performance evaluation, curriculum adjustments and updating the educational model. The updated model was approved in September 2026. Source: PEDI 2025–2029 pp.55–60, signed educational model PDF p.22. Verification of implementation in courses is NOT available from the policies alone.

**R2. Publicly documented operational activity.** UTN's 2025 annual report recorded 60,634 portfolio activities and 4,417 virtual classrooms across faculties. Those are digital-operations indicators, not independently measured pedagogical competence or student learning effects. Source: 2025 annual report, tables 73–74, pp.97–98. These results describe activity BEFORE adoption of the September 2026 model.

**R3. Document linkage performance and audit:** [HOLD for CPU baseline and optional GPU E5, human verification, exact denominators. Do not invent.]

**R4. Measurability / traceability gaps:** [HOLD for full corpus audit; missing information should be described as not found in the documents accessed, not as institutional absence.]

**R5. Evidence-informed PEDLAB architecture:** combine (a) identification of policy-specific indicators, (b) teacher-facing voluntary assessment/mentoring protocol, (c) documented curriculum co-design, (d) pre-specified outcome evaluation, and (e) budget/capacity scenario analysis. The latter remain hypothetical pending local effects.

### Discussion plan
1. Policy adoption versus documented enactment and outcomes; note the September 2026 model updates the historical claim of an outdated model.
2. Why the current international FD evidence cannot be imported as a universal effect size; describe self-report and comparison-group limitations (2026 Frontiers scoping review).
3. What public documents can establish (formal governance, reporting activity, operational footprint) and cannot establish (individual competence, observed teaching, causal learning gains).
4. Transferable methodological contribution: dated crosswalk and human-validated evidence taxonomy, reproducible source hashes, lexical/E5 comparison and sensitivity to missingness.
5. Operational design of an ex-ante PEDLAB evaluation protocol and future experimental or stepped-wedge comparison.
6. Single case-study limits, heterogeneity in public reporting, lack of direct classroom observation and external validation.

### Planned tables and figures
Table 1: Document inventory, dated roles, availability, hashes and source quality.
Table 2: Six policy-domain definitions, institutional source, associated declared targets.
Table 3: Manual coding rubric and inter-rater agreement / adjudication.
Table 4: Verified documentary coverage by domain, role and time.
Table 5: Evidence layer comparison — policy target, activity output, practice observation and outcome measurement.
Figure 1: Auditable research pipeline from official PDFs through lexical/E5 ranking to human validation.
Figure 2: Temporal policy-alignment Sankey (verified links only; arrow widths mean validated links, NOT effects).
Figure 3: Heat map of verifiable action/indicator evidence conditional on inspected corpus.
Figure 4: Timeline of 2024/25 reported actions, Sep 2026 model adoption, future monitoring requirements.
Figure 5: PEDLAB theory of change and proposed causal assessment (explicitly FUTURE, not already observed).

### Manuscript readiness gate
MUST HAVE before Results: downloaded/extracted official registry; clear retrieval coverage; PDF pages and dates checked; validated annotated link sample; weighted/unweighted reporting appropriate to sampling; links/figures reproducible; availability and ethical limitations transparent; citations cross-checked.

MAY write immediately: Introduction, research questions, public source inventory, protocol, ethics, limitations, proposed intervention framework. Do NOT fill Results with inferred corpus rates or E5 similarities until the run has completed and human labels exist.

### Important contemporary literature to integrate
- 2026 Scoping review: **Impact of faculty development on teaching practices in higher education: a scoping review**. DOI 10.3389/feduc.2026.1947549. Field predominantly self-reported practice change.
- OECD. *Education Policy Outlook 2024*, chapter "Strengthening capacity in evaluation and monitoring".
- 2024 International systematised review: "What makes professional teacher development in universities effective?" DOI 10.1080/19415257.2024.2386666.
- Official PEDI UTN 2025–2029, official signed updated educational model September 2026, and 2025 annual accountability report. All URLs in source registry.

**Do not advertise Q1 acceptance or novelty without current journal-specific scope/competition check.** A six-policy, seven-PDF single-site descriptive map alone is unlikely to carry an ambitious Q1 methodological contribution: expand public-document coverage, verify links rigorously and demonstrate portability/robustness to another institution or a temporally independent UTN corpus.
