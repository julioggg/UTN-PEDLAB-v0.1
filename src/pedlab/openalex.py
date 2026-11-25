"""OpenAlex discovery metadata collector (not a systematic review).

Run only on an internet-connected authorized machine. Do not publish restricted full texts,
and do not treat bibliographic results as screened research evidence.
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


def harvest(query, pages, per_page, api_key=None):
    entries = []
    for page in range(1, pages + 1):
        params = {"search": query, "per_page": per_page, "page": page,
                  "filter": "from_publication_date:2016-01-01,to_publication_date:2026-11-25"}
        if api_key:
            params["api_key"] = api_key
        endpoint = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(endpoint, headers={
            "User-Agent": "UTN-PEDLAB/0.1 (research bibliographic discovery)"
        })
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=35) as resp:
                    obj = json.load(resp)
                break
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
                if attempt == 3:
                    raise RuntimeError(f"OpenAlex query failed, query={query}, page={page}: {exc}") from exc
                time.sleep(2**attempt)
        for w in obj.get("results", []):
            entries.append({
                "openalex_id": w.get("id"), "doi": w.get("doi"),
                "title": w.get("title"), "publication_year": w.get("publication_year"),
                "publication_date": w.get("publication_date"), "type": w.get("type"),
                "cited_by_count": w.get("cited_by_count"),
                "open_access": w.get("open_access"),
                "primary_location": w.get("primary_location"),
                "abstract_inverted_index": w.get("abstract_inverted_index"),
                "search_query": query, "retrieved_utc": datetime.now(timezone.utc).isoformat(),
            })
        time.sleep(0.5)
    return entries


def main():
    p = argparse.ArgumentParser(description="OpenAlex preliminary bibliographic discovery")
    p.add_argument("--pages", type=int, default=1)
    p.add_argument("--per-page", type=int, default=25)
    p.add_argument("--out", default="data/raw/openalex_pilot.jsonl")
    args = p.parse_args()
    if not 1 <= args.pages <= 5 or not 1 <= args.per_page <= 100:
        raise SystemExit("Pilot bounds: pages 1..5, per-page 1..100")
    key = os.environ.get("OPENALEX_API_KEY")
    records = []
    for query in QUERIES:
        records.extend(harvest(query, args.pages, args.per_page, key))
    unique = {}
    for record in records:
        if record["openalex_id"]:
            unique.setdefault(record["openalex_id"], record)
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in unique.values())
    path.write_text(content, encoding="utf-8")
    manifest = {
        "warning": "Bibliographic discovery only; no full-text screening or synthesized effect estimates",
        "queries": QUERIES, "pages_per_query": args.pages, "per_page": args.per_page,
        "raw_records_before_deduplication": len(records), "unique_records": len(unique),
        "data_file": str(path), "sha256": hashlib.sha256(content.encode()).hexdigest(),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
    }
    path.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Stored {len(unique)} unique metadata records: {path}")
    print("No evidence screening has yet been performed.")

if __name__ == "__main__":
    main()
