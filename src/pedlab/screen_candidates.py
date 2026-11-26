"""Unscreened OpenAlex human-review queue; public metadata only, no abstracts exported."""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import json
import re
from pathlib import Path

FACULTY = (
    "faculty development", "academic development", "educational development",
    "university teacher", "university lecturer", "college instructor",
    "faculty member", "faculty training", "teaching staff",
    "professional development", "higher education", "university teaching",
    "pedagogical competence",
)
INTERVENTION = (
    "workshop", "mentoring", "peer observation", "instructional coaching",
    "teacher training", "faculty training", "professional learning",
    "pedagogical training", "teaching enhancement", "teaching intervention",
    "faculty development", "academic development", "teaching center",
    "teaching centre", "curriculum redesign", "syllabus redesign",
)
EVALUATION = (
    "randomized", "randomised", "quasi-experiment", "difference-in-differences",
    "controlled trial", "evaluation", "pretest", "pre-test", "posttest",
    "post-test", "student learning", "student outcome", "learning outcome",
    "effectiveness", "impact", "mixed methods", "longitudinal", "cost-effect",
)
GOVERNANCE = (
    "learning analytics", "algorithmic", "artificial intelligence",
    "higher education policy", "educational policy", "equity",
    "inequality", "governance", "resource allocation", "faculty workload",
    "institutional policy", "digital transformation",
)
FIELDS = [
    "openalex_id", "doi", "title", "publication_year", "type",
    "matched_queries", "title_abstract_heuristic_score", "reading_priority",
    "faculty_signal", "intervention_signal", "evaluation_signal",
    "governance_signal", "doi_present", "indexed_abstract_present",
    "human_screening_decision", "reviewer_1", "reviewer_2",
    "exclusion_reason", "human_notes",
]


def abstract_local(index):
    """Reconstruct indexed abstract in memory. Never store the resulting text."""
    if not isinstance(index, dict):
        return ""
    positions = {}
    for token, offsets in index.items():
        if not isinstance(token, str) or not isinstance(offsets, list):
            continue
        for pos in offsets:
            if isinstance(pos, int) and 0 <= pos < 5000:
                positions[pos] = token
    return " ".join(positions[k] for k in sorted(positions))


def signal(text, phrases):
    return int(any(phrase in text for phrase in phrases))


def safe_cell(value, limit=600):
    value = re.sub(r"[\r\n\t]+", " ", str(value or "")).strip()[:limit]
    # CSV consumers can evaluate formulas starting with these characters.
    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def to_queue(work):
    title = str(work.get("title") or "").lower()
    combined = title + " " + abstract_local(work.get("abstract_inverted_index")).lower()
    flags = {
        "faculty_signal": signal(combined, FACULTY),
        "intervention_signal": signal(combined, INTERVENTION),
        "evaluation_signal": signal(combined, EVALUATION),
        "governance_signal": signal(combined, GOVERNANCE),
    }
    score = (2 * flags["faculty_signal"] + 2 * flags["intervention_signal"]
             + 2 * flags["evaluation_signal"] + flags["governance_signal"])
    priority = "A_review_first" if score >= 6 else "B_review_second" if score >= 4 else "C_review_third"
    return {
        "openalex_id": safe_cell(work.get("openalex_id"), 180),
        "doi": safe_cell(work.get("doi"), 300),
        "title": safe_cell(work.get("title")),
        "publication_year": safe_cell(work.get("publication_year"), 10),
        "type": safe_cell(work.get("type"), 100),
        "matched_queries": safe_cell(" | ".join(work.get("matched_queries") or [])),
        "title_abstract_heuristic_score": score,
        "reading_priority": priority,
        **flags,
        "doi_present": int(bool(work.get("doi"))),
        "indexed_abstract_present": int(bool(work.get("abstract_inverted_index"))),
        "human_screening_decision": "",
        "reviewer_1": "",
        "reviewer_2": "",
        "exclusion_reason": "",
        "human_notes": "",
    }


def make_queue(records):
    ids = [r.get("openalex_id") for r in records]
    if any(not identifier for identifier in ids) or len(ids) != len(set(ids)):
        raise ValueError("Missing or duplicate OpenAlex IDs")
    queue = [to_queue(r) for r in records]
    return sorted(queue, key=lambda r: (
        -int(r["title_abstract_heuristic_score"]),
        -int(r["publication_year"]) if r["publication_year"].isdigit() else 0,
        r["openalex_id"],
    ))


def main():
    parser = argparse.ArgumentParser(description="Build an UNSCREENED bibliographic index")
    parser.add_argument("--raw", type=Path, default=Path("data/raw/openalex_pilot.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("reports/screening_queue_v0.1"))
    args = parser.parse_args()
    raw = args.raw.read_bytes()
    manifest = json.loads(args.raw.with_suffix(".manifest.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    if not manifest.get("sha256_jsonl") or manifest["sha256_jsonl"] != digest:
        raise ValueError("Raw bibliographic source SHA-256 mismatch")
    records = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    if manifest.get("unique_records") != len(records):
        raise ValueError("Manifest count mismatch")
    queue = make_queue(records)
    args.out.mkdir(parents=True, exist_ok=True)
    dest = args.out / "screening_queue.csv"
    with dest.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(queue)
    audit = {
        "warning": "UNSCREENED metadata; heuristic priority is NOT study inclusion",
        "raw_sha256_verified": digest,
        "retrieval_utc": manifest.get("retrieved_utc"),
        "retrieval_source_commit": manifest.get("github_commit"),
        "queue_rows": len(queue),
        "human_screened": 0,
        "verified_effect_sizes": 0,
        "priority_counts": dict(sorted(collections.Counter(
            row["reading_priority"] for row in queue).items())),
        "queue_sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        "abstracts_exported": False,
        "limitations": [
            "Only top-25 results from each initial OpenAlex query; NOT exhaustive",
            "English lexical heuristic may miss multilingual or differently worded research",
            "All records retained regardless of heuristic score",
            "Human review and source verification required",
        ],
    }
    (args.out / "queue_audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.out / "README.md").write_text(
        "# Unscreened OpenAlex screening queue\n\n"
        "Public titles and DOIs only; no full texts or abstracts uploaded. "
        "All source records retained. A/B/C are reading priorities, not inclusion "
        "or quality decisions. No human screening or effects extracted.\n",
        encoding="utf-8")
    print("Saved bibliographic queue:", dest)
    print("Records:", len(queue), "priorities:", audit["priority_counts"])
    print("Source checksum verified; no inclusion/exclusion decisions made.")


if __name__ == "__main__":
    main()
