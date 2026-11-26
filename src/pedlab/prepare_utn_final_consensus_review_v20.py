"""Phase 30: private final-source-verification packet for 107 preliminary UTN cases.

Phase 29 certified 92 complete case-level adjudications, but the 107
exact reviewer agreements (including 29 OCR cases) are PRELIMINARY.
Do not silently promote them. This step prepares a targeted, private
third-adjudicator packet with blank final decisions, page context and
explicit flags. No additional GPU or model ranking. No source full-text,
case IDs or decisions in public GitHub reports.
"""
from __future__ import annotations
import argparse
import csv
import io
import json
import os
import stat
import zipfile
from collections import Counter
from pathlib import Path

from .import_utn_adjudication_v19 import (
    PRIVATE_ROOT, ARCHIVE, STATUS_ADJ, STATUS_PRE, GRADE, KINDS,
    load_bundle, csv_master, compare_master, sha
)

DEFAULT_OUTPUT=Path.home()/"PEDLAB_PARA_DESCARGAR_UTN_FASE30"
PUBLIC_ROOT=Path("reports/utn_document_validation_v2.0")
PACKET_NAME="UTN_PEDLAB_107_ACUERDOS_PENDIENTES_VERIFICACION_FINAL.zip"
CSV_NAME="02_VERIFICAR_107_CASOS.csv"
SHEET_FIELDS=(
    "case_id","priority_id","priority_name","requested_evidence_role",
    "official_source_title","official_source_url","PDF_physical_page",
    "source_is_OCR","excerpt_private_for_page_check",
    "reviewer_A_grade","reviewer_B_grade",
    "reviewer_A_evidence_kind","reviewer_B_evidence_kind",
    "reviewer_A_source_matches","reviewer_B_source_matches",
    "preliminary_consensus_grade","preliminary_consensus_evidence_kind",
    "priority_review_flag",
    "original_pdf_page_checked_FINAL",
    "ocr_exact_quote_verified_FINAL",
    "final_grade",
    "final_evidence_kind",
    "final_decision_rationale",
    "final_source_page_or_visual_evidence",
    "final_review_status",
)
EDITABLE_FIELDS=(
    "original_pdf_page_checked_FINAL","ocr_exact_quote_verified_FINAL",
    "final_grade","final_evidence_kind","final_decision_rationale",
    "final_source_page_or_visual_evidence","final_review_status"
)
FINAL_STATUS=("VERIFIED_FINAL","RETURN_FOR_REVIEW")

def safely_csv(value):
    s=str(value)
    if s.lstrip().startswith(("=","+","-","@")) or s.startswith(("\n","\r","\t")):
        return "'"+s
    return s

def serialize_csv(rows,fields=SHEET_FIELDS):
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf,fieldnames=list(fields),extrasaction="raise")
    writer.writeheader()
    for r in rows:
        writer.writerow({field:safely_csv(r.get(field,"")) for field in fields})
    return buf.getvalue().encode("utf-8-sig")

def prepare_preliminary(rows,master):
    if len(rows)!=199 or len(master)!=199:
        raise ValueError("Expected complete 199-case phase-29 sources")
    if {r["case_id"] for r in rows}!=set(master):
        raise ValueError("Phase-29 case IDs mismatch phase-27 master")
    output=[]
    for r in rows:
        if r["adjudication_status"]==STATUS_ADJ:
            continue
        if r["adjudication_status"]!=STATUS_PRE:
            raise ValueError("Unknown decision status")
        m=master[r["case_id"]]
        if (r["grade_reviewer_A"]!=r["grade_reviewer_B"] or
            r["type_reviewer_A"]!=r["type_reviewer_B"]):
            raise ValueError("Nonmatching reviewer opinions marked preliminary")
        ocr=r["source_is_OCR"]=="yes_unverified"
        direct=r["preliminary_consensus_grade"]=="A"
        source_flag=(
            r["source_matches_A"]!="yes" or r["source_matches_B"]!="yes"
        )
        flags=[]
        if ocr:flags.append("OCR_REQUIRES_VERIFICACION_VISUAL")
        if direct:flags.append("GRADO_A_REQUIERE_FUNDAMENTO_DIRECTO")
        if source_flag:flags.append("CITA_O_PAGINA_DUDOSA")
        if not flags:flags=["CONTROL_DE_ACUERDO_PRELIMINAR"]
        excerpt=m.get("source_text_full","")
        if len(excerpt.strip())<30:
            raise ValueError("Missing private source passage to verify")
        item={
            "case_id":r["case_id"],
            "priority_id":r["priority_id"],
            "priority_name":r["priority_name"],
            "requested_evidence_role":r["requested_evidence_role"],
            "official_source_title":m.get("official_source_title",""),
            "official_source_url":r["official_source_url"],
            "PDF_physical_page":r["PDF_physical_page"],
            "source_is_OCR":r["source_is_OCR"],
            "excerpt_private_for_page_check":excerpt[:1200],
            "reviewer_A_grade":r["grade_reviewer_A"],
            "reviewer_B_grade":r["grade_reviewer_B"],
            "reviewer_A_evidence_kind":r["type_reviewer_A"],
            "reviewer_B_evidence_kind":r["type_reviewer_B"],
            "reviewer_A_source_matches":r["source_matches_A"],
            "reviewer_B_source_matches":r["source_matches_B"],
            "preliminary_consensus_grade":r["preliminary_consensus_grade"],
            "preliminary_consensus_evidence_kind":r["preliminary_consensus_evidence_kind"],
            "priority_review_flag":";".join(flags),
        }
        item.update({field:"" for field in EDITABLE_FIELDS})
        output.append(item)
    if len(output)!=107 or len({x["case_id"] for x in output})!=107:
        raise ValueError("Expected 107 distinct preliminary cases")
    output.sort(key=lambda r:(
        0 if "CITA_O_PAGINA_DUDOSA" in r["priority_review_flag"] else 1,
        0 if r["source_is_OCR"]=="yes_unverified" else 1,
        0 if r["preliminary_consensus_grade"]=="A" else 1,
        r["priority_id"],r["requested_evidence_role"],r["case_id"],
    ))
    return output

def guide(n,ocr_count,direct_count):
    return f"""UTN-PEDLAB | FASE 30 — REVISIÓN FINAL DE CONSENSOS PRELIMINARES

Este paquete contiene {n} casos que recibieron EXACTAMENTE el mismo
grado y tipo de evidencia de ambos evaluadores, pero aún NO
tienen adjudicación final documentada.

Prioridades del control:
- {ocr_count} casos de texto OCR que requieren comparación VISUAL con el PDF.
- {direct_count} coincidencias preliminares A/A que necesitan comprobar
  que la fuente documenta DIRECTAMENTE el rol solicitado.
- Registros con cita o página marcada como dudosa por A o B.
- Todos los demás consensos: se verifican igualmente.

PROCEDIMIENTO DEL ADJUDICADOR FINAL
1. Abrir el CSV en Excel (UTF-8, delimitador coma).
2. Consultar los cinco PDF oficiales proporcionados a los revisores,
   y si el formulario apunta a otras fuentes de los siete documentos,
   acceder a su URL oficial. Verificar su página FÍSICA de PDF.
3. Revisar la oración COMPLETA y párrafos vecinos. En OCR verificar
   visualmente fechas, negaciones, cifras y nombres.
4. Para todos los registros completar:
   original_pdf_page_checked_FINAL = yes/no
   ocr_exact_quote_verified_FINAL = yes/no/not_applicable
   final_grade = A/B/C/D/U
   final_evidence_kind = policy_priority/planned_target/reported_action/
     reported_metric/direct_classroom_practice/student_outcome/other/unclear
   final_decision_rationale = texto explicativo sustantivo
   final_source_page_or_visual_evidence = referencia comprobable a la página
   final_review_status = VERIFIED_FINAL / RETURN_FOR_REVIEW
5. Si no se puede contrastar el original, marcar U y
   RETURN_FOR_REVIEW. No inventar una decisión de grado A.
6. No modificar case_id, fuente, rol, ni los criterios de A/B.
7. Entregar solo al coordinador. No subir a GitHub.

ESCALA
A = prueba directa del rol documental solicitado
B = evidencia parcial o indirecta
C = solo coincidencia temática
D = contradicción verificable
U = no verificable / OCR dudoso

La existencia de una norma no prueba su implementación docente.
Un informe de actividades o uso de plataformas no prueba calidad de
enseñanza ni beneficios estudiantiles. La norma educativa 2026 no se
demuestra implementada mediante actividades de 2024-25.
Los casos son prioridad x rol x fragmento, NO actividades
institucionales independientes ni efectos causales.
"""

def package(private_root=PRIVATE_ROOT,output_root=DEFAULT_OUTPUT,
            public_root=PUBLIC_ROOT):
    private_root=Path(private_root)
    output_root=Path(output_root).expanduser()
    public_root=Path(public_root)
    adjudication_rows,_=load_bundle(private_root/ARCHIVE)
    master=csv_master(private_root/"MASTER_CANDIDATOS_PRIVADO.csv")
    compare_master(adjudication_rows,master)
    prelim=prepare_preliminary(adjudication_rows,master)
    counts=Counter()
    for x in prelim:
        if x["source_is_OCR"]=="yes_unverified":counts["ocr"]+=1
        if x["preliminary_consensus_grade"]=="A":counts["direct"]+=1
        if "CITA_O_PAGINA_DUDOSA" in x["priority_review_flag"]:counts["source_doubt"]+=1
    output_root.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chmod(output_root,0o700)
    out=output_root/PACKET_NAME
    if out.exists():
        raise FileExistsError("A final-review packet already exists; will not overwrite previously distributed material")
    content={
        "01_GUIA_ES.txt":guide(len(prelim),counts["ocr"],counts["direct"]).encode("utf8"),
        CSV_NAME:serialize_csv(prelim),
        "03_INSTRUCCIONES_ENTREGA.txt":(
            "REVISOR FINAL: complete las 107 filas. Las decisiones finales\n"
            "son TODAVÍA BLANCAS; los acuerdos A/B solo sirven de contexto.\n"
            "Conserve case_id. Envie CSV al coordinador por un canal privado.\n"
        ).encode("utf8"),
    }
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for name,raw in sorted(content.items()):
            z.writestr(name,raw)
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None:
            raise RuntimeError("Final review ZIP failed CRC check")
    os.chmod(out,stat.S_IRUSR|stat.S_IWUSR)
    audit={
        "status":"FINAL REVIEW PACKET PREPARED; 107 CONSENSUSES STILL PRELIMINARY",
        "original_case_count":199,
        "already_final_adjudications_unmodified":92,
        "preliminary_cases_to_verify":107,
        "preliminary_cases_with_OCR":counts["ocr"],
        "preliminary_grade_A_cases":counts["direct"],
        "preliminary_cases_with_source_match_doubt":counts["source_doubt"],
        "final_grade_fields_prefilled":0,
        "review_packet_sha256":sha(out.read_bytes()),
        "private_case_level_data_exported_to_GitHub":False,
        "source_pdf_pages_individually_certified_by_script":False,
        "qualifying_classroom_or_causal_effects":0,
        "remaining_work":"Human final adjudicator must check all 107 against original source pages",
    }
    public_root.mkdir(parents=True,exist_ok=True)
    (public_root/"audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    (public_root/"README.md").write_text(
        "# Phase 30: verification of 107 provisional documentary agreements\n\n"
        "Original 92 adjudications remain unchanged. The 107 reviewer-consensus "
        "cases require a source-page check before certification; the private packet "
        "has blank final labels. OCR and grade A are prioritized, but all 107 "
        "must be considered. No row data or adjudications are published.\n",
        encoding="utf8")
    print("SUCCESS: final verifier packet generated for 107 cases")
    print("Pending source-image OCR checks:",counts["ocr"])
    print("Pending grade A verification:",counts["direct"])
    print("Pages/quotes flagged as doubtful:",counts["source_doubt"])
    print("PRIVATE final verification ZIP:",out)
    print("Aggregate-only public audit:",public_root/"audit.json")
    print("IMPORTANT: decisions remain preliminary until returned and imported.")
    return audit

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default=str(DEFAULT_OUTPUT))
    args=parser.parse_args()
    package(output_root=Path(args.output).parent if
            Path(args.output).name==PACKET_NAME else Path(args.output))

if __name__=="__main__":
    main()
