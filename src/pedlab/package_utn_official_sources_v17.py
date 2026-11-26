"""Package five ORIGINAL official UTN PDFs already on CEDIA for blinded reviewers.

This is NOT research-data export: PDFs are publicly available official
sources. The review packets A/B remain separate and contain no model ranks,
scores or reviewer decisions. Source PDFs are rechecked against the
unchanged phase-22 inventory (bytes and SHA256) and original page counts.
Only a ZIP saved to the user's HOME download folder is produced.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import stat
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path("results/utn_public_alignment_v1.2")
REGISTRY=Path("docs/public_alignment_v1.2/source_registry.json")
DEFAULT_OUTPUT=Path.home()/"PEDLAB_PARA_DESCARGAR_UTN_FASE27"/"FUENTES_OFICIALES_UTN_PARA_VALIDADORES.zip"
# The original file lengths and PDF-page counts were reported by CEDIA's
# successful phase-22 collection/extraction and scan diagnosis.
SOURCES=[
    ("PEDI_2025_2029","01_PEDI_2025_2029.pdf",4267406,75),
    ("RC_2025","02_RENDICION_DE_CUENTAS_2025.pdf",1459617,104),
    ("FORM_RC_2025","03_FORMULARIO_PRELIMINAR_RC_2025.pdf",781725,9),
    ("RC_2024","04_RENDICION_DE_CUENTAS_2024.pdf",448119,7),
    ("MODELO_2026","05_MODELO_EDUCATIVO_ACTUALIZADO_2026.pdf",5910750,22),
]
PINNED_MODEL_SHA256="df6dad20d6fdad99de3cf7e50afc1d8ad7003f8a0a51193770e6e7592d3f17a0"

def sha_file(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def generate(root=ROOT,registry_path=REGISTRY,output=DEFAULT_OUTPUT,expected=SOURCES):
    from pypdf import PdfReader
    root=Path(root)
    cfg=json.loads(Path(registry_path).read_text(encoding="utf-8"))
    inventory=json.loads((root/"inventory.json").read_text(encoding="utf-8"))
    srcmap={s["id"]:s for s in cfg["sources"]}
    invmap={s["id"]:s for s in inventory["sources"]}
    output=Path(output).expanduser()
    if output.exists():
        raise FileExistsError("Package already exists; refusing to overwrite a distributed original: "+str(output))
    records=[]
    for sid,name,expected_bytes,expected_pages in expected:
        if sid not in srcmap or sid not in invmap:
            raise ValueError("Source ID missing from official source registry/inventory: "+sid)
        p=root/"pdf"/(sid+".pdf")
        if not p.is_file():
            raise FileNotFoundError("Source PDF missing; do not replace with a different version: "+str(p))
        size=p.stat().st_size
        digest=sha_file(p)
        meta=invmap[sid]
        if size!=expected_bytes or size!=meta["bytes"] or digest!=meta["sha256"]:
            raise ValueError("PDF mismatch vs CEDIA phase-22 collection: "+sid)
        if sid=="MODELO_2026" and digest!=PINNED_MODEL_SHA256:
            raise ValueError("Updated 2026 model source has unexpected SHA256")
        with p.open("rb") as f:
            if f.read(5)!=b"%PDF-":
                raise ValueError("Not a valid PDF header: "+sid)
        try:
            pages=len(PdfReader(str(p),strict=False).pages)
        except Exception as exc:
            raise ValueError("Unparseable PDF: "+sid) from exc
        if pages!=expected_pages:
            raise ValueError("PDF page count mismatch: "+sid)
        official=srcmap[sid]
        url=official.get("url","")
        if not url.startswith("https://") or "utn.edu.ec/" not in url:
            raise ValueError("Unexpected nonofficial source domain: "+sid)
        records.append({
            "id":sid,"archivo_en_zip":"DOCUMENTOS_OFICIALES/"+name,
            "titulo_oficial":official["title"],"ano_referencia":official["reference_year"],
            "paginas_PDF_fisicas":pages,"bytes":size,"sha256":digest,
            "url_fuente_oficial":url,"relevancia":"Fuente documental UTN; NO evidencia causal",
        })

    readme=(
        "UTN-PEDLAB | FUENTES OFICIALES PARA EVALUADORES A Y B\n"
        "Fecha de corte de la investigación: 26-11-2026\n\n"
        "Este paquete contiene LOS CINCO PDF originales descargados y\n"
        "verificados durante la fase 22 en CEDIA. Los archivos no fueron\n"
        "recortados, convertidos por OCR, modificados ni reescritos.\n\n"
        "Documentos:\n"
        "1. PEDI 2025-2029\n"
        "2. Informe Rendicion de Cuentas 2025\n"
        "3. Formulario preliminar Rendicion de Cuentas 2025\n"
        "4. Rendicion de Cuentas 2024\n"
        "5. Actualizacion del Modelo Educativo 2026\n\n"
        "USO EN VALIDACION DOCUMENTAL:\n"
        "- En cada formulario, abrir el PDF fuente correspondiente a\n"
        "  official_source_url y contrastar el texto con la pagina FISICA\n"
        "  del PDF empezando en 1, no con la numeracion impresa.\n"
        "- El Modelo 2026 es un PDF escaneado: no buscar por texto si\n"
        "  no devuelve coincidencias; revisar visualmente la pagina.\n"
        "- Los hechos reportados en 2024 y 2025 son anteriores a la\n"
        "  actualizacion del modelo 2026; no demuestran su implantacion.\n"
        "- La coincidencia de palabras no confirma una accion, un\n"
        "  indicador educativo, ni mejoras reales en el aula.\n"
        "- Cada evaluador trabaja SOLO su formulario A o B, de manera\n"
        "  independiente. Este paquete de fuentes es IDENTICO para ambos.\n"
        "- Los formularios y sus respuestas NO estan dentro de este ZIP.\n"
        "- No enviar a GitHub archivos privados, respuestas ni scores.\n\n"
        "El MANIFIESTO contiene URLs, bytes, SHA256 y paginas para\n"
        "comprobar que cada PDF coincide con el original.\n"
    )
    output.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chmod(output.parent,0o700)
    man={
        "purpose":"Identical official-source package to reviewers A and B",
        "study_cutoff_date":"2026-11-26",
        "source_inventory":"CEDIA UTN-PEDLAB phase 22, all 5 unchanged originals",
        "number_of_pdf_documents":len(records),
        "total_pdf_physical_pages":sum(x["paginas_PDF_fisicas"] for x in records),
        "source_files":records,
        "no_reviewer_decisions_or_model_scores":True,
        "no_ocr_derivative_used_instead_of_original_pdf":True,
    }
    csvtext=io.StringIO(newline="")
    writer=csv.DictWriter(csvtext,fieldnames=list(records[0]))
    writer.writeheader();writer.writerows(records)
    with ZipFile(output,"w",compression=ZIP_DEFLATED,compresslevel=5) as z:
        for rec in records:
            p=root/"pdf"/(rec["id"]+".pdf")
            z.write(p,arcname=rec["archivo_en_zip"])
        z.writestr("LEER_PRIMERO_VALIDADORES.txt",readme.encode("utf-8"))
        z.writestr("MANIFIESTO_FUENTES_OFICIALES.json",
                   (json.dumps(man,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
        z.writestr("MANIFIESTO_FUENTES_OFICIALES.csv",
                   csvtext.getvalue().encode("utf-8-sig"))
    os.chmod(output,stat.S_IRUSR|stat.S_IWUSR)
    with ZipFile(output) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP failed CRC integrity test")
        for record in records:
            if hashlib.sha256(z.read(record["archivo_en_zip"])).hexdigest()!=record["sha256"]:
                raise ValueError("ZIP PDF bytes differ from official original")
    print("SUCCESS: identical official UTN source package for reviewers A and B")
    print("Verified PDFs:",len(records),"| Physical PDF pages:",man["total_pdf_physical_pages"])
    for record in records:
        print(record["id"],"pages",record["paginas_PDF_fisicas"],"sha256",record["sha256"])
    print("ZIP path:",output)
    print("ZIP size:",output.stat().st_size,"bytes")
    print("ZIP SHA256:",sha_file(output))
    print("No reviewer forms, data, OCR or model scores included.")
    return output,man

def main():
    generate()

if __name__=="__main__":
    main()
