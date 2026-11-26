"""UTN-PEDLAB v1.2: reproducible public-document alignment, WITHOUT inferred effects.

Three epistemic roles:
  priority (policy and updated educational model)
  reported_action (annual report; DOCUMENTARY claim only)
  observed_indicator (aggregate metric reported in annual report)

Pipeline: authorized official UTN PDF URLs -> local hashes -> page-aware
text chunks -> lexical or pinned multilingual-E5 retrieval -> human queue.
Nothing is marked as implemented, aligned, effective, or causally valid
until independently checked. No underlying PDF/text/row content goes to
GitHub. Priorities dated 2026 cannot be 'implemented' by 2024/25 reports.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import json
import math
import re
import shutil
import subprocess
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT=Path("results/utn_public_alignment_v1.2")
REGISTRY=Path("docs/public_alignment_v1.2/source_registry.json")
REPORT=Path("reports/utn_public_alignment_v1.2")
MAX_PDF_BYTES=35_000_000
MODEL="intfloat/multilingual-e5-base"
MODEL_REVISION="d128750597153bb5987e10b1c3493a34e5a4502a"
STOP=set(("el la los las de del y o a en un una unos unas para por con que se su sus como al "
          "es esta este estos estas sobre entre desde hasta en mediante de su mediante mas "
          "in la educacion universidad tecnica norte institucion institucional").split())
ROLE_TO_DOCROLE={"priority":"priority","action":"reported_action","indicator":"observed_indicator"}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def read_registry(path=REGISTRY):
    obj=json.loads(Path(path).read_text(encoding="utf-8"))
    sources=obj["sources"]
    if len(sources)<3 or len({s["id"] for s in sources})!=len(sources):
        raise ValueError("Source registry too small or duplicated")
    for s in sources:
        parsed=urllib.parse.urlparse(s["url"])
        host=(parsed.hostname or "").lower()
        if parsed.scheme!="https" or not (host=="utn.edu.ec" or host.endswith(".utn.edu.ec")):
            raise ValueError("Refuse non-HTTPS or non-UTN source: "+str(s.get("id")))
        if re.fullmatch(r"[A-Za-z0-9_]+",s["id"]) is None:
            raise ValueError("Invalid source filename/ID")
        if s["reference_year"]>int(obj["cutoff_date"][:4]):
            raise ValueError("Source cannot be later than corpus cutoff")
    if len({p["id"] for p in obj["priorities"]})!=len(obj["priorities"]):
        raise ValueError("Repeated priority IDs")
    return obj

def pdf_path(source_id,root=ROOT):
    return Path(root)/"pdf"/(source_id+".pdf")

def pull_pdf(source,max_bytes=MAX_PDF_BYTES):
    request=urllib.request.Request(
        source["url"],
        headers={"User-Agent":"UTN-PEDLAB-academic-evidence-mapping/1.2 (+public UTN research)",
                 "Accept":"application/pdf,*/*;q=0.5"})
    with urllib.request.urlopen(request,timeout=35) as r:
        parsed=urllib.parse.urlparse(r.url)
        host=(parsed.hostname or "").lower()
        if not (host=="utn.edu.ec" or host.endswith(".utn.edu.ec")):
            raise ValueError("PDF redirect left official UTN domain")
        block=r.read(max_bytes+1)
        if len(block)>max_bytes or not block.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF, unexpected HTML, or file beyond size limit")
        return block

def collect(registry=REGISTRY,root=ROOT):
    cfg=read_registry(registry)
    root=Path(root)
    (root/"pdf").mkdir(parents=True,exist_ok=True)
    inventory=[]
    for source in cfg["sources"]:
        path=pdf_path(source["id"],root)
        note=""
        if path.exists():
            raw=path.read_bytes()
            if not raw.startswith(b"%PDF-") or len(raw)>MAX_PDF_BYTES:
                raise ValueError("Existing source file is not valid PDF: "+str(path))
            status="existing"
        else:
            try:
                raw=pull_pdf(source)
                path.write_bytes(raw)
                status="downloaded"
            except (urllib.error.URLError,ValueError,TimeoutError, OSError) as exc:
                status="not_downloaded"
                raw=b""
                note=str(exc)[:250]
        inventory.append({
            "id":source["id"],"reference_year":source["reference_year"],
            "roles":source["roles"],"status":status,
            "sha256":sha(raw) if raw else None,"bytes":len(raw),
            "download_issue":note,
        })
        print(source["id"],status, len(raw),"bytes",flush=True)
    manifest={"cutoff_date":cfg["cutoff_date"],"sources":inventory,
              "retrieval_summary":"Only existing or successfully obtained PDFs are used; missing docs remain missing"}
    (root/"inventory.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("PDFs available:",sum(s["status"]!="not_downloaded" for s in inventory),"/",len(inventory))
    return manifest

def extract_pdf_pages(pdf):
    """Read PDF text while retaining empty pages and their original numbers."""
    pdf=Path(pdf)
    errors=[]
    if shutil.which("pdftotext"):
        try:
            proc=subprocess.run(
                ["pdftotext","-enc","UTF-8","-layout",str(pdf),"-"],
                capture_output=True,text=True,timeout=120)
            if proc.returncode==0 and proc.stdout.strip():
                return [p.strip() for p in proc.stdout.rstrip("\f").split("\f")]
            errors.append("pdftotext failed/empty: "+(proc.stderr or "").strip()[:170])
        except (OSError,subprocess.TimeoutExpired) as exc:
            errors.append("pdftotext: "+str(exc)[:170])
    try:
        import fitz
        with fitz.open(str(pdf)) as doc:
            pages=[page.get_text(sort=True).strip() for page in doc]
        if any(pages):
            return pages
        errors.append("PyMuPDF: all pages returned empty text")
    except (ImportError,RuntimeError,ValueError,OSError) as exc:
        errors.append("PyMuPDF: "+str(exc)[:170])
    try:
        from pypdf import PdfReader
        pages=[(p.extract_text() or "").strip() for p in PdfReader(str(pdf)).pages]
        if any(pages):
            return pages
        errors.append("pypdf: all pages returned empty text")
    except (ImportError,RuntimeError,ValueError,OSError) as exc:
        errors.append("pypdf: "+str(exc)[:170])
    try:
        from PyPDF2 import PdfReader
        pages=[(p.extract_text() or "").strip() for p in PdfReader(str(pdf)).pages]
        if any(pages):
            return pages
        errors.append("PyPDF2: all pages returned empty text")
    except (ImportError,RuntimeError,ValueError,OSError) as exc:
        errors.append("PyPDF2: "+str(exc)[:170])
    try:
        import pdfplumber
        with pdfplumber.open(str(pdf)) as doc:
            pages=[(p.extract_text() or "").strip() for p in doc.pages]
        if any(pages):
            return pages
        errors.append("pdfplumber: all pages returned empty text")
    except (ImportError,RuntimeError,ValueError,OSError) as exc:
        errors.append("pdfplumber: "+str(exc)[:170])
    raise RuntimeError("No PDF text backend succeeded. "+("; ".join(errors))[:700])

def page_chunks(page,window_words=110,overlap_words=16):
    if not 50<=window_words<=250 or not 0<=overlap_words<window_words:
        raise ValueError("Invalid chunking parameters")
    words=page.split()
    out=[]
    stride=window_words-overlap_words
    for start in range(0,len(words),stride):
        segment=words[start:start+window_words]
        if not segment:
            break
        out.append((" ".join(segment),start))
        if start+window_words>=len(words):
            break
    return out

def extract(registry=REGISTRY,root=ROOT):
    cfg=read_registry(registry)
    root=Path(root)
    pieces=[]; stats=[]
    for source in cfg["sources"]:
        path=pdf_path(source["id"],root)
        if not path.exists():
            stats.append({"id":source["id"],"state":"missing_pdf","pages":0,"chunks":0})
            continue
        try:
            pages=extract_pdf_pages(path)
            item_chunks=0
            for i,page in enumerate(pages,1):
                for chunk,offset in page_chunks(page):
                    if len(chunk.strip())<30:
                        continue
                    pieces.append({"source_id":source["id"],"year":source["reference_year"],
                                   "roles":source["roles"],"page":i,
                                   "word_offset":offset,"text":chunk})
                    item_chunks+=1
            stats.append({"id":source["id"],"state":"ok" if item_chunks else "no_extractable_text",
                          "pages":len(pages),"chunks":item_chunks})
        except (RuntimeError,ValueError,OSError,subprocess.TimeoutExpired) as exc:
            stats.append({"id":source["id"],"state":"parse_error",
                          "pages":0,"chunks":0,"error":str(exc)[:200]})
    path=root/"pages.jsonl"
    with path.open("w",encoding="utf-8") as f:
        for row in pieces:
            f.write(json.dumps(row,ensure_ascii=False)+"\n")
    (root/"extraction.json").write_text(json.dumps(
        {"source_stats":stats,"n_chunks":len(pieces),"pages_jsonl_sha256":sha(path.read_bytes()),
         "note":"Text and page chunks stored ONLY in gitignored results/"},
        indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    for x in stats:
        print("EXTRACT SOURCE:",x["id"],"state:",x["state"],
              "pages:",x["pages"],"chunks:",x["chunks"],
              "error:",x.get("error",""),flush=True)
    print("Extracted",len(pieces),"page-aware chunks from",sum(x["state"] in ("ok","ok_ocr_unverified") for x in stats),"documents")
    if not pieces:
        raise RuntimeError(
            "All documents failed extraction. PDFs are retained. "
            "Inspect results/utn_public_alignment_v1.2/extraction.json "
            "and run hpc/22_repair_public_utn_pdf_extraction.sh.")
    return pieces,stats

def words(s):
    n=unicodedata.normalize("NFKD",s.lower())
    n="".join(c for c in n if not unicodedata.combining(c))
    return [w for w in re.findall(r"[a-z]{3,}",n) if w not in STOP]

def lexical_scores(queries,passages):
    """Deterministic IDF-weighted cosine with no unverified alignment labels."""
    corpus=[collections.Counter(words(x)) for x in passages]
    freq=collections.Counter()
    for row in corpus:
        freq.update(row.keys())
    n=len(corpus)
    idf={key:math.log((n+1)/(count+1))+1 for key,count in freq.items()}
    def vector(c):
        v={k:(1+math.log(f))*idf.get(k,0.) for k,f in c.items() if k in idf}
        norm=math.sqrt(sum(x*x for x in v.values()))
        return {k:x/norm for k,x in v.items()} if norm else {}
    docvec=list(map(vector,corpus))
    out=[]
    for q in queries:
        v=vector(collections.Counter(words(q)))
        out.append([sum(v.get(k,0.)*d.get(k,0.) for k in v) for d in docvec])
    return out

def model_scores(queries,passages,batch=8,revision=MODEL_REVISION):
    """Optional pinned GPU E5; explicit CUDA requirement, token-safe windows."""
    import torch
    import numpy as np
    from sentence_transformers import SentenceTransformer
    if not torch.cuda.is_available():
        raise RuntimeError("No CUDA/MIG allocation: use lexical pipeline or request GPU")
    model=SentenceTransformer(MODEL,revision=revision,device="cuda")
    model.max_seq_length=512
    tokenizer=model.tokenizer
    docs=[];mapping=[]
    for i,txt in enumerate(passages):
        ids=tokenizer.encode(txt,add_special_tokens=False)
        capacity=440; stride=400
        for start in range(0,len(ids),stride):
            subset=ids[start:start+capacity]
            if not subset:
                continue
            rendered="passage: "+tokenizer.decode(subset,skip_special_tokens=True)
            while len(tokenizer.encode(rendered,add_special_tokens=True))>512:
                subset=subset[:-8]
                rendered="passage: "+tokenizer.decode(subset,skip_special_tokens=True)
            docs.append(rendered);mapping.append(i)
            if start+capacity>=len(ids):
                break
    if not docs:
        raise ValueError("No text passages after tokenization")
    dvec=model.encode(docs,batch_size=batch,normalize_embeddings=True,convert_to_numpy=True)
    qvec=model.encode(["query: "+q for q in queries],batch_size=batch,
                      normalize_embeddings=True,convert_to_numpy=True)
    sc=np.asarray(qvec,dtype="float32") @ np.asarray(dvec,dtype="float32").T
    scores=np.full((len(queries),len(passages)),-1.0,dtype="float32")
    for j,idx in enumerate(mapping):
        scores[:,idx]=np.maximum(scores[:,idx],sc[:,j])
    if not np.isfinite(scores).all():
        raise ValueError("Nonfinite semantic scores")
    model_hash=getattr(model[0].auto_model.config,"_commit_hash",None)
    return scores.tolist(),{"model":MODEL,"requested_revision":revision,
                            "loaded_revision":model_hash,
                            "num_token_safe_windows":len(docs),
                            "gpu":torch.cuda.get_device_name(0)}

def relation_time(prior,source_year):
    if source_year < prior["adopted_year"]:
        return "historical_pre_adoption_evidence_NOT_implementation"
    return "contemporaneous_or_later_document_NOT_causal_proof"

def make_queue(cfg,pieces,scores,engine,k=5):
    if k<1 or k>10:
        raise ValueError("k must be 1 to 10")
    if len(scores)!=len(cfg["priorities"]) or any(len(s)!=len(pieces) for s in scores):
        raise ValueError("Score dimensions do not match priority and page chunks")
    out=[]
    for index,p in enumerate(cfg["priorities"]):
        for kind,role in ROLE_TO_DOCROLE.items():
            eligible=[]
            for j,part in enumerate(pieces):
                if role not in part["roles"]:
                    continue
                if kind=="priority" and part["year"] < p["adopted_year"]:
                    continue
                score=float(scores[index][j])
                if not math.isfinite(score) or (engine=="lexical" and score<=0):
                    continue
                eligible.append((score,j))
            eligible.sort(key=lambda pair:(-pair[0],
                pieces[pair[1]]["source_id"],pieces[pair[1]]["page"],pieces[pair[1]]["word_offset"]))
            for rank, (score,j) in enumerate(eligible[:k],1):
                part=pieces[j]
                out.append({
                    "priority_id":p["id"],"priority_name":p["name"],
                    "candidate_role":kind,"source_id":part["source_id"],
                    "source_year":part["year"],"page":part["page"],
                    "word_offset":part["word_offset"],"rank":rank,
                    "retrieval_engine":engine,"similarity_retrieval_score":round(score,6),
                    "temporal_interpretation":relation_time(p,part["year"]),
                    "passage_preview_FOR_HUMAN_QA":part["text"][:500],
                    "human_rater_A":"","human_rater_B":"","adjudicated_evidence_grade":"",
                    "verified_page_and_claim":"","notes":"","decision_status":"PENDING_HUMAN_VALIDATION"
                })
    return out

def report_aggregates(cfg, pieces, stats, queue, engine, model_meta=None,root=ROOT,report=REPORT):
    root=Path(root);report=Path(report)
    roles=collections.Counter(x["candidate_role"] for x in queue)
    counts=collections.Counter(x["priority_id"] for x in queue)
    historical=sum("historical_pre_adoption" in x["temporal_interpretation"] for x in queue)
    private=root/("link_candidates_"+engine+".csv")
    root.mkdir(parents=True,exist_ok=True)
    if queue:
        with private.open("w",encoding="utf-8-sig",newline="") as f:
            wr=csv.DictWriter(f,fieldnames=list(queue[0]))
            wr.writeheader();wr.writerows(queue)
    summary={
        "status":"AUTOMATED CANDIDATE RETRIEVAL ONLY; 0 VERIFIED POLICY-ACTION-INDICATOR LINKS",
        "cutoff_date":cfg["cutoff_date"],
        "engine":engine,"source_registry_sha256":sha(Path(REGISTRY).read_bytes()),
        "sources_registered":len(cfg["sources"]),
        "sources_with_extractable_text":sum(x["state"] in ("ok","ok_ocr_unverified") for x in stats),
        "sources_with_native_text_extraction":sum(x["state"]=="ok" for x in stats),
        "sources_with_machine_readable_passages":sum(x["state"] in ("ok","ok_ocr_unverified") for x in stats),
        "source_statuses":{x["id"]:x["state"] for x in stats},
        "pages_or_chunks_extracted":len(pieces),
        "sources_with_unverified_ocr":sum(x["state"]=="ok_ocr_unverified" for x in stats),
        "priority_domains":len(cfg["priorities"]),
        "candidate_pairs":len(queue),
        "candidate_pairs_by_role":dict(roles),
        "candidate_pairs_by_priority":dict(counts),
        "candidate_pairs_marked_pre_adoption":historical,
        "verified_pairs":0,
        "verified_implementation_events":0,
        "measured_classroom_quality_effects":0,
        "privacy":{
            "pdfs_or_page_text_published":False,
            "unvalidated_row_level_candidate_links_published":False,
            "individual_staff_or_student_records_used":False
        },
        "model":model_meta,
        "cautions":[
            "2026 educational model adopted 21 September 2026; 2024-25 actions cannot demonstrate its implementation",
            "Textual similarity is thematic retrieval only; no manual validation or demonstrated intervention",
            "Public activity volumes and teaching digital footprints are not teacher competence outcomes",
            "A document missing from the corpus cannot establish institutional absence of an action",
            "No causal program coefficient can be inferred from this corpus"
        ],
        "next_step":"Two independent reviewers should verify source PDF pages, classify each link and adjudicate before figures/manuscript claims"
    }
    report.mkdir(parents=True,exist_ok=True)
    (report/("audit_"+engine+".json")).write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (report/"README.md").write_text(
        "# UTN-PEDLAB: public documentary alignment retrieval (v1.2)\n\n"
        "The code registers official UTN PDF URLs, records document integrity and "
        "retrieves *unvalidated* action/indicator passages in a private Git-ignored folder. "
        "The public reports contain only aggregated ingestion/retrieval QC. "
        "No demonstrated institutional policy-to-practice link or effect is asserted.\n",
        encoding="utf-8")
    return summary

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["collect","extract","lexical","e5"])
    parser.add_argument("--k",type=int,default=5)
    parser.add_argument("--batch",type=int,default=8)
    args=parser.parse_args()
    if args.stage=="collect":
        collect()
        return
    if args.stage=="extract":
        extract()
        return
    cfg=read_registry()
    if not (ROOT/"pages.jsonl").exists():
        raise SystemExit("Missing extracted page text: run collect then extract")
    pieces=[json.loads(s) for s in (ROOT/"pages.jsonl").read_text(encoding="utf-8").splitlines() if s]
    if not pieces:
        raise SystemExit("No extractable public documents; check PDF downloads")
    if not any("reported_action" in p["roles"] for p in pieces):
        raise SystemExit("No reported_action documents. Do not infer institutional implementation from plans.")
    if not any("observed_indicator" in p["roles"] for p in pieces):
        raise SystemExit("No indicator documents. Do not infer coverage from plans.")
    queries=[p["query"] for p in cfg["priorities"]]
    passages=[p["text"] for p in pieces]
    if args.stage=="lexical":
        scores=lexical_scores(queries,passages)
        model_meta=None
    else:
        scores,model_meta=model_scores(queries,passages,batch=args.batch)
    queue=make_queue(cfg,pieces,scores,args.stage,k=args.k)
    stats=json.loads((ROOT/"extraction.json").read_text(encoding="utf-8"))["source_stats"]
    report=report_aggregates(cfg,pieces,stats,queue,args.stage,model_meta,root=ROOT,report=REPORT)
    print("SUCCESS: candidate documentary links (not verified):",len(queue))
    print("PUBLIC AGGREGATES:",REPORT/("audit_"+args.stage+".json"))
    print("PRIVATE HUMAN REVIEW QUEUE:",ROOT/("link_candidates_"+args.stage+".csv"))
    print("Verified institutional policy-action-indicator links: 0")

if __name__=="__main__":
    main()
