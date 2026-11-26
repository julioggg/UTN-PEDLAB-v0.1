"""OpenAlex bibliographic DISCOVERY (not screened evidence, not a systematic review).

No institutional records or personally identifying teacher/student data.
The tool does not scrape full texts and does not calculate educational effect sizes.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

QUERIES = [
    '"faculty development" "higher education"',
    '"university teaching" "professional development"',
    '"pedagogical competence" "higher education"',
    '"learning analytics" "faculty development"',
]


def normalize_work(work, query, retrieved_utc):
    return {
        "openalex_id": work.get("id"),
        "doi": work.get("doi"),
        "title": work.get("title"),
        "publication_year": work.get("publication_year"),
        "publication_date": work.get("publication_date"),
        "type": work.get("type"),
        "cited_by_count": work.get("cited_by_count"),
        "open_access": work.get("open_access"),
        "abstract_inverted_index": work.get("abstract_inverted_index"),
        "matched_queries": [query],
        "retrieved_utc": retrieved_utc,
    }


def merge_records(records):
    """Deduplicate by OpenAlex ID, preserving all query matches."""
    dedup = {}
    for record in records:
        key = record.get("openalex_id")
        if not key:
            continue
        if key not in dedup:
            dedup[key] = dict(record)
            dedup[key]["matched_queries"] = list(record.get("matched_queries", []))
        else:
            for query in record.get("matched_queries", []):
                if query not in dedup[key]["matched_queries"]:
                    dedup[key]["matched_queries"].append(query)
    return list(dedup.values())


def harvest(query, pages, per_page, start_date, end_date, api_key=None):
    entries = []
    meta_counts = []
    for page in range(1, pages + 1):
        params = {
            "search": query,
            "per_page": per_page,
            "page": page,
            "filter": "from_publication_date:" + start_date + ",to_publication_date:" + end_date,
        }
        endpoint = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
        headers = {"User-Agent": "UTN-PEDLAB/0.2 bibliographic discovery"}
        if api_key:
            headers["Authorization"] = "Bearer " + api_key
        request = urllib.request.Request(endpoint, headers=headers)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=35) as resp:
                    response = json.load(resp)
                break
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
                if attempt == 3:
                    # Deliberately avoid printing URL, auth values, or request headers.
                    raise RuntimeError(
                        "OpenAlex query failed after retries: query index data not stored; "
                        "check outbound internet, rate limits, and API credentials"
                    ) from None
                time.sleep(2 ** attempt)
        meta_counts.append(response.get("meta", {}).get("count"))
        timestamp = datetime.now(timezone.utc).isoformat()
        entries.extend(normalize_work(work, query, timestamp)
                       for work in response.get("results", []))
        time.sleep(0.5)
    return entries, meta_counts


def main():
    p = argparse.ArgumentParser(description="Preliminary OpenAlex bibliographic discovery only")
    p.add_argument("--pages", type=int, default=1)
    p.add_argument("--per-page", type=int, default=25)
    p.add_argument("--start-date", default="2016-01-01")
    p.add_argument("--end-date", default="2026-11-25")
    p.add_argument("--out", default="data/raw/openalex_pilot.jsonl")
    args = p.parse_args()
    if not 1 <= args.pages <= 5 or not 1 <= args.per_page <= 100:
        p.error("Pilot page limits: 1..5 pages, 1..100 works per page")
    if args.start_date > args.end_date:
        p.error("Start date must not exceed end date")
    raw = []
    query_counts = {}
    for query in QUERIES:
        found, counts = harvest(
            query, args.pages, args.per_page, args.start_date, args.end_date,
            api_key=os.environ.get("OPENALEX_API_KEY"),
        )
        raw.extend(found)
        query_counts[query] = {"retrieved": len(found), "backend_total_count_by_page": counts}
    unique = merge_records(raw)
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in unique)
    path.write_text(content, encoding="utf-8")
    manifest = {
        "warning": "DISCOVERY ONLY: unscreened metadata; no verified causal estimates",
        "source": "OpenAlex works API",
        "queries": QUERIES,
        "query_counts": query_counts,
        "start_date": args.start_date,
        "end_date": args.end_date,
        "pages_per_query": args.pages,
        "per_page": args.per_page,
        "raw_records_before_deduplication": len(raw),
        "unique_records": len(unique),
        "sha256_jsonl": hashlib.sha256(content.encode()).hexdigest(),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "github_commit": get_git_commit(),
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
    }
    path.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8",
    )
    print("OpenAlex discovery: fetched", len(raw), "records and", len(unique), "unique works")
    print("Saved local unscreened raw metadata:", path)
    print("No articles have been screened or effects estimated.")


def get_git_commit():
    import subprocess
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


if __name__ == "__main__":
    main()
