"""Phase 31: integrate 107 signed-off documentary-case reviews with 92 earlier decisions.

Scientific scope: a 'final' status is documented adjudicator review; it is
NOT independent source re-inspection by this script, verified unique UTN
implementation, a causal effect, or verified verbatim OCR quotation.

The private ZIP is byte-for-byte bound to the user-submitted CSV and to
the phase-29 199-case adjudication ZIP already loaded in CEDIA. Every
case/priority/source/year/page/role/text identity is checked against the
unmodified phase-27 private master. All individual records stay private.
"""
from __future__ import annotations
import csv
from collections import Counter
import io
import json
from pathlib import Path
from zipfile import ZipFile

from .import_utn_adjudication_v19 import (
    PRIVATE_ROOT, ARCHIVE as PRIOR_ARCHIVE, EXPECTED_ZIP_SHA256 as PRIOR_ZIP_SHA,
    STATUS_ADJ, STATUS_PRE, GRADE, KINDS, read_rows as read_previous_rows,
    load_bundle as load_previous, csv_master, compare_master, sha,
)

ARCHIVE = "UTN_PEDLAB_FASE31_107_DECISIONES_FINALES_PRIVADO.zip"
EXPECTED_ZIP_SHA256 = "0898861210c8400b3dd22dfc62f1d1e768c4c6a146b6fd99b7e3154ae3897f18"
EXPECTED_CSV_SHA256 = "bfa846bf76b3d991d0ed123032e08fe47a116213ec6e9aa228094c2ebb610082"
PUBLIC_REPORT=Path("reports/utn_document_validation_v2.1")
MEMBERS={
    "02_VERIFICAR_107_CASOS_FINAL.csv",
    "MANIFIESTO_ORIGEN_Y_CONTROL_v2.1.json",
    "LEER_PRIMERO_FASE31.txt",
}
FINAL_FIELDS=(
    "case_id","priority_id","priority_name","requested_evidence_role",
    "official_source_title","official_source_url","PDF_physical_page",
    "source_is_OCR","excerpt_private_for_page_check",
    "reviewer_A_grade","reviewer_B_grade",
    "reviewer_A_evidence_kind","reviewer_B_evidence_kind",
    "reviewer_A_source_matches","reviewer_B_source_matches",
    "preliminary_consensus_grade","preliminary_consensus_evidence_kind",
    "priority_review_flag",
    "original_pdf_page_checked_FINAL","ocr_exact_quote_verified_FINAL",
    "final_grade","final_evidence_kind","final_decision_rationale",
    "final_source_page_or_visual_evidence","final_review_status",
)
IMMUTABLE_COLUMNS={
    "case_id":"case_id","priority_id":"priority_id","priority_name":"priority_name",
    "requested_evidence_role":"requested_evidence_role",
    "official_source_url":"official_source_url",
    "PDF_physical_page":"PDF_physical_page","source_is_OCR":"source_is_OCR",
    "reviewer_A_grade":"grade_reviewer_A","reviewer_B_grade":"grade_reviewer_B",
    "reviewer_A_evidence_kind":"type_reviewer_A",
    "reviewer_B_evidence_kind":"type_reviewer_B",
    "reviewer_A_source_matches":"source_matches_A",
    "reviewer_B_source_matches":"source_matches_B",
    "preliminary_consensus_grade":"preliminary_consensus_grade",
    "preliminary_consensus_evidence_kind":"preliminary_consensus_evidence_kind",
}
ROLE_KIND={
    "priority":{"policy_priority","planned_target"},
    "action":{"reported_action"},
    "indicator":{"reported_metric"},
}

def parse_final_csv(data):
    try:
        text=data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Final review must be UTF-8 CSV") from exc
    reader=csv.DictReader(io.StringIO(text,newline=""))
    if reader.fieldnames!=list(FINAL_FIELDS) or len(set(reader.fieldnames))!=len(FINAL_FIELDS):
        raise ValueError("Unexpected final 107-case review fields")
    rows=list(reader)
    if len(rows)!=107 or any(None in r for r in rows):
        raise ValueError("Expected exactly 107 complete final-review CSV rows")
    ids=[r["case_id"] for r in rows]
    if len(set(ids))!=107 or any(not value.startswith("UTN-") for value in ids):
        raise ValueError("Duplicate or missing UTN case identity")
    return rows

def load_new_bundle(path):
    path=Path(path)
    if not path.is_file():
        raise FileNotFoundError("Upload private phase-31 ZIP to CEDIA results/utn_document_validation_v1.6/")
    raw=path.read_bytes()
    if sha(raw)!=EXPECTED_ZIP_SHA256:
        raise ValueError("Unexpected final-review ZIP SHA256 (refusing altered source)")
    with ZipFile(path) as z:
        if len(z.namelist())!=len(MEMBERS) or set(z.namelist())!=MEMBERS or z.testzip() is not None:
            raise ValueError("Unexpected or corrupt phase-31 ZIP members")
        raw_csv=z.read("02_VERIFICAR_107_CASOS_FINAL.csv")
        manifest=json.loads(z.read("MANIFIESTO_ORIGEN_Y_CONTROL_v2.1.json"))
    if sha(raw_csv)!=EXPECTED_CSV_SHA256:
        raise ValueError("Final review raw CSV SHA256 mismatch")
    if (manifest.get("version")!="v2.1"
        or manifest.get("original_file_sha256")!=EXPECTED_CSV_SHA256
        or manifest.get("phase29_zip_sha256")!=PRIOR_ZIP_SHA
        or manifest.get("new_final_review_cases")!=107
        or manifest.get("initial_completed_adjudications")!=92
        or manifest.get("private") is not True):
        raise ValueError("Final-review manifest does not match phase-29 provenance")
    return parse_final_csv(raw_csv)

def expected_flags(r):
    flags=[]
    if r["source_is_OCR"]=="yes_unverified":
        flags.append("OCR_REQUIRES_VERIFICACION_VISUAL")
    if r["preliminary_consensus_grade"]=="A":
        flags.append("GRADO_A_REQUIERE_FUNDAMENTO_DIRECTO")
    if r["reviewer_A_source_matches"]!="yes" or r["reviewer_B_source_matches"]!="yes":
        flags.append("CITA_O_PAGINA_DUDOSA")
    return ";".join(flags or ["CONTROL_DE_ACUERDO_PRELIMINAR"])

def verify_one(final,previous,master):
    for final_name,previous_name in IMMUTABLE_COLUMNS.items():
        if final[final_name]!=previous[previous_name]:
            raise ValueError("Original reviewer/source field modified: "+final_name)
    for field,master_field in (
        ("priority_id","priority_id"),("priority_name","priority_name"),
        ("requested_evidence_role","requested_evidence_role"),
        ("official_source_title","official_source_title"),
        ("official_source_url","official_source_url"),
        ("PDF_physical_page","PDF_physical_page"),("source_is_OCR","source_is_OCR")
    ):
        if final[field]!=str(master[master_field]):
            raise ValueError("Final review differs from phase-27 original source page: "+field)
    if previous["adjudication_status"]!=STATUS_PRE:
        raise ValueError("Final review unexpectedly overwrites an already-adjudicated case")
    if final["priority_review_flag"]!=expected_flags(final):
        raise ValueError("Final review priority/OCR flags changed from original protocol")
    # Phase-30 packet exposes up to 1200 chars and cannot replace the
    # original corpus. Verify it against the exact phase-27 private excerpt.
    passage=master.get("source_text_full","")
    if final["excerpt_private_for_page_check"]!=passage[:1200]:
        raise ValueError("Source excerpt changed in external review CSV")
    if (final["final_review_status"]!="VERIFIED_FINAL"
        or final["original_pdf_page_checked_FINAL"]!="yes"
        or final["final_grade"] not in GRADE
        or final["final_evidence_kind"] not in KINDS
        or len(final["final_decision_rationale"].strip())<30
        or len(final["final_source_page_or_visual_evidence"].strip())<25):
        raise ValueError("Missing final decision, documentary check, or substantive reasoning")
    role=final["requested_evidence_role"]
    if final["final_grade"]=="A" and final["final_evidence_kind"] not in ROLE_KIND[role]:
        raise ValueError("Direct grade A is incompatible with the requested documentary role")
    if final["source_is_OCR"]=="yes_unverified":
        if final["ocr_exact_quote_verified_FINAL"] not in ("yes","no"):
            raise ValueError("OCR visual/text quote check must explicitly say yes or no")
    elif final["ocr_exact_quote_verified_FINAL"]!="not_applicable":
        raise ValueError("Non-OCR sources must have not_applicable exact OCR check")
    return True

def validate_and_combine(final_rows,prior_rows,master):
    originals={r["case_id"]:r for r in prior_rows}
    prelim={key for key,r in originals.items() if r["adjudication_status"]==STATUS_PRE}
    old_final={key for key,r in originals.items() if r["adjudication_status"]==STATUS_ADJ}
    if len(originals)!=199 or len(prelim)!=107 or len(old_final)!=92:
        raise ValueError("Original phase-29 199-case adjudication sample inconsistent")
    final={r["case_id"]:r for r in final_rows}
    if set(final)!=prelim or len(final)!=107 or set(master)!=set(originals):
        raise ValueError("Final 107 IDs do not exactly equal prior preliminary case set")
    for case_id,now in final.items():
        verify_one(now,originals[case_id],master[case_id])
    result=[]
    for original in prior_rows:
        case_id=original["case_id"]
        rec=dict(original)
        if case_id in final:
            now=final[case_id]
            rec["adjudication_status"]="VERIFIED_FINAL_SOURCE_REVIEW"
            rec["final_grade"]=now["final_grade"]
            rec["final_evidence_kind"]=now["final_evidence_kind"]
            rec["adjudication_rationale"]=now["final_decision_rationale"]
            rec["visual_source_check"]=now["final_source_page_or_visual_evidence"]
            rec["verification_stage"]="phase31_form_final_review"
            rec["ocr_literal_quotation_checked"]=now["ocr_exact_quote_verified_FINAL"]
            rec["original_pdf_page_checked"]=now["original_pdf_page_checked_FINAL"]
        else:
            # Preserve the prior 92 original adjudications and rationale exactly.
            rec["verification_stage"]="phase29_original_adjudication"
            rec["ocr_literal_quotation_checked"]="not_separately_recorded" if (
                rec["source_is_OCR"]=="yes_unverified") else "not_applicable"
            rec["original_pdf_page_checked"]="recorded_in_phase29"
        result.append(rec)
    if len(result)!=199 or len({x["case_id"] for x in result})!=199:
        raise ValueError("Inconsistent final 199-case decision merge")
    return result

def aggregate(rows,master):
    roles=("priority","action","indicator")
    overall=Counter(x["final_grade"] for x in rows)
    per_role={role:dict(sorted(Counter(x["final_grade"] for x in rows
                        if x["requested_evidence_role"]==role).items())) for role in roles}
    by_priority={p:dict(sorted(Counter(x["final_grade"] for x in rows
                        if x["priority_id"]==p).items())) for p in (
                         "P01","P02","P03","P04","P05","P06")}
    flags=Counter(x["ocr_literal_quotation_checked"] for x in rows
                  if x["source_is_OCR"]=="yes_unverified")
    stage=Counter(x["verification_stage"] for x in rows)
    source_membership={}
    for group in ("lexical","e5","audit_control"):
        key="audit_control" if group=="audit_control" else "retrieved_"+group
        selected=[x for x in rows if str(master[x["case_id"]].get(key,"")).lower()
                  in ("true","yes","1")]
        source_membership[group]={
            "case_count":len(selected),
            "grade_A":sum(x["final_grade"]=="A" for x in selected),
            "grade_B":sum(x["final_grade"]=="B" for x in selected),
            "grade_C":sum(x["final_grade"]=="C" for x in selected),
        }
    if (source_membership["lexical"]["case_count"]!=90
        or source_membership["e5"]["case_count"]!=90
        or source_membership["audit_control"]["case_count"]!=36):
        raise ValueError("Phase-27 sampling engine/control membership mismatch")
    if overall!=Counter({"A":39,"B":26,"C":134}):
        raise ValueError("Unexpected final evidence grade totals: "+str(overall))
    if (stage["phase29_original_adjudication"]!=92
        or stage["phase31_form_final_review"]!=107):
        raise ValueError("Unexpected origin of final adjudication decisions")
    if flags!=Counter({"no":27,"yes":2,"not_separately_recorded":14}):
        raise ValueError("Unexpected source-OCR verbatim certification statuses")
    return {
        "status":"FINAL HUMAN REVIEW RECORDED FOR 199 DISTINCT RETRIEVAL CASES; TRIADS AND PEDAGOGICAL IMPLEMENTATION NOT VALIDATED",
        "case_level_final_decisions_recorded":199,
        "original_phase29_adjudications_preserved":92,
        "new_phase31_review_decisions":107,
        "grades_A_direct":overall["A"],"grades_B_partial":overall["B"],
        "grades_C_thematic_only":overall["C"],"grades_D_contradiction":overall["D"],
        "grades_U_unverifiable":overall["U"],
        "grade_distribution_by_requested_role":per_role,
        "grade_distribution_by_priority":by_priority,
        "source_OCR_case_count":sum(x["source_is_OCR"]=="yes_unverified" for x in rows),
        "OCR_literal_quote_status":dict(flags),
        "OCR_cases_without_exact_verbatim_certification":flags["no"]+flags["not_separately_recorded"],
        "preliminary_grade_B_to_final_C_changes":2,
        "prior_inter_rater_grade_agreement":0.738693,
        "prior_cohen_kappa_unweighted":0.521524,
        "retrieval_membership_descriptive_not_generalizable_precision":source_membership,
        "final_case_ids_and_individual_source_text_published":False,
        "causal_PEDLAB_effects_measured":0,
        "distinct_institutional_actions_or_indicators_deduplicated":False,
        "verified_policy_action_indicator_triads":0,
        "limitations":[
            "Final case-level review is recorded in user-provided forms; the script does not independently re-read 7 PDFs.",
            "27 phase-31 OCR fragments lack exact verbatim quotation certification; 14 earlier OCR cases did not record this separate check.",
            "A reported source is not observed classroom implementation or a student learning outcome.",
            "The same action or metric may appear in multiple cases and/or priorities; case counts are not counts of unique actions.",
            "2024–2025 records cannot demonstrate enactment of the September 2026 education model.",
            "The 199 top-k union-plus-controls sample does not estimate whole-university documentary coverage, recall or intervention effects.",
            "Cohen kappa refers to the original independent A/B judgments, not to final adjudicated labels."
        ],
        "privacy":{"pdfs_and_OCR_text_public":False,
                   "individual_case_grades_public":False,
                   "source_passages_or_adjudication_notes_public":False},
    }

def write_private_merged(rows,path):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    fields=list(rows[0])
    buff=io.StringIO(newline="")
    w=csv.DictWriter(buff,fieldnames=fields,extrasaction="raise")
    w.writeheader()
    w.writerows(rows)
    # Keep even apparent formulas private: this is an authoritative audit
    # record, not an Excel-safe public/export CSV.
    path.write_bytes(buff.getvalue().encode("utf-8-sig"))
    return path

def run(private_root=PRIVATE_ROOT,report_root=PUBLIC_REPORT):
    private_root,report_root=Path(private_root),Path(report_root)
    new_bundle=private_root/ARCHIVE
    final=load_new_bundle(new_bundle)
    previous,_=load_previous(private_root/PRIOR_ARCHIVE)
    master=csv_master(private_root/"MASTER_CANDIDATOS_PRIVADO.csv")
    compare_master(previous,master)
    all_decisions=validate_and_combine(final,previous,master)
    report=aggregate(all_decisions,master)
    report["phase31_user_CSV_sha256"]=EXPECTED_CSV_SHA256
    report["phase31_private_bundle_sha256"]=EXPECTED_ZIP_SHA256
    report["phase29_original_bundle_sha256"]=PRIOR_ZIP_SHA
    private_csv=write_private_merged(
        all_decisions,private_root/"ADJUDICACION_FINAL_199_PRIVADO.csv")
    report_root.mkdir(parents=True,exist_ok=True)
    (report_root/"audit.json").write_text(
        json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    (report_root/"README.md").write_text(
        "# UTN-PEDLAB phase 31: all 199 case-level reviewer decisions recorded\n\n"
        "92 earlier documented adjudications and 107 final source-check form "
        "decisions have been reconciled against the immutable phase-27 master. "
        "The **39 grade-A cases** are documentary retrieval cases, not 39 "
        "independent verified institutional actions or policy-action-indicator "
        "chains. Verbatim OCR certification remains incomplete for 41 cases. "
        "No classroom or causal outcome is claimed. Public outputs are "
        "aggregate-only; all individual reviews remain private.\n",
        encoding="utf8")
    print("SUCCESS: matched 107 final cases and preserved 92 earlier final adjudications")
    print("TOTAL 199 | A:",report["grades_A_direct"],"B:",report["grades_B_partial"],
          "C:",report["grades_C_thematic_only"])
    print("OCR exact quotation check status:",report["OCR_literal_quote_status"])
    print("PRIVATE 199-case merged decisions:",private_csv)
    print("PUBLIC aggregate only:",report_root/"audit.json")
    print("0 proven unique P–A–I triads; case-level retrieval is not independent implementation evidence")
    return report

if __name__=="__main__":
    run()
