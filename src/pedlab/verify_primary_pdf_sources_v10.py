"""Phase 20 private archival verification for 3 user-supplied primary PDFs.

Nothing here evaluates causal effects or formally rates risk of bias.
Never exports the PDFs, row-level results, titles or author names to GitHub.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

INPUT_DIR=Path("data/private/primary_sources_v1.0")
ZIP_NAME="PEDLAB_HPC_TRES_PDF_AUDITADOS_PRIVADO_v1.0.zip"
EXPECTED_ZIP_SHA256="dfa2502de38dde0bb1ea06baad83021a24780e4da5003c15f9738faedf989240"
PHASE19_DIR=Path("data/private/evidence_extraction_v0.9")
PHASE19_ZIP="PEDLAB_HPC_EXTRACCION_COMPLETADA_PRIVADA_v0.9.zip"
PUBLIC_DIR=Path("reports/primary_source_verification_v1.0")
STUDIES_CSV="UTN_PEDLAB_FASE20_ESTUDIOS_3_PRIMARIO_PRIVADO.csv"
OUTCOMES_CSV="UTN_PEDLAB_FASE20_RESULTADOS_4_PRIMARIO_PRIVADO.csv"
WARNINGS_CSV="UTN_PEDLAB_FASE20_ALERTAS_12_PRIMARIO_PRIVADO.csv"
MANIFEST="UTN_PEDLAB_FASE20_MANIFIESTO_PRIVADO_v1.0.json"
PDF_NAMES={
 "1_s2.0_S0191491X20302145_main (1).pdf",
 "Dialnet-ProfesionalizacionDocenteEnEducacionSuperior-10089475 (1).pdf",
 "feduc-09-1360712 (1).pdf",
}
EXPECTED_SET=PDF_NAMES | {
 STUDIES_CSV,OUTCOMES_CSV,WARNINGS_CSV,MANIFEST,
 "UTN_PEDLAB_AUDITORIA_PDF_3_ESTUDIOS_v1.0.xlsx",
 "README_CEDIA_PRIVADO_ES.txt","SOURCE_FILE_HASHES.json"
}

def digest(v:bytes)->str:
 return hashlib.sha256(v).hexdigest()

def csv_rows(v:bytes):
 with io.TextIOWrapper(io.BytesIO(v),encoding="utf-8-sig",newline="") as stream:
  reader=csv.DictReader(stream)
  rows=list(reader)
  fields=reader.fieldnames or []
 if any(None in r for r in rows) or len(fields)!=len(set(fields)):
  raise ValueError("Invalid CSV schema or malformed rows")
 return rows

def parse_number(v):
 if v is None or not str(v).strip():
  return None
 return float(v)

def verify_numeric_outcomes(rows):
 """Check simple descriptive arithmetic, not effect identification."""
 if len(rows)!=4:
  raise ValueError("Expected 4 outcome records")
 double_changes=0
 single_changes=0
 no_quant=0
 for r in rows:
  if r.get("causal_effect_certified")!="NO":
   raise ValueError("Scientific restriction: no study has a certified causal effect")
  pre,post=(parse_number(r.get("mean_experimental_"+s)) for s in ("pre","post"))
  cp,cq=(parse_number(r.get("mean_control_"+s)) for s in ("pre","post"))
  recorded_change=parse_number(r.get("experimental_change_post_minus_pre"))
  recorded_did=parse_number(r.get("difference_of_changes_descriptive"))
  if pre is None and post is None:
   no_quant+=1
   if recorded_change is not None or recorded_did is not None:
    raise ValueError("Nonquantitative outcome has derived numeric effects")
   continue
  if pre is None or post is None or recorded_change is None:
   raise ValueError("Incomplete experimental pre-post values")
  if abs((post-pre)-recorded_change)>5e-5:
   raise ValueError("Experimental change arithmetic mismatch")
  if cp is None and cq is None:
   single_changes+=1
   if recorded_did is not None:
    raise ValueError("No-control study cannot have a difference-of-changes")
  else:
   if cp is None or cq is None or recorded_did is None:
    raise ValueError("Incomplete control/derived values")
   if abs(((post-pre)-(cq-cp))-recorded_did)>5e-5:
    raise ValueError("Descriptive difference-of-changes mismatch")
   double_changes+=1
  if r.get("standard_error_of_change","").strip()!="NOT AVAILABLE":
   raise ValueError("Missing longitudinal SE must not be fabricated")
 if (single_changes,double_changes,no_quant)!=(1,2,1):
  raise ValueError("Unexpected evidence classification counts")
 return {"pre_post_only_outcomes":single_changes,
         "two_group_descriptive_changes":double_changes,
         "outcomes_without_numeric_contrast":no_quant,
         "certified_causal_effects":0}

def verify_package(path):
 path=Path(path)
 if path.resolve().parent != (Path.cwd()/INPUT_DIR).resolve():
  raise ValueError("Private ZIP must stay under data/private/primary_sources_v1.0/")
 raw=path.read_bytes()
 if digest(raw)!=EXPECTED_ZIP_SHA256:
  raise ValueError("Unexpected ZIP bytes; do not use a modified evidence archive")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist()
  if set(names)!=EXPECTED_SET or len(names)!=len(EXPECTED_SET):
   raise ValueError("Unexpected ZIP inventory")
  if any("/" in n or "\\" in n or n.startswith(".") for n in names):
   raise ValueError("Unsafe nested or hidden ZIP paths")
  if any(x.file_size>15_000_000 for x in z.infolist()):
   raise ValueError("Unexpected oversized source file")
  contents={n:z.read(n) for n in names}
 expected=json.loads(contents["SOURCE_FILE_HASHES.json"].decode("utf-8"))
 if set(expected)!=EXPECTED_SET-{"SOURCE_FILE_HASHES.json","README_CEDIA_PRIVADO_ES.txt"}:
  raise ValueError("SOURCE_FILE_HASHES.json missing source entries")
 for name,hash_value in expected.items():
  if digest(contents[name])!=hash_value:
   raise ValueError("Internal SHA256 mismatch for source: "+name)
 manifest=json.loads(contents[MANIFEST].decode("utf-8"))
 if manifest.get("user_source_pdf_sha256") is None:
  raise ValueError("PDF source provenance not supplied")
 if set(manifest["user_source_pdf_sha256"].values())!={digest(contents[n]) for n in PDF_NAMES}:
  raise ValueError("Three source PDFs do not match evidence manifest")
 studies=csv_rows(contents[STUDIES_CSV])
 if len(studies)!=3 or len({r.get("openalex_id") for r in studies})!=3:
  raise ValueError("Expected exactly 3 unique primary source IDs")
 if not all(r.get("causal_effect_certified")=="NO" for r in studies):
  raise ValueError("Do not assert unsupported causal effects")
 if {r.get("source_pdf_sha256") for r in studies}!={digest(contents[n]) for n in PDF_NAMES}:
  raise ValueError("Studies CSV does not match the source PDFs")
 outcomes=csv_rows(contents[OUTCOMES_CSV])
 checks=verify_numeric_outcomes(outcomes)
 if {r.get("study_id") for r in outcomes}!={r.get("study_id") for r in studies}:
  raise ValueError("Unknown source study in outcome file")
 risks=csv_rows(contents[WARNINGS_CSV])
 if len(risks)!=12 or any(r.get("formal_risk_of_bias_assessment_completed")!="NO" for r in risks):
  raise ValueError("Risk-of-bias alert count/verification mismatch")
 return raw,studies,outcomes,checks,risks

def verify_against_phase19(studies):
 importpath=PHASE19_DIR/PHASE19_ZIP
 if not importpath.exists():
  raise ValueError("Previous v0.9 extraction private ZIP missing")
 audit=json.loads(Path("reports/evidence_extraction_import_v0.9/audit.json").read_text(encoding="utf-8"))
 if digest(importpath.read_bytes())!=audit["input_zip_sha256"]:
  raise ValueError("Previous v0.9 archive modified")
 with zipfile.ZipFile(importpath) as z:
  baseline=csv_rows(z.read("01_IMPACTO_28_CANDIDATOS_PRIVADO.csv"))
 existing={r["openalex_id"]:r for r in baseline}
 if len(existing)!=28:
  raise ValueError("Expected 28 original impact candidates")
 for study in studies:
  ref=existing.get(study["openalex_id"])
  if not ref or ref["doi"].lower()!=study["doi"].lower():
   raise ValueError("Source PDF not linked to a previously adjudicated impact candidate")
 return True

def build_summary(checks,source_sha):
 return {
  "status":"3 PRIMARY PDF SOURCES ARCHIVED AND EXTRACTED; NO CAUSAL EFFECT CERTIFIED",
  "private_evidence_zip_sha256":source_sha,
  "n_original_pdf_sources":3,
  "n_study_level_records":3,
  "n_outcome_rows":4,
  "n_documentary_methodological_alerts":12,
  "descriptive_arithmetic_checks":checks,
  "n_accepted_causal_policy_coefficients":0,
  "n_formal_risk_of_bias_assessments_completed":0,
  "primary_source_files_published":False,
  "notes_or_titles_published":False,
  "interpretation":[
   "Within-person pre-post change is not a causal program effect",
   "Two-group differences of observed changes are descriptive without suitable longitudinal uncertainty and identification",
   "Reported two-group post-test ANOVA p values are not a formal causal intervention estimator",
   "Institutional satisfaction and student grade median graphics cannot generate adjusted causal impact without additional design/data",
   "Risk-of-bias assessment must precede use of effect-size parameters in UTN PEDLAB simulator",
  ]
 }

def main():
 raw,studies,outcomes,checks,risks=verify_package(INPUT_DIR/ZIP_NAME)
 verify_against_phase19(studies)
 summary=build_summary(checks,digest(raw))
 PUBLIC_DIR.mkdir(parents=True,exist_ok=True)
 (PUBLIC_DIR/"audit.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 (PUBLIC_DIR/"README.md").write_text(
  "# UTN-PEDLAB phase 20: published aggregate primary-source verification audit\n\n"
  "Three full-text source PDFs were verified from SHA256-pinned private ZIP "
  "and linked to original v0.9 candidate metadata. Only counts and "
  "methodological caveats are published here. No DOI, PDF, source table, "
  "study title, free-text human notes or causal coefficients were exported.\n",
  encoding="utf-8")
 print("SUCCESS: 3 source PDF hashes and 3 historical impact candidate IDs verified")
 print("1 paired pre-post, 2 descriptive group-change differences, 1 grade outcome without effect")
 print("0 causal effect estimates, 0 formal risk-of-bias ratings")
 print("PUBLIC AGGREGATES:",PUBLIC_DIR)
 print("PRIVATE ORIGINALS remain in data/private/; do not upload to GitHub")

if __name__=="__main__":
 main()
