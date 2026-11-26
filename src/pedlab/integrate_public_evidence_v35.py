"""Phase 35: public-report consistency gate and manuscript-ready aggregate tables.

Only reads curated public reports. Does not access private CEDIA PDFs, teacher
data, OCR text, adjudication records or private entity mapping. This is NOT
empirical effect calibration, a causal analysis or a PRISMA review.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from pathlib import Path

REPORTS = {
    "retrieval": "reports/utn_document_validation_v1.6/audit.json",
    "e5": "reports/utn_public_alignment_v1.2/audit_e5.json",
    "documentary": "reports/utn_document_validation_v2.1/audit.json",
    "entities": "reports/utn_entity_reconciliation_v2.2/audit.json",
    "literature": "reports/human_validation_v0.7/audit.json",
    "literature_extract": "reports/evidence_extraction_import_v0.9/audit.json",
    "primary": "reports/primary_source_verification_v1.1/audit.json",
    "simulation": "reports/hpc_robustness_v0.4/audit.json",
    "decisions": "reports/decision_audit_v0.5/audit.json",
    "pilot": "reports/synthetic_pilot_v0.1/audit.json",
}
OUT = Path("reports/integrated_evidence_v0.1")
POLICY_WINNERS = {
    "P1_general_workshop",
    "P2_targeted_mentoring",
    "P3_integrated_lab",
    "P4_reassessed_lab",
}
ROLES = ("priority", "action", "indicator")


def require(condition, description):
    if not condition:
        raise ValueError("Phase-35 evidence inconsistency: " + description)


def load(root=Path(".")):
    root = Path(root)
    audits, hashes = {}, {}
    for name, rel in REPORTS.items():
        source = root / rel
        require(source.is_file(), "missing source: " + rel)
        raw = source.read_bytes()
        audits[name] = json.loads(raw.decode("utf-8-sig"))
        hashes[rel] = hashlib.sha256(raw).hexdigest()
    return audits, hashes


def validate(a):
    r, e, d = a["retrieval"], a["e5"], a["documentary"]
    x, h = a["entities"], a["literature"]
    extraction, p = a["literature_extract"], a["primary"]
    sim, decisions, pilot = a["simulation"], a["decisions"], a["pilot"]

    require(e["sources_registered"] == 7 and
            e["sources_with_machine_readable_passages"] == 7 and
            e["pages_or_chunks_extracted"] == 1039 and
            e["sources_with_unverified_ocr"] == 2,
            "seven-source corpus and OCR provenance")
    require(e["candidate_pairs"] == r["n_e5_retrievals"] == 90 and
            r["n_lexical_retrievals"] == 90 and
            r["overlap_lexical_and_e5"] == 17 and
            r["unique_retrieved_union"] == 163 and
            r["control_sample_size"] == 36 and
            r["total_cases_each_independent_reviewer"] == 199 and
            90 + 90 - 17 + 36 == 199,
            "retrieval/validation frame counts")
    require(d["case_level_final_decisions_recorded"] == 199 and
            d["original_phase29_adjudications_preserved"] +
            d["new_phase31_review_decisions"] == 199 and
            d["grades_A_direct"] + d["grades_B_partial"] +
            d["grades_C_thematic_only"] +
            d["grades_D_contradiction"] +
            d["grades_U_unverifiable"] == 199,
            "documentary grade totals")
    for role in ROLES:
        role_counts = d["grade_distribution_by_requested_role"][role]
        require(all(k in role_counts for k in "ABC"),
                "role-specific grade schema: " + role)
    require(sum(d["grade_distribution_by_requested_role"][role]["A"]
                for role in ROLES) == d["grades_A_direct"],
            "direct evidence totals by role")
    require(sum(sum(v.values()) for v in
                d["grade_distribution_by_requested_role"].values()) == 199,
            "all grades by role")
    require(sum(sum(v.values()) for v in
                d["grade_distribution_by_priority"].values()) == 199,
            "all grades by priority")
    require(sum(d["OCR_literal_quote_status"].values()) ==
            d["source_OCR_case_count"] == 43 and
            d["OCR_cases_without_exact_verbatim_certification"] == 41,
            "original OCR review status")
    require(x["sample_case_count"] == d["grades_A_direct"] == 39 and
            x["documentary_entities_within_selected_sample"] == 31 and
            x["accepted_same_entity_pairs"] +
            x["rejected_same_entity_pairs"] ==
            x["human_reviewed_pair_decisions"] == 12 and
            x["human_reviewed_partial_link_proposals"] == 6 and
            x["verified_complete_policy_action_indicator_triads"] == 0 and
            x["causal_PEDLAB_effects_measured"] == 0 and
            x["original_phase33_baseline_immutable_fields_matched"] is True,
            "phase-34 reconciliation totals")
    require(sum(x["distinct_documentary_entities_by_role"].values()) == 31 and
            all(x["distinct_documentary_entities_by_role"][role] <=
                d["grade_distribution_by_requested_role"][role]["A"]
                for role in ROLES),
            "deduplicated role counts")
    require(x["human_reviewed_ocr_case_count"] == 23 and
            x["ocr_literal_verification_recorded_yes"] +
            x["ocr_literal_verification_recorded_no"] == 23 and
            x["ocr_literal_verification_recorded_yes"] == 2,
            "phase-34 OCR status within A cases")
    classes = h["sample_classification_counts"]
    require(h["n_corpus"] == 381 and h["n_sample"] == 150 and
            sum(classes.values()) == 150 and
            classes["include_impact_candidate"] == 28 and
            classes["include_context_candidate"] == 62 and
            classes["uncertain"] == 22 and
            classes["exclude"] == 38,
            "bibliographic sampling and screening")
    require(extraction["records"]["impact_candidate"] == 28 and
            extraction["records"]["context_candidate"] == 62 and
            extraction["records"]["uncertain"] == 22 and
            extraction["records"]["excluded_unchanged_from_v0.7"] == 38,
            "bibliographic review/extraction consistency")
    require(p["n_target_impact_candidates"] == 28 and
            p["n_fulltext_or_document_pdf"] == 23 and
            p["n_candidates_missing_pdf"] == 5 and
            p["n_doi_conflicts_between_bibliographic_metadata_and_source_pdf"] == 2 and
            p["n_descriptive_outcome_rows"] == 16 and
            p["n_qualified_causal_policy_coefficients"] == 0 and
            p["n_formal_risk_of_bias_evaluations"] == 0,
            "primary-literature verification")
    require(sim["scenarios"] == 1024 and
            sim["replicates_per_scenario"] == 32 and
            sim["total_policy_evaluations"] == 1024 * 32 * 5 and
            set(sim["wins_by_mean_policy"]) == POLICY_WINNERS and
            sum(sim["wins_by_mean_policy"].values()) == 1024 and
            decisions["scenario_count"] == 1024 and
            decisions["win_count_benefit_only"] == sim["wins_by_mean_policy"],
            "synthetic scenario evaluation and decision audit")
    for key in ("P3_minus_P1_paired", "P3_minus_P4_paired"):
        from_scenario = sim["paired_policy_contrasts"][key]
        from_decision = decisions["paired_contrasts"][key]
        require(abs(from_scenario["mean"] - from_decision["mean"]) < 1e-12 and
                abs(from_scenario["p025"] - from_decision["p025"]) < 1e-12 and
                abs(from_scenario["p975"] - from_decision["p975"]) < 1e-12,
                "paired synthetic contrast: " + key)
        require(from_scenario["p025"] <= from_scenario["median"] <=
                from_scenario["p975"] and
                0 <= from_scenario["share_above_zero"] <= 1,
                "synthetic contrast bounds: " + key)
    require(pilot["row_counts"]["summary"] == 5 and
            pilot["replicate_count"] == 250,
            "legacy pilot separated from 1024-scenario robustness")
    return True


def rows_and_summary(a, hashes):
    d, x = a["documentary"], a["entities"]
    h, p = a["literature"], a["primary"]
    sim, decisions = a["simulation"], a["decisions"]
    e = a["e5"]
    rows = []
    def add(layer, metric, value, population, claim, source):
        rows.append({
            "evidence_layer": layer,
            "metric": metric,
            "value": value,
            "denominator_or_scope": population,
            "scientific_interpretation": claim,
            "source_audit": source,
        })
    add("institutional_documentary", "official_source_documents", e["sources_registered"],
        "Seven prespecified UTN PDFs",
        "Public documentary seed corpus; not complete university coverage",
        REPORTS["e5"])
    add("institutional_documentary", "human_adjudicated_retrieval_cases",
        d["case_level_final_decisions_recorded"], "Selected top-k union plus nonretrieved controls",
        "Passage-level retrieval cases, not unique actions or faculty observations",
        REPORTS["documentary"])
    for grade, field in (("A","grades_A_direct"), ("B","grades_B_partial"),
                         ("C","grades_C_thematic_only")):
        add("institutional_documentary", "case_grade_" + grade, d[field],
            "199 selected case reviews",
            "Documentary evidence grade only; NOT intervention outcome",
            REPORTS["documentary"])
    add("institutional_entity_review", "unique_documentary_entities", x["documentary_entities_within_selected_sample"],
        "39 selected grade-A cases",
        "Human-adjudicated entity equivalence; NOT institution-wide inventory",
        REPORTS["entities"])
    for role in ROLES:
        add("institutional_entity_review", "distinct_" + role + "_entities",
            x["distinct_documentary_entities_by_role"][role],
            "39 selected grade-A cases",
            "Entity role, not independently observed teaching implementation",
            REPORTS["entities"])
    add("institutional_entity_review", "complete_P_A_I_triads",
        x["verified_complete_policy_action_indicator_triads"],
        "Six partial link proposals examined",
        "No complete link demonstrated among proposals; not proof of university absence",
        REPORTS["entities"])
    add("institutional_entity_review", "OCR_literal_quotations_recorded_certified",
        x["ocr_literal_verification_recorded_yes"], "23 OCR cases in selected grade-A set",
        "Recorded human check; software did not inspect original PDF images",
        REPORTS["entities"])
    add("exploratory_bibliography", "OpenAlex_candidate_records", h["n_corpus"],
        "Exploratory discovery corpus", "Not systematic or exhaustive PRISMA coverage",
        REPORTS["literature"])
    add("exploratory_bibliography", "reviewed_records", h["n_sample"],
        "Rank-stratified sample of 381", "Two-reader classification, not clinical trial-quality review",
        REPORTS["literature"])
    add("primary_literature", "impact_candidate_publications", p["n_target_impact_candidates"],
        "Selected candidate publications", "Candidate design only; not verified causal effects",
        REPORTS["primary"])
    add("primary_literature", "source_PDFs_audited", p["n_fulltext_or_document_pdf"],
        "28 impact candidates", "Five candidate PDFs remain missing",
        REPORTS["primary"])
    add("primary_literature", "DOI_identity_conflicts", p["n_doi_conflicts_between_bibliographic_metadata_and_source_pdf"],
        "23 available source documents", "Publication identity/metadata need reconciliation",
        REPORTS["primary"])
    add("primary_literature", "causal_effect_coefficients_qualified",
        p["n_qualified_causal_policy_coefficients"], "28 impact candidates",
        "No effect estimates eligible for empirical scenario calibration",
        REPORTS["primary"])
    add("synthetic_simulation", "scenarios", sim["scenarios"],
        "Eight-dimensional Latin hypercube", "Hypothetical parameter exploration, NOT observed UTN effects",
        REPORTS["simulation"])
    add("synthetic_simulation", "policy_evaluations", sim["total_policy_evaluations"],
        "1024 scenarios × 32 replicates × five policies",
        "Simulation evaluations, not independent human observations",
        REPORTS["simulation"])
    add("synthetic_simulation", "model_surrogate_count",
        len(decisions["surrogate_models"]), "Synthetic policy contrasts",
        "Surrogate fit concerns simulator behavior, not external validity or pedagogy",
        REPORTS["decisions"])
    winners = [
        {"policy": policy, "scenario_benefit_only_wins": count,
         "scenarios": sim["scenarios"],
         "selection_rule": "highest synthetic mean benefit only; ignores costs and equity"}
        for policy, count in sorted(sim["wins_by_mean_policy"].items())
    ]
    contrasts = []
    for name in ("P3_minus_P1_paired", "P3_minus_P4_paired"):
        value = sim["paired_policy_contrasts"][name]
        contrasts.append({
            "synthetic_paired_comparison": name,
            "scenario_mean": value["mean"], "scenario_median": value["median"],
            "scenario_p025": value["p025"], "scenario_p975": value["p975"],
            "share_positive_over_1024_scenarios": value["share_above_zero"],
            "interpretation": "Scenario-design dispersion; NOT empirical CI or causal effect",
        })
    summary = {
        "status": "CROSS-SOURCE PUBLIC AGGREGATE CHECKS PASSED; NONCAUSAL SYNTHESIS ONLY",
        "source_audit_sha256": hashes,
        "public_sources_only": True,
        "evidence_layers": {
            "public_UTN_seed_PDFs": e["sources_registered"],
            "adjudicated_documentary_cases": d["case_level_final_decisions_recorded"],
            "direct_documentary_cases": d["grades_A_direct"],
            "distinct_entities_within_selected_A_cases": x["documentary_entities_within_selected_sample"],
            "verified_complete_triads_among_six_proposals": 0,
            "exploratory_bibliographic_records": h["n_corpus"],
            "human_screened_bibliographic_sample": h["n_sample"],
            "impact_candidates": p["n_target_impact_candidates"],
            "audited_primary_documents": p["n_fulltext_or_document_pdf"],
            "qualified_causal_coefficients": 0,
            "synthetic_scenarios": sim["scenarios"],
            "synthetic_policy_evaluations": sim["total_policy_evaluations"],
        },
        "methodological_gates": {
            "documentary_case_results_reportable_with_sample_qualification": True,
            "deduplicated_entity_counts_reportable_with_selected_subset_qualification": True,
            "P_A_I_chain_verified": False,
            "teacher_or_student_empirical_outcomes_present": False,
            "simulation_effects_empirically_calibrated": False,
            "full_literature_risk_of_bias_review_completed": False,
            "systematic_review_PRISMA_claim_allowed": False,
            "institutional_absence_claim_allowed": False,
            "university_wide_recall_estimable_from_top_k_sample": False,
        },
        "limitations": [
            "Separate documentary, bibliographic and synthetic populations; never pool denominators.",
            "Review forms document human judgments; the integrator does not inspect seven original PDFs.",
            "No verified complete policy-action-indicator triad within six investigated proposals.",
            "A zero verified triad count does not mean the university has no initiatives or indicators.",
            "Two human-certified OCR quotations are recorded, not independently revalidated by this script.",
            "Five impact candidate PDFs are missing; two DOI discrepancies and formal risk-of-bias review remain open.",
            "Simulation percentiles and benefit-winner counts are conditional on hypothetical assumptions, not confidence intervals or effect estimates.",
            "2024-2025 reports cannot establish enactment of the updated September 2026 UTN educational model.",
        ],
        "privacy": {
            "individual_case_identifiers_exported": False,
            "source_passages_exported": False,
            "reviewer_notes_exported": False,
            "private_entity_mapping_accessed": False,
            "student_or_teacher_data_accessed": False,
        },
    }
    return rows, winners, contrasts, summary


def csv_bytes(rows, fields):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="raise", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        safe = {}
        for field in fields:
            value = str(row.get(field, ""))
            if ((value.lstrip().startswith(("=", "+", "-", "@")) and not re.fullmatch(r"[+-]?(?:\\d+(?:\\.\\d*)?|\\.\\d+)(?:[eE][+-]?\\d+)?", value.strip())) or value.startswith(("\t", "\r", "\n"))):
                value = "'" + value
            safe[field] = value
        writer.writerow(safe)
    return buffer.getvalue().encode("utf-8-sig")


def write_report(rows, winners, contrasts, summary, out=OUT):
    out = Path(out)
    if out.exists():
        raise FileExistsError("Phase-35 report already exists; refusing to overwrite")
    out.mkdir(parents=True)
    (out / "audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "TABLE_1_EVIDENCE_LAYERS.csv").write_bytes(
        csv_bytes(rows, list(rows[0])))
    (out / "TABLE_2_SYNTHETIC_WINNERS.csv").write_bytes(
        csv_bytes(winners, list(winners[0])))
    (out / "TABLE_3_SYNTHETIC_PAIRED_CONTRASTS.csv").write_bytes(
        csv_bytes(contrasts, list(contrasts[0])))
    (out / "README.md").write_text(
        "# UTN-PEDLAB phase 35: cross-source, noncausal evidence synthesis\n\n"
        "Read-only integration of *public aggregate* audits from the existing "
        "seven-source UTN documentary study, an exploratory OpenAlex sample, "
        "and synthetic five-policy simulations. These are **different units "
        "of analysis** and must never be pooled or used to infer causal "
        "educational improvements.\n\n"
        "TABLE_1 describes evidence scope; TABLE_2 counts benefit-only "
        "simulation winners under assumed parameters; TABLE_3 reports "
        "scenario-conditioned paired contrasts (NOT confidence intervals "
        "or empirical outcomes). The documentary review gives 39 direct "
        "cases and 31 distinct entities within that selected subset; zero "
        "complete P-A-I triads were verified among six proposals. "
        "These do not establish absence of programs at the university.\n\n"
        "The literature review is exploratory, with five missing candidate "
        "PDFs, two unresolved DOI discrepancies and zero qualified causal "
        "policy coefficients. No raw documents, private cases or individual "
        "records are read or exported.\n",
        encoding="utf-8")
    print("SUCCESS: phase-35 cross-source scientific consistency audit")
    print("PRIVATE RECORDS READ: 0")
    print("OUTPUT:", out)
    print("FILES:", ", ".join(sorted(p.name for p in out.iterdir())))
    print("VALIDATED CAUSAL PEDLAB EFFECTS: 0; VERIFIED COMPLETE TRIADS: 0")
    return summary


def run(root=Path("."), out=None):
    audits, hashes = load(root)
    validate(audits)
    rows, winners, contrasts, summary = rows_and_summary(audits, hashes)
    target = Path(out) if out is not None else Path(root) / OUT
    return write_report(rows, winners, contrasts, summary, target)


if __name__ == "__main__":
    run()
