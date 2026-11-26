"""Build a reproducible, BLINDED dual-reviewer bibliographic validation pilot.

Input evidence: published SHA256-verified E5 rank CSV and OpenAlex master queue,
plus locally stored, checksum-verified public OpenAlex abstract indices.

Public GitHub outputs contain sampling design and PUBLIC METADATA ONLY.
Private local reviewer workbooks contain reconstructed abstracts, but no
rankings/scores, and remain in the ignored results/ folder. Every reviewer
decision is BLANK. No screening or causal effect estimation is performed.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import json
import random
from pathlib import Path

from .screen_candidates import abstract_local, safe_cell
from .semantic_gpu import load_verified

SOURCE = Path("reports/semantic_chunked_v0.5")
MASTER = Path("reports/master_screening_v0.3")
REVIEW_FIELDS = (
    "openalex_id", "doi", "title", "publication_year", "type",
    "abstract_text_public_metadata", "abstract_availability",
    "eligibility_decision", "eligibility_reason_code",
    "target_population_university_faculty",
    "faculty_pedagogical_intervention",
    "empirical_intervention_comparator", "outcome_measurement_reported",
    "full_text_required", "reviewer_notes",
)
PUBLIC_FIELDS = (
    "openalex_id", "stratum", "e5_rank", "sampling_probability",
    "title", "doi", "publication_year", "type",
    "has_abstract", "long_original_input", "possible_title_version_group",
)
STRATA = (
    ("high_1_50", 1, 50, 50),
    ("middle_51_200", 51, 200, 50),
    ("lower_201_381", 201, 381, 50),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_csv_verified(folder, name, checksum_key):
    folder = Path(folder)
    path = folder / name
    raw = path.read_bytes()
    audit = json.loads((folder / "audit.json").read_text(encoding="utf-8"))
    checksum = audit
    for part in checksum_key:
        checksum = checksum[part]
    if digest(raw) != checksum:
        raise ValueError("SHA256 mismatch for published source: " + str(path))
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("Empty input queue: " + str(path))
    ids = [row.get("openalex_id") for row in rows]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Missing/duplicate OpenAlex ID in published queue")
    return rows, audit


def select_sample(rank_rows, seed=20261126):
    """Sample 50/50/50 by prespecified rank strata, without replacement."""
    n = len(rank_rows)
    if n != 381:
        raise ValueError("Expected exactly 381 unique OpenAlex works")
    ranks = [int(row["chunked_rank"]) for row in rank_rows]
    if sorted(ranks) != list(range(1, n+1)):
        raise ValueError("Rank set is not exactly 1..381")
    rank_map = {int(row["chunked_rank"]): row for row in rank_rows}
    rng = random.Random(seed)
    selected = []
    for label, lo, hi, take in STRATA:
        ids = list(range(lo, hi+1))
        chosen = sorted(rng.sample(ids, take))
        fraction = take / len(ids)
        for rank in chosen:
            selected.append((label, rank_map[rank], fraction))
    selected.sort(key=lambda x: int(x[1]["chunked_rank"]))
    if len(selected) != 150 or len({row["openalex_id"] for _,row,_ in selected}) != 150:
        raise ValueError("Sample design did not select 150 unique works")
    return selected


def write_csv(path, fields, rows):
    path = Path(path)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def compile_packet(rank_rows, master_rows, selected, raw_works):
    master = {r["openalex_id"]: r for r in master_rows}
    local = {r["openalex_id"]: r for r in raw_works}
    if set(master) != set(local) or set(master) != {r["openalex_id"] for r in rank_rows}:
        raise ValueError("Master/rank/raw OpenAlex ID sets differ")
    public, private = [], []
    for stratum, item, probability in selected:
        work_id = item["openalex_id"]
        m = master[work_id]
        raw = local[work_id]
        text = abstract_local(raw.get("abstract_inverted_index"))
        has_abstract = bool(raw.get("abstract_inverted_index"))
        # A source with an inverted index should reconstruct nonempty text.
        if has_abstract and not text:
            raise ValueError("OpenAlex abstract reconstruction failed: " + work_id)
        public.append({
            "openalex_id": safe_cell(work_id),
            "stratum": stratum,
            "e5_rank": item["chunked_rank"],
            "sampling_probability": f"{probability:.12f}",
            "title": safe_cell(m.get("title")),
            "doi": safe_cell(m.get("doi")),
            "publication_year": safe_cell(m.get("publication_year")),
            "type": safe_cell(m.get("type")),
            "has_abstract": int(has_abstract),
            "long_original_input": item["was_long_input"],
            "possible_title_version_group": m.get("possible_title_version_group") or "",
        })
        private.append({
            "openalex_id": safe_cell(work_id),
            "doi": safe_cell(m.get("doi")),
            "title": safe_cell(m.get("title")),
            "publication_year": safe_cell(m.get("publication_year")),
            "type": safe_cell(m.get("type")),
            "abstract_text_public_metadata": safe_cell(text, maxlen=20000)
            if not text[:1] in ("=", "+", "-", "@") else "'" + text,
            "abstract_availability": "indexed_openalex" if has_abstract else "MISSING_VERIFY_SOURCE",
            "eligibility_decision": "",
            "eligibility_reason_code": "",
            "target_population_university_faculty": "",
            "faculty_pedagogical_intervention": "",
            "empirical_intervention_comparator": "",
            "outcome_measurement_reported": "",
            "full_text_required": "",
            "reviewer_notes": "",
        })
    return public, private


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--seed",type=int,default=20261126)
    ap.add_argument("--report",default="reports/human_validation_design_v0.6")
    ap.add_argument("--private",default="results/human_validation_v0.6")
    args=ap.parse_args()

    rank, rank_audit = read_csv_verified(SOURCE, "semantic_queue.csv", ("new_queue_sha256",))
    master, master_audit = read_csv_verified(
        MASTER, "master_queue.csv", ("sha256_outputs","master_queue.csv")
    )
    if len(rank) != 381 or len(master) != 381:
        raise ValueError("Expected 381 records in both files")
    raw, raw_provenance = load_verified()
    selected=select_sample(rank,args.seed)
    public,private=compile_packet(rank,master,selected,raw)

    rep=Path(args.report)
    priv=Path(args.private)
    if rep.resolve() == priv.resolve() or rep in priv.parents:
        raise ValueError("Public and private output directories must remain separate")
    # A fail-closed path check protects against accidental abstract publication.
    if "results" not in priv.parts:
        raise ValueError("Private reviewer packets must be under gitignored results/")
    rep.mkdir(parents=True,exist_ok=True)
    priv.mkdir(parents=True,exist_ok=True)
    write_csv(rep/"sample_manifest.csv",PUBLIC_FIELDS,public)

    for reviewer,shuffle_seed in (("A",args.seed+101),("B",args.seed+202)):
        independent=private[:]
        random.Random(shuffle_seed).shuffle(independent)
        write_csv(priv/("reviewer_"+reviewer+"_PRIVATE.csv"),REVIEW_FIELDS,independent)

    changes=sorted(
        (r for r in rank if r["was_long_input"]=="1"),
        key=lambda r:-int(r["absolute_rank_shift"]),
    )
    hard_fields=(
        "openalex_id","title","doi","previous_rank","chunked_rank",
        "absolute_rank_shift","full_input_tokens","chunk_count",
        "human_verification_status",
    )
    hard=[]
    for row in changes:
        hard.append({
            key:safe_cell(row.get(key,"")) if key in ("title","doi","openalex_id")
            else row.get(key,"") for key in hard_fields
        })
        hard[-1]["human_verification_status"]=""
    write_csv(rep/"chunking_sensitivity_cases.csv",hard_fields,hard)

    counts=collections.Counter(row["stratum"] for row in public)
    n_missing=sum(row["has_abstract"]==0 for row in public)
    n_long=sum(int(row["long_original_input"]) for row in public)
    n_versions=sum(bool(row["possible_title_version_group"]) for row in public)
    audit={
        "status":"SAMPLE DESIGN ONLY; NO HUMAN LABELS, NO EFFECT SIZE EXTRACTION",
        "study_type":"exploratory bibliographic E5 ranking validation pilot",
        "target_corpus":381,
        "sample_size":150,
        "random_seed":args.seed,
        "selection_design":"Rank 1-50 full census; SRSWOR n=50 from ranks 51-200; SRSWOR n=50 from ranks 201-381",
        "strata":[
            {"stratum":label,"rank_min":lo,"rank_max":hi,"population":hi-lo+1,
             "selected":counts[label],"inclusion_probability":take/(hi-lo+1)}
            for label,lo,hi,take in STRATA
        ],
        "selected_missing_abstract":n_missing,
        "selected_original_long_input":n_long,
        "selected_possible_duplicate_title_group":n_versions,
        "supplemental_full_long_text_audit_n":len(hard),
        "public_input_checksums":{
            "chunked_e5":rank_audit["new_queue_sha256"],
            "master_queue":master_audit["sha256_outputs"]["master_queue.csv"],
        },
        "local_OpenAlex_provenance":raw_provenance,
        "local_reviewer_packets":[
            "results/human_validation_v0.6/reviewer_A_PRIVATE.csv",
            "results/human_validation_v0.6/reviewer_B_PRIVATE.csv",
        ],
        "local_packets_have_unpublished_abstract_text":True,
        "public_report_has_abstract_text":False,
        "reviewers_completed":0,
        "screened_works":0,
        "adjudicated_labels":0,
        "effect_sizes_extracted":0,
        "metrics_not_yet_available":[
            "Interrater agreement", "Cohen kappa", "Precision@50",
            "weighted rank-stratum relevance prevalence",
        ],
        "analysis_guidance":[
            "Use blinded independent label sheets, then reconcile with documented adjudicator.",
            "Top-50 is fully sampled, so Precision@50 is estimable once labels exist.",
            "For prevalence across 381, apply inverse-probability weights per stratum.",
            "Do not infer Precision@100 or nDCG@100 without appropriate missing-label handling.",
            "The 17 long-source cases are an additional diagnostic list; not 17 independently validated studies.",
            "Title-only records require searching primary sources or must remain uncertain.",
        ],
    }
    audit["public_report_sha256"]={
        p.name:digest(p.read_bytes()) for p in sorted(rep.glob("*.csv"))
    }
    (rep/"audit.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (rep/"README.md").write_text(
        "# Independent bibliographic validation pilot v0.6\n\n"
        "150 candidates, rank-stratified: full top-50 and 50 each from middle "
        "and lower E5 ranks. PUBLIC: metadata, sampling probabilities and "
        "the 17 long-input sensitivity cases. PRIVATE reviewer forms with "
        "OpenAlex abstract texts live ONLY under gitignored results/. "
        "All inclusion decisions are blank. E5 score is not study eligibility.\n",
        encoding="utf-8",
    )
    print("SUCCESS: 150 sampled works in 3 strata; all eligibility fields blank.")
    print("Selected title-only:",n_missing,"; original long inputs:",n_long)
    print("PUBLIC:",rep)
    print("PRIVATE (DO NOT GIT ADD):",priv)
    print("No human screening or verified causal effects.")


if __name__=="__main__":
    main()
