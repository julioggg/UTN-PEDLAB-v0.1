"""Create two PRIVATE reviewer ZIP packages with Spanish instructions and checks.

Reads the 150-item blinded forms from gitignored results/. Does not
publish abstracts, reviewer forms, identity information, or validation
decisions to GitHub. Only Python standard library is required.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import os
from pathlib import Path
import stat
import zipfile

EXPECTED = 150
DECISIONS = (
    "include_impact_candidate",
    "include_context_candidate",
    "exclude",
    "uncertain",
)
REASONS = (
    "P_WRONG_POPULATION",
    "I_UNRELATED_INTERVENTION",
    "O_IRRELEVANT_OUTCOME",
    "N_NONRESEARCH",
    "V_CONFIRMED_DUPLICATE",
    "T_ABSTRACT_MISSING",
    "T_FULL_TEXT_NEEDED",
    "OTHER",
)
EVIDENCE = ("yes", "no", "unclear")
FIELD_HELP = [
    ("openalex_id", "ID de OpenAlex", "NO MODIFICAR. Identificador único para cotejar a ambos evaluadores.", "Automático"),
    ("doi", "Enlace DOI", "Abrir para consultar fuente editorial o texto primario. Puede estar vacío.", "Automático"),
    ("title", "Título", "Leer título y verificar coherencia con la educación superior.", "Automático"),
    ("publication_year", "Año", "Referencia bibliográfica, no prueba calidad ni elegibilidad.", "Automático"),
    ("type", "Tipo OpenAlex", "Orientativo: OpenAlex puede clasificar erróneamente el tipo.", "Automático"),
    ("abstract_text_public_metadata", "Resumen", "Resumen reconstruido de metadatos OpenAlex. Puede faltar o estar incompleto.", "Automático"),
    ("abstract_availability", "Disponibilidad de resumen", "indexed_openalex o MISSING_VERIFY_SOURCE; no equivale a verificación humana.", "Automático"),
    ("eligibility_decision", "DECISIÓN", "Incluir como candidato de impacto, contexto, excluir o incierto, según criterios.", " | ".join(DECISIONS)),
    ("eligibility_reason_code", "Motivo", "Obligatorio si la decisión es exclude o uncertain; si no, puede quedar vacío.", " | ".join(REASONS)),
    ("target_population_university_faculty", "Población docente universitaria", "yes si el objeto son docentes universitarios; no si solo alumnado/escuela; unclear si falta evidencia.", "yes | no | unclear"),
    ("faculty_pedagogical_intervention", "Intervención pedagógica", "yes para capacitación, mentoría, observación, inducción, rediseño docente; no si no existe; unclear si dudoso.", "yes | no | unclear"),
    ("empirical_intervention_comparator", "Comparador de la intervención", "yes solo si se describe comparación, control, antes-después u otra evaluación explícita; no si falta; unclear si no puede determinarse.", "yes | no | unclear"),
    ("outcome_measurement_reported", "Resultado medido", "yes si reporta datos de práctica docente, aprendizaje o resultados; no si no; unclear si no puede determinarse.", "yes | no | unclear"),
    ("full_text_required", "¿Necesita texto completo?", "yes cuando el título/resumen no bastan; no cuando la decisión es clara.", "yes | no"),
    ("reviewer_notes", "Notas y evidencia", "Breve fundamento de decisión, página/sección cuando se consultó fuente; puede ser en español.", "Texto libre"),
]
DECISION_EXPLANATIONS = [
    ("include_impact_candidate", "Estudio empírico potencialmente pertinente para investigar intervención pedagógica dirigida a docentes universitarios y sus resultados. NO implica efecto causal comprobado."),
    ("include_context_candidate", "Revisión de literatura, marco conceptual, política, gobernanza, metodología o estudio descriptivo útil al PEDLAB, pero no se usa como efecto de intervención."),
    ("exclude", "Falla claramente los criterios de población/enfoque; no es investigación pertinente o duplicado confirmado tras verificar."),
    ("uncertain", "La información es insuficiente, falta resumen/texto completo, la población no está clara o la versión bibliográfica necesita comprobación."),
]
REASON_EXPLANATIONS = [
    ("P_WRONG_POPULATION", "Docentes de primaria/secundaria, estudiantes sin intervención docente o población incompatible."),
    ("I_UNRELATED_INTERVENTION", "No aborda desarrollo pedagógico, observación, acompañamiento, rediseño o gobernanza de la docencia universitaria."),
    ("O_IRRELEVANT_OUTCOME", "Resultados no vinculados con la pregunta de investigación."),
    ("N_NONRESEARCH", "Comentario, reseña de pares, editorial u otro documento sin aporte pertinente; comprobar tipo de fuente."),
    ("V_CONFIRMED_DUPLICATE", "Solo cuando verificaste que es la misma publicación/versión, no por similitud de título."),
    ("T_ABSTRACT_MISSING", "El registro carece de resumen y aún no pudiste consultar fuente suficiente."),
    ("T_FULL_TEXT_NEEDED", "El resumen no permite determinar elegibilidad; requiere artículo/capítulo completo."),
    ("OTHER", "Otro motivo; especificarlo en reviewer_notes."),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_reviewer_csv(path):
    data = Path(path).read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ValueError("Reviewer CSV must be UTF-8") from e
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if len(rows) != EXPECTED:
        raise ValueError(f"Expected {EXPECTED} rows in {path}, got {len(rows)}")
    fieldnames = reader.fieldnames or []
    if len(fieldnames) != len(set(fieldnames)):
        raise ValueError("Duplicate columns in reviewer form")
    fields = {n for n, *_ in FIELD_HELP}
    if set(fieldnames) != fields:
        raise ValueError(f"Unexpected reviewer fields: {set(fieldnames) ^ fields}")
    ids = [row["openalex_id"] for row in rows]
    if not all(ids) or len(set(ids)) != EXPECTED:
        raise ValueError("Missing/duplicate IDs")
    editable = set(fields) - {
        "openalex_id","doi","title","publication_year","type",
        "abstract_text_public_metadata","abstract_availability"
    }
    for row in rows:
        if any(row[k].strip() for k in editable):
            raise ValueError("Reviewer form already has answers. Refusing to repackage potentially completed decisions.")
        if any(row.get(k,"") for k in ("faculty_development", "chunked_rank", "stratum")):
            raise ValueError("Blinding compromised by rank/score")
    return data, rows


def html_page(reviewer):
    styles = """
    body{font:15px/1.55 system-ui,Arial,sans-serif;max-width:1060px;margin:38px auto;
    padding:0 22px;color:#14243a}h1{color:#15395f}h2{margin-top:32px;color:#15395f}
    p,li{max-width:980px}table{width:100%;border-collapse:collapse;margin:12px 0 24px}
    th,td{border-bottom:1px solid #d5dce5;text-align:left;padding:11px;vertical-align:top}
    th{background:#eaf1f9;color:#233b55}code{background:#eef2f7;padding:2px 4px}
    .note{border-left:3px solid #386ba1;background:#f5f8fd;padding:14px 20px}
    .warn{border-left:3px solid #bf7a26;background:#fffaf1;padding:14px 20px}
    """
    heading = f"Manual de revisión bibliográfica — Evaluador {reviewer}"
    body = [
        f"<h1>{html.escape(heading)}</h1>",
        "<p><strong>UTN-PEDLAB · Piloto de validación de 150 referencias OpenAlex</strong></p>",
        "<div class='note'><strong>Objetivo:</strong> verificar independientemente la pertinencia de "
        "publicaciones sobre formación pedagógica de docentes universitarios, observación entre pares, "
        "mentoría, rediseño de cursos y gobernanza analítica. <strong>No evaluar la puntuación de IA:</strong> "
        "el formulario es deliberadamente ciego al ranking E5.</div>",
        "<h2>Pasos para llenar el formulario</h2>",
        "<ol><li>Abra <code>02_FORMULARIO_REVISOR_"+reviewer+".csv</code> en Excel o LibreOffice Calc "
        "importando como <strong>CSV UTF-8</strong> con separador coma; compruebe que hay 150 registros.</li>"
        "<li>Lea el título y el resumen. Abra el enlace DOI o OpenAlex cuando haga falta corroborar "
        "el tipo de publicación, población o intervención.</li>"
        "<li>Complete las columnas desde <code>eligibility_decision</code> hasta "
        "<code>reviewer_notes</code> usando <em>exactamente</em> los códigos de la guía.</li>"
        "<li>Si el registro no tiene resumen, no suponga que es irrelevante: consulte la fuente. "
        "Si no logra comprobar, marque <code>uncertain</code> y el motivo adecuado.</li>"
        "<li>Guarde como <strong>CSV UTF-8 delimitado por comas</strong>. Mantenga las 150 filas, "
        "los identificadores OpenAlex y los encabezados sin cambios.</li>"
        "<li>Entregue la copia respondida <strong>únicamente al coordinador</strong> por un canal "
        "privado, sin consultar las decisiones del otro evaluador.</li></ol>",
        "<div class='warn'><strong>Integridad científica:</strong> No clasifique automáticamente "
        "un artículo como estudio de impacto por llamarse «impact» o «effectiveness». Una revisión "
        "sistemática aporta contexto/síntesis; no es por sí misma un experimento de intervención. "
        "La similitud temática de la IA no equivale a calidad metodológica ni a causalidad.</div>",
        "<h2>Decisión principal (columna eligibility_decision)</h2>",
        "<table><tr><th>Código exacto</th><th>Cuándo utilizarlo</th></tr>"
    ]
    body += [f"<tr><td><code>{html.escape(c)}</code></td><td>{html.escape(d)}</td></tr>" for c,d in DECISION_EXPLANATIONS]
    body.append("</table><h2>Razones para exclusión o incertidumbre</h2><table><tr><th>Código exacto</th><th>Definición</th></tr>")
    body += [f"<tr><td><code>{html.escape(c)}</code></td><td>{html.escape(d)}</td></tr>" for c,d in REASON_EXPLANATIONS]
    body.append("</table><h2>Diccionario de columnas</h2><table><tr><th>Columna</th><th>Qué registrar</th><th>Valores aceptados</th></tr>")
    body += [f"<tr><td><code>{html.escape(c)}</code></td><td>{html.escape(d)}</td><td>{html.escape(allowed)}</td></tr>" for c,_,d,allowed in FIELD_HELP]
    body.append("</table><h2>Ejemplos FICTICIOS, no artículos del estudio</h2>"
                "<p><strong>Ejemplo 1:</strong> evaluación antes-después de un programa de mentoría "
                "pedagógica para profesores universitarios, con medición docente: "
                "<code>include_impact_candidate</code>, indicadores de población/intervención/resultado "
                "<code>yes</code>, comparador <code>yes</code> si el diseño antes-después está descrito.</p>"
                "<p><strong>Ejemplo 2:</strong> revisión sobre centros de desarrollo docente universitario: "
                "<code>include_context_candidate</code>. No atribuya a esa revisión tamaños de efecto "
                "como si fuese un ensayo independiente.</p>"
                "<p><strong>Ejemplo 3:</strong> formación profesional de maestros de primaria: "
                "<code>exclude</code>, razón <code>P_WRONG_POPULATION</code>, aunque su título contenga "
                "«teacher training».</p>"
                "<p><strong>Ejemplo 4:</strong> solo título, no se encuentra el texto: "
                "<code>uncertain</code>, razón <code>T_ABSTRACT_MISSING</code>, "
                "<code>full_text_required=yes</code>.</p>"
                "<h2>Alcance y confidencialidad</h2>"
                "<p>Los resúmenes proceden de metadatos bibliográficos OpenAlex y se distribuyen "
                "solo para revisión académica; no publique los archivos ni incluya textos completos "
                "de editoriales en repositorios abiertos. Los registros duplicados deben comprobarse "
                "por DOI, autores, edición, año y publicación, nunca por parecido de título solamente.</p>"
                "<p>El coordinador reconciliará decisiones independientes; ningún registro se considera "
                "validado hasta completar evaluación/adjudicación y documentar el protocolo.</p>")
    return "<!doctype html><html lang='es'><head><meta charset='utf-8'><title>" + html.escape(heading) + "</title><style>" + styles + "</style></head><body>" + "".join(body) + "</body></html>"


def make_catalog():
    output = io.StringIO(newline="")
    w = csv.writer(output)
    w.writerow(["campo","codigo","significado_ES"])
    for c,d in DECISION_EXPLANATIONS:
        w.writerow(["eligibility_decision",c,d])
    for c,d in REASON_EXPLANATIONS:
        w.writerow(["eligibility_reason_code",c,d])
    for field in ("target_population_university_faculty","faculty_pedagogical_intervention",
                  "empirical_intervention_comparator","outcome_measurement_reported"):
        for code,meaning in (("yes","Sí, existe evidencia"),("no","No, el registro demuestra ausencia"),
                             ("unclear","No se puede determinar")):
            w.writerow([field,code,meaning])
    for code,meaning in (("yes","Requiere consulta del texto completo"),("no","No se requiere para decisión preliminar")):
        w.writerow(["full_text_required",code,meaning])
    return output.getvalue().encode("utf-8-sig")


def write_one_zip(dest, reviewer, source):
    name=f"02_FORMULARIO_REVISOR_{reviewer}.csv"
    pieces={
        "01_LEER_PRIMERO_GUIA_ES.html":html_page(reviewer).encode("utf-8"),
        name:source,
        "03_CATALOGO_CODIGOS_ES.csv":make_catalog(),
        "04_ACLARACIONES_Y_ENTREGA.txt":(
            f"UTN-PEDLAB · Evaluador {reviewer}\n\n"
            "1. Abrir primero la guía HTML en el navegador.\n"
            "2. Completar SOLO el formulario CSV con códigos exactos de la guía.\n"
            "3. No consultar ni conocer decisiones del otro evaluador.\n"
            "4. Preservar los 150 OpenAlex IDs y todas las columnas.\n"
            "5. Guardar como CSV UTF-8, no Excel con varias hojas.\n"
            "6. Entregar al coordinador por canal privado.\n"
            "7. No subir este ZIP ni el formulario respondido a GitHub.\n"
            "Las decisiones vienen en blanco: no hay estudios ya validados.\n"
        ).encode("utf-8"),
    }
    with zipfile.ZipFile(dest,mode="w",compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for name,data in sorted(pieces.items()):
            z.writestr(name,data)
    os.chmod(dest,stat.S_IRUSR|stat.S_IWUSR)
    return {name:sha(data) for name,data in pieces.items()}


def create_packages(input_dir, out_dir, overwrite=False):
    input_dir,out_dir=Path(input_dir),Path(out_dir).expanduser()
    forms={}
    for reviewer in "AB":
        source,rows=read_reviewer_csv(input_dir / f"reviewer_{reviewer}_PRIVATE.csv")
        forms[reviewer]=(source,rows)
    ids_a={r["openalex_id"] for r in forms["A"][1]}
    ids_b={r["openalex_id"] for r in forms["B"][1]}
    if ids_a != ids_b:
        raise ValueError("Reviewer sample ID mismatch")
    if [r["openalex_id"] for r in forms["A"][1]] == [r["openalex_id"] for r in forms["B"][1]]:
        raise ValueError("Reviewer forms unexpectedly have identical order")
    if out_dir.resolve() == input_dir.resolve():
        raise ValueError("Do not write archives into the raw review input directory")
    out_dir.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chmod(out_dir,0o700)
    dests={rev:out_dir / f"PEDLAB_VALIDACION_REVISOR_{rev}.zip" for rev in "AB"}
    if not overwrite and any(path.exists() for path in dests.values()):
        raise FileExistsError("Existing ZIP detected; refusing to overwrite. Use --overwrite only before distribution.")
    report={"warning":"PRIVATE blinded reviewer packets; NEVER commit, distribute only reviewer-specific ZIP",
            "records_per_reviewer":EXPECTED,"matching_openalex_id_sets":True,
            "editable_label_cells_are_blank":True,"contains_abstract_text":True,
            "zip_files":{}}
    for rev,path in dests.items():
        content_hashes=write_one_zip(path,rev,forms[rev][0])
        report["zip_files"][path.name]={"sha256":sha(path.read_bytes()),
                                       "bytes":path.stat().st_size,
                                       "zip_members_sha256":content_hashes}
        print("READY:",path)
    audit=out_dir/"AUDITORIA_LOCAL_NO_PUBLICAR.json"
    audit.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    os.chmod(audit,0o600)
    print("PRIVATE PACKAGES READY. Two independent 150-record ZIPs, with guides. NOT uploaded to GitHub.")
    print("Download directory:",out_dir)
    return report


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--inputs",default="results/human_validation_v0.6")
    p.add_argument("--output",default="~/PEDLAB_PARA_DESCARGAR")
    p.add_argument("--overwrite",action="store_true")
    args=p.parse_args()
    create_packages(args.inputs,args.output,args.overwrite)


if __name__=="__main__":
    main()
