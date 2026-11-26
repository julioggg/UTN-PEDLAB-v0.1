"""Phase 34 tests use synthetic documents and synthetic IDs only."""
import copy
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from pedlab import phase34_import_final_adjudication as m

def sample():
    cases = {}
    for i in range(39):
        cid = "UTN-" + format(i + 1, "018x")
        role = "priority" if i < 29 else ("action" if i < 37 else "indicator")
        kind = {"priority": "policy_priority", "action": "reported_action",
                "indicator": "reported_metric"}[role]
        status = {"priority": "POLICY", "action": "REPORTED", "indicator": "REPORTED"}[role]
        cases[cid] = {
            "case_id": cid, "priority_id": "P01", "requested_evidence_role": role,
            "source_is_OCR": "yes_unverified" if i < 23 else "no_native",
            "adjudicator_final_type": kind, "adjudicator_final_report_status": status,
            "adjudicator_final_entity_name": "Synthetic entity " + str(i),
            "adjudicator_final_definition_and_scope": "Scope of synthetic source entity.",
            "adjudicator_final_reporting_period": "Synthetic 2026",
            "adjudicator_reasoning_and_source_page": "The original synthetic document supports this classification.",
            "adjudicator_review_status": "REVIEWED",
        }
    ids = list(cases)
    pairs = {}
    for i in range(12):
        pairs["EDGE-%02d" % (i + 1)] = {
            "case_id_1": ids[i], "case_id_2": ids[i+1], "role_1": "priority",
            "role_2": "priority", "priority_1": "P01", "priority_2": "P01",
            "final_same_entity_decision": "DISTINCT_ENTITY", "final_canonical_case_id": "",
            "final_evidence_document_page": "Synthetic pages 1-2",
            "final_reasoning": "These two synthetic records refer to different institutional entities.",
            "adjudicator_review_status": "REVIEWED",
        }
    links = {}
    for i in range(6):
        links["LINK-%02d" % (i+1)] = {
            "case_id": ids[i], "complete_P_A_I_explicitly_verified": "no",
            "final_classification": "PARTIAL_P_I_PLANNED_NO_TRIAD",
            "explicit_source_P_to_A_page": "NO EXPLÍCITO",
            "explicit_source_A_to_I_page": "NO EXPLÍCITO",
            "final_reasoning": "This synthetic partial link provides neither of the two source-backed links.",
            "adjudicator_review_status": "REVIEWED",
        }
    ocr = {}
    for i in range(23):
        ocr[ids[i]] = {
            "final_literal_quote_exact_certified": "no",
            "exact_verified_quote_PRIVATE": "",
            "physical_pdf_page_and_checker": "Synthetic PDF page one; checker initials.",
            "adjudicator_reasoning": "OCR exact literal quotation could not be verified in the source page.",
            "adjudicator_review_status": "REVIEWED",
        }
    return cases, pairs, links, ocr

class Phase34Tests(unittest.TestCase):
    def test_39_documentary_cases(self):
        cases, _, _, _ = sample()
        mapping, roles, accepted, rejected, _ = m.group_entities(cases, {})
        self.assertEqual(len(set(mapping.values())), 39)
        self.assertEqual(roles["priority"], 29)
        self.assertEqual((accepted, rejected), (0, 0))

    def test_same_entity_deduplicated(self):
        cases, pairs, _, _ = sample()
        row = next(iter(pairs.values()))
        row["final_same_entity_decision"] = "SAME_ENTITY"
        row["final_canonical_case_id"] = row["case_id_1"]
        cases[row["case_id_2"]]["adjudicator_final_entity_name"] = (
            cases[row["case_id_1"]]["adjudicator_final_entity_name"])
        mapping, roles, accepted, _, _ = m.group_entities(cases, pairs)
        self.assertEqual(len(set(mapping.values())), 38)
        self.assertEqual(roles["priority"], 28)
        self.assertEqual(accepted, 1)

    def test_conflicting_names_fail(self):
        cases, pairs, _, _ = sample()
        row = next(iter(pairs.values()))
        row["final_same_entity_decision"] = "SAME_ENTITY"
        row["final_canonical_case_id"] = row["case_id_1"]
        with self.assertRaises(ValueError):
            m.group_entities(cases, pairs)

    def test_role_type_mismatch_rejected(self):
        cases, _, _, _ = sample()
        cases[next(iter(cases))]["adjudicator_final_type"] = "reported_action"
        with self.assertRaises(ValueError):
            m.group_entities(cases, {})

    def test_ocr_false_certification_rejected(self):
        cases, _, links, ocr = sample()
        ocr[next(iter(ocr))]["final_literal_quote_exact_certified"] = "yes"
        with self.assertRaises(ValueError):
            m.check_links_ocr(cases, links, ocr)

    def test_unsupported_triad_rejected(self):
        cases, _, links, ocr = sample()
        links[next(iter(links))]["complete_P_A_I_explicitly_verified"] = "yes"
        with self.assertRaises(ValueError):
            m.check_links_ocr(cases, links, ocr)

    def test_modified_immutable_field_rejected(self):
        originals = {}
        for kind in m.FILES:
            fields = ["locked_field"] + sorted(m.EDITABLE[kind])
            row = {f: "" for f in fields}
            row["locked_field"] = "immutable"
            originals[kind] = (fields, {"synthetic": row})
        modified = copy.deepcopy(originals)
        modified["cases"][1]["synthetic"]["locked_field"] = "tampered"
        with self.assertRaises(ValueError):
            m.compare_immutable(originals, modified)

    def test_unexpected_zip_member_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.zip"
            with ZipFile(path, "w", ZIP_DEFLATED) as archive:
                archive.writestr("../unsafe.csv", "record")
            with self.assertRaises(ValueError):
                m.read_reviewed_zip(path)

    def test_public_privacy_and_output_nonoverwrite(self):
        report = {
            "status": "SYNTHETIC", "documentary_entities_within_selected_sample": 1,
            "distinct_documentary_entities_by_role": {"priority": 1},
            "ocr_literal_verification_recorded_yes": 0,
            "human_reviewed_ocr_case_count": 0, "reviewed_files_sha256": {},
        }
        mapping = [{"case_id": "UTN-" + "0"*18,
                    "canonical_case_id": "UTN-" + "0"*18,
                    "priority_id": "P01"}]
        with tempfile.TemporaryDirectory() as directory:
            old_root = m.ROOT
            try:
                m.ROOT = Path(directory) / "results"
                private_dir = m.ROOT / "private"
                public_dir = Path(directory) / "public"
                m.write_outputs(report, mapping, private_dir, public_dir)
                self.assertNotIn("UTN-", (public_dir / "audit.json").read_text())
                with self.assertRaises(FileExistsError):
                    m.write_outputs(report, mapping, private_dir, public_dir)
            finally:
                m.ROOT = old_root

if __name__ == "__main__":
    unittest.main()
