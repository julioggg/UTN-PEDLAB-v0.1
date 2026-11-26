"""Chunk-aware multilingual E5 comparison for public OpenAlex metadata.

Scientific purpose: recover abstract-token coverage for records whose text
exceeds 512 tokens and audit ranking changes versus the original run.
No automatic inclusion/exclusion, no empirical intervention outcomes.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from collections import Counter
from pathlib import Path

from .screen_candidates import abstract_local, safe_cell
from .semantic_gpu import CONCEPTS, load_verified, metadata_text

OLD_DIR = Path("reports/semantic_triage_v0.4")
DEFAULT_REVISION = "d128750597153bb5987e10b1c3493a34e5a4502a"
CONCEPT_NAMES = tuple(CONCEPTS)


def chunks_for_record(work, tokenizer, max_tokens=512, overlap=48):
    """Produce complete abstract coverage, preserving title in each window.

    Returns: passages, token-coverage metadata. A passage for a short record
    exactly matches v0.4. Long abstracts are divided into overlapping
    windows; no input tokens are intentionally discarded.
    """
    title = str(work.get("title") or "").strip()
    abstract = abstract_local(work.get("abstract_inverted_index"))
    full = metadata_text(work)
    full_length = len(tokenizer.encode(full, add_special_tokens=True))
    info = {
        "full_input_tokens": full_length,
        "indexed_abstract_present": bool(work.get("abstract_inverted_index")),
        "long_input": full_length > max_tokens,
        "abstract_tokens": 0,
        "chunk_count": 1,
        "chunk_max_tokens": full_length,
        "abstract_tokens_uncovered": 0,
    }
    if full_length <= max_tokens:
        return [full], info
    if not abstract:
        raise ValueError("Long title-only text cannot be safely chunked; inspect metadata")
    prefix = "passage: " + title + " "
    prefix_ids = tokenizer.encode(prefix, add_special_tokens=False)
    abstract_ids = tokenizer.encode(abstract, add_special_tokens=False)
    info["abstract_tokens"] = len(abstract_ids)
    specials = tokenizer.num_special_tokens_to_add(pair=False)
    capacity = max_tokens - len(prefix_ids) - specials - 8
    if capacity < 64:
        raise ValueError("Title/prompt consumes too much of the 512-token budget")
    overlap = min(overlap, capacity // 5)
    step = capacity - overlap
    passages = []
    coverage = [False] * len(abstract_ids)
    max_seen = 0
    cursor = 0
    while cursor < len(abstract_ids):
        take = min(capacity, len(abstract_ids)-cursor)
        while True:
            segment = tokenizer.decode(
                abstract_ids[cursor: cursor+take],
                skip_special_tokens=True, clean_up_tokenization_spaces=False,
            )
            passage = prefix + segment
            n = len(tokenizer.encode(passage, add_special_tokens=True))
            if n <= max_tokens:
                break
            take -= 4
            if take < 16:
                raise ValueError("Tokenizer cannot produce a safe window")
        for i in range(cursor, cursor+take):
            coverage[i] = True
        passages.append(passage)
        max_seen = max(max_seen, n)
        if cursor + take >= len(abstract_ids):
            break
        cursor += max(1, take-overlap)
    uncovered = coverage.count(False)
    if uncovered:
        raise ValueError(f"Chunking left {uncovered} input token(s) without a window")
    info.update(
        chunk_count=len(passages),
        chunk_max_tokens=max_seen,
        abstract_tokens_uncovered=uncovered,
    )
    return passages, info


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_original_queue(directory=OLD_DIR):
    directory = Path(directory)
    audit = json.loads((directory / "audit.json").read_text(encoding="utf-8"))
    path = directory / "semantic_queue.csv"
    if sha256_file(path) != audit["exported_queue_sha256"]:
        raise ValueError("Original semantic queue checksum mismatch")
    with path.open(encoding="utf-8", newline="") as f:
        old_rows = list(csv.DictReader(f))
    if len(old_rows) != audit["works_processed"]:
        raise ValueError("Original semantic queue row count mismatch")
    original = {row["openalex_id"]:row for row in old_rows}
    if len(original) != len(old_rows):
        raise ValueError("Original semantic queue has repeated OpenAlex IDs")
    return audit, original


def compare_ranks(old, new, ids):
    old_order = sorted(ids, key=lambda key:(-float(old[key]["faculty_development"]),key))
    new_order = sorted(ids, key=lambda key:(-float(new[key]["faculty_development"]),key))
    old_rank = {key:i+1 for i,key in enumerate(old_order)}
    new_rank = {key:i+1 for i,key in enumerate(new_order)}
    def overlap(k):
        return len(set(old_order[:k]) & set(new_order[:k]))
    return {
        "top_10_overlap": overlap(10),
        "top_25_overlap": overlap(25),
        "top_50_overlap": overlap(50),
        "top_100_overlap": overlap(100),
        "mean_absolute_rank_change": sum(abs(old_rank[k]-new_rank[k]) for k in ids) / len(ids),
        "max_absolute_rank_change": max(abs(old_rank[k]-new_rank[k]) for k in ids),
    }, old_rank, new_rank


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="intfloat/multilingual-e5-base")
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--expected-works", type=int, default=381)
    parser.add_argument("--out", default="results/semantic_chunked_v0.5")
    parser.add_argument("--report", default="reports/semantic_chunked_v0.5")
    args = parser.parse_args()
    if not 1 <= args.batch <= 32:
        parser.error("batch must be 1..32")
    import torch
    import numpy as np
    from sentence_transformers import SentenceTransformer
    if not torch.cuda.is_available():
        raise SystemExit("No CUDA allocation; refusing CPU fallback")
    works, sources = load_verified()
    if len(works) != args.expected_works:
        raise ValueError(f"Expected {args.expected_works} source IDs, found {len(works)}")
    old_audit, old = load_original_queue()
    if old_audit["model_name"] != args.model or old_audit["model_revision"] != args.revision:
        raise ValueError("Old and new experiments must use the same encoder and revision")
    ids = [row["openalex_id"] for row in works]
    if set(ids) != set(old):
        raise ValueError("OpenAlex work ID mismatch with original queue")

    print("Loading SAME E5 model revision as v0.4:",args.revision,flush=True)
    model = SentenceTransformer(args.model, revision=args.revision, device="cuda")
    model.max_seq_length = 512
    tokenizer = model.tokenizer
    all_passages, boundaries, info = [], [], []
    for work in works:
        parts, metadata = chunks_for_record(work, tokenizer, model.max_seq_length)
        boundaries.append((len(all_passages),len(all_passages)+len(parts)))
        all_passages.extend(parts)
        info.append(metadata)
    print(f"Encoding {len(all_passages)} passage windows for {len(works)} works", flush=True)
    embedded = model.encode(
        all_passages,batch_size=args.batch,show_progress_bar=True,
        normalize_embeddings=True,convert_to_numpy=True,
    )
    # Weight by window token count; normalize final pooled vector.
    pooled = []
    for left,right in boundaries:
        subset = np.asarray(embedded[left:right],dtype="float64")
        weights = np.asarray(
            [len(tokenizer.encode(t,add_special_tokens=True)) for t in all_passages[left:right]],
            dtype="float64",
        )
        vector = np.average(subset,axis=0,weights=weights)
        norm = float(np.linalg.norm(vector))
        if norm <= 0 or not math.isfinite(norm):
            raise ValueError("Invalid pooled embedding")
        pooled.append(vector / norm)
    docvec = np.asarray(pooled,dtype="float32")
    queries=model.encode(
        ["query: "+phrase for phrase in CONCEPTS.values()],
        normalize_embeddings=True,convert_to_numpy=True,batch_size=args.batch,
    )
    scores=docvec @ np.asarray(queries,dtype="float32").T
    if not np.isfinite(scores).all():
        raise ValueError("Nonfinite cosine scores")
    out=Path(args.out)
    out.mkdir(parents=True,exist_ok=True)
    np.save(out / "chunked_embeddings.npy",docvec)
    report=Path(args.report)
    report.mkdir(parents=True,exist_ok=True)

    rows=[]
    for i,work in enumerate(works):
        row={
            "openalex_id":safe_cell(work.get("openalex_id") or ""),
            "doi":safe_cell(work.get("doi") or ""),
            "title":safe_cell(work.get("title") or ""),
            "publication_year":safe_cell(work.get("publication_year") or ""),
            "type":safe_cell(work.get("type") or ""),
            "indexed_abstract_present":int(info[i]["indexed_abstract_present"]),
            "full_input_tokens":info[i]["full_input_tokens"],
            "was_long_input":int(info[i]["long_input"]),
            "chunk_count":info[i]["chunk_count"],
            "chunk_max_tokens":info[i]["chunk_max_tokens"],
            "abstract_tokens_uncovered":info[i]["abstract_tokens_uncovered"],
            "human_screening_status":"PENDING",
        }
        for j,key in enumerate(CONCEPT_NAMES):
            row[key]=round(float(scores[i,j]),6)
        positive=max(float(scores[i,j]) for j in range(4))
        negative=max(float(scores[i,4]),float(scores[i,5]))
        row["positive_vs_negative_margin"]=round(positive-negative,6)
        rows.append(row)
    current={row["openalex_id"]:row for row in rows}
    ranking,old_rank,new_rank=compare_ranks(old,current,ids)
    for row in rows:
        key=row["openalex_id"]
        row["previous_rank"]=old_rank[key]
        row["chunked_rank"]=new_rank[key]
        row["absolute_rank_shift"]=abs(new_rank[key]-old_rank[key])
        row["faculty_score_delta"]=round(
            float(row["faculty_development"])-float(old[key]["faculty_development"]),6
        )
    rows.sort(key=lambda r:(-float(r["faculty_development"]),r["openalex_id"]))
    path=report / "semantic_queue.csv"
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    docs_long=[row for row in rows if row["was_long_input"]]
    docs_short=[row for row in rows if not row["was_long_input"]]
    drift_short=max(abs(row["faculty_score_delta"]) for row in docs_short)
    audit={
        "warning":"UNSCREENED bibliographic discovery; semantic cosine scores are NOT study eligibility, quality, or effect sizes",
        "method":"Same pinned multilingual E5; token-safe title+abstract windows; length-weighted normalized pooling",
        "model_name":args.model,"model_revision_requested":args.revision,
        "model_revision_loaded":getattr(model[0].auto_model.config,"_commit_hash",None),
        "torch_version":torch.__version__,
        "gpu":torch.cuda.get_device_name(0),
        "visible_gpu_gib":round(torch.cuda.get_device_properties(0).total_memory / 2**30,2),
        "works":len(works),
        "works_with_abstracts":sum(v["indexed_abstract_present"] for v in info),
        "title_only_records":sum(not v["indexed_abstract_present"] for v in info),
        "long_full_input_records":len(docs_long),
        "total_passage_windows":len(all_passages),
        "max_window_tokens":max(v["chunk_max_tokens"] for v in info),
        "abstract_tokens_uncovered":sum(v["abstract_tokens_uncovered"] for v in info),
        "old_report_sha256":old_audit["exported_queue_sha256"],
        "top_k_rank_comparison":ranking,
        "short_input_max_abs_faculty_score_delta":drift_short,
        "old_vs_new_long_records_mean_abs_rank_shift":(
            sum(r["absolute_rank_shift"] for r in docs_long)/len(docs_long)
            if docs_long else 0
        ),
        "new_queue_sha256":sha256_file(path),
        "local_vectors_sha256":sha256_file(out/"chunked_embeddings.npy"),
        "provenance":sources,
        "slurm_job_id":os.getenv("SLURM_JOB_ID"),
        "human_screened":0,"effects_extracted":0,
        "limitations":[
            "Chunk pooling is a heuristic without ground-truth relevance labels",
            "57+ title-only records cannot be corrected without source abstracts",
            "Token-decoded windows can alter punctuation/word boundaries",
            "Embedding all passages does not confer quality appraisal or causal effects",
            "No automatic record inclusion/exclusion or empirical policy calibration",
        ],
    }
    if audit["max_window_tokens"] > 512 or audit["abstract_tokens_uncovered"] != 0:
        raise ValueError("Token safety/coverage invariant failed; refusing published audit")
    (report / "audit.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (report / "README.md").write_text(
        "# GPU token-aware E5 triage v0.5\n\n"
        "Same encoder revision and 381 ID corpus as v0.4, with chunk windows "
        "instead of silent truncation for long OpenAlex abstracts. "
        "Similarity remains unvalidated and not suitable for auto-exclusion.\n",
        encoding="utf-8",
    )
    print("SUCCESS:",len(works),"works,",len(all_passages),"token-safe windows",flush=True)
    print("Top-25 overlap:",ranking["top_25_overlap"],"max short score delta:",drift_short,flush=True)
    print("Audit/report:",report,flush=True)


if __name__=="__main__":
    main()
