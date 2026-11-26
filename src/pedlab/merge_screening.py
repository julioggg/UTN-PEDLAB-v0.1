"""Merge public OpenAlex screening queues without automatic study exclusions."""
import argparse
import collections
import csv
import hashlib
import json
import re
import unicodedata
from pathlib import Path

INPUTS = [
    ("initial", "reports/screening_queue_v0.1"),
    ("targeted", "reports/targeted_screening_queue_v0.2"),
]
MASTER_FIELDS = [
    "openalex_id", "doi", "title", "publication_year", "type",
    "corpora", "matched_queries", "initial_priority",
    "possible_title_version_group", "potential_nonstudy_type",
    "human_screening_status",
]
REVIEW_FIELDS = [
    "openalex_id", "doi", "title", "publication_year", "type",
    "eligibility_decision", "reason_code", "faculty_population_confirmed",
    "faculty_intervention_confirmed", "study_design", "effect_extraction_possible",
    "reviewer_notes",
]
NONSTUDY = {"peer-review", "editorial", "letter", "book-review", "reference-entry"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def titlekey(value):
    value = unicodedata.normalize("NFKD", str(value or "").lower())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.sub("[^a-z0-9]+", " ", value).split())


def safe(value):
    value = re.sub(r"[\r\n\t]+", " ", str(value or "")).strip()[:700]
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def load_index(directory):
    directory = Path(directory)
    raw = (directory / "screening_queue.csv").read_bytes()
    audit = json.loads((directory / "queue_audit.json").read_text(encoding="utf-8"))
    if digest(raw) != audit["queue_sha256"]:
        raise ValueError("Mismatch in source queue SHA256: " + str(directory))
    with (directory / "screening_queue.csv").open(encoding="utf-8", newline="") as f:
        records = list(csv.DictReader(f))
    if len(records) != audit["queue_rows"]:
        raise ValueError("Mismatch in queue row count")
    ids = [r["openalex_id"] for r in records]
    if len(set(ids)) != len(ids) or not all(ids):
        raise ValueError("Duplicate or missing OpenAlex identifier within source")
    return records, digest(raw)


def merge(sources):
    works = {}
    membership = collections.defaultdict(set)
    for source, records in sources:
        for row in records:
            key = row["openalex_id"]
            membership[key].add(source)
            if key not in works:
                works[key] = {
                    "openalex_id": key, "doi": row.get("doi", ""),
                    "title": row.get("title", ""),
                    "publication_year": row.get("publication_year", ""),
                    "type": row.get("type", ""), "corpora": set(),
                    "matched_queries": set(), "initial_priority": set(),
                }
            w = works[key]
            w["corpora"].add(source)
            w["matched_queries"].update(
                q.strip() for q in row.get("matched_queries", "").split(" | ") if q.strip()
            )
            w["initial_priority"].add(row.get("reading_priority", ""))
    groups = collections.defaultdict(list)
    for k, w in works.items():
        title = titlekey(w["title"])
        if title:
            groups[title].append(k)
    duplicate_ids = {}
    candidate_groups = []
    for key, ids in sorted(groups.items()):
        if len(ids) < 2:
            continue
        group = "T" + digest(key.encode())[:10]
        for work_id in ids:
            duplicate_ids[work_id] = group
        candidate_groups.append({
            "group_id": group, "n_records": len(ids),
            "title_example": safe(works[ids[0]]["title"]),
            "openalex_ids": " | ".join(sorted(ids)),
            "human_version_decision": "",
        })
    master = []
    for key in sorted(works):
        w = works[key]
        master.append({
            "openalex_id": safe(key), "doi": safe(w["doi"]),
            "title": safe(w["title"]),
            "publication_year": safe(w["publication_year"]),
            "type": safe(w["type"]),
            "corpora": " | ".join(sorted(w["corpora"])),
            "matched_queries": " | ".join(sorted(w["matched_queries"])),
            "initial_priority": " | ".join(sorted(w["initial_priority"])),
            "possible_title_version_group": duplicate_ids.get(key, ""),
            "potential_nonstudy_type": int(w["type"] in NONSTUDY),
            "human_screening_status": "PENDING",
        })
    overlap = sum(len(v) > 1 for v in membership.values())
    return master, candidate_groups, overlap


def save_csv(path, fields, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/master_screening_v0.3")
    args = ap.parse_args()
    inputs, provenance = [], {}
    for name, folder in INPUTS:
        records, checksum = load_index(folder)
        inputs.append((name, records))
        provenance[name] = {"rows": len(records), "sha256": checksum}
    master, groups, overlap = merge(inputs)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    save_csv(out / "master_queue.csv", MASTER_FIELDS, master)
    save_csv(out / "possible_title_versions.csv",
             ["group_id", "n_records", "title_example", "openalex_ids", "human_version_decision"],
             groups)
    blank_reviews = [{k: row.get(k, "") for k in REVIEW_FIELDS} for row in master]
    for name in ("reviewer_A_blank", "reviewer_B_blank"):
        save_csv(out / (name + ".csv"), REVIEW_FIELDS, blank_reviews)
    report = {
        "status": "UNSCREENED bibliographic records; no human eligibility decisions",
        "input_checksums_verified": True, "sources": provenance,
        "shared_openalex_ids": overlap, "unique_openalex_ids": len(master),
        "possible_title_version_groups": len(groups),
        "confirmed_duplicate_publications": 0, "studies_screened": 0,
        "effect_sizes_extracted": 0,
        "sha256_outputs": {p.name: digest(p.read_bytes()) for p in out.glob("*.csv")},
        "limitations": [
            "Automatic title matching only flags possible publication versions",
            "Peer-review and other nonstudy labels are only metadata flags",
            "Two reviewer forms are blank; screening must be independently performed",
            "This is exploratory discovery, not a completed systematic review",
        ],
    }
    (out / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (out / "README.md").write_text(
        "# Preliminary master queue\n\n"
        "Public bibliographic titles and DOIs only. IDs unified; possible title "
        "versions flagged, not automatically excluded. No verified causal effect sizes.\n",
        encoding="utf-8")
    print("Combined", len(master), "unique OpenAlex IDs; overlap", overlap)
    print("Possible title-version groups:", len(groups))
    print("Two blank reviewer sheets created; no studies screened.")


if __name__ == "__main__":
    main()
