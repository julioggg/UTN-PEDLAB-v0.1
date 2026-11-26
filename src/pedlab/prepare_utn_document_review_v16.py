"""Phase 27: private, reproducible and blinded UTN public-document review packets.

Inputs: identical seven-source/1039-chunk corpus, lexical top-5 and pinned
E5 top-5. Scientific safeguard: retriever matches are not verified
policy-action-indicator links, and no classroom/causal effects are inferred.

The complete retrieval union plus two stratified, reproducible *audit
controls* per priority/role are independently double-coded. Control
passages are NOT presumed negatives, and these samples are NOT sufficient
to estimate unconstrained recall. Human decisions are never prefilled.

Only anonymized aggregate counts and method checks are published to
reports/. All excerpts, reviewer packets, original PDFs and private
master records are kept in gitignored results/ or user HOME.
"""
from __future__ import annotations

import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import random
import shutil
import stat
import zipfile

from .public_utn_alignment_v12 import (
    ROOT,REGISTRY,read_registry,sha,relation_time,ROLE_TO_DOCROLE,MODEL_REVISION,
)

SOURCE_ROOT=ROOT
PUBLIC_REPORT=Path("reports/utn_document_validation_v1.6")
PRIVATE_OUTPUT=Path("results/utn_document_validation_v1.6")
AUDIT_SEED=20261126
CONTROLS_PER_STRATUM=2
EXPECTED_ENGINES=("lexical","e5")
ORIGINAL_EXPECTED_CHUNKS=1039
EXPECTED_FIELDS={
    "priority_id","priority_name","candidate_role","source_id","source_year",
    "page","word_offset","rank","retrieval_engine","similarity_retrieval_score",
    "temporal_interpretation","passage_preview_FOR_HUMAN_QA",
    "human_rater_A","human_rater_B","adjudicated_evidence_grade",
    "verified_page_and_claim","notes","decision_status",
}
ROLE_CODE={"priority":"P","action":"A","indicator":"I"}
REVIEW_FIELDS=(
    "case_id","priority_id","priority_name","requested_evidence_role",
    "official_source_title","official_source_year","PDF_physical_page",
    "official_source_url","text_excerpt_for_verification","source_is_OCR",
    "temporal_caution","independent_source_page_checked",
    "excerpt_matches_original","grade","evidence_kind_verified",
    "precise_quotation_or_paraphrase","actual_reporting_period",
    "measured_indicator_definition_and_denominator",
    "reviewer_notes",
)
EDITABLE_FIELDS={
    "independent_source_page_checked","excerpt_matches_original","grade",
    "evidence_kind_verified","precise_quotation_or_paraphrase",
    "actual_reporting_period","measured_indicator_definition_and_denominator",
    "reviewer_notes",
}
GRADES={
    "A":"Prueba documental directa y verificable del rol solicitado, en el periodo apropiado; no implica causalidad ni práctica de aula.",
    "B":"Conexión parcial/indirecta; falta alcance, periodo, ejecución o definición suficiente.",
    "C":"Coincidencia de vocabulario o tema sin evidencia para el rol solicitado.",
    "D":"Contradice la relación propuesta, la fuente, el periodo o el alcance.",
    "U":"No verificable, fragmento OCR dudoso o fuente insuficiente.",
}
EVIDENCE_KINDS={
    "policy_priority","planned_target","reported_action","reported_metric",
    "direct_classroom_practice","student_outcome","other","unclear",
}

def read_csv(path):
    raw=Path(path).read_text(encoding="utf-8-sig")
    reader=csv.DictReader(io.StringIO(raw,newline=""))
    fields=reader.fieldnames or []
    rows=list(reader)
    if len(fields)!=len(set(fields)) or set(fields)!=EXPECTED_FIELDS:
        raise ValueError("Unexpected input retrieval CSV fields or duplicates: "+str(path))
    if any(None in row for row in rows):
        raise ValueError("Malformed CSV row: "+str(path))
    return rows

def cast_int(value,field):
    try:
        i=int(value)
        if str(i)!=str(value).strip(): raise ValueError("Noncanonical integer")
        return i
    except (ValueError,TypeError) as exc:
        raise ValueError("Invalid integer "+field) from exc

def case_key(row):
    return (
        row["priority_id"],row["candidate_role"],row["source_id"],
        cast_int(row["page"],"page"),cast_int(row["word_offset"],"word_offset")
    )

def case_id(key):
    material=json.dumps(key,ensure_ascii=False,separators=(",",":")).encode("utf8")
    return "UTN-"+hashlib.sha256(material).hexdigest()[:18]

def validate_inputs(root=SOURCE_ROOT,registry_path=REGISTRY,report_root=Path("reports/utn_public_alignment_v1.2")):
    root,report_root=Path(root),Path(report_root)
    cfg=read_registry(registry_path)
    pieces_path=root/"pages.jsonl"
    raw=pieces_path.read_bytes()
    extraction=json.loads((root/"extraction.json").read_text(encoding="utf8"))
    ocr_audit=json.loads((report_root/"audit_ocr_v1.5.json").read_text(encoding="utf8"))
    if (sha(raw)!=extraction.get("pages_jsonl_sha256")
        or sha(raw)!=ocr_audit.get("merged_pages_jsonl_sha256")):
        raise ValueError("Source text differs from SHA256-locked OCR/inventory baseline")
    pieces=[json.loads(x) for x in raw.decode("utf8").splitlines() if x.strip()]
    if len(pieces)!=ORIGINAL_EXPECTED_CHUNKS or extraction.get("n_chunks")!=len(pieces):
        raise ValueError("Unexpected 1039-chunk reference corpus")
    source_by_id={x["id"]:x for x in cfg["sources"]}
    priority_by_id={x["id"]:x for x in cfg["priorities"]}
    lookup={}
    for part in pieces:
        sid=part.get("source_id")
        if sid not in source_by_id:
            raise ValueError("Page chunk has unknown source")
        year=part.get("year")
        if year!=source_by_id[sid]["reference_year"]:
            raise ValueError("Page chunk year mismatch")
        key=(sid,part.get("page"),part.get("word_offset"))
        if key in lookup:
            raise ValueError("Duplicate source/page/offset corpus identity")
        lookup[key]=part
    outputs={}
    reg_sha=sha(Path(registry_path).read_bytes())
    for engine in EXPECTED_ENGINES:
        audit=json.loads((report_root/("audit_"+engine+".json")).read_text(encoding="utf8"))
        if (audit.get("engine")!=engine or audit.get("candidate_pairs")!=90
            or audit.get("pages_or_chunks_extracted")!=len(pieces)
            or audit.get("source_registry_sha256")!=reg_sha
            or audit.get("verified_pairs")!=0):
            raise ValueError("Incompatible or unverified retrieval audit: "+engine)
        if engine=="e5":
            model=audit.get("model") or {}
            if (model.get("requested_revision")!=MODEL_REVISION
                or model.get("loaded_revision")!=MODEL_REVISION
                or model.get("num_token_safe_windows")!=len(pieces)):
                raise ValueError("E5 revision or input windows differ from documented baseline")
        rows=read_csv(root/("link_candidates_"+engine+".csv"))
        if len(rows)!=audit["candidate_pairs"]:
            raise ValueError("Incomplete input engine CSV: "+engine)
        counts=Counter()
        for row in rows:
            p=priority_by_id.get(row["priority_id"])
            if p is None or row["priority_name"]!=p["name"]:
                raise ValueError("Unknown priority or mismatch")
            role=row["candidate_role"]
            if role not in ROLE_TO_DOCROLE or row["retrieval_engine"]!=engine:
                raise ValueError("Unknown evidence role/engine")
            part=lookup.get((row["source_id"],
                            cast_int(row["page"],"page"),cast_int(row["word_offset"],"word_offset")))
            if part is None or ROLE_TO_DOCROLE[role] not in part["roles"]:
                raise ValueError("Retrieved passage is not in original source/role")
            if row["source_year"]!=str(part["year"]):
                raise ValueError("Date mismatch from source")
            if row["passage_preview_FOR_HUMAN_QA"]!=part["text"][:500]:
                raise ValueError("Passage preview differs from SHA256-verified page text")
            if role=="priority" and part["year"]<p["adopted_year"]:
                raise ValueError("Post-adoption policy retrieved from earlier document")
            if row["temporal_interpretation"]!=relation_time(p,part["year"]):
                raise ValueError("Incorrect policy adoption timing")
            score=float(row["similarity_retrieval_score"])
            if not math.isfinite(score) or not -1.001<=score<=1.001:
                raise ValueError("Nonfinite/invalid retrieval score")
            if row["decision_status"]!="PENDING_HUMAN_VALIDATION":
                raise ValueError("Reviewer decision wrongly prefilled by model")
            if any(row.get(x,"").strip() for x in (
                "human_rater_A","human_rater_B","adjudicated_evidence_grade",
                "verified_page_and_claim","notes")):
                raise ValueError("Nonblank or leaked prior human decisions")
            stratum=(p["id"],role)
            counts[stratum]+=1
            if cast_int(row["rank"],"rank") not in range(1,6):
                raise ValueError("Unexpected top-k rank")
        if len({case_key(row) for row in rows})!=len(rows):
            raise ValueError("Duplicate source candidate within retrieval engine")
        if any(counts[(p,role)]!=5 for p in priority_by_id for role in ROLE_TO_DOCROLE):
            raise ValueError("Not exactly five candidate passages per priority-role stratum")
        outputs[engine]=rows
    return cfg,pieces,lookup,outputs,reg_sha,sha(raw)

def safe_excel_cell(value):
    """Avoid Excel formula execution when reviewing untrusted source PDF text."""
    s=str(value)
    if s.lstrip().startswith(("=","+","-","@")) or s.startswith(("\t","\r","\n")):
        return "'"+s
    return s

def to_csv(rows,fields):
    s=io.StringIO(newline="")
    w=csv.DictWriter(s,fieldnames=list(fields),extrasaction="raise")
    w.writeheader()
    for row in rows:
        w.writerow({k:safe_excel_cell(row.get(k,"")) for k in fields})
    return s.getvalue().encode("utf-8-sig")

def merge_and_controls(cfg,pieces,lookup,engine_rows,control_per_stratum=CONTROLS_PER_STRATUM):
    source_by_id={s["id"]:s for s in cfg["sources"]}
    indexed={}
    for engine in EXPECTED_ENGINES:
        for row in engine_rows[engine]:
            key=case_key(row)
            record=indexed.setdefault(key,{
                "key":key,"retrieved_lexical":False,"retrieved_e5":False,
                "lexical_rank":None,"lexical_score":None,
                "e5_rank":None,"e5_score":None,"audit_control":False})
            record["retrieved_"+engine]=True
            record[engine+"_rank"]=int(row["rank"])
            record[engine+"_score"]=float(row["similarity_retrieval_score"])
    matches=Counter()
    for key,rec in indexed.items():
        if rec["retrieved_lexical"] and rec["retrieved_e5"]:
            matches[(key[0],key[1])]+=1
    # Controls: prespecified stratified randomly sampled *passages* not
    # selected by either top-5. They are NOT designated negative cases.
    pool=defaultdict(list)
    for p in cfg["priorities"]:
        for role,document_role in ROLE_TO_DOCROLE.items():
            for part in pieces:
                if document_role not in part["roles"]:
                    continue
                if role=="priority" and part["year"]<p["adopted_year"]:
                    continue
                key=(p["id"],role,part["source_id"],part["page"],part["word_offset"])
                if key not in indexed:
                    pool[(p["id"],role)].append(key)
    controls=Counter()
    for p in cfg["priorities"]:
        for role in ROLE_TO_DOCROLE:
            stratum=(p["id"],role)
            available=sorted(set(pool[stratum]))
            rng=random.Random(AUDIT_SEED+int(hashlib.sha256(
                "|".join(stratum).encode()).hexdigest()[:12],16))
            chosen=rng.sample(available,min(control_per_stratum,len(available)))
            for key in chosen:
                indexed[key]={
                    "key":key,"retrieved_lexical":False,"retrieved_e5":False,
                    "lexical_rank":None,"lexical_score":None,
                    "e5_rank":None,"e5_score":None,"audit_control":True}
                controls[stratum]+=1
    master=[]
    for key,rec in sorted(indexed.items(),key=lambda kv:kv[0]):
        priority_id,role,sid,page,offset=key
        part=lookup[(sid,page,offset)]
        source=source_by_id[sid]
        pr=next(x for x in cfg["priorities"] if x["id"]==priority_id)
        master.append({
            "case_id":case_id(key),
            "priority_id":priority_id,"priority_name":pr["name"],
            "requested_evidence_role":role,
            "official_source_id":sid,
            "official_source_title":source["title"],
            "official_source_year":source["reference_year"],
            "PDF_physical_page":page,"word_offset":offset,
            "official_source_url":source["url"],
            "source_is_OCR":"yes_unverified" if part.get("source_method","").startswith("Spanish OCR") else "no_native",
            "source_text_full":part["text"],
            "temporal_caution":relation_time(pr,part["year"]),
            "retrieved_lexical":rec["retrieved_lexical"],
            "lexical_rank":rec["lexical_rank"],"lexical_score":rec["lexical_score"],
            "retrieved_e5":rec["retrieved_e5"],
            "e5_rank":rec["e5_rank"],"e5_score":rec["e5_score"],
            "audit_control":rec["audit_control"],
            "manual_validation_status":"PENDING_HUMAN_VALIDATION",
        })
    if len({r["case_id"] for r in master})!=len(master):
        raise ValueError("Case ID collision")
    return master,matches,controls

def reviewer_rows(master):
    result=[]
    for m in master:
        row={
            "case_id":m["case_id"],"priority_id":m["priority_id"],
            "priority_name":m["priority_name"],
            "requested_evidence_role":m["requested_evidence_role"],
            "official_source_title":m["official_source_title"],
            "official_source_year":m["official_source_year"],
            "PDF_physical_page":m["PDF_physical_page"],
            "official_source_url":m["official_source_url"],
            "text_excerpt_for_verification":m["source_text_full"][:900],
            "source_is_OCR":m["source_is_OCR"],
            "temporal_caution":m["temporal_caution"],
        }
        for field in EDITABLE_FIELDS:
            row[field]=""
        result.append(row)
    return result

def review_guide(reviewer,n):
    guide=(
        f"UTN–PEDLAB | Evaluación independiente {reviewer} | {n} casos\n\n"
        "OBJETIVO: confirmar o rechazar las correspondencias documentales\n"
        "de PRIORIDAD (P), ACCIÓN REPORTADA (A) e INDICADOR (I) mediante\n"
        "la verificación del PDF original, página física y periodo real.\n"
        "Los fragmentos son candidatos AUTOMÁTICOS; pueden ser erróneos.\n\n"
        "No se muestra el motor de recuperación, su score, rank ni si\n"
        "el caso fue seleccionado como control de auditoría.\n\n"
        "CÓMO TRABAJAR:\n"
        "1. Abrir el CSV en Excel en UTF-8 con delimitador coma.\n"
        "2. Abrir el PDF oficial indicado en official_source_url.\n"
        "3. Comprobar la página PDF física (inicia en 1; no es el número\n"
        "   de página impreso del documento) y el contexto circundante.\n"
        "4. Rellenar independent_source_page_checked: yes/no.\n"
        "5. Rellenar excerpt_matches_original: yes/no/unclear. En OCR\n"
        "   revisar cifras, fechas, negaciones, acentos y tablas con imagen.\n"
        "6. Rellenar grade con A/B/C/D/U según las definiciones.\n"
        "7. Especificar evidence_kind_verified (ver códigos abajo).\n"
        "8. Si hay indicadores, anotar unidad, periodo, numerador,\n"
        "   denominador, meta/resultado, y página, cuando existan.\n"
        "9. Guardar CSV UTF-8 conservando TODOS los casos, columnas y IDs.\n"
        "10. Entregar al coordinador en privado, sin consultar las\n"
        "    respuestas del otro evaluador. No publicar este CSV.\n\n"
        "GRADOS:\n"
    )
    for code,desc in GRADES.items():
        guide+=f" {code}: {desc}\n"
    guide+=(
        "\nCÓDIGOS PARA evidence_kind_verified:\n"
        +", ".join(sorted(EVIDENCE_KINDS))+"\n\n"
        "REGLAS DE INFERENCIA:\n"
        "- Una norma de 2026 NO fue implementada por acciones de 2024/25.\n"
        "- Un informe puede documentar una acción REPORTADA, no práctica\n"
        "  docente efectivamente observada.\n"
        "- Una meta planeada no es un indicador medido alcanzado.\n"
        "- Una actividad en una plataforma no mide calidad de enseñanza.\n"
        "- La falta de un pasaje no demuestra ausencia institucional.\n"
        "- Un control de auditoría no es necesariamente negativo.\n"
        "- Las fuentes OCR siguen sin validación hasta contrastar imagen.\n"
        "- La clasificación A confirma solo el rol documental solicitado,\n"
        "  NO un impacto causal de PEDLAB ni aprendizaje estudiantil.\n"
    )
    return guide

def write_zip(target,items):
    with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for filename,data in sorted(items.items()):
            z.writestr(filename,data)
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP CRC failed")
    os.chmod(target,stat.S_IRUSR|stat.S_IWUSR)

def build_packages(master,private_root,download_root):
    private_root=Path(private_root)
    download_root=Path(download_root).expanduser()
    private_root.mkdir(parents=True,exist_ok=True,mode=0o700)
    download_root.mkdir(parents=True,exist_ok=True,mode=0o700)
    if private_root.resolve()==download_root.resolve():
        raise ValueError("Coordinator master and reviewer packages must be separate")
    if any(download_root.glob("UTN_PEDLAB_VALIDACION_DOCUMENTAL_*.zip")):
        raise FileExistsError("Review ZIP already exists; prevent overwriting distributed forms")
    master_fields=list(master[0])
    master_path=private_root/"MASTER_CANDIDATOS_PRIVADO.csv"
    master_path.write_bytes(to_csv(master,master_fields))
    packages={}
    ids={x["case_id"] for x in master}
    for rev in ("A","B"):
        rows=reviewer_rows(master)
        random.Random(AUDIT_SEED+(101 if rev=="A" else 202)).shuffle(rows)
        if {x["case_id"] for x in rows}!=ids or any(
            x[f].strip() for x in rows for f in EDITABLE_FIELDS):
            raise ValueError("Blinded review packet has incompatible cases or labels")
        form=to_csv(rows,REVIEW_FIELDS)
        target=download_root/("UTN_PEDLAB_VALIDACION_DOCUMENTAL_"+rev+".zip")
        write_zip(target,{
            "01_GUIA_REVISION_ES.txt":review_guide(rev,len(rows)).encode("utf8"),
            "02_FORMULARIO_REVISOR_"+rev+".csv":form,
            "03_LEER_PRIMERO.txt":(
                "Abrir primero la guia de revision y el CSV individual.\n"
                "La revision debe ser independiente; no compartir formularios\n"
                "entre evaluadores ni consultar motor E5, scores o rank.\n"
                "Enviar CSV respondido al coordinador, no a GitHub.\n"
            ).encode("utf8"),
        })
        packages[rev]={"path":str(target),"sha256":sha(target.read_bytes()),
                        "bytes":target.stat().st_size,"cases":len(rows)}
    if packages["A"]["sha256"]==packages["B"]["sha256"]:
        raise ValueError("Independent reviewers must receive different randomized order")
    private_manifest=private_root/"MANIFIESTO_PRIVADO.json"
    private_manifest.write_text(json.dumps({
        "master_sha256":sha(master_path.read_bytes()),
        "candidate_count":len(master),"packages":packages,
        "warning":"Private individual evidence, do not publish"
    },indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    return packages,master_path

def public_aggregate(master,matches,controls,source_hash,registry_hash,packages):
    selected=sum(not m["audit_control"] for m in master)
    overlap=sum(bool(m["retrieved_lexical"] and m["retrieved_e5"]) for m in master)
    lexical_only=sum(bool(m["retrieved_lexical"] and not m["retrieved_e5"]) for m in master)
    e5_only=sum(bool(m["retrieved_e5"] and not m["retrieved_lexical"]) for m in master)
    total_review=len(master)
    agg={
        "status":"PRIVATE BLINDED HUMAN REVIEW PACKETS PREPARED; NO VERIFIED ALIGNMENTS",
        "study_cutoff":"2026-11-26","source_pdf_registry_sha256":registry_hash,
        "ocr_augmented_pages_sha256":source_hash,
        "n_lexical_retrievals":selected - e5_only,
        "n_e5_retrievals":selected - lexical_only,
        "unique_retrieved_union":selected,
        "overlap_lexical_and_e5":overlap,
        "retrieved_only_lexical":lexical_only,
        "retrieved_only_e5":e5_only,
        "overlap_fraction_of_each_top5_list":round(overlap/90,6),
        "overlap_by_priority_and_evidence_role":{
            p:{role:matches.get((p,role),0) for role in ROLE_CODE}
            for p in sorted({m["priority_id"] for m in master})},
        "records_referencing_unverified_ocr":sum(
            m["source_is_OCR"]=="yes_unverified" for m in master),
        "sampling_controls_per_priority_role_requested":CONTROLS_PER_STRATUM,
        "control_sample_size":sum(controls.values()),
        "total_cases_each_independent_reviewer":total_review,
        "priority_domains":len({m["priority_id"] for m in master}),
        "evidence_roles":3,
        "agreement_calculated":False,
        "num_verified_links":0,
        "num_ocr_pages_human_validated":0,
        "review_packages_are_private":True,
        "reviewer_packet_zip_sha256":{key:value["sha256"] for key,value in packages.items()},
        "limitations":[
            "Two top-5 retrieval engines are evaluated on an identical OCR-augmented seven-source UTN corpus",
            "A candidate is a priority × role × source-page-offset, not necessarily a unique real-world action or indicator",
            "Control cases are randomly sampled from nonretrieved eligible passages, not known negative evidence",
            "This sample supports retrieval screening and within-corpus sensitivity checks, not corpus-wide recall",
            "All grades are blank pending two independent reviewers and adjudication",
            "The September 2026 model cannot be shown implemented by 2024/25 reports",
            "OCR transcripts require comparison with scanned PDF page images"
        ],
        "public_report_contains_private_passages":False,
        "public_report_contains_row_level_ids_or_scores":False,
    }
    if agg["n_lexical_retrievals"]!=90 or agg["n_e5_retrievals"]!=90:
        raise ValueError("Invalid engine retrieval counts in merged results")
    if selected!=overlap+lexical_only+e5_only:
        raise ValueError("Merged membership partition inconsistent")
    return agg

def make_all(root=SOURCE_ROOT,registry_path=REGISTRY,
             report_root=Path("reports/utn_public_alignment_v1.2"),
             private_root=PRIVATE_OUTPUT,
             download_root=Path.home()/"PEDLAB_PARA_DESCARGAR_UTN_FASE27"):
    cfg,pieces,lookup,engines,reg_sha,pages_sha=validate_inputs(
        root=root,registry_path=registry_path,report_root=report_root)
    master,matches,controls=merge_and_controls(cfg,pieces,lookup,engines)
    packages,master_path=build_packages(master,private_root,download_root)
    report=public_aggregate(master,matches,controls,pages_sha,reg_sha,packages)
    target=PUBLIC_REPORT
    target.mkdir(parents=True,exist_ok=True)
    (target/"audit.json").write_text(
        json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    (target/"README.md").write_text(
        "# Phase 27 - private blinded review of UTN documentary links\n\n"
        "Two independent reviewer packets are privately generated from the union of "
        "lexical and E5 top-5 retrievals plus stratified nonretrieved controls. "
        "The published audit contains aggregate counts only and **zero** validated "
        "institutional correspondences. No PDFs, OCR transcripts, source excerpts, "
        "case-level metadata or reviewer decisions are published.\n",encoding="utf8")
    print("SUCCESS: independent UTN documentary review packets ready")
    print("Unique top-k retrieved cases:",report["unique_retrieved_union"])
    print("Lexical/E5 shared cases:",report["overlap_lexical_and_e5"])
    print("Audit controls (NOT presumed negatives):",report["control_sample_size"])
    print("Cases per independent reviewer:",report["total_cases_each_independent_reviewer"])
    print("PRIVATE master:",master_path)
    for reviewer,pkg in packages.items():
        print("REVIEWER",reviewer,"PRIVATE ZIP:",pkg["path"])
    print("Public aggregate only:",target/"audit.json")
    print("No documentary evidence link is considered validated.")
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--private-output",default=str(PRIVATE_OUTPUT))
    parser.add_argument("--download-output",
                        default=str(Path.home()/"PEDLAB_PARA_DESCARGAR_UTN_FASE27"))
    args=parser.parse_args()
    make_all(private_root=Path(args.private_output),
             download_root=Path(args.download_output))

if __name__=="__main__":
    main()
