"""GPU-only multilingual E5 semantic triage of *public OpenAlex* metadata.

No article full text, no personal/institutional teaching data, and NO automated
study inclusion. Embeddings are saved locally and not committed to GitHub.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from .screen_candidates import abstract_local, safe_cell

SOURCES = (
    Path("data/raw/openalex_pilot.jsonl"),
    Path("data/raw/openalex_targeted_v0.2.jsonl"),
)
CONCEPTS = {
    "faculty_development": "evidence that university faculty pedagogical training changes teaching practice",
    "observation_coaching": "peer observation of university teaching and instructional coaching outcomes",
    "curriculum_redesign": "university syllabus or curriculum redesign and students learning outcomes",
    "governance_equity": "higher education learning analytics ethics governance equity resource allocation",
    "student_only": "academic development of university students without teaching staff intervention",
    "school_only": "professional development for primary and secondary school teachers",
}


def load_verified(sources=SOURCES):
    merged, provenance = {}, []
    for path in sources:
        data = Path(path).read_bytes()
        manifest = json.loads(Path(path).with_suffix(".manifest.json").read_text(encoding="utf-8"))
        sha = hashlib.sha256(data).hexdigest()
        if sha != manifest.get("sha256_jsonl"):
            raise ValueError("OpenAlex source checksum mismatch: " + str(path))
        rows = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
        if len(rows) != manifest["unique_records"]:
            raise ValueError("OpenAlex source record count mismatch")
        provenance.append({"source": str(path), "sha256": sha, "records": len(rows)})
        for row in rows:
            identifier = row.get("openalex_id")
            if not identifier:
                continue
            if identifier not in merged or (
                not merged[identifier].get("abstract_inverted_index")
                and row.get("abstract_inverted_index")
            ):
                merged[identifier] = row
    return [merged[key] for key in sorted(merged)], provenance


def metadata_text(row):
    title = (row.get("title") or "").strip()
    abstract = abstract_local(row.get("abstract_inverted_index"))
    return "passage: " + title + (" " + abstract if abstract else "")


def main():
    parser = argparse.ArgumentParser(description="HPC GPU OpenAlex semantic triage")
    parser.add_argument("--model", default="intfloat/multilingual-e5-base")
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--expected-works", type=int, default=None)
    parser.add_argument("--out", default="results/semantic_v0.4")
    parser.add_argument("--report", default="reports/semantic_triage_v0.4")
    args = parser.parse_args()
    if not 1 <= args.batch <= 64:
        parser.error("batch size must be 1..64")
    try:
        import torch
        import numpy as np
        import sentence_transformers
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise SystemExit(
            "Missing GPU packages. Need CUDA-enabled torch, numpy and sentence-transformers. "
            "Install in an authorized CEDIA GPU environment; no automatic installation."
        ) from exc
    if not torch.cuda.is_available():
        raise SystemExit("CUDA not visible. Request an authorized CEDIA GPU/MIG allocation.")
    works, provenance = load_verified()
    if not works:
        raise ValueError("No OpenAlex works available; refusing empty GPU experiment")
    if args.expected_works is not None and len(works) != args.expected_works:
        raise ValueError(f"Expected {args.expected_works} OpenAlex records; got {len(works)}")
    passages = [metadata_text(w) for w in works]
    model = SentenceTransformer(args.model, device="cuda")
    model.max_seq_length = 512
    if not hasattr(model, "tokenizer"):
        raise RuntimeError("Cannot audit token truncation for this model")
    lengths = [len(model.tokenizer.encode(p, add_special_tokens=True)) for p in passages]
    docs = model.encode(
        passages, batch_size=args.batch, show_progress_bar=True,
        normalize_embeddings=True, convert_to_numpy=True,
    )
    queries = model.encode(
        ["query: " + q for q in CONCEPTS.values()],
        batch_size=args.batch, show_progress_bar=False,
        normalize_embeddings=True, convert_to_numpy=True,
    )
    scores = np.asarray(docs, dtype="float32") @ np.asarray(queries, dtype="float32").T
    if not np.isfinite(scores).all():
        raise ValueError("Semantic scores contained NaN/inf; refusing export")
    raw_out = Path(args.out)
    raw_out.mkdir(parents=True, exist_ok=True)
    embedding_path = raw_out / "embeddings.npy"
    np.save(embedding_path, docs)
    report = Path(args.report)
    report.mkdir(parents=True, exist_ok=True)
    fields = [
        "openalex_id", "doi", "title", "publication_year", "type",
        "indexed_abstract_present", "input_tokens_before_truncation"
    ] + list(CONCEPTS)
    ranked = []
    for i, w in enumerate(works):
        row = {key: safe_cell(w.get(key) or "") for key in fields[:5]}
        row["indexed_abstract_present"] = int(bool(w.get("abstract_inverted_index")))
        row["input_tokens_before_truncation"] = lengths[i]
        row.update({concept: round(float(scores[i, j]), 6) for j, concept in enumerate(CONCEPTS)})
        ranked.append(row)
    ranked.sort(key=lambda r: (-float(r["faculty_development"]), str(r["openalex_id"])))
    queue = report / "semantic_queue.csv"
    with queue.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(ranked)
    model_revision = None
    try:
        model_revision = model[0].auto_model.config._commit_hash
    except (KeyError, IndexError, AttributeError):
        pass
    audit = {
        "warning": "UNVALIDATED SEMANTIC TRIAGE: not inclusion decisions or causal evidence",
        "model_name": args.model,
        "model_revision": model_revision,
        "torch_version": torch.__version__,
        "sentence_transformers_version": sentence_transformers.__version__,
        "max_tokens": model.max_seq_length,
        "works_processed": len(works),
        "indexed_abstracts": sum(bool(w.get("abstract_inverted_index")) for w in works),
        "documents_exceeding_model_token_limit": sum(n > model.max_seq_length for n in lengths),
        "documents_missing_abstract": sum(not bool(w.get("abstract_inverted_index")) for w in works),
        "token_length_max": max(lengths),
        "token_length_mean": round(sum(lengths) / len(lengths), 2),
        "embedding_dimensions": int(docs.shape[1]),
        "local_embeddings_sha256": hashlib.sha256(embedding_path.read_bytes()).hexdigest(),
        "exported_queue_sha256": hashlib.sha256(queue.read_bytes()).hexdigest(),
        "provenance": provenance,
        "slurm_job_id": os.getenv("SLURM_JOB_ID"),
        "gpu_name": torch.cuda.get_device_name(0),
        "visible_gpu_memory_gib": round(torch.cuda.get_device_properties(0).total_memory / 2**30, 2),
        "human_screened": 0,
        "verified_effect_sizes": 0,
        "limitations": [
            "Similarity scores NOT validated as relevance or quality",
            "No records automatically included or excluded",
            "Input abstracts above 512 tokens truncated by model",
            "Public OpenAlex metadata only; no article full texts",
            "Model revision needs a stable SHA for strict replay",
        ],
    }
    (report / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    (report / "README.md").write_text(
        "# GPU semantic triage v0.4\n\n"
        "Only public bibliographic metadata and unvalidated cosine scores. "
        "No full texts, abstracts or embedding tensors uploaded.\n",
        encoding="utf-8",
    )
    print(f"SUCCESS: {len(works)} works semantically indexed, no human screening or effect estimates")


if __name__ == "__main__":
    main()
