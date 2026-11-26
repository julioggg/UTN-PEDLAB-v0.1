"""Generate non-sensitive aggregate QC for an OpenAlex bibliographic discovery pilot."""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
from pathlib import Path


def summarize(records, manifest):
    ids = [r.get("openalex_id") for r in records]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Invalid or duplicate OpenAlex IDs; aborting")
    if manifest["unique_records"] != len(records):
        raise ValueError("Manifest count disagrees with JSONL")
    years = collections.Counter(str(r.get("publication_year") or "unknown") for r in records)
    types = collections.Counter(str(r.get("type") or "unknown") for r in records)
    matching = collections.Counter(
        query for r in records for query in r.get("matched_queries", [])
    )
    has_doi = sum(bool(r.get("doi")) for r in records)
    has_abstract = sum(bool(r.get("abstract_inverted_index")) for r in records)
    oa = sum(bool((r.get("open_access") or {}).get("is_oa")) for r in records)
    return {
        "warning": "UNSCREENED BIBLIOGRAPHIC DISCOVERY: NOT A SYSTEMATIC REVIEW, NO EFFECT ESTIMATES",
        "source": "OpenAlex works API",
        "retrieved_utc": manifest["retrieved_utc"],
        "queries": manifest["queries"],
        "search_start_date": manifest["start_date"],
        "search_end_date": manifest["end_date"],
        "retrieved_before_deduplication": manifest["raw_records_before_deduplication"],
        "unique_records": len(records),
        "deduplicated_overlap_count": manifest["raw_records_before_deduplication"] - len(records),
        "with_doi_count": has_doi,
        "with_abstract_index_count": has_abstract,
        "oa_flag_count": oa,
        "years": dict(sorted(years.items())),
        "types": dict(sorted(types.items())),
        "matched_queries_after_deduplication": dict(sorted(matching.items())),
        "source_sha256": manifest["sha256_jsonl"],
        "source_git_commit": manifest.get("github_commit"),
        "slurm_job_id": manifest.get("slurm_job_id"),
        "screened_studies": 0,
        "extracted_effect_sizes": 0,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path("reports/bibliographic_discovery_v0.1"))
    args = p.parse_args()
    data = args.raw.read_bytes()
    manifest_path = args.raw.with_suffix(".manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if hashlib.sha256(data).hexdigest() != manifest["sha256_jsonl"]:
        raise ValueError("SHA-256 mismatch for OpenAlex raw metadata")
    records = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
    result = summarize(records, manifest)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "metadata_qc.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
    )
    (args.out / "README.md").write_text(
        "# UTN-PEDLAB: Bibliographic discovery QC\n\n"
        "Unscreened, preliminary OpenAlex metadata only. "
        "Not a systematic review or study-effect synthesis.\n\n"
        "No full texts, teacher/student data, or private data are included.\n",
        encoding="utf-8",
    )
    print("Saved aggregate discovery QC:", args.out / "metadata_qc.json")
    print("Unique records:", result["unique_records"])
    print("Duplicate search hits:", result["deduplicated_overlap_count"])


if __name__ == "__main__":
    main()
