"""UTN-PEDLAB phase 33: private reconciliation of two phase-32 reviewer forms.

This program creates a *review packet*, not final adjudications. No automatic
entity deduplication, policy-action-indicator triad, literal OCR quote, classroom
implementation or causal effect is certified. Never commit its private outputs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path("results/utn_document_validation_v1.6")
PHASE32 = ROOT / "phase32_entity_review_private"
IMPORT = ROOT / "phase33_review_import_private"
OUTPUT = ROOT / "phase33_consensus_private"

FIELDS = [
    "review_row_id", "case_id", "priority_id", "priority_name",
    "requested_evidence_role", "final_evidence_kind", "official_source_id",
    "official_source_title", "official_source_year", "official_source_url",
    "PDF_physical_page", "word_offset", "temporal_caution", "source_is_OCR",
    "ocr_literal_quotation_checked", "verification_stage",
    "original_pdf_page_checked", "source_text_sha256",
    "source_text_full_private", "final_adjudication_rationale_private",
    "visual_source_check_private", "entity_type_confirmed",
    "normalized_entity_name", "entity_definition_and_scope",
    "reporting_period_verified", "reported_or_implemented",
    "same_entity_as_case_ids", "independent_supporting_document_and_page",
    "ocr_quote_usable", "proposed_priority_action_indicator_link",
    "link_evidence_and_page", "reviewer_decision", "reviewer_notes_private",
]
LOCKED = FIELDS[:21]
ID_PATTERN = re.compile(r"UTN-[a-f0-9]{18}")
ROLE_TYPES = {
    "priority": {"policy_priority", "planned_target"},
    "action": {"reported_action"},
    "indicator": {"reported_metric"},
}
CORE = [
    "case_id", "priority_id", "requested_evidence_role",
    "official_source_id", "PDF_physical_page", "source_is_OCR",
    "ocr_literal_quotation_checked", "source_text_sha256",
]
CASES_COLS = CORE + [
    "a_entity_type", "b_entity_type", "type_agrees_after_alias",
    "a_normalized_name_PRIVATE", "b_normalized_name_PRIVATE",
    "a_definition_PRIVATE", "b_definition_PRIVATE",
    "a_reporting_period_PRIVATE", "b_reporting_period_PRIVATE",
    "a_reported_or_implemented", "b_reported_or_implemented",
    "a_duplicate_refs_PRIVATE", "b_duplicate_refs_PRIVATE",
    "a_decision", "b_decision",
    "a_independent_support_PRIVATE", "b_independent_support_PRIVATE",
    "a_ocr_quote_usable_PRIVATE", "b_ocr_quote_usable_PRIVATE",
    "a_link_proposal_PRIVATE", "b_link_proposal_PRIVATE",
    "a_link_evidence_PRIVATE", "b_link_evidence_PRIVATE",
    "source_excerpt_PRIVATE", "a_reviewer_notes_PRIVATE",
    "b_reviewer_notes_PRIVATE", "flags", "adjudicator_final_type",
    "adjudicator_final_entity_name",
    "adjudicator_final_definition_and_scope",
    "adjudicator_final_reporting_period",
    "adjudicator_final_report_status",
    "adjudicator_reasoning_and_source_page",
    "adjudicator_review_status",
]
EDGES_COLS = [
    "edge_id", "case_id_1", "case_id_2", "role_1", "role_2",
    "priority_1", "priority_2", "source_1", "source_2",
    "page_1", "page_2", "reviewer_A_proposes_same_entity",
    "reviewer_B_proposes_same_entity", "source_name_A_for_1_PRIVATE",
    "source_name_A_for_2_PRIVATE", "source_name_B_for_1_PRIVATE",
    "source_name_B_for_2_PRIVATE", "original_excerpt_1_PRIVATE",
    "original_excerpt_2_PRIVATE", "risk_flags",
    "final_same_entity_decision", "final_canonical_case_id",
    "final_evidence_document_page", "final_reasoning",
    "adjudicator_review_status",
]
LINKS_COLS = [
    "candidate_id", "case_id", "proposed_by", "priority_id",
    "requested_evidence_role", "raw_link_proposal_PRIVATE",
    "link_evidence_PRIVATE", "parsed_related_case_ids_PRIVATE",
    "all_linked_ids_in_39", "complete_P_A_I_explicitly_verified",
    "final_classification", "explicit_source_P_to_A_page",
    "explicit_source_A_to_I_page", "final_reasoning",
    "adjudicator_review_status",
]
OCR_COLS = [
    "case_id", "priority_id", "source_id", "page",
    "original_ocr_literal_check", "reviewer_A_ocr_usable_PRIVATE",
    "reviewer_B_ocr_usable_PRIVATE", "source_excerpt_PRIVATE",
    "final_literal_quote_exact_certified",
    "exact_verified_quote_PRIVATE", "physical_pdf_page_and_checker",
    "adjudicator_reasoning", "adjudicator_review_status",
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _csv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected phase-32 CSV schema: " + str(path))
        rows = list(reader)
    if len(rows) != 39 or any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError("Exactly 39 complete phase-32 rows required")
    lookup = {r["case_id"]: r for r in rows}
    if len(lookup) != 39 or any(not ID_PATTERN.fullmatch(cid) for cid in lookup):
        raise ValueError("Duplicate or invalid case identifiers")
    return lookup


def _edges(rows):
    edges = set()
    for case_id, row in rows.items():
        text = row["same_entity_as_case_ids"]
        refs = ID_PATTERN.findall(text)
        if text.strip() and not refs:
            raise ValueError("Unparseable duplicate reference")
        for ref in refs:
            if ref not in rows or ref == case_id:
                raise ValueError("Unknown or self-referential case ID")
            edges.add(tuple(sorted((case_id, ref))))
    return edges


def _valid(a, b, original_a, original_b, manifest):
    if not (set(a) == set(b) == set(original_a) == set(original_b)):
        raise ValueError("Returned and original case IDs differ")
    if manifest.get("case_level_grade_A_candidates") != 39 or manifest.get("data_private") is not True:
        raise ValueError("Invalid phase-32 manifest")
    roles = Counter(x["requested_evidence_role"] for x in a.values())
    if roles != Counter(priority=29, action=8, indicator=2):
        raise ValueError("Unexpected A-grade case distribution")
    for cid in a:
        ra, rb, oa, ob = a[cid], b[cid], original_a[cid], original_b[cid]
        if any(r["review_row_id"] != cid for r in (ra, rb, oa, ob)):
            raise ValueError("Review-row identity mismatch")
        for col in LOCKED:
            if ra[col] != rb[col] or ra[col] != oa[col] or rb[col] != ob[col]:
                raise ValueError("Immutable source field changed: " + col)
        source = ra["source_text_full_private"]
        if not source.strip() or sha(source.encode("utf-8")) != ra["source_text_sha256"]:
            raise ValueError("Original source passage/hash mismatch")
        for review in (ra, rb):
            for ref in ID_PATTERN.findall(review["proposed_priority_action_indicator_link"]):
                if ref not in a:
                    raise ValueError("Unknown link proposal ID")
    _edges(a)
    _edges(b)


def _type(value):
    value = value.strip()
    return "policy_priority" if value == "priority" else value


def _build(a, b, file_a_hash, file_b_hash):
    edge_a, edge_b = _edges(a), _edges(b)
    cases = []
    type_conflicts = 0
    for cid in sorted(a):
        left, right = a[cid], b[cid]
        role = left["requested_evidence_role"]
        ta, tb = _type(left["entity_type_confirmed"]), _type(right["entity_type_confirmed"])
        flags = []
        if ta != tb:
            flags.append("ENTITY_TYPE_MISMATCH")
            type_conflicts += 1
        if ta not in ROLE_TYPES[role] or tb not in ROLE_TYPES[role]:
            flags.append("TYPE_INCOMPATIBLE_WITH_ROLE")
        if left["source_is_OCR"] == "yes_unverified":
            flags.append("OCR_QUOTE_REQUIRES_PDF_RECHECK")
        if left["same_entity_as_case_ids"] or right["same_entity_as_case_ids"]:
            flags.append("DUPLICATE_PROPOSAL_CHECK_EDGES")
        if left["proposed_priority_action_indicator_link"] or right["proposed_priority_action_indicator_link"]:
            flags.append("LINK_CANDIDATE_NOT_VERIFIED")
        if left["reported_or_implemented"] != right["reported_or_implemented"]:
            flags.append("PLANNED_REPORTED_MISMATCH")
        rec = {key: left[key] for key in CORE}
        for side, row in (("a", left), ("b", right)):
            mappings = {
                "entity_type": "entity_type_confirmed",
                "normalized_name_PRIVATE": "normalized_entity_name",
                "definition_PRIVATE": "entity_definition_and_scope",
                "reporting_period_PRIVATE": "reporting_period_verified",
                "reported_or_implemented": "reported_or_implemented",
                "duplicate_refs_PRIVATE": "same_entity_as_case_ids",
                "decision": "reviewer_decision",
                "independent_support_PRIVATE": "independent_supporting_document_and_page",
                "ocr_quote_usable_PRIVATE": "ocr_quote_usable",
                "link_proposal_PRIVATE": "proposed_priority_action_indicator_link",
                "link_evidence_PRIVATE": "link_evidence_and_page",
                "reviewer_notes_PRIVATE": "reviewer_notes_private",
            }
            rec.update({side + "_" + target: row[source] for target, source in mappings.items()})
        rec.update(type_agrees_after_alias=str(ta == tb).lower(),
                   source_excerpt_PRIVATE=left["source_text_full_private"],
                   flags=";".join(flags))
        cases.append(rec)

    edges = []
    for index, (first, second) in enumerate(sorted(edge_a | edge_b), 1):
        ra, rb = a[first], a[second]
        flags = []
        if ra["requested_evidence_role"] != rb["requested_evidence_role"]:
            flags.append("CROSS_ROLE_NOT_SAME_ENTITY_AUTOMATICALLY")
        if ra["priority_id"] != rb["priority_id"]:
            flags.append("CROSS_PRIORITY_REQUIRES_SCOPE_CHECK")
        if (first, second) in edge_a ^ edge_b:
            flags.append("REVIEWER_DISAGREEMENT")
        edges.append(dict(
            edge_id="EDGE-%02d" % index, case_id_1=first, case_id_2=second,
            role_1=ra["requested_evidence_role"], role_2=rb["requested_evidence_role"],
            priority_1=ra["priority_id"], priority_2=rb["priority_id"],
            source_1=ra["official_source_id"], source_2=rb["official_source_id"],
            page_1=ra["PDF_physical_page"], page_2=rb["PDF_physical_page"],
            reviewer_A_proposes_same_entity="yes" if (first, second) in edge_a else "no",
            reviewer_B_proposes_same_entity="yes" if (first, second) in edge_b else "no",
            source_name_A_for_1_PRIVATE=a[first]["normalized_entity_name"],
            source_name_A_for_2_PRIVATE=a[second]["normalized_entity_name"],
            source_name_B_for_1_PRIVATE=b[first]["normalized_entity_name"],
            source_name_B_for_2_PRIVATE=b[second]["normalized_entity_name"],
            original_excerpt_1_PRIVATE=ra["source_text_full_private"],
            original_excerpt_2_PRIVATE=rb["source_text_full_private"],
            risk_flags=";".join(flags),
        ))

    links = []
    for who, rows in (("A", a), ("B", b)):
        for cid in sorted(rows):
            row = rows[cid]
            if not row["proposed_priority_action_indicator_link"].strip():
                continue
            ids = list(dict.fromkeys(ID_PATTERN.findall(row["proposed_priority_action_indicator_link"])))
            links.append(dict(
                candidate_id="LINK-%02d" % (len(links) + 1), case_id=cid,
                proposed_by=who, priority_id=row["priority_id"],
                requested_evidence_role=row["requested_evidence_role"],
                raw_link_proposal_PRIVATE=row["proposed_priority_action_indicator_link"],
                link_evidence_PRIVATE=row["link_evidence_and_page"],
                parsed_related_case_ids_PRIVATE=";".join(ids),
                all_linked_ids_in_39=str(all(key in a for key in ids)).lower(),
                complete_P_A_I_explicitly_verified="no",
            ))

    ocr = []
    for cid in sorted(a):
        ra, rb = a[cid], b[cid]
        if ra["source_is_OCR"] == "yes_unverified":
            ocr.append(dict(
                case_id=cid, priority_id=ra["priority_id"],
                source_id=ra["official_source_id"], page=ra["PDF_physical_page"],
                original_ocr_literal_check=ra["ocr_literal_quotation_checked"],
                reviewer_A_ocr_usable_PRIVATE=ra["ocr_quote_usable"],
                reviewer_B_ocr_usable_PRIVATE=rb["ocr_quote_usable"],
                source_excerpt_PRIVATE=ra["source_text_full_private"],
            ))
    audit = {
        "status": "PRIVATE PRE-ADJUDICATION; NO VERIFIED UNIQUE ENTITIES OR P-A-I TRIADS",
        "baseline_phase32_original_files_verified": True,
        "grade_A_cases": len(a),
        "role_counts": dict(sorted(Counter(r["requested_evidence_role"] for r in a.values()).items())),
        "candidate_duplicate_edges_reviewer_A": len(edge_a),
        "candidate_duplicate_edges_reviewer_B": len(edge_b),
        "candidate_duplicate_edges_union": len(edge_a | edge_b),
        "duplicate_edges_shared": len(edge_a & edge_b),
        "duplicate_edges_A_only": len(edge_a - edge_b),
        "duplicate_edges_B_only": len(edge_b - edge_a),
        "cross_role_candidate_duplicate_edges": sum("CROSS_ROLE" in r["risk_flags"] for r in edges),
        "cross_priority_candidate_duplicate_edges": sum("CROSS_PRIORITY" in r["risk_flags"] for r in edges),
        "material_entity_type_conflicts_after_alias": type_conflicts,
        "ocr_cases_requiring_quote_recheck": len(ocr),
        "ocr_without_separately_certified_literal_quote":
            sum(r["original_ocr_literal_check"] != "yes" for r in ocr),
        "proposed_link_entries_A": sum(bool(r["proposed_priority_action_indicator_link"].strip()) for r in a.values()),
        "proposed_link_entries_B": sum(bool(r["proposed_priority_action_indicator_link"].strip()) for r in b.values()),
        "verified_unique_entities": None,
        "verified_policy_action_indicator_triads": 0,
        "independently_verified_implementation_effects": 0,
        "reviewer_a_file_sha256": file_a_hash,
        "reviewer_b_file_sha256": file_b_hash,
        "privacy": {
            "case_records_public": False,
            "source_text_public": False,
            "reviewer_notes_public": False,
        },
    }
    return {"cases": cases, "edges": edges, "links": links, "ocr": ocr, "audit": audit}


def _cell(value):
    string = str(value if value is not None else "")
    if string.lstrip().startswith(("=", "+", "-", "@")) or string.startswith(("\t", "\r", "\n")):
        return "'" + string
    return string


def _write_csv(path, rows, fields):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="raise")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: _cell(row.get(key, "")) for key in fields})
    path.write_bytes(buffer.getvalue().encode("utf-8-sig"))


GUIDE = """UTN-PEDLAB FASE 33: PAQUETE PRIVADO DE CONCILIACION

No publicar ningun CSV, fuente, cita, nota o decision individual en GitHub.
1. REVISAR_12_PARES_PRIVADO.csv: cotejar cada par con fuentes originales.
   SAME_ENTITY no se determina por similitud ni por coincidencia de revisores.
2. REVISAR_39_CASOS_PRIVADO.csv: confirmar tipos, definiciones y periodos.
3. REVISAR_CANDIDATOS_PAI_PRIVADO.csv: propuestas parciales; sin P-A e A-I
   comprobados por fuente no hay cadena completa.
4. REVISAR_OCR_PRIVADO.csv: una cita textual exige cotejo exacto con PDF.
5. Solo completar campos final_ y adjudicator_; conservar originales.
6. Devolver archivos revisados por canal privado, no por git.
"""


def _output(data, folder):
    if folder.exists():
        raise FileExistsError("Refusing to overwrite private adjudication packet")
    previous_mask = os.umask(0o077)
    try:
        folder.mkdir(parents=True, mode=0o700)
        files = {
            "cases": ("REVISAR_39_CASOS_PRIVADO.csv", CASES_COLS),
            "edges": ("REVISAR_12_PARES_PRIVADO.csv", EDGES_COLS),
            "links": ("REVISAR_CANDIDATOS_PAI_PRIVADO.csv", LINKS_COLS),
            "ocr": ("REVISAR_OCR_PRIVADO.csv", OCR_COLS),
        }
        for key, (name, cols) in files.items():
            _write_csv(folder / name, data[key], cols)
        (folder / "AUDITORIA_PRELIMINAR_PRIVADA.json").write_text(
            json.dumps(data["audit"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (folder / "LEER_PRIMERO_FASE33.txt").write_text(GUIDE, encoding="utf-8")
        with ZipFile(folder / "UTN_PEDLAB_FASE33_ADJUDICADOR_PRIVADO.zip", "w",
                     compression=ZIP_DEFLATED) as archive:
            for path in sorted(folder.iterdir()):
                if path.suffix in {".csv", ".json", ".txt"}:
                    archive.write(path, arcname=path.name)
    finally:
        os.umask(previous_mask)
    print("SUCCESS: phase33 private adjudication packet generated")
    print("39 grade-A cases | %d candidate duplicate pairs | %d link proposals | %d OCR cases" %
          (len(data["edges"]), len(data["links"]), len(data["ocr"])))
    print("Baseline phase32 inputs verified: True")
    print("PRIVATE OUTPUT:", folder)
    print("No unique entities, P-A-I triads, or classroom effects certified")


def run(args):
    paths = [Path(args.a), Path(args.b), Path(args.original_a),
             Path(args.original_b), Path(args.manifest)]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError("Required private input missing: " + str(path))
    manifest = json.loads(paths[4].read_text(encoding="utf-8"))
    if (sha(paths[2].read_bytes()) != manifest.get("reviewer_A_sheet_sha256")
            or sha(paths[3].read_bytes()) != manifest.get("reviewer_B_sheet_sha256")):
        raise ValueError("Original phase32 sheets differ from private manifest")
    a, b, oa, ob = (_csv(path) for path in paths[:4])
    _valid(a, b, oa, ob, manifest)
    target = Path(args.out)
    if not target.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Private output must remain inside ignored results/ directory")
    _output(_build(a, b, sha(paths[0].read_bytes()), sha(paths[1].read_bytes())), target)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", default=str(IMPORT / "FASE32_REVISOR_A_39_CASOS_COMPLETADO.csv"))
    parser.add_argument("--b", default=str(IMPORT / "FASE32_REVISOR_B_39_CASOS_PRIVADO.csv"))
    parser.add_argument("--original-a", default=str(PHASE32 / "FASE32_REVISOR_A_39_CASOS_PRIVADO.csv"))
    parser.add_argument("--original-b", default=str(PHASE32 / "FASE32_REVISOR_B_39_CASOS_PRIVADO.csv"))
    parser.add_argument("--manifest", default=str(PHASE32 / "MANIFIESTO_PRIVADO.json"))
    parser.add_argument("--out", default=str(OUTPUT))
    run(parser.parse_args())


if __name__ == "__main__":
    cli()
