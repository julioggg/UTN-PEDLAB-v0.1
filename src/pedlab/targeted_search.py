"""Targeted OpenAlex title/abstract retrieval (UNSCREENED).

Run from an allocated CEDIA session with outbound internet. Does not claim
systematic completeness. No DOI/education effect estimation or auto-exclusion.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
from datetime import datetime, timezone
import urllib.error
import urllib.parse
import urllib.request

from .openalex import merge_records, normalize_work


def validate_spec(spec):
    if spec.get("search_field") != "search.title_and_abstract":
        raise ValueError("Targeted searches must be scoped to title/abstract")
    queries = spec.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("At least one query must be specified")
    ids = [q.get("id") for q in queries]
    if not all(isinstance(s, str) and s for s in ids) or len(ids) != len(set(ids)):
        raise ValueError("Query IDs must be unique and nonblank")
    if not all(isinstance(q.get("query"), str) and q["query"].strip() for q in queries):
        raise ValueError("Every query needs Boolean text")
    if not 1 <= spec.get("pages_per_query", 0) <= 3:
        raise ValueError("Only 1..3 pilot pages per query allowed")
    if not 1 <= spec.get("per_page", 0) <= 100:
        raise ValueError("per_page must be 1..100")
    if spec["start_date"] > spec["end_date"]:
        raise ValueError("Invalid date range")
    if spec["pages_per_query"] * spec["per_page"] > 300:
        raise ValueError("Pilot budget exceeded")
    return spec


def normalize_title(title):
    text = (title or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def duplicate_indicators(records):
    titles = collections.defaultdict(list)
    dois = collections.defaultdict(list)
    for record in records:
        name = normalize_title(record.get("title"))
        if name:
            titles[name].append(record.get("openalex_id"))
        doi = str(record.get("doi") or "").lower().strip()
        doi = doi.removeprefix("https://doi.org/")
        if doi:
            dois[doi].append(record.get("openalex_id"))
    t = {name: ids for name, ids in titles.items() if len(ids) > 1}
    d = {doi: ids for doi, ids in dois.items() if len(ids) > 1}
    # Counts only in QC; full titles and IDs are already in local raw data.
    return {"duplicate_title_group_count": len(t),
            "duplicate_doi_group_count": len(d),
            "records_in_title_duplicate_groups": sum(map(len, t.values())),
            "records_in_doi_duplicate_groups": sum(map(len, d.values()))}


def one_page(query, page, spec, key):
    params = {
        "search.title_and_abstract": query,
        "page": page,
        "per_page": spec["per_page"],
        "filter": f"from_publication_date:{spec['start_date']},to_publication_date:{spec['end_date']}",
    }
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": "UTN-PEDLAB/0.2 focused research-discovery"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, headers=headers)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=50) as response:
                return json.load(response)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            if attempt == 2:
                # Do not echo token, URL, headers or user identity to logs.
                raise RuntimeError(f"OpenAlex error on targeted page {page}; "
                                   "check network/API limits/Boolean syntax") from None
            time.sleep(1 + attempt * 2)


def git_head():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def main():
    parser = argparse.ArgumentParser(description="Targeted bibliographic discovery v0.2")
    parser.add_argument("--spec", type=Path, default=Path("configs/openalex_targeted_v0.2.json"))
    parser.add_argument("--out", type=Path, default=Path("data/raw/openalex_targeted_v0.2.jsonl"))
    args = parser.parse_args()
    spec_bytes = args.spec.read_bytes()
    spec = validate_spec(json.loads(spec_bytes))
    raw = []
    qlog = []
    key = os.environ.get("OPENALEX_API_KEY")
    for q in spec["queries"]:
        count = 0
        backend_count = None
        for page in range(1, spec["pages_per_query"] + 1):
            result = one_page(q["query"], page, spec, key)
            meta = result.get("meta", {})
            backend_count = meta.get("count")
            timestamp = datetime.now(timezone.utc).isoformat()
            works = result.get("results", [])
            for w in works:
                r = normalize_work(w, q["id"], timestamp)
                raw.append(r)
            count += len(works)
            if not works:
                break
            time.sleep(0.4)
        qlog.append({"id": q["id"], "query": q["query"],
                     "records_downloaded": count,
                     "total_matching_openalex": backend_count})
        print(q["id"], ": downloaded", count, "OpenAlex total", backend_count)
    unique = merge_records(raw)
    output = args.out
    output.parent.mkdir(parents=True, exist_ok=True)
    content = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in unique)
    output.write_text(content, encoding="utf-8")
    manifest = {
        "warning": "UNSCREENED retrieval, NOT a systematic review or effect synthesis",
        "source": "OpenAlex /works with search.title_and_abstract",
        "query_spec_path": str(args.spec),
        "query_spec_sha256": hashlib.sha256(spec_bytes).hexdigest(),
        "queries": [q["id"] for q in spec["queries"]],
        "query_details": qlog,
        "start_date": spec["start_date"],
        "end_date": spec["end_date"],
        "pages_per_query": spec["pages_per_query"],
        "per_page": spec["per_page"],
        "raw_records_before_deduplication": len(raw),
        "unique_records": len(unique),
        "sha256_jsonl": hashlib.sha256(content.encode()).hexdigest(),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "github_commit": git_head(),
        "slurm_job_id": os.getenv("SLURM_JOB_ID"),
        **duplicate_indicators(unique),
        "human_screened": 0,
        "effect_sizes_extracted": 0,
    }
    output.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("Saved", len(unique), "unique OpenAlex IDs, including all candidate types.")
    print("Duplicate title groups:", manifest["duplicate_title_group_count"],
          "(candidate relations only, nothing excluded)")
    print("Results are unscreened and cannot calibrate policy effects.")


if __name__ == "__main__":
    main()
