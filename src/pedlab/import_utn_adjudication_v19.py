"""Phase 29: import user-adjudicated UTN documentary evidence with STRICT provenance.

The supplied private v1.9 bundle contains 199 phase-27 cases:
92 fully adjudicated decisions and 107 *preliminary* exact reviewer
agreements. The 107 must NOT silently become final adjudications.

All individual records remain private. Public reports contain only
aggregated metrics and clearly separate adjudicated vs preliminary.
Authoritative controls: ZIP hash; embedded manifest; original XLSX and
normalized CSV hashes; 199 source/case/role/page/URL identities matched
against the private phase-27 MASTER_CANDIDATOS_PRIVADO.csv. Original
reviewer opinions and source records are not modified.
"""
from __future__ import annotations

from collections import Counter,defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

ARCHIVE="UTN_PEDLAB_ADJUDICACION_199_IMPORTAR_CEDIA_v1.9.zip"
EXPECTED_ZIP_SHA256="c0e14125fddf3f8eef1302b7a3b2d411c6a7a03ac6e9de6ef49354f4a4cedd28"
EXPECTED_CSV_SHA256="8686317c3d9e189bb7309314d5b244ad4c6628b9e97b5f54f9a4379f1132ec16"
EXPECTED_XLSX_SHA256="c15c7fb92e4137542857c448cc46d8d9a88f011fe0eb0a1c44629a9c5218f67f"
PRIVATE_ROOT=Path("results/utn_document_validation_v1.6")
PUBLIC_ROOT=Path("reports/utn_document_validation_v1.9")
MEMBERS={
    "adjudicacion_199_normalizada.csv",
    "manifest.json",
    "LEER_PRIMERO.txt",
    "ORIGINAL_ADJUDICACION_199_RESUELTA.xlsx",
}
FIELDS=(
    "case_id","priority_id","priority_name","requested_evidence_role",
    "official_source_url","PDF_physical_page","source_is_OCR",
    "grade_reviewer_A","grade_reviewer_B",
    "type_reviewer_A","type_reviewer_B",
    "source_matches_A","source_matches_B",
    "adjudication_status","final_grade","final_evidence_kind",
    "adjudication_rationale","visual_source_check",
    "preliminary_consensus_grade","preliminary_consensus_evidence_kind",
)
GRADE=set("ABCDU")
KINDS={
    "policy_priority","planned_target","reported_action","reported_metric",
    "direct_classroom_practice","student_outcome","other","unclear",
}
ROLE={"priority","action","indicator"}
STATUS_ADJ="ADJUDICADO"
STATUS_PRE="CONCORDANCIA PRELIMINAR — VERIFICAR"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def read_rows(data):
    rdr=csv.DictReader(io.StringIO(data.decode("utf-8-sig"),newline=""))
    if rdr.fieldnames!=list(FIELDS) or len(set(rdr.fieldnames))!=len(FIELDS):
        raise ValueError("Unexpected normalized decision CSV schema")
    rows=list(rdr)
    if len(rows)!=199 or any(None in r for r in rows):
        raise ValueError("Adjudication sidecar must have exactly 199 valid records")
    ids=[r["case_id"] for r in rows]
    if any(not i.startswith("UTN-") for i in ids) or len(set(ids))!=199:
        raise ValueError("Missing or repeated UTN source case identities")
    return rows

def review_decision(row):
    a=row["grade_reviewer_A"]; b=row["grade_reviewer_B"]
    ka=row["type_reviewer_A"];kb=row["type_reviewer_B"]
    if a not in GRADE or b not in GRADE or ka not in KINDS or kb not in KINDS:
        raise ValueError("Invalid reviewer grade or evidence category")
    if row["requested_evidence_role"] not in ROLE or row["priority_id"] not in (
        "P01","P02","P03","P04","P05","P06"):
        raise ValueError("Invalid requested priority or role")
    try:
        if int(row["PDF_physical_page"])<=0:
            raise ValueError("Nonpositive PDF page")
    except (TypeError,ValueError) as exc:
        raise ValueError("Invalid PDF physical page") from exc
    if row["source_is_OCR"] not in ("yes_unverified","no_native"):
        raise ValueError("Unexpected source OCR status")
    if row["source_matches_A"] not in ("yes","no","unclear"):
        raise ValueError("Invalid original-source check A")
    if row["source_matches_B"] not in ("yes","no","unclear"):
        raise ValueError("Invalid original-source check B")
    st=row["adjudication_status"]
    if st==STATUS_ADJ:
        if (row["final_grade"] not in GRADE
            or row["final_evidence_kind"] not in KINDS
            or not row["adjudication_rationale"].strip()
            or not row["visual_source_check"].strip()
            or row["preliminary_consensus_grade"]
            or row["preliminary_consensus_evidence_kind"]):
            raise ValueError("Incomplete or contaminated finalized adjudication")
        kind=row["final_evidence_kind"]
        role=row["requested_evidence_role"]
        if row["final_grade"]=="A" and (
            (role=="priority" and kind not in ("policy_priority","planned_target"))
            or (role=="action" and kind!="reported_action")
            or (role=="indicator" and kind!="reported_metric")):
            raise ValueError("Grade A source does not directly match requested role")
    elif st==STATUS_PRE:
        if (a!=b or ka!=kb or row["final_grade"] or row["final_evidence_kind"]
            or row["adjudication_rationale"] or row["visual_source_check"]
            or row["preliminary_consensus_grade"]!=a
            or row["preliminary_consensus_evidence_kind"]!=ka):
            raise ValueError("Premature or mismatched preliminary consensus")
    else:
        raise ValueError("Unexpected adjudication status")
    return st

def load_bundle(archive):
    archive=Path(archive)
    if not archive.is_file():
        raise FileNotFoundError("Upload private adjudication ZIP to phase-27 results/ first")
    if sha(archive.read_bytes())!=EXPECTED_ZIP_SHA256:
        raise ValueError("Unrecognized ZIP SHA256: do not import modified workbook/decisions")
    with ZipFile(archive) as z:
        if len(z.namelist())!=len(MEMBERS) or set(z.namelist())!=MEMBERS:
            raise ValueError("Unexpected package contents")
        if z.testzip() is not None:
            raise ValueError("Damaged ZIP")
        objects={name:z.read(name) for name in MEMBERS}
    if (sha(objects["adjudicacion_199_normalizada.csv"])!=EXPECTED_CSV_SHA256 or
        sha(objects["ORIGINAL_ADJUDICACION_199_RESUELTA.xlsx"])!=EXPECTED_XLSX_SHA256):
        raise ValueError("Source XLSX or normalized decision CSV altered")
    manifest=json.loads(objects["manifest.json"].decode("utf8"))
    if (manifest.get("version")!="v1.9"
        or manifest.get("records")!=199 or manifest.get("adjudicated")!=92
        or manifest.get("preliminary_consensus")!=107
        or manifest.get("normalized_csv_sha256")!=EXPECTED_CSV_SHA256
        or manifest.get("original_workbook_sha256")!=EXPECTED_XLSX_SHA256
        or manifest.get("private") is not True):
        raise ValueError("Adjudication manifest differs from expected sample")
    rows=read_rows(objects["adjudicacion_199_normalizada.csv"])
    statuses=Counter(review_decision(r) for r in rows)
    if statuses[STATUS_ADJ]!=92 or statuses[STATUS_PRE]!=107:
        raise ValueError("Changed number of validated vs preliminary cases")
    return rows,manifest

def csv_master(path):
    p=Path(path)
    if not p.exists():
        raise FileNotFoundError("No phase-27 private master. Run phase 27, without overriding distributed reviewer packets.")
    rdr=csv.DictReader(io.StringIO(p.read_text(encoding="utf-8-sig"),newline=""))
    rows=list(rdr)
    if len(rows)!=199 or len({r["case_id"] for r in rows})!=199:
        raise ValueError("Phase-27 master must contain exactly 199 unique case IDs")
    return {r["case_id"]:r for r in rows}

def compare_master(rows,master):
    ids={r["case_id"] for r in rows}
    if ids!=set(master):
        raise ValueError("199 reviewer case IDs differ from private phase-27 master")
    for r in rows:
        m=master[r["case_id"]]
        checks=(
            ("priority_id","priority_id"),
            ("priority_name","priority_name"),
            ("requested_evidence_role","requested_evidence_role"),
            ("official_source_url","official_source_url"),
            ("PDF_physical_page","PDF_physical_page"),
            ("source_is_OCR","source_is_OCR"),
        )
        for left,right in checks:
            if str(r[left]).strip()!=str(m[right]).strip():
                raise ValueError("Adjudication/master mismatch: "+left+" in "+r["case_id"])
    return True

def cohen_kappa(rows):
    categories=sorted(set([r["grade_reviewer_A"] for r in rows]+
                          [r["grade_reviewer_B"] for r in rows]))
    n=len(rows)
    pa=Counter(r["grade_reviewer_A"] for r in rows)
    pb=Counter(r["grade_reviewer_B"] for r in rows)
    observed=sum(r["grade_reviewer_A"]==r["grade_reviewer_B"] for r in rows)/n
    expected=sum(pa[c]*pb[c] for c in categories)/(n*n)
    return observed,(observed-expected)/(1-expected) if expected<1 else None

def summarize(rows,master,archive_hash):
    observed,kappa=cohen_kappa(rows)
    adj=[r for r in rows if r["adjudication_status"]==STATUS_ADJ]
    pre=[r for r in rows if r["adjudication_status"]==STATUS_PRE]
    grade_adj=Counter(r["final_grade"] for r in adj)
    grade_pre=Counter(r["preliminary_consensus_grade"] for r in pre)
    by_role={}
    for role in ("priority","action","indicator"):
        ad=[r for r in adj if r["requested_evidence_role"]==role]
        pr=[r for r in pre if r["requested_evidence_role"]==role]
        by_role[role]={
            "n_adjudicated":len(ad),
            "adjudicated_grade_counts":dict(sorted(Counter(x["final_grade"] for x in ad).items())),
            "n_preliminary_consensus":len(pr),
            "preliminary_grade_counts":dict(sorted(Counter(x["preliminary_consensus_grade"] for x in pr).items())),
        }
    by_priority={}
    for priority in ("P01","P02","P03","P04","P05","P06"):
        ad=[r for r in adj if r["priority_id"]==priority]
        pr=[r for r in pre if r["priority_id"]==priority]
        by_priority[priority]={
            "adjudicated":len(ad),
            "adjudicated_grade_A":sum(x["final_grade"]=="A" for x in ad),
            "preliminary_consensus":len(pr),
            "preliminary_grade_A":sum(x["preliminary_consensus_grade"]=="A" for x in pr),
        }
    retrieved=Counter()
    for r in rows:
        m=master[r["case_id"]]
        for engine in ("lexical","e5"):
            if str(m["retrieved_"+engine]).strip().lower() in ("true","1","yes"):
                retrieved[engine]+=1
        if str(m["audit_control"]).strip().lower() in ("true","1","yes"):
            retrieved["control"]+=1
    if retrieved["lexical"]!=90 or retrieved["e5"]!=90:
        raise ValueError("Invalid master engine inclusion counts")
    same_kind=sum(r["type_reviewer_A"]==r["type_reviewer_B"] for r in rows)
    report={
        "status":"92 ADJUDICATED, 107 PRELIMINARY CONSENSUS; FULL 199-CASE ADJUDICATION NOT YET COMPLETE",
        "source":"private v1.9 adjudication bundle, exact match to phase-27 CEDIA master",
        "archive_sha256":archive_hash,
        "total_cases":len(rows),
        "adjudicated_cases":len(adj),
        "preliminary_consensus_cases":len(pre),
        "agreement_raw_grade":round(observed,6),
        "cohen_kappa_unweighted_grade":round(kappa,6) if kappa is not None else None,
        "exact_grade_agreements":sum(r["grade_reviewer_A"]==r["grade_reviewer_B"] for r in rows),
        "evidence_kind_agreements":same_kind,
        "adjudicated_grade_counts":dict(sorted(grade_adj.items())),
        "preliminary_consensus_grade_counts":dict(sorted(grade_pre.items())),
        "adjudicated_grade_A_by_role":{
            role:by_role[role]["adjudicated_grade_counts"].get("A",0) for role in by_role
        },
        "by_role":by_role,"by_priority":by_priority,
        "unverified_OCR_case_total":sum(r["source_is_OCR"]=="yes_unverified" for r in rows),
        "OCR_cases_adjudicated_with_review_record":sum(
            r["source_is_OCR"]=="yes_unverified" for r in adj),
        "OCR_cases_in_preliminary_consensus":sum(
            r["source_is_OCR"]=="yes_unverified" for r in pre),
        "phase27_engine_source_membership_counts":dict(retrieved),
        "qualified_causal_PEDLAB_effects":0,
        "precision_or_recall_estimated":False,
        "policy_action_indicator_triads_validated":False,
        "limitations":[
            "Grade A validates at most the assigned documentary role, not an institutional implementation outcome.",
            "107 exact reviewer agreements are provisional; they have no signed final adjudication or systematic visual recheck.",
            "This case-weighted sample includes top-5 engine retrievals plus controls; not a census or random sample of UTN documentation.",
            "Case counts are NOT counts of distinct institutional activities, indicators or independent observations.",
            "Reviewer-sidecar visual verification is recorded, not independently repeated by this importer.",
            "2024/2025 reports cannot prove implementation of the September 2026 education model.",
            "No independent causal learning-effect estimates or measured teaching competencies."
        ],
        "privacy":{"source_excerpts_published":False,"case_ids_published":False,
                   "rationale_or_review_notes_published":False,
                   "original_excel_published":False}
    }
    return report

def import_adjudication(private_root=PRIVATE_ROOT,report_root=PUBLIC_ROOT):
    private_root,report_root=Path(private_root),Path(report_root)
    archive=private_root/ARCHIVE
    rows,manifest=load_bundle(archive)
    master=csv_master(private_root/"MASTER_CANDIDATOS_PRIVADO.csv")
    compare_master(rows,master)
    report=summarize(rows,master,sha(archive.read_bytes()))
    # Private merged decision file: preserve ALL final-vs-preliminary labels.
    private_path=private_root/"ADJUDICACION_199_IMPORTADA_PRIVADA.csv"
    data=archive.read_bytes()
    with ZipFile(io.BytesIO(data)) as z:
        private_path.write_bytes(z.read("adjudicacion_199_normalizada.csv"))
    report_root.mkdir(parents=True,exist_ok=True)
    (report_root/"audit.json").write_text(
        json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    (report_root/"README.md").write_text(
        "# UTN-PEDLAB phase 29: adjudication results, privacy-safe aggregate\n\n"
        "N=199, of which 92 completed adjudications; 107 concordant reviewer "
        "decisions remain *preliminary*. Do not claim 199 certified final links. "
        "Both source and case identities were matched against the private "
        "phase-27 master prior to reporting. No source text, reviewer note, "
        "individual decision, Excel or original PDF is published.\n",encoding="utf8")
    print("SUCCESS: 199 identities match phase-27 master; 92 adjudicated, 107 preliminary")
    print("Adjudicated grade totals:",report["adjudicated_grade_counts"])
    print("Preliminary (NOT final) grade totals:",report["preliminary_consensus_grade_counts"])
    print("Grade agreement:",report["agreement_raw_grade"],
          "Cohen kappa:",report["cohen_kappa_unweighted_grade"])
    print("Private merged labels:",private_path)
    print("Public aggregate ONLY:",report_root/"audit.json")
    print("No verified teaching effects or institutional policy-action-indicator triads.")
    return report

if __name__=="__main__":
    import_adjudication()
