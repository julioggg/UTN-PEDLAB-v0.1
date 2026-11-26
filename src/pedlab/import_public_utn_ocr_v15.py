"""Phase 25: import SHA256-locked OCR of 37 publicly available UTN pages.

Automatic Spanish OCR is NOT a validated literal transcription.
Original PDFs are immutable and retained in the gitignored results/ tree.
All individual OCR texts and retrieved passage-level links remain private.
Only aggregate counts/hashes are written to reports/.
"""
from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from .public_utn_alignment_v12 import ROOT, REPORT, REGISTRY, page_chunks, read_registry, sha

ARCHIVE_NAME="UTN_PEDLAB_OCR_37_PAGINAS_PARA_CEDIA_v1.5.zip"
EXPECTED_ARCHIVE_SHA256="6a3fe2afdce443baa0480a3c8623d6bda4bccf56218e8a65b17b5355c327d37c"
EXPECTED_SOURCES={
    "MODELO_2026":(22,"df6dad20d6fdad99de3cf7e50afc1d8ad7003f8a0a51193770e6e7592d3f17a0"),
    "INSTRUCTIVO_2024":(15,"4ea3678b554d127c64c9b9fdffe4fd1a123518d21cc755bc7e72c05e1ac4cb94"),
}
EXPECTED_FILES={"ocr_pages.jsonl","ocr_page_qa.csv","ocr_summary.json",
                "ocr_manifest_v1.5.json","LEER_PRIMERO_OCR.txt"}


def verify_ocr_records(rows,expected=EXPECTED_SOURCES):
    """Strictly check origin/page text/metadata, without certifying accuracy."""
    if len(rows)!=sum(x[0] for x in expected.values()):
        raise ValueError("Wrong OCR page total")
    by_source={}
    for row in rows:
        sid=row.get("source_id")
        if sid not in expected:
            raise ValueError("Unexpected source identifier")
        page_count,source_sha=expected[sid]
        page=row.get("pdf_page")
        if type(page) is not int or not 1<=page<=page_count:
            raise ValueError("Invalid PDF page number")
        if row.get("source_pdf_sha256")!=source_sha:
            raise ValueError("Original PDF hash identity mismatch")
        if row.get("manual_validation_status")!="PENDING_HUMAN_VALIDATION":
            raise ValueError("Do not import OCR as already human validated")
        if row.get("ocr_language")!="spa":
            raise ValueError("Unexpected language model")
        text=row.get("ocr_text")
        if not isinstance(text,str) or len(text.strip())<150:
            raise ValueError("Missing/short OCR source text")
        if sha(text.encode("utf8"))!=row.get("ocr_text_sha256"):
            raise ValueError("OCR page text SHA256 mismatch")
        by_source.setdefault(sid,{}).setdefault(page,[]).append(row)
    for sid,(count,_) in expected.items():
        found=by_source.get(sid,{})
        if set(found)!=set(range(1,count+1)) or any(len(v)!=1 for v in found.values()):
            raise ValueError("Missing/duplicate/reordered source OCR pages: "+sid)
    return {sid:len(v) for sid,v in by_source.items()}


def load_verified_bundle(archive):
    archive=Path(archive)
    raw=archive.read_bytes()
    if sha(raw)!=EXPECTED_ARCHIVE_SHA256:
        raise ValueError("Unrecognized ZIP sha256; do not import altered OCR")
    with ZipFile(archive) as z:
        names=z.namelist()
        if set(names)!=EXPECTED_FILES or len(names)!=len(EXPECTED_FILES):
            raise ValueError("Unexpected OCR ZIP inventory")
        if any(x.file_size>3_000_000 for x in z.infolist()):
            raise ValueError("Unexpected oversized OCR member")
        payload={k:z.read(k) for k in names}
    manifest=json.loads(payload["ocr_manifest_v1.5.json"].decode("utf8"))
    if manifest.get("version")!="v1.5" or manifest.get("records_expected")!=37:
        raise ValueError("Unexpected OCR manifest version or number")
    expected_hashes=manifest["data_files_sha256"]
    for name in ("ocr_pages.jsonl","ocr_page_qa.csv"):
        if expected_hashes.get(name)!=sha(payload[name]):
            raise ValueError("Internal SHA256 mismatch: "+name)
    rows=[json.loads(line) for line in payload["ocr_pages.jsonl"].decode("utf8").splitlines()
          if line.strip()]
    counts=verify_ocr_records(rows)
    if manifest.get("manual_validation_status")!="PENDING_FOR_ALL_37_PAGES":
        raise ValueError("Unsupported manual validation claim")
    if manifest.get("may_publish_ocr_page_text_to_github") is not False:
        raise ValueError("OCR text release restricted")
    return rows,counts,sha(raw)


def extend_existing_pages(original,ocr_rows,registry):
    """Preserve original page-aware chunks; idempotently replace OCR-origin chunks."""
    srcmap={s["id"]:s for s in registry["sources"]}
    src_ids=set(EXPECTED_SOURCES)
    existing=[x for x in original if x["source_id"] not in src_ids]
    if not existing:
        raise ValueError("Original five-document PDF text corpus is missing")
    if not any("reported_action" in x["roles"] for x in existing):
        raise ValueError("Missing original reported-action source")
    if not any("observed_indicator" in x["roles"] for x in existing):
        raise ValueError("Missing original indicator source")
    chunks=[]
    per=Counter()
    for row in ocr_rows:
        sid=row["source_id"]
        src=srcmap.get(sid)
        if src is None:
            raise ValueError("Original source not in the public document registry")
        for text,offset in page_chunks(row["ocr_text"]):
            if len(text.strip())<30:
                continue
            chunks.append({
                "source_id":sid,"year":src["reference_year"],
                "roles":src["roles"],"page":row["pdf_page"],
                "word_offset":offset,"text":text,
                "source_method":"Spanish OCR; awaiting human page verification",
            })
            per[sid]+=1
    if any(per[sid]==0 for sid in src_ids):
        raise ValueError("OCR source has no usable page chunks")
    combined=existing+chunks
    if len({(x["source_id"],x["page"],x["word_offset"]) for x in combined})!=len(combined):
        raise ValueError("Duplicate source-page-offset chunk identity")
    return combined,per,len(existing)


def integrate(root=ROOT,report=REPORT,registry=REGISTRY):
    root=Path(root)
    archive=root/ARCHIVE_NAME
    rows,counts,archive_hash=load_verified_bundle(archive)
    config=read_registry(registry)
    for sid,(number,expected_sha) in EXPECTED_SOURCES.items():
        source_pdf=root/"pdf"/(sid+".pdf")
        if not source_pdf.is_file() or sha(source_pdf.read_bytes())!=expected_sha:
            raise ValueError("Original UTN PDF absent/altered in CEDIA results: "+sid)
    pages_path=root/"pages.jsonl"
    extraction_path=root/"extraction.json"
    original_raw=pages_path.read_bytes()
    old=[json.loads(line) for line in original_raw.decode("utf8").splitlines() if line.strip()]
    combined,counts_chunks,base_count=extend_existing_pages(old,rows,config)
    extraction=json.loads(extraction_path.read_text("utf8"))
    if set(x["id"] for x in extraction["source_stats"])!={s["id"] for s in config["sources"]}:
        raise ValueError("Original seven-document registry/source audit mismatch")

    # A snapshot of the pre-OCR input is kept only in ignored results/.
    baseline_path=root/"pages.pre_ocr_v1.2.jsonl"
    if not baseline_path.exists():
        baseline_path.write_bytes(original_raw)
    new_raw=("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in combined)).encode("utf8")
    staged=pages_path.with_name("pages.jsonl.tmp")
    staged.write_bytes(new_raw)
    staged.replace(pages_path)
    for status in extraction["source_stats"]:
        sid=status["id"]
        if sid in EXPECTED_SOURCES:
            status["state"]="ok_ocr_unverified"
            status["pages"]=counts[sid]
            status["chunks"]=counts_chunks[sid]
            status.pop("error",None)
            status["source_method"]="Spanish OCR, NOT human-validated"
    extraction["n_chunks"]=len(combined)
    extraction["pages_jsonl_sha256"]=sha(new_raw)
    extraction["unverified_ocr_source_count"]=2
    extraction["unverified_ocr_page_count"]=37
    extraction["original_non_ocr_chunk_count"]=base_count
    extraction["note"]="OCR pages are indexed for retrieval ONLY; no page was independently validated"
    staged_extraction=extraction_path.with_name("extraction.json.tmp")
    staged_extraction.write_text(json.dumps(extraction,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    staged_extraction.replace(extraction_path)
    aggregate={
        "status":"37 PAGES OF UNVERIFIED OCR ADDED TO PREEXISTING FIVE-DOCUMENT BASELINE",
        "ocr_sidecar_zip_sha256":archive_hash,
        "n_source_pdfs":len(config["sources"]),
        "sources_with_extracted_or_ocr_text":7,
        "sources_with_unverified_ocr":2,
        "source_pages_recognized":counts,
        "original_non_ocr_chunks":base_count,
        "ocr_chunks_added":sum(counts_chunks.values()),
        "total_chunks_after_import":len(combined),
        "merged_pages_jsonl_sha256":sha(new_raw),
        "manually_validated_ocr_pages":0,
        "manually_validated_documentary_links":0,
        "publication_safeguards":{
            "pdf_fulltext_exported":False,"ocr_page_text_exported":False,
            "source_page_candidates_exported":False
        },
        "notes":[
            "An OCR page is an unverified transcription, not authoritative text",
            "Priority/policy source presence is not evidence of policy enactment",
            "Existing five-source corpus retained; two scanned documents now available for prospective retrieval",
            "Any scientific quotation, date, figure or negation must be checked in the scanned source first"
        ]
    }
    report=Path(report)
    report.mkdir(parents=True,exist_ok=True)
    (report/"audit_ocr_v1.5.json").write_text(
        json.dumps(aggregate,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("SUCCESS: verified and imported 37 unvalidated OCR pages (22 + 15)")
    print("Original chunks preserved:",base_count)
    print("OCR chunks added:",sum(counts_chunks.values()))
    print("All 7 documents now have machine-readable passages; 0 OCR pages human-validated")
    print("Private page-level corpus:",pages_path)
    print("Public aggregate:",report/"audit_ocr_v1.5.json")
    return aggregate


def main():
    integrate()

if __name__=="__main__":
    main()
