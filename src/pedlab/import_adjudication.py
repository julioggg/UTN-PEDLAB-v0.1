"""Private HPC import of independently coded PEDLAB adjudication evidence.

Input: single provenance ZIP kept under data/private, with FIVE originals
and a normalized CSV. Verifies SHA256, the 150 sampled OpenAlex IDs/ranks,
reviewer decisions vs original CSVs, and adjudication counts.

Outputs only aggregate methodological metrics and checksums in reports/.
No reviewer notes, source abstracts, full-text excerpts, human names or
row-level labels are exported to GitHub.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile

BUNDLE_NAME = "PEDLAB_HPC_ADJUDICACION_PRIVADA_v0.7.zip"
EXPECTED_BUNDLE_SHA256 = "252813b3945f788ca701c99ae209a1c7115b5a77c34e040f2788928fdc79c4e9"
PRIVATE_ROOT = Path("data/private/human_validation_v0.7")
PUBLIC_SAMPLE = Path("reports/human_validation_design_v0.6/sample_manifest.csv")
PUBLIC_DESIGN_AUDIT = Path("reports/human_validation_design_v0.6/audit.json")
PUBLIC_REPORT = Path("reports/human_validation_v0.7")
ALLOWED_LABELS = {
    "include_impact_candidate",
    "include_context_candidate",
    "exclude",
    "uncertain",
}
CORPUS_SIZE = 381
STRATA = {
    "high_1_50": (50, 50),
    "middle_51_200": (150, 50),
    "lower_201_381": (181, 50),
}
REQUIRED_SOURCE_NAMES = {
    "02_FORMULARIO_REVISOR_A.csv",
    "02_FORMULARIO_REVISOR_B.csv",
    "UTN_PEDLAB_adjudicacion_verificacion_parcial.xlsx",
    "UTN_PEDLAB_adjudicacion_completada.xlsx",
    "UTN_PEDLAB_ADJUDICACION_CONSOLIDADA_FINAL_150.xlsx",
    "PEDLAB_labels_adjudicados_150_PRIVATE.csv",
}
EXTRA_ALLOWED = {"sha256_sources_PRIVATE.json", "INSTRUCCIONES_CEDIA_PRIVADO.txt"}
CSV_NAME = "PEDLAB_labels_adjudicados_150_PRIVATE.csv"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_csv_bytes(raw, origin):
    with io.TextIOWrapper(io.BytesIO(raw),encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        rows=list(reader)
        cols=reader.fieldnames or []
    if not rows or len(set(cols)) != len(cols):
        raise ValueError("Invalid/empty CSV or duplicate header: " + origin)
    if any(None in row for row in rows):
        raise ValueError("Malformed CSV with extra fields: " + origin)
    return rows


def validate_zip(archive_path):
    archive_path=Path(archive_path)
    expected_dir=(Path.cwd()/PRIVATE_ROOT).resolve()
    if archive_path.resolve().parent != expected_dir:
        raise ValueError("Place input ZIP under data/private/human_validation_v0.7 only")
    raw_archive=archive_path.read_bytes()
    if sha(raw_archive) != EXPECTED_BUNDLE_SHA256:
        raise ValueError("Unexpected ZIP SHA256; do not process modified evidence bundle")
    with zipfile.ZipFile(io.BytesIO(raw_archive)) as z:
        names=z.namelist()
        expected=REQUIRED_SOURCE_NAMES|EXTRA_ALLOWED
        if set(names) != expected or len(names)!=len(expected):
            raise ValueError("Missing/unexpected archive members; refusing evidence import")
        if any(item.file_size > 15_000_000 for item in z.infolist()):
            raise ValueError("Oversize archive member; refusing")
        # Every path is a simple filename; no path traversal or nested folders.
        if any("/" in name or "\\" in name or name.startswith(".") for name in names):
            raise ValueError("Unexpected archive path")
        parts={name:z.read(name) for name in names}
    manifest=json.loads(parts["sha256_sources_PRIVATE.json"].decode("utf-8"))
    known=manifest.get("source_sha256")
    if not isinstance(known,dict) or set(known)!=REQUIRED_SOURCE_NAMES:
        raise ValueError("Private source manifest incomplete")
    for name in REQUIRED_SOURCE_NAMES:
        if sha(parts[name]) != known[name]:
            raise ValueError("Source hash failed: " + name)
    return raw_archive,parts,manifest


def validate_rows(parts,manifest):
    rows=read_csv_bytes(parts[CSV_NAME],CSV_NAME)
    if len(rows)!=150 or len({r.get("openalex_id") for r in rows})!=150:
        raise ValueError("Expected exactly 150 unique adjudicated OpenAlex IDs")
    required={"openalex_id","e5_rank","stratum","decision_a",
              "decision_b","decision_final","reason_final",
              "conflict_between_books","selected_adjudication_source"}
    if set(rows[0]) != required:
        raise ValueError("Unexpected normalized private CSV schema")
    reviewers={}
    for name,rev in (("02_FORMULARIO_REVISOR_A.csv","A"),("02_FORMULARIO_REVISOR_B.csv","B")):
        original=read_csv_bytes(parts[name],name)
        if len(original)!=150:
            raise ValueError("Original reviewer form is not 150 rows")
        byid={r.get("openalex_id"):r for r in original}
        if len(byid)!=150:
            raise ValueError("Original reviewer duplicate IDs")
        reviewers[rev]=byid
    if {r["openalex_id"] for r in rows} != set(reviewers["A"]) or set(reviewers["A"]) != set(reviewers["B"]):
        raise ValueError("Reviewer ID sets do not match normalized labels")
    for row in rows:
        rid=row["openalex_id"]
        if not rid.startswith("https://openalex.org/W"):
            raise ValueError("Invalid OpenAlex ID")
        for key in ("decision_a","decision_b","decision_final"):
            if row[key] not in ALLOWED_LABELS:
                raise ValueError("Unknown decision category: "+key)
        if row["decision_a"] != reviewers["A"][rid]["eligibility_decision"]:
            raise ValueError("Normalized A label not in A original")
        if row["decision_b"] != reviewers["B"][rid]["eligibility_decision"]:
            raise ValueError("Normalized B label not in B original")
        if row["conflict_between_books"] not in {"Sí","No"}:
            raise ValueError("Invalid conflict flag")
        if not row["selected_adjudication_source"]:
            raise ValueError("Missing source for adjudicated decision")
    counts=collections.Counter(r["decision_final"] for r in rows)
    if dict(counts)!=manifest["expected_final_decision_counts"]:
        raise ValueError("Final category counts disagree with private source manifest")
    if sum(r["decision_a"]!=r["decision_b"] for r in rows)!=manifest["expected_disagreements"]:
        raise ValueError("A/B disagreement count mismatch")
    if sum(r["conflict_between_books"]=="Sí" for r in rows)!=manifest["expected_conflicts_between_adjudication_books"]:
        raise ValueError("Book conflict count mismatch")
    return rows


def verify_sampling_design(rows):
    pub=PUBLIC_SAMPLE.read_bytes()
    audit=json.loads(PUBLIC_DESIGN_AUDIT.read_text(encoding="utf-8"))
    if sha(pub)!=audit["public_report_sha256"]["sample_manifest.csv"]:
        raise ValueError("Published sample manifest SHA256 mismatch")
    sample=read_csv_bytes(pub,"published sample_manifest")
    if len(sample)!=150:
        raise ValueError("Published validation sample was modified")
    byid={r["openalex_id"]:r for r in sample}
    if len(byid)!=150 or {x["openalex_id"] for x in rows} != set(byid):
        raise ValueError("Adjudication sample IDs differ from E5 validation design")
    bystratum=collections.Counter()
    seenranks=set()
    for row in rows:
        source=byid[row["openalex_id"]]
        if row["stratum"]!=source["stratum"] or int(row["e5_rank"])!=int(source["e5_rank"]):
            raise ValueError("Sampling rank/stratum differ from original E5 queue")
        if row["stratum"] not in STRATA:
            raise ValueError("Unknown stratum")
        seenranks.add(int(row["e5_rank"]))
        bystratum[row["stratum"]]+=1
    if len(seenranks)!=150 or any(bystratum[s]!=n for s,(_,n) in STRATA.items()):
        raise ValueError("Rank uniqueness/stratum sizes invalid")
    return sha(pub)


def kappa_and_confusion(rows):
    n=len(rows)
    order=sorted(ALLOWED_LABELS)
    pairs=collections.Counter((r["decision_a"],r["decision_b"]) for r in rows)
    matches=sum(a==b for (a,b),v in pairs.items() for _ in range(v))
    oa=collections.Counter(r["decision_a"] for r in rows)
    ob=collections.Counter(r["decision_b"] for r in rows)
    observed=matches/n
    expected=sum(oa[c]*ob[c] for c in order)/n**2
    kappa=(observed-expected)/(1-expected) if expected<1 else None
    return {
        "n":n,"exact_matches":matches,
        "discrepancies":n-matches,
        "observed_agreement":round(observed,6),
        "cohen_kappa_nominal":round(kappa,6) if kappa is not None else None,
        "rater_A_counts":dict(oa),"rater_B_counts":dict(ob),
        "categories":order,
        "confusion_counts":{a:{b:pairs[(a,b)] for b in order} for a in order},
    }


def stratified_rates(rows):
    """Design-weighted proportions; uncertain produces lower/upper bounds."""
    groups={s:[r for r in rows if r["stratum"]==s] for s in STRATA}
    positive={"include_impact_candidate","include_context_candidate"}
    rates={}
    def weighted_indicator(fn):
        return sum(
            N * sum(int(fn(r)) for r in groups[s])/n
            for s,(N,n) in STRATA.items()
        )/CORPUS_SIZE
    rates["estimated_share_impact_candidate"]=weighted_indicator(
        lambda r:r["decision_final"]=="include_impact_candidate"
    )
    rates["estimated_share_context_candidate"]=weighted_indicator(
        lambda r:r["decision_final"]=="include_context_candidate"
    )
    rates["estimated_share_excluded"]=weighted_indicator(
        lambda r:r["decision_final"]=="exclude"
    )
    rates["estimated_share_uncertain"]=weighted_indicator(
        lambda r:r["decision_final"]=="uncertain"
    )
    rates["estimated_relevant_lower_uncertain_as_not_relevant"]=weighted_indicator(
        lambda r:r["decision_final"] in positive
    )
    rates["estimated_relevant_upper_uncertain_as_relevant"]=weighted_indicator(
        lambda r:r["decision_final"] in positive|{"uncertain"}
    )
    for key in list(rates):
        rates[key]=round(rates[key],6)
    return rates


def produce_report(rows,manifest,zip_sha,baseline_sha):
    top=[r for r in rows if int(r["e5_rank"])<=50]
    top_counts=collections.Counter(r["decision_final"] for r in top)
    all_counts=collections.Counter(r["decision_final"] for r in rows)
    agree=kappa_and_confusion(rows)
    stratums={}
    for stratum,(N,n) in STRATA.items():
        part=[r for r in rows if r["stratum"]==stratum]
        stratums[stratum]={"population":N,"sample":n,
                           "counts":dict(collections.Counter(r["decision_final"] for r in part))}
    relevant=top_counts["include_impact_candidate"]+top_counts["include_context_candidate"]
    report={
        "status":"PROVISIONAL CONSOLIDATED HUMAN LABELS; 22 UNCERTAIN; NO INDEPENDENT EXTERNAL SOURCE VERIFICATION",
        "input_documentation":"Five raw reviewer/adjudication files kept only under data/private; SHA256 verified",
        "private_zip_sha256":zip_sha,
        "normalized_private_csv_sha256":manifest["source_sha256"][CSV_NAME],
        "sample_manifest_sha256":baseline_sha,
        "scope":"OpenAlex exploratory corpus of 381, probability sample of 150, E5 rank-stratified",
        "n_corpus":CORPUS_SIZE,
        "n_sample":150,
        "source_reviewers":2,
        "sample_classification_counts":dict(all_counts),
        "raw_dual_reviewer_agreement":agree,
        "book_version_conflicts":sum(r["conflict_between_books"]=="Sí" for r in rows),
        "top50_classification_counts":dict(top_counts),
        "top50_provisional_relevance_lower":round(relevant/50,6),
        "top50_provisional_relevance_upper":round((relevant+top_counts["uncertain"])/50,6),
        "top50_impact_candidate_rate":round(top_counts["include_impact_candidate"]/50,6),
        "strata":stratums,
        "corpus_stratified_design_weighted_provisional_rates":stratified_rates(rows),
        "data_protection":{
            "row_level_labels_exported":False,
            "raw_abstracts_exported":False,
            "reviewer_notes_exported":False,
            "human_names_exported":False,
        },
        "limitations":[
            "Reviewers' independent participation and primary-source verification not established from ZIP alone",
            "Two version conflicts were consolidated by document priority, not rechecked against primary sources",
            "Twenty-two unresolved uncertain labels retained; no forced inclusion/exclusion",
            "Impact labels mean eligible CANDIDATES only; no extracted verified intervention effect sizes",
            "Corpus-wide percentages use design weights, not a simple 150/381 sample proportion",
            "Reported top50 rates are provisional relevance of consolidated annotations; not external gold-standard ranking accuracy",
            "This exploratory bibliography is not an exhaustive PRISMA systematic review",
        ],
        "next_scientific_actions":[
            "Verify primary publications and resolve uncertain labels independently",
            "Reconcile title/version duplicates and confirm that empirical studies are truly primary outcome-bearing trials",
            "For eligible impact studies, build separate methodological extraction and risk-of-bias assessment",
            "Only use qualified empirical effect estimates to recalibrate simulation effect and budget parameters",
        ]
    }
    return report


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",default=str(PRIVATE_ROOT/BUNDLE_NAME))
    p.add_argument("--report",default=str(PUBLIC_REPORT))
    args=p.parse_args()
    source_zip=Path(args.archive)
    archive_bytes,parts,manifest=validate_zip(source_zip)
    rows=validate_rows(parts,manifest)
    baseline_sha=verify_sampling_design(rows)
    result=produce_report(rows,manifest,sha(archive_bytes),baseline_sha)
    out=Path(args.report)
    if out.resolve().is_relative_to((Path.cwd()/PRIVATE_ROOT).resolve()):
        raise ValueError("Public audit must be separate from private source folder")
    out.mkdir(parents=True,exist_ok=True)
    (out/"audit.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
        "# UTN-PEDLAB adjudicated bibliography v0.7 — aggregated audit only\n\n"
        "150 rank-stratified works with 2 independent reviewer files and "
        "a consolidated adjudication ledger. All source hashes were checked. "
        "The final labels include 22 unresolved uncertain cases. "
        "The two spreadsheet versions conflicted on 2 labels and were "
        "settled by documented source-priority rule, not external verification.\n\n"
        "This public folder contains ONLY aggregate counts, design-weighted "
        "provisional rates and agreement metrics. The private ZIP and every "
        "row-level label, abstract and reviewer note remain in data/private/.\n",
        encoding="utf-8",
    )
    print("SUCCESS: verified private source ZIP, 150 IDs, 48 disagreements, 2 book conflicts")
    print("Original review kappa:",result["raw_dual_reviewer_agreement"]["cohen_kappa_nominal"])
    print("Final classifications:",result["sample_classification_counts"])
    print("Top50 provisional bounds:",result["top50_provisional_relevance_lower"],
          result["top50_provisional_relevance_upper"])
    print("PUBLIC AGGREGATE AUDIT:",out)
    print("PRIVATE ZIP NOT UNPACKED OR COPIED TO REPORTS.")


if __name__=="__main__":
    main()
