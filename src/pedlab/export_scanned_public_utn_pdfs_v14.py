"""Make a private handoff archive with ONLY two already-downloaded public UTN scans.

The documents remain local to CEDIA unless the researcher explicitly downloads
the ZIP and attaches it for OCR. Never publish PDF bytes, scanned page images
or extracted text in the repository. The archive includes exact source hashes
and physical page counts to prevent OCR-to-source mismatches.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

SOURCE_ROOT=Path("results/utn_public_alignment_v1.2")
EXPECTED={
    "MODELO_2026":{
        "sha256":"df6dad20d6fdad99de3cf7e50afc1d8ad7003f8a0a51193770e6e7592d3f17a0",
        "pages":22,
        "url":"https://legislacion.utn.edu.ec/wp-content/uploads/2026/09/Actualizaci%C3%B3n%20Modelo%20Educativo%20UTN.pdf",
    },
    "INSTRUCTIVO_2024":{
        "sha256":"4ea3678b554d127c64c9b9fdffe4fd1a123518d21cc755bc7e72c05e1ac4cb94",
        "pages":15,
        "url":"https://legislacion.utn.edu.ec/wp-content/uploads/2024/10/INSTRUCTIVO-PARA-LA-DISTRIBUCION-DE-ACT-DE%20ENSE%C3%91ANZA-DOCENCIA-INVEST-UTN.pdf",
    },
}
OUTPUT="UTN_PEDLAB_2_PDF_ESCANEADOS_PARA_OCR.zip"

def sha_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def make_handoff(root=SOURCE_ROOT):
    root=Path(root)
    vendor=root/"vendor"
    if str(vendor.resolve()) not in sys.path:
        sys.path.insert(0,str(vendor.resolve()))
    from pypdf import PdfReader
    inputs=[]
    meta=[]
    for source_id,expected in EXPECTED.items():
        path=root/"pdf"/(source_id+".pdf")
        if not path.exists():
            raise FileNotFoundError("Original scanned PDF missing: "+str(path))
        if sha_file(path)!=expected["sha256"]:
            raise ValueError("Original scanned PDF SHA256 mismatch: "+source_id)
        reader=PdfReader(str(path))
        if len(reader.pages)!=expected["pages"]:
            raise ValueError("Original scanned PDF page-count mismatch: "+source_id)
        existing_text=sum(bool((page.extract_text() or "").strip()) for page in reader.pages)
        if existing_text:
            raise ValueError("PDF has now extractable text; do not OCR blindly: "+source_id)
        inputs.append((source_id,path))
        meta.append({
            "source_id":source_id,"original_pdf_filename":path.name,
            "source_url":expected["url"],
            "original_sha256":expected["sha256"],
            "physical_pages":expected["pages"],
            "pages_with_embedded_text":existing_text,
            "ocr_status":"NOT_STARTED; SOURCE HANDOFF ONLY",
        })
    target=root/OUTPUT
    manifest={
        "purpose":"Manual transfer for source-faithful OCR of two official public UTN PDFs",
        "source_count":len(meta),
        "pages_total":sum(x["physical_pages"] for x in meta),
        "documents":meta,
        "rules":{
            "original_pdfs_are_immutable":True,
            "page_numbering_starts_at_1":True,
            "OCR_needs_page_level_review":True,
            "OCR_cannot_support_implementation_inference":True,
            "repository_upload_disallowed":True,
        },
    }
    instructions=(
        "UTN-PEDLAB - dos PDF oficiales escaneados\n\n"
        "Estos archivos fueron descargados por CEDIA desde el servidor oficial de la UTN.\n"
        "Conservar los PDFs originales, sus SHA256 y el orden de sus paginas.\n"
        "Reconocer el texto con OCR en espanol, registrar por pagina la procedencia\n"
        "y revisar manualmente titulos, negaciones, tablas, fechas, cifras y citas.\n"
        "NO asumir que un documento normativo demuestra una practica docente real.\n"
        "NO publicar los textos o PDFs completos en GitHub.\n"
    )
    with ZipFile(target,"w",compression=ZIP_DEFLATED,compresslevel=6) as z:
        for source_id,path in inputs:
            z.write(path,arcname="source_pdfs/"+source_id+".pdf")
        z.writestr("source_provenance.json",json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
        z.writestr("LEER_PRIMERO.txt",instructions)
    with ZipFile(target) as z:
        if z.testzip() is not None:
            raise ValueError("Archive CRC verification failed")
    print("SUCCESS: two source PDFs packed without modification")
    print("Documents:",len(meta),"Pages:",manifest["pages_total"])
    print("Handoff ZIP:",target)
    print("Handoff SHA256:",sha_file(target))
    print("Repository staging forbidden; user must explicitly upload ZIP to their OCR analysis chat.")
    return target,manifest

def main():
    make_handoff()

if __name__=="__main__":
    main()
