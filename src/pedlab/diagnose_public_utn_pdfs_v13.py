"""Diagnose scan-like official UTN PDFs without OCR or data publication.

Checks page count, extracted-text character count and image XObjects.
An image XObject is suggestive but not by itself proof of a scanned page.
Outputs only aggregate metadata; no images/text/personal data.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from .public_utn_alignment_v12 import ROOT, sha

TARGETS=("MODELO_2026","INSTRUCTIVO_2024")
def pdf_summary(pdf):
    from pypdf import PdfReader
    reader=PdfReader(str(pdf))
    pages=len(reader.pages)
    nonblank=0
    n_chars=0
    image_pages=0
    for pg in reader.pages:
        text=(pg.extract_text() or "").strip()
        if text:
            nonblank+=1
            n_chars+=len(text)
        try:
            resources=pg.get("/Resources")
            resources=resources.get_object() if resources else {}
            xobjects=resources.get("/XObject")
            xobjects=xobjects.get_object() if xobjects else {}
            has_image=any(
                obj.get_object().get("/Subtype") == "/Image"
                for obj in xobjects.values()
            )
        except (KeyError,TypeError,ValueError):
            has_image=False
        if has_image:
            image_pages+=1
    return {
        "source_id":pdf.stem,"source_pdf_sha256":sha(pdf.read_bytes()),
        "pages":pages,"pages_with_extractable_text":nonblank,
        "extractable_characters":n_chars,
        "pages_containing_image_objects":image_pages,
        "likely_scan_or_image_only":nonblank==0 and image_pages>0
    }

def main():
    vendor=ROOT/"vendor"
    if str(vendor.resolve()) not in sys.path:
        sys.path.insert(0,str(vendor.resolve()))
    try: import pypdf
    except ImportError as exc:
        raise SystemExit("pypdf unavailable: install in ignored results/vendor first") from exc
    rows=[]
    for src in TARGETS:
        path=ROOT/"pdf"/(src+".pdf")
        if not path.exists():
            raise SystemExit("Required official UTN PDF missing: "+str(path))
        rows.append(pdf_summary(path))
    destination=ROOT/"scan_diagnostics.json"
    destination.write_text(json.dumps(
        {"method":"pypdf page text + image XObject detection, NOT OCR",
         "sources":rows},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"sources":rows},indent=2,ensure_ascii=False))
    print("PRIVATE DIAGNOSTICS:",destination)
    print("No text from image-only pages has been inferred or invented.")
if __name__=="__main__":main()
