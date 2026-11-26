"""Validate private 23-PDF evidence archive v1.1 against prior PEDLAB adjudication.

Only aggregate counts and hashes are written into reports/. No article
text, PDF, identifiers, individual result rows or reviewer notes are
published. Source/full-text and effect extraction are preliminary,
not formal risk-of-bias adjudication or causal model calibration.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

PRIVATE_ROOT=Path("data/private/primary_sources_v1.1")
BUNDLE_NAME="UTN_PEDLAB_HPC_EVIDENCIA_23_PDF_v1.1.zip"
EXPECTED_ZIP_SHA256="4be451867c6674c4325706023f9e04632f6402c8a04f3673e618b7ab26bcc59f"
PREVIOUS_SOURCE=Path("data/private/evidence_extraction_v0.9/PEDLAB_HPC_EXTRACCION_COMPLETADA_PRIVADA_v0.9.zip")
PREVIOUS_PUBLIC=Path("reports/evidence_extraction_import_v0.9/audit.json")
PUBLIC_REPORT=Path("reports/primary_source_verification_v1.1")
CSV_MAIN="01_MATRIZ_28_REFERENCIAS_PRIVADA.csv"
CSV_RESULTS="02_RESULTADOS_16_EXTRAIDOS_PRIVADOS.csv"
CSV_WARNINGS="03_ALERTAS_METODOLOGICAS_PRIVADAS.csv"
CSV_PDFS="04_MANIFIESTO_23_PDF_PRIVADO.csv"
XLSX="UTN_PEDLAB_AUDITORIA_INTEGRAL_28_23_PDF_v1.1.xlsx"
MANIFEST="05_MANIFIESTO_PRIVADO_v1.1.json"
README="06_LEER_PRIMERO_PRIVADO_ES.txt"
ROOT_FILES={CSV_MAIN,CSV_RESULTS,CSV_WARNINGS,CSV_PDFS,XLSX,MANIFEST,README}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def csv_read(raw,where):
    with io.TextIOWrapper(io.BytesIO(raw),encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        fields=reader.fieldnames or []
        rows=list(reader)
    if not fields or len(set(fields))!=len(fields) or any(None in row for row in rows):
        raise ValueError("Invalid CSV field names/rows: "+where)
    return rows

def normalize_doi(v):
    return (v or "").strip().lower().replace("https://doi.org/","").replace("http://doi.org/","").replace("doi:","").rstrip(".,;")

def verify_bundle(path):
    path=Path(path)
    if path.resolve().parent!=(Path.cwd()/PRIVATE_ROOT).resolve():
        raise ValueError("Stage 21 private ZIP must be placed under data/private/primary_sources_v1.1/")
    payload=path.read_bytes()
    if sha(payload)!=EXPECTED_ZIP_SHA256:
        raise ValueError("The uploaded ZIP does not match the SHA256-pinned source archive")
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        filelist=z.infolist()
        names=[x.filename for x in filelist]
        pdfnames=[n for n in names if n.startswith("pdf/") and n.lower().endswith(".pdf")]
        if len(names)!=len(set(names)) or len(pdfnames)!=23 or set(names)!=(ROOT_FILES|set(pdfnames)):
            raise ValueError("Wrong/duplicate ZIP member inventory")
        if any(n.startswith("/") or ".." in Path(n).parts or "\\" in n for n in names):
            raise ValueError("ZIP path traversal or absolute name refused")
        if any(x.file_size>17_000_000 or x.compress_size>17_000_000 for x in filelist):
            raise ValueError("ZIP member above predeclared size bound")
        if sum(x.file_size for x in filelist)>60_000_000:
            raise ValueError("ZIP uncompressed size is excessive")
        parts={n:z.read(n) for n in names}
    manifest=json.loads(parts[MANIFEST].decode("utf-8"))
    known=manifest["file_sha256"]
    if set(known)!=set(names)-{MANIFEST,README}:
        raise ValueError("Private evidence manifest has missing/unexpected files")
    for name,want in known.items():
        if sha(parts[name])!=want:
            raise ValueError("Failed source SHA256 check: "+name)
    if len(pdfnames)!=manifest["pdf_verified_by_title"]:
        raise ValueError("PDF count inconsistent with manifest")
    if manifest["e5_candidates"]!=28 or manifest["missing_pdf_candidates"]!=[2,6,8,23,24]:
        raise ValueError("Unexpected bibliography/sample design")
    if manifest["causal_effects_certified"]!=0 or manifest["formal_RoB_assessments"]!=0:
        raise ValueError("Unreviewed claim of certified effects or formal RoB")
    for filename in pdfnames:
        if not parts[filename].startswith(b"%PDF-"):
            raise ValueError("PDF header missing: "+filename)
    return parts,manifest,sha(payload)

def verify_rows(parts,manifest):
    candidates=csv_read(parts[CSV_MAIN],CSV_MAIN)
    pdfs=csv_read(parts[CSV_PDFS],CSV_PDFS)
    results=csv_read(parts[CSV_RESULTS],CSV_RESULTS)
    warnings=csv_read(parts[CSV_WARNINGS],CSV_WARNINGS)
    if len(candidates)!=28 or len(pdfs)!=23 or len(results)!=16 or len(warnings)!=27:
        raise ValueError("Expected 28 candidates, 23 PDF, 16 outcomes and 27 warning rows")
    ids=[r["openalex_id"] for r in candidates]
    nums=[int(r["catalogo_numero"]) for r in candidates]
    if len(set(ids))!=28 or nums!=list(range(1,29)):
        raise ValueError("Duplicate or reordered study identities")
    bynum={int(r["catalogo_numero"]):r for r in candidates}
    matched=[r for r in candidates if r["pdf_en_zip"]=="SI"]
    missing=[int(r["catalogo_numero"]) for r in candidates if r["pdf_en_zip"]=="NO"]
    if len(matched)!=23 or missing!=[2,6,8,23,24]:
        raise ValueError("Unexpected PDF-to-candidate mapping")
    if any(r["pasa_a_modelo_causal"]!="NO" for r in candidates):
        raise ValueError("Must not automatically certify causal effects")
    if sum(r["coincidencia_doi"]=="DOI_DISCREPANTE" for r in candidates)!=2:
        raise ValueError("Both DOI metadata/source mismatches must be retained")
    pdf_keys={r["nombre_en_paquete"] for r in pdfs}
    if len(pdf_keys)!=23:
        raise ValueError("Duplicate PDF source filenames")
    if {r["archivo_pdf"] for r in matched}!=pdf_keys:
        raise ValueError("PDF manifest does not match candidate mapping")
    if set("pdf/"+x for x in pdf_keys)!={n for n in parts if n.startswith("pdf/")}:
        raise ValueError("PDF filenames not in archive")
    for r in pdfs:
        candidate=bynum[int(r["catalogo_numero"])]
        if r["openalex_id"]!=candidate["openalex_id"] or r["pdf_sha256"]!=sha(parts["pdf/"+r["nombre_en_paquete"]]):
            raise ValueError("Source file hash or identity mismatch")
        if normalize_doi(r["doi_en_openalex"])!=normalize_doi(candidate["doi_openalex"]):
            raise ValueError("OpenAlex DOI changed between matrices")
    for r in results:
        if r["efecto_causal_certificado"]!="NO" or r["openalex_id"]!=bynum[int(r["catalogo_numero"])]["openalex_id"]:
            raise ValueError("Outcomes contain unknown study/unsupported causal claim")
        a,b=r["media_pre_intervencion"],r["media_post_intervencion"]
        if a and b:
            if abs((float(b)-float(a))-float(r["cambio_post_menos_pre"]))>1.0e-5:
                raise ValueError("Reported descriptive pre-post change does not match source values")
            if r["media_pre_control"] and r["media_post_control"]:
                c=float(r["media_post_control"])-float(r["media_pre_control"])
                if abs((float(b)-float(a)-c)-float(r["diferencia_cambios_descriptiva"]))>1.0e-5:
                    raise ValueError("Descriptive difference-of-changes mismatch")
    for r in warnings:
        if r["riesgo_sesgo_formal_completo"]!="NO":
            raise ValueError("False assertion of completed formal risk of bias")
        if r["openalex_id"]!=bynum[int(r["catalogo_numero"])]["openalex_id"]:
            raise ValueError("Warning linked to unknown publication")
    return candidates,pdfs,results,warnings

def verify_previous_private_baseline(candidates):
    old_audit=json.loads(PREVIOUS_PUBLIC.read_text(encoding="utf-8"))
    if sha(PREVIOUS_SOURCE.read_bytes())!=old_audit["input_zip_sha256"]:
        raise ValueError("Historical v0.9 completed private extraction ZIP changed")
    with zipfile.ZipFile(PREVIOUS_SOURCE) as z:
        old=csv_read(z.read("01_IMPACTO_28_CANDIDATOS_PRIVADO.csv"),"v0.9 original matrix")
    if len(old)!=28:
        raise ValueError("Missing original 28 study candidates")
    for now,prior in zip(candidates,old):
        if (now["openalex_id"]!=prior["openalex_id"] or
            int(now["e5_rank"])!=int(prior["e5_rank"]) or
            normalize_doi(now["doi_openalex"])!=normalize_doi(prior["doi"]) or
            now["titulo"]!=prior["title"]):
            raise ValueError("Baseline candidate title/DOI/rank/openalex_id changed")
    return sha(PREVIOUS_SOURCE.read_bytes())

def aggregate(candidates,pdfs,results,warnings,source_hash,baseline_hash):
    types=collections.Counter(r["tipo_de_evidencia"] for r in candidates if r["pdf_en_zip"]=="SI")
    status=collections.Counter(r["coincidencia_doi"] for r in candidates)
    return {
        "status":"23 SOURCE PDFS AUDITED AND SHA256 VERIFIED; ZERO CAUSAL EFFECTS CERTIFIED",
        "input_private_zip_sha256":source_hash,
        "baseline_v0.9_sha256":baseline_hash,
        "n_target_impact_candidates":28,
        "n_fulltext_or_document_pdf":len(pdfs),
        "n_candidates_missing_pdf":5,
        "n_executive_summaries_not_complete_studies":sum(r["tipo_archivo"]=="PDF_INFORME_EJECUTIVO" for r in candidates),
        "n_doi_conflicts_between_bibliographic_metadata_and_source_pdf":status["DOI_DISCREPANTE"],
        "n_descriptive_outcome_rows":len(results),
        "n_methodological_alerts":len(warnings),
        "study_design_class_counts":dict(types),
        "n_qualified_causal_policy_coefficients":0,
        "n_formal_risk_of_bias_evaluations":0,
        "private_source_fulltext_exported_to_public":False,
        "private_titles_doi_ids_or_results_exported_to_public":False,
        "limitations":[
            "PDF title matching and DOI front-matter audit are preliminary; two DOI identities conflict and require editorial reconciliation",
            "The PDFs were submitted by the user; five selected candidates lack PDFs",
            "Full-text summaries and statistical extracts do not establish causal identification",
            "Sixteen rows include heterogeneous post-activity opinions and descriptive changes, not sixteen effect sizes",
            "No independent full risk-of-bias instrument has been completed",
            "The 381-work OpenAlex discovery was exploratory, not an exhaustive PRISMA review",
        ],
        "next_actions":[
            "Retrieve and check the five missing candidate publications",
            "Resolve source DOI discrepancies and preprint/version status",
            "Use source designs to select a RoB/ROBINS-I or suitable quality instrument",
            "Keep effect-size calibration hypothetical until independently qualified evidence is available",
        ],
    }

def main():
    parts,manifest,source_sha=verify_bundle(PRIVATE_ROOT/BUNDLE_NAME)
    candidates,pdfs,results,warnings=verify_rows(parts,manifest)
    baseline_sha=verify_previous_private_baseline(candidates)
    summary=aggregate(candidates,pdfs,results,warnings,source_sha,baseline_sha)
    PUBLIC_REPORT.mkdir(parents=True,exist_ok=True)
    (PUBLIC_REPORT/"audit.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (PUBLIC_REPORT/"README.md").write_text(
        "# UTN-PEDLAB v1.1: source-PDF audit of 23/28 candidates\n\n"
        "Published aggregate-only inventory: 23 private user PDFs SHA256 checked, "
        "five candidates without PDFs, two source-versus-index DOI discrepancies, "
        "16 descriptive outcome rows, 27 methodological alerts and zero certified "
        "causal effect coefficients. All 28 candidate IDs/DOIs/ranks were checked "
        "against the prior private v0.9 sample. No PDFs, record-level data, abstracts "
        "or reviewer notes have been exported to GitHub.\n",encoding="utf-8")
    print("SUCCESS: 23 private source PDFs, 28 original E5 candidate IDs, 16 descriptive outcomes and 27 alerts verified")
    print("5 missing PDFs; 2 DOI conflicts; 0 causal effect coefficients certified")
    print("PUBLIC AGGREGATE REPORT:",PUBLIC_REPORT)
    print("PRIVATE SOURCES remain in data/private/ only; never git add these")

if __name__=="__main__":
    main()
