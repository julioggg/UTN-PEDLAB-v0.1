"""Prepare PRIVATE full-text evidence extraction from the v0.7 adjudication ZIP.

Offline only; no PDFs downloaded or automatically interpreted.
Study effects, methods and risk of bias are deliberately BLANK.
Only aggregate, anonymous counts are published in reports/.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import zipfile

from .import_adjudication import (
    BUNDLE_NAME, CSV_NAME, EXPECTED_BUNDLE_SHA256, PRIVATE_ROOT,
    PUBLIC_REPORT as V07_REPORT, read_csv_bytes, validate_rows,
    validate_zip, verify_sampling_design,
)
from .screen_candidates import safe_cell

PRIVATE_OUTPUT = Path("results/evidence_extraction_v0.8")
PUBLIC_OUTPUT = Path("reports/evidence_extraction_design_v0.8")
EXPORT_DIR_NAME = "PEDLAB_FASE18_PARA_DESCARGAR"

FIELDS_COMMON = [
    "openalex_id","doi","title","publication_year","type",
    "abstract_availability","abstract_text_openalex","e5_rank","stratum",
    "preliminary_consolidated_label","original_adjudication_source",
]
# Never prefill any verification, effectiveness, budget, design or RoB fields.
IMPACT_EDITABLE = [
    "primary_source_url_verified","full_text_access","primary_study_verified",
    "higher_education_faculty_population_confirmed",
    "intervention_category","study_design","n_participants","n_faculty",
    "control_or_comparison_group","intervention_duration_weeks",
    "measured_outcome","outcome_instrument","followup_months",
    "point_estimate","effect_size_metric","effect_size_se",
    "lower_95ci","upper_95ci","reported_p_value",
    "reported_cost_per_teacher","cost_currency","cost_year",
    "risk_of_bias_instrument","risk_of_bias_judgment",
    "extractable_effect_confirmed","page_or_table_for_extraction",
    "author_year_citation_verified","limitations_notes","extractor_notes",
]
CONTEXT_EDITABLE=["primary_source_url_verified","full_text_access",
                  "context_topic","key_concept_for_PEDLAB",
                  "page_or_section_verified","extractor_notes"]
UNCERTAIN_EDITABLE=["primary_source_url_verified","full_text_access",
                    "population_verified","source_is_duplicate_verified",
                    "missing_information","proposed_followup_status",
                    "supporting_page_or_section","extractor_notes"]

GROUPS = {
    "include_impact_candidate": ("01_IMPACTO_28_CANDIDATOS_PRIVADO.csv",IMPACT_EDITABLE),
    "include_context_candidate": ("02_CONTEXTO_62_REFERENCIAS_PRIVADO.csv",CONTEXT_EDITABLE),
    "uncertain": ("03_INCIERTOS_22_REGISTROS_PRIVADO.csv",UNCERTAIN_EDITABLE),
}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def encode_csv(cols,rows):
    mem=io.StringIO(newline="")
    writer=csv.DictWriter(mem,fieldnames=cols,extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return mem.getvalue().encode("utf-8-sig")


def build_rows(adjudicated,original_reviewer_a,manifest):
    """Build only 28/62/22 *preliminary* files; never modify original labels."""
    baseline={r["openalex_id"]:r for r in manifest}
    a={r["openalex_id"]:r for r in original_reviewer_a}
    if len(baseline)!=150 or len(a)!=150:
        raise ValueError("Must have exactly 150 unique sample and reviewer IDs")
    if {r["openalex_id"] for r in adjudicated}!=set(a) or set(a)!=set(baseline):
        raise ValueError("Selected OpenAlex identifiers do not match source reviewer/sample")
    out={k:[] for k in GROUPS}
    for r in sorted(adjudicated,key=lambda x:int(x["e5_rank"])):
        label=r["decision_final"]
        if label not in out:
            # Exclusions remain in authenticated source ZIP and the v0.7 audit.
            continue
        ref=a[r["openalex_id"]]
        sampled=baseline[r["openalex_id"]]
        if int(sampled["e5_rank"])!=int(r["e5_rank"]) or sampled["stratum"]!=r["stratum"]:
            raise ValueError("Sampling frame rank/stratum mismatch")
        if r["openalex_id"]!=ref["openalex_id"]:
            raise ValueError("OpenAlex ID mismatch")
        cols=GROUPS[label][1]
        row={
            "openalex_id":safe_cell(r["openalex_id"]),
            "doi":safe_cell(ref.get("doi","")),
            "title":safe_cell(ref.get("title",""),limit=1000),
            "publication_year":safe_cell(ref.get("publication_year","")),
            "type":safe_cell(ref.get("type","")),
            "abstract_availability":safe_cell(ref.get("abstract_availability","")),
            "abstract_text_openalex":safe_cell(ref.get("abstract_text_public_metadata",""),limit=18000),
            "e5_rank":int(r["e5_rank"]),
            "stratum":r["stratum"],
            "preliminary_consolidated_label":label,
            "original_adjudication_source":safe_cell(r.get("selected_adjudication_source",""),limit=300),
        }
        row.update({name:"" for name in cols})
        out[label].append(row)
    expected={"include_impact_candidate":28,"include_context_candidate":62,"uncertain":22}
    if {k:len(v) for k,v in out.items()}!=expected:
        raise ValueError("Unexpected consolidated candidate counts; input provenance changed")
    for key,records in out.items():
        for r in records:
            if any(r[field]!="" for field in GROUPS[key][1]):
                raise ValueError("An evidence extraction field is not blank")
    return out


GUIDE = """UTN-PEDLAB · FASE 18 — EXTRACCIÓN Y VERIFICACIÓN DE EVIDENCIA

ESTADO: 28 candidatos de impacto; NO son 28 estudios primarios
confirmados. Las decisiones y fuentes provienen de la adjudicación
documental v0.7, con 22 incertidumbres sin resolver.

DOCUMENTOS DEL ZIP:
  01_IMPACTO_28_CANDIDATOS_PRIVADO.csv
  02_CONTEXTO_62_REFERENCIAS_PRIVADO.csv
  03_INCIERTOS_22_REGISTROS_PRIVADO.csv
  04_GUIA_DE_EXTRACCION_ES.txt

Orden recomendado:
  1) Abrir el CSV de los 28 candidatos. Consultar DOI/OpenAlex y
     localizar el texto completo de la fuente primaria.
  2) Verificar si cada documento es realmente un estudio empírico
     original sobre intervención pedagógica dirigida a DOCENTES de
     educación SUPERIOR. Revisiones de literatura aportan contexto,
     pero no se contabilizan como nuevos ensayos primarios.
  3) Registrar diseño (RCT, control no aleatorizado, antes-después,
     cohortes, correlacional, estudio descriptivo, etc.), muestra,
     intervención, comparador, resultados, tiempos y limitaciones.
  4) Solo si los autores reportan datos suficientes, registrar una
     estimación de efecto y su medida, intervalo de confianza o SE,
     indicando la página y la tabla exacta. NO INVENTAR EFECTOS.
  5) No convertir una correlación, puntuación de similitud E5,
     resultado cualitativo o diferencia bruta no comparable en efecto
     causal. Documentar el riesgo de sesgo apropiado al diseño.
  6) Si falta la información, dejar el valor en blanco y anotarlo;
     no escribir '0' para efectos o costos no reportados.
  7) Revisar los 62 documentos de contexto para el marco conceptual,
     sin inventar coeficientes de intervención.
  8) Conservar los 22 inciertos como inciertos hasta comprobar fuentes.
     No hay obligación de reclutar otro evaluador ni de forzar decisión.

Campos 'source_verified' y 'effect_size' se entregan VACÍOS:
esta fase prepara la plantilla, no simula verificación externa.

No editar openalex_id, DOI, títulos, ranking E5, estrato o decisión
preliminar. Guardar respuestas únicamente en copias locales privadas,
manteniendo la estructura de columnas en CSV UTF-8.

Este conjunto procede de una búsqueda EXPLORATORIA OpenAlex de
381 obras, no de una revisión exhaustiva PRISMA. Para usar efectos
en políticas UTN, valorar transportabilidad y heterogeneidad entre
universidades, países, disciplinas y diseño de estudio.

PROTECCIÓN:
  Estos archivos contienen metadatos/abstracts y rutas de auditoría.
  NUNCA subirlos a GitHub ni publicar PDFs sujetos a derechos de autor.
  El HPC guardará el ZIP de descarga en ~/PEDLAB_FASE18_PARA_DESCARGAR.
"""

def prepare(
    private_zip=PRIVATE_ROOT/BUNDLE_NAME,
    private_dest=PRIVATE_OUTPUT,
    public_dest=PUBLIC_OUTPUT,
    home_export=None
):
    private_zip=Path(private_zip)
    private_dest=Path(private_dest)
    public_dest=Path(public_dest)
    export_dir=Path(home_export or (Path.home()/EXPORT_DIR_NAME))
    if "results" not in private_dest.parts or "reports" not in public_dest.parts:
        raise ValueError("Output private must be results/, public must be reports/")
    if any(f.exists() for f in (private_dest,public_dest)):
        raise FileExistsError("Existing extraction/audit folder found; refusing overwrite of reviewer edits")
    if export_dir.exists():
        raise FileExistsError("Existing export folder found; refusing overwrite of downloaded packets")

    archive,parts,source_manifest=validate_zip(private_zip)
    adjudicated=validate_rows(parts,source_manifest)
    verify_sampling_design(adjudicated)

    actual_v07=json.loads((V07_REPORT/"audit.json").read_text(encoding="utf-8"))
    if actual_v07["private_zip_sha256"] != digest(archive):
        raise ValueError("v0.7 public audit does not match uploaded private ZIP")
    sample_path=Path("reports/human_validation_design_v0.6/sample_manifest.csv")
    sample=read_csv_bytes(sample_path.read_bytes(),"rank-stratified manifest")
    reviewer_a=read_csv_bytes(parts["02_FORMULARIO_REVISOR_A.csv"],"reviewer A private")
    out=build_rows(adjudicated,reviewer_a,sample)

    # Keep outputs private and file permissions strict. Do not create until all
    # validations have passed; no source files are overwritten or extracted.
    private_dest.mkdir(parents=True,mode=0o700)
    os.chmod(private_dest,0o700)
    export_dir.mkdir(parents=True,mode=0o700)
    os.chmod(export_dir,0o700)
    blobs={}
    private_hashes={}
    for label,(filename,fields) in GROUPS.items():
        data=encode_csv(FIELDS_COMMON+fields,out[label])
        target=private_dest/filename
        target.write_bytes(data)
        os.chmod(target,0o600)
        blobs[filename]=data
        private_hashes[filename]=digest(data)
    blobs["04_GUIA_DE_EXTRACCION_ES.txt"]=GUIDE.encode("utf-8")
    guide_path=private_dest/"04_GUIA_DE_EXTRACCION_ES.txt"
    guide_path.write_bytes(blobs["04_GUIA_DE_EXTRACCION_ES.txt"])
    os.chmod(guide_path,0o600)

    zip_path=export_dir/"UTN_PEDLAB_FASE18_EVIDENCIA_28_PRIVADO.zip"
    with zipfile.ZipFile(zip_path,"w",zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for filename,data in sorted(blobs.items()):
            z.writestr(filename,data)
    os.chmod(zip_path,0o600)
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None:
            raise ValueError("Output private ZIP integrity check failed")

    public_dest.mkdir(parents=True)
    summary={
        "status":"EXTRACTION PACKET CREATED; NO PRIMARY PUBLICATION VERIFIED",
        "source_provenance_sha256":digest(archive),
        "n_original_screened":150,
        "n_candidates_impact":len(out["include_impact_candidate"]),
        "n_context":len(out["include_context_candidate"]),
        "n_uncertain_kept":len(out["uncertain"]),
        "n_original_excluded_unchanged":38,
        "n_effect_estimates_extracted":0,
        "n_primary_studies_verified":0,
        "n_risk_of_bias_assessments_completed":0,
        "impact_candidates_missing_doi":sum(not r["doi"] for r in out["include_impact_candidate"]),
        "impact_candidates_missing_abstract":sum(
            r["abstract_availability"]!="indexed_openalex"
            for r in out["include_impact_candidate"]
        ),
        "impact_candidates_by_e5_rank_stratum":dict(collections.Counter(
            r["stratum"] for r in out["include_impact_candidate"]
        )),
        "impact_candidate_extraction_columns":len(FIELDS_COMMON)+len(IMPACT_EDITABLE),
        "private_files_sha256":private_hashes,
        "private_zip_sha256":digest(zip_path.read_bytes()),
        "private_titles_or_abstracts_in_public_audit":False,
        "limitations":[
            "All 28 impact labels are provisional from v0.7 adjudication",
            "No new external primary-source verification, causal effect or cost extraction occurred",
            "Review and assessment of primary studies requires source full texts",
            "The 22 uncertain works remain uncertain; do not force exclusion",
            "Bibliographic discovery was exploratory, not an exhaustive systematic review",
        ],
    }
    (public_dest/"audit.json").write_text(
        json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    (public_dest/"README.md").write_text(
        "# UTN-PEDLAB phase 18 evidence extraction — design/preparation only\n\n"
        "Private source ZIP validated against v0.7 SHA-256. Generated 28 provisional "
        "impact candidates, 62 context and 22 uncertain. The private files include "
        "public bibliographic abstracts, are gitignored under results/ and "
        "downloadable separately from HOME. No research outcomes, effects, "
        "costs, full-text confirmations or risk-of-bias ratings were invented.\n",
        encoding="utf-8"
    )
    print("SUCCESS: phase 18 private evidence extraction packet prepared")
    print("28 impact candidate rows, 62 context rows, 22 uncertain rows")
    print("NO primary studies verified or effect sizes extracted")
    print("PRIVATE download:",zip_path)
    print("PUBLIC aggregate-only audit:",public_dest)
    return summary


if __name__=="__main__":
    prepare()
