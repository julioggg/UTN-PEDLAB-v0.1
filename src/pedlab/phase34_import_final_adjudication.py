"""Phase 34: source-locked, private adjudication import for UTN-PEDLAB.

Unique entity counts describe 39 selected grade-A documentary cases, not a
university census. Neither P-A-I chains nor implementation effects are proved.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path("results/utn_document_validation_v1.6")
BASE = ROOT / "phase33_consensus_private"
ARCHIVE = ROOT / "UTN_PEDLAB_FASE34_4_FORMULARIOS_COMPLETADOS_PRIVADO.zip"
PRIVATE_OUT = ROOT / "phase34_final_private"
PUBLIC_OUT = Path("reports/utn_entity_reconciliation_v2.2")
MANIFEST = "MANIFIESTO_SHA256_PRIVADO.json"
FILES = {
    "pairs": ("REVISAR_12_PARES_PRIVADO.csv", 12, "edge_id"),
    "cases": ("REVISAR_39_CASOS_PRIVADO.csv", 39, "case_id"),
    "links": ("REVISAR_CANDIDATOS_PAI_PRIVADO.csv", 6, "candidate_id"),
    "ocr": ("REVISAR_OCR_PRIVADO.csv", 23, "case_id"),
}
EDITABLE = {
    "pairs": {"final_same_entity_decision", "final_canonical_case_id",
              "final_evidence_document_page", "final_reasoning", "adjudicator_review_status"},
    "cases": {"adjudicator_final_type", "adjudicator_final_entity_name",
              "adjudicator_final_definition_and_scope", "adjudicator_final_reporting_period",
              "adjudicator_final_report_status", "adjudicator_reasoning_and_source_page",
              "adjudicator_review_status"},
    "links": {"final_classification", "explicit_source_P_to_A_page",
              "explicit_source_A_to_I_page", "final_reasoning", "adjudicator_review_status"},
    "ocr": {"final_literal_quote_exact_certified", "exact_verified_quote_PRIVATE",
            "physical_pdf_page_and_checker", "adjudicator_reasoning",
            "adjudicator_review_status"},
}
ROLE_TYPE = {
    "priority": {"policy_priority": "POLICY", "planned_target": "PLANNED"},
    "action": {"reported_action": "REPORTED"},
    "indicator": {"reported_metric": "REPORTED"},
}
CASE_ID = re.compile(r"UTN-[0-9a-f]{18}")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def decode_csv(raw, label):
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        columns = reader.fieldnames or []
        rows = list(reader)
    except UnicodeError as exc:
        raise ValueError("Non-UTF8 source: " + label) from exc
    if not columns or len(columns) != len(set(columns)):
        raise ValueError("Duplicate or missing CSV headers: " + label)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError("Incomplete or malformed CSV: " + label)
    return columns, rows

def keyed(rows, key, n, label):
    indexed = {r[key]: r for r in rows}
    if len(rows) != n or len(indexed) != n or any(not k for k in indexed):
        raise ValueError("Missing/repeated source identities in " + label)
    return indexed

def read_originals(base=BASE):
    base = Path(base)
    path = base / "AUDITORIA_PRELIMINAR_PRIVADA.json"
    if not path.is_file():
        raise FileNotFoundError("Phase-33 original private baseline audit missing")
    audit = json.loads(path.read_text(encoding="utf-8"))
    if (audit.get("baseline_phase32_original_files_verified") is not True or
        audit.get("grade_A_cases") != 39 or
        audit.get("candidate_duplicate_edges_union") != 12 or
        audit.get("ocr_cases_requiring_quote_recheck") != 23 or
        audit.get("proposed_link_entries_A", 0) +
        audit.get("proposed_link_entries_B", 0) != 6 or
        audit.get("verified_policy_action_indicator_triads") != 0):
        raise ValueError("Original phase-33 baseline audit inconsistent")
    out = {}
    for kind, (filename, expected, key) in FILES.items():
        f = base / filename
        if not f.is_file():
            raise FileNotFoundError("Original phase-33 form missing: " + str(f))
        columns, rows = decode_csv(f.read_bytes(), filename)
        out[kind] = (columns, keyed(rows, key, expected, filename))
    return audit, out

def read_reviewed_zip(path=ARCHIVE):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError("Upload the private ZIP to: " + str(path))
    with ZipFile(path) as z:
        names = {item[0] for item in FILES.values()}
        if set(z.namelist()) != names | {MANIFEST} or z.testzip() is not None:
            raise ValueError("ZIP corrupted or unexpected members")
        manifest = json.loads(z.read(MANIFEST))
        fingerprints = manifest.get("file_sha256")
        if not isinstance(fingerprints, dict) or set(fingerprints) != names:
            raise ValueError("ZIP missing private source checksum manifest")
        out = {}
        for kind, (name, n, key) in FILES.items():
            raw = z.read(name)
            if digest(raw) != fingerprints[name]:
                raise ValueError("ZIP content checksum mismatch: " + name)
            columns, rows = decode_csv(raw, name)
            out[kind] = (columns, keyed(rows, key, n, name))
    return fingerprints, out

def compare_immutable(originals, reviewed):
    for kind in FILES:
        old_columns, old = originals[kind]
        new_columns, new = reviewed[kind]
        if old_columns != new_columns or set(old) != set(new):
            raise ValueError("Unexpected original CSV columns or IDs: " + kind)
        for key in old:
            for field in old_columns:
                if field not in EDITABLE[kind] and old[key][field] != new[key][field]:
                    raise ValueError("Protected source field modified: " + kind + "/" + field)
            if any(old[key][field].strip() for field in EDITABLE[kind]):
                raise ValueError("Original adjudication field unexpectedly filled: " + kind)
    return True

def filled(row, *names):
    return all(bool(row[name].strip()) for name in names)

def group_entities(cases, pairs):
    if any(CASE_ID.fullmatch(cid) is None for cid in cases):
        raise ValueError("Unknown case-ID pattern")
    for row in cases.values():
        role, kind = row["requested_evidence_role"], row["adjudicator_final_type"]
        if (role not in ROLE_TYPE or kind not in ROLE_TYPE[role] or
            row["adjudicator_final_report_status"] != ROLE_TYPE[role][kind] or
            row["adjudicator_review_status"] != "REVIEWED" or
            not filled(row, "adjudicator_final_entity_name",
                       "adjudicator_final_definition_and_scope",
                       "adjudicator_final_reporting_period",
                       "adjudicator_reasoning_and_source_page") or
            len(row["adjudicator_reasoning_and_source_page"].strip()) < 40):
            raise ValueError("Unresolved or incompatible case-level adjudication")
    parent = {cid: cid for cid in cases}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(x, y):
        parent[find(y)] = find(x)
    accepted, rejected = [], []
    for row in pairs.values():
        a, b = row["case_id_1"], row["case_id_2"]
        decision = row["final_same_entity_decision"]
        if (a not in cases or b not in cases or a == b or
            decision not in {"SAME_ENTITY", "DISTINCT_ENTITY"} or
            row["adjudicator_review_status"] != "REVIEWED" or
            not filled(row, "final_evidence_document_page", "final_reasoning") or
            len(row["final_reasoning"].strip()) < 40):
            raise ValueError("Incomplete or malformed pair adjudication")
        if decision == "SAME_ENTITY":
            if (row["role_1"] != row["role_2"] or
                row["priority_1"] != row["priority_2"] or
                not row["final_canonical_case_id"].strip()):
                raise ValueError("Cross-role/priority or noncanonical entity equivalence")
            union(a, b)
            accepted.append(row)
        else:
            if row["final_canonical_case_id"].strip():
                raise ValueError("Distinct entities cannot have canonical-ID field")
            rejected.append(row)
    if any(find(r["case_id_1"]) == find(r["case_id_2"]) for r in rejected):
        raise ValueError("Transitive equivalence contradicts distinct-entity adjudication")
    components = defaultdict(list)
    for cid in cases:
        components[find(cid)].append(cid)
    canonical = {}
    for group in components.values():
        decisions = [r for r in accepted if r["case_id_1"] in group]
        choices = {r["final_canonical_case_id"] for r in decisions}
        if decisions and (len(choices) != 1 or next(iter(choices)) not in group):
            raise ValueError("Conflicting canonical IDs for equivalent entities")
        chosen = next(iter(choices)) if decisions else group[0]
        if len({cases[x]["adjudicator_final_entity_name"].strip().casefold() for x in group}) != 1:
            raise ValueError("Equivalent records have inconsistent entity names")
        for cid in group:
            canonical[cid] = chosen
    by_name = defaultdict(set)
    for cid, row in cases.items():
        by_name[row["adjudicator_final_entity_name"].strip().casefold()].add(canonical[cid])
    if any(len(groups) > 1 for groups in by_name.values()):
        raise ValueError("Unresolved identical names in different equivalence groups")
    roles = Counter(cases[cid]["requested_evidence_role"] for cid in set(canonical.values()))
    return canonical, roles, len(accepted), len(rejected), components

def check_links_ocr(cases, links, ocr):
    for link in links.values():
        if (link["case_id"] not in cases or
            link["adjudicator_review_status"] != "REVIEWED" or
            link["complete_P_A_I_explicitly_verified"] != "no" or
            link["final_classification"] != "PARTIAL_P_I_PLANNED_NO_TRIAD" or
            link["explicit_source_P_to_A_page"].strip().upper() != "NO EXPLÍCITO" or
            link["explicit_source_A_to_I_page"].strip().upper() != "NO EXPLÍCITO" or
            not filled(link, "final_reasoning") or
            len(link["final_reasoning"].strip()) < 40):
            raise ValueError("Unsupported complete P-A-I chain or missing link adjudication")
    expected = {cid for cid, row in cases.items() if row["source_is_OCR"] == "yes_unverified"}
    if set(ocr) != expected:
        raise ValueError("Incomplete OCR source set")
    counts = Counter()
    for cid, row in ocr.items():
        answer = row["final_literal_quote_exact_certified"]
        if (answer not in {"yes", "no"} or
            row["adjudicator_review_status"] != "REVIEWED" or
            not filled(row, "physical_pdf_page_and_checker", "adjudicator_reasoning") or
            len(row["adjudicator_reasoning"].strip()) < 40 or
            (answer == "yes") != bool(row["exact_verified_quote_PRIVATE"].strip())):
            raise ValueError("Invalid OCR literal quotation decision")
        counts[answer] += 1
    return counts

def make_report(originals, reviewed, fingerprints):
    compare_immutable(originals, reviewed)
    cases = reviewed["cases"][1]
    pairs = reviewed["pairs"][1]
    links = reviewed["links"][1]
    ocr = reviewed["ocr"][1]
    canonical, roles, accepted, rejected, _ = group_entities(cases, pairs)
    ocr_status = check_links_ocr(cases, links, ocr)
    if sum(roles.values()) != len(set(canonical.values())):
        raise ValueError("Entity-role count mismatch")
    report = {
        "status": "HUMAN ADJUDICATION RECORDED FOR 39 SELECTED GRADE-A DOCUMENTARY CASES; NO COMPLETE P-A-I TRIADS AMONG SIX LINK PROPOSALS",
        "sample_case_count": 39,
        "human_reviewed_pair_decisions": len(pairs),
        "accepted_same_entity_pairs": accepted,
        "rejected_same_entity_pairs": rejected,
        "documentary_entities_within_selected_sample": len(set(canonical.values())),
        "distinct_documentary_entities_by_role": dict(sorted(roles.items())),
        "human_reviewed_partial_link_proposals": len(links),
        "verified_complete_policy_action_indicator_triads": 0,
        "human_reviewed_ocr_case_count": len(ocr),
        "ocr_literal_verification_recorded_yes": ocr_status["yes"],
        "ocr_literal_verification_recorded_no": ocr_status["no"],
        "adjudication_reviewed_rows_by_form": {kind: len(reviewed[kind][1]) for kind in FILES},
        "original_phase33_baseline_immutable_fields_matched": True,
        "reviewed_files_sha256": fingerprints,
        "causal_PEDLAB_effects_measured": 0,
        "privacy": {"individual_case_ids_public": False, "source_quotes_public": False,
                    "reviewer_or_adjudicator_notes_public": False,
                    "private_entity_mapping_public": False},
        "limitations": [
            "Counts concern a selected 39-case grade-A retrieval subset, not institution-wide coverage or unique UTN actions.",
            "Human adjudications are recorded in CSV; the script checks consistency and does not visually re-read original PDFs.",
            "Reported action or metric does not demonstrate independently verified implementation or student learning outcomes.",
            "Two OCR quotations are human-certified in submitted forms, not independently inspected by this software.",
            "Six link proposals remain partial; neither explicit P-to-A nor A-to-I links are established.",
            "Top-k retrieval plus controls does not establish full-document recall or institutional absence of an action.",
            "2024-2025 reports cannot prove enactment of the educational model updated September 2026."
        ],
    }
    private_mapping = []
    for cid in sorted(cases):
        r = cases[cid]
        private_mapping.append({
            "case_id": cid,
            "canonical_case_id": canonical[cid],
            "priority_id": r["priority_id"],
            "requested_evidence_role": r["requested_evidence_role"],
            "official_source_id": r["official_source_id"],
            "PDF_physical_page": r["PDF_physical_page"],
            "final_entity_type": r["adjudicator_final_type"],
            "final_entity_name_PRIVATE": r["adjudicator_final_entity_name"],
            "final_period_PRIVATE": r["adjudicator_final_reporting_period"],
            "final_report_status": r["adjudicator_final_report_status"],
        })
    return report, private_mapping

def write_outputs(report, mapping, private_out=PRIVATE_OUT, public_out=PUBLIC_OUT):
    private_out, public_out = Path(private_out), Path(public_out)
    if private_out.exists() or public_out.exists():
        raise FileExistsError("Refusing to overwrite phase-34 output")
    if not private_out.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Private output must remain inside ignored results/")
    umask = os.umask(0o077)
    try:
        private_out.mkdir(parents=True, mode=0o700)
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, fieldnames=list(mapping[0]))
        writer.writeheader()
        for record in mapping:
            writer.writerow({
                name: ("'" + str(value) if str(value).lstrip().startswith(("=", "+", "-", "@"))
                       else str(value)) for name, value in record.items()
            })
        (private_out / "MAPEO_ENTIDADES_FINALES_PRIVADO.csv").write_bytes(
            buffer.getvalue().encode("utf-8-sig"))
        (private_out / "MANIFIESTO_PRIVADO.json").write_text(
            json.dumps({"private": True, "reviewed_files_sha256": report["reviewed_files_sha256"]},
                       indent=2) + "\n", encoding="utf-8")
        public_out.mkdir(parents=True)
        (public_out / "audit.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (public_out / "README.md").write_text(
            "# UTN-PEDLAB: phase-34 adjudicated documentary entities\n\n"
            "Only non-identifying aggregate counts for 39 selected grade-A cases. "
            "Private reviewer records, source excerpts and entity mapping are not published. "
            "These results do not prove institution-wide coverage, implementation, "
            "complete P-A-I triads or causal educational effects.\n",
            encoding="utf-8")
    finally:
        os.umask(umask)
    print("SUCCESS: phase 34 adjudications imported; immutable phase-33 source fields matched")
    print("39 selected cases |", report["documentary_entities_within_selected_sample"],
          "distinct documentary entities")
    print("Distinct entities by role:", report["distinct_documentary_entities_by_role"])
    print("Human-certified exact OCR quotations:",
          report["ocr_literal_verification_recorded_yes"], "of",
          report["human_reviewed_ocr_case_count"])
    print("Complete P-A-I triads among proposed links: 0 | Causal effects: 0")
    print("PRIVATE RESULTS:", private_out)
    print("PUBLIC AGGREGATES (review before committing):", public_out)

def run(archive=ARCHIVE, base=BASE, private_out=PRIVATE_OUT, public_out=PUBLIC_OUT):
    _, originals = read_originals(base)
    fingerprints, reviewed = read_reviewed_zip(archive)
    report, mapping = make_report(originals, reviewed, fingerprints)
    write_outputs(report, mapping, private_out, public_out)
    return report

if __name__ == "__main__":
    run()
