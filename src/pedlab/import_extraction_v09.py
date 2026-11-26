"""Audit imported COMPLETED phase-18 CSVs without publishing row-level evidence.

The 3 CSVs have been annotated, but source PDFs are not inside the ZIP.
This module verifies provenance against the adjudicated v0.7 private ZIP,
validates immutable bibliographic fields and exact IDs against the phase-18
blank templates, and reports ONLY aggregate QC. No causal inference.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

from .import_adjudication import (
    BUNDLE_NAME as ADJ_BUNDLE,
    PRIVATE_ROOT as ADJ_ROOT,
    read_csv_bytes,
    validate_rows,
    validate_zip as validate_adjudication_zip,
    verify_sampling_design,
)
from .prepare_evidence_extraction import (
    FIELDS_COMMON, GROUPS, build_rows,
)

PRIVATE_ROOT = Path("data/private/evidence_extraction_v0.9")
BUNDLE_NAME = "PEDLAB_HPC_EXTRACCION_COMPLETADA_PRIVADA_v0.9.zip"
EXPECTED_ZIP_SHA256 = "a742f316dae509225c7f97a44d7f26763fdfb8ed832c248eb6a0f28f0d4097d7"
PUBLIC_REPORT = Path("reports/evidence_extraction_import_v0.9")
OTHER_FILES = {"SHA256_ENTRADAS_v0.9.json", "LEER_ANTES_DE_IMPORTAR.txt"}
REQUIRED_INPUTS = {name for name,fields in GROUPS.values()}
METADATA = tuple(FIELDS_COMMON)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_completed_zip(path):
    path=Path(path)
    if path.resolve().parent != (Path.cwd()/PRIVATE_ROOT).resolve():
        raise ValueError("Completed extraction ZIP must remain in data/private/evidence_extraction_v0.9/")
    raw=path.read_bytes()
    if sha(raw)!=EXPECTED_ZIP_SHA256:
        raise ValueError("Unexpected ZIP content SHA256; refusing unreviewed changes")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        expected=REQUIRED_INPUTS|OTHER_FILES
        if set(names)!=expected or len(names)!=len(expected):
            raise ValueError("Unexpected ZIP members or duplicate filenames")
        if any("/" in item.filename or "\\" in item.filename or item.file_size>2_000_000
               for item in z.infolist()):
            raise ValueError("Unexpected ZIP paths/oversized members")
        parts={name:z.read(name) for name in names}
    manifest=json.loads(parts["SHA256_ENTRADAS_v0.9.json"].decode("utf-8"))
    described=manifest.get("source_files")
    if not isinstance(described,dict) or set(described)!=REQUIRED_INPUTS:
        raise ValueError("Missing input entries in manifest")
    for label,(filename,fields) in GROUPS.items():
        data=parts[filename]
        expected=described[filename]
        if sha(data)!=expected["sha256"]:
            raise ValueError("Hash mismatch: "+filename)
        if expected["rows"]!={"include_impact_candidate":28,
                               "include_context_candidate":62,"uncertain":22}[label]:
            raise ValueError("Unexpected manifest group count")
        if expected["cols"]!=len(METADATA)+len(fields):
            raise ValueError("Wrong field count in source manifest")
    return raw,parts,manifest


def validate_completed_rows(parts,expected_groups):
    completed={}
    reserved={}
    for label,(filename,editable) in GROUPS.items():
        source=parts[filename]
        with io.TextIOWrapper(io.BytesIO(source),encoding="utf-8-sig",newline="") as f:
            reader=csv.DictReader(f)
            headers=reader.fieldnames or []
            rows=list(reader)
        if headers!=list(METADATA)+list(editable):
            raise ValueError("Wrong column schema/order for: "+filename)
        if any(None in r for r in rows) or len(rows)!=len(expected_groups[label]):
            raise ValueError("Malformed/incorrect row count for "+filename)
        byid={r["openalex_id"]:r for r in rows}
        if len(byid)!=len(rows) or set(byid)!={r["openalex_id"] for r in expected_groups[label]}:
            raise ValueError("IDs changed/duplicated in: "+filename)
        expect={r["openalex_id"]:r for r in expected_groups[label]}
        for record in rows:
            baseline=expect[record["openalex_id"]]
            if any(str(record[name]).strip()!=str(baseline[name]).strip() for name in METADATA):
                raise ValueError("Original publication metadata or preliminary label changed: "+filename)
        completed[label]=rows
        reserved[label]=set(byid)
    if len(set.union(*reserved.values()))!=112:
        raise ValueError("Unexpected overlap between impact, context and uncertain")
    return completed


def group_field_counts(rows,editable):
    return {field:sum(bool((row.get(field) or "").strip()) for row in rows) for field in editable}


def summarize(completed,raw_sha,manifest):
    impact=completed["include_impact_candidate"]
    context=completed["include_context_candidate"]
    uncertain=completed["uncertain"]
    counts={
        "impact":len(impact),"context":len(context),"uncertain":len(uncertain),
        "excluded_not_reopened":38
    }
    source_access=collections.Counter(x["full_text_access"] for x in impact)
    study_status=collections.Counter(x["primary_study_verified"] for x in impact)
    bias=collections.Counter(x["risk_of_bias_judgment"] for x in impact)
    nonblank=group_field_counts(impact,GROUPS["include_impact_candidate"][1])
    estimate=sum(bool(x["point_estimate"].strip()) for x in impact)
    confirming=sum(bool(x["effect_size_se"].strip()) for x in impact)
    actual_pages=sum(bool(x["page_or_table_for_extraction"].strip()) and
        not x["page_or_table_for_extraction"].startswith("PDF adjunto:")
        for x in impact)
    context_counts=group_field_counts(context,GROUPS["include_context_candidate"][1])
    uncertain_counts=group_field_counts(uncertain,GROUPS["uncertain"][1])
    # Do not export content, sources, titles, IDs, notes or record-level decisions.
    report={
        "status":"PRELIMINARY USER-ANNOTATED MATRICES IMPORTED; NOT INDEPENDENTLY SOURCE-VERIFIED",
        "input_zip_sha256":raw_sha,
        "input_document_sha256":{key:rec["sha256"] for key,rec in manifest["source_files"].items()},
        "n_sample_original":150,
        "records":{
            "impact_candidate":counts["impact"],
            "context_candidate":counts["context"],
            "uncertain":counts["uncertain"],
            "excluded_unchanged_from_v0.7":38,
        },
        "impact_extraction":{
            "source_access_as_entered":dict(source_access),
            "primary_study_verification_claim_as_entered":dict(study_status),
            "risk_of_bias_judgment_as_entered":dict(bias),
            "records_with_doi":sum(bool(x["doi"]) for x in impact),
            "records_with_reported_sample_size":nonblank["n_participants"],
            "records_with_reported_faculty_count":nonblank["n_faculty"],
            "records_with_numeric_point_estimate_field":estimate,
            "records_with_effect_standard_error_field":confirming,
            "records_with_any_ci_lower_bound":nonblank["lower_95ci"],
            "records_with_any_ci_upper_bound":nonblank["upper_95ci"],
            "records_with_reported_per_teacher_cost":nonblank["reported_cost_per_teacher"],
            "records_with_source_reference_field_filled":nonblank["page_or_table_for_extraction"],
            "records_with_non_generic_page_or_table_location":actual_pages,
        },
        "context_extraction":{
            "n":len(context),"records_with_source_url_claim":context_counts["primary_source_url_verified"],
            "records_with_context_topic":context_counts["context_topic"],
        },
        "uncertain_extraction":{
            "n":len(uncertain),"records_with_primary_source_url":uncertain_counts["primary_source_url_verified"],
            "no_automatic_resolution":True,
        },
        "scientific_evidence_status":{
            "primary_source_pdfs_in_private_package":0,
            "primary_full_text_verified_independently_by_import_script":0,
            "risk_of_bias_assessed_by_import_script":0,
            "effect_estimates_independently_verified_by_import_script":0,
            "causal_effect_estimates_qualified_for_simulator":0,
            "pre_post_point_estimate_is_not_controlled_causal_effect":True,
        },
        "data_protection":{
            "record_level_labels_in_public_report":False,
            "doi_or_titles_in_public_report":False,
            "article_abstracts_in_public_report":False,
            "reviewer_notes_in_public_report":False,
        },
        "limitations":[
            "User annotations are not independently checked against journal PDFs",
            "No source full-text PDF is included in this ZIP",
            "Entries marked PDF consulted or primary verified remain unconfirmed by this import process",
            "21 or more source-location entries may be generic rather than exact pages",
            "No formal risk-of-bias ratings or validated causal intervention coefficients",
            "22 uncertain publications intentionally remain undecided",
            "Discovery was exploratory OpenAlex; this is not an exhaustive PRISMA review",
        ],
        "next_actions":[
            "Check DOI/publisher and source primary PDF for each impact candidate",
            "Prioritize quantitative comparative studies; validate effect denominators, CIs and design",
            "Carry out appropriate formal risk-of-bias evaluation before empirical policy calibration",
            "Keep 62 context articles and 22 uncertain cases separate from impact estimates",
        ],
    }
    return report


def main():
    path=PRIVATE_ROOT/BUNDLE_NAME
    raw,parts,manifest=load_completed_zip(path)
    raw_old,orig_parts,old_manifest=validate_adjudication_zip(ADJ_ROOT/ADJ_BUNDLE)
    reviewed=validate_rows(orig_parts,old_manifest)
    verify_sampling_design(reviewed)
    with open("reports/human_validation_design_v0.6/sample_manifest.csv",encoding="utf-8",newline="") as f:
        sample=list(csv.DictReader(f))
    reviewer_a=read_csv_bytes(orig_parts["02_FORMULARIO_REVISOR_A.csv"],"reviewer A")
    expected=build_rows(reviewed,reviewer_a,sample)
    completed=validate_completed_rows(parts,expected)
    summary=summarize(completed,sha(raw),manifest)
    out=PUBLIC_REPORT
    out.mkdir(parents=True,exist_ok=True)
    (out/"audit.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
        "# UTN-PEDLAB completed extraction v0.9: provisional annotation audit only\n\n"
        "Exact 28/62/22 rows and their immutable OpenAlex metadata matched the "
        "SHA256-verified private v0.7 adjudication bundle. The completed CSVs "
        "remained in data/private/; only aggregated field-completion and QC "
        "counts are public. Source PDF verification and formal bias analysis "
        "have NOT been independently performed by this importer.\n",encoding="utf-8"
    )
    print("SUCCESS: 112 annotated reference rows verified against 150-work original adjudication")
    print("Impact records:",summary["records"]["impact_candidate"],
          "Context:",summary["records"]["context_candidate"],
          "Uncertain:",summary["records"]["uncertain"])
    print("Only aggregate QC exported:",out)
    print("No primary PDFs were imported, no causal effects certified")


if __name__=="__main__":
    main()
