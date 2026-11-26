"""Synthetic, privacy-safe phase-33 reconciliation tests."""
import tempfile
import unittest
from pathlib import Path
from pedlab import phase33_entity_reconciliation as m

class Phase33ReconciliationTests(unittest.TestCase):
    def sample(self):
        a, b = {}, {}
        roles = ["priority"] * 29 + ["action"] * 8 + ["indicator"] * 2
        for i, role in enumerate(roles, 1):
            cid = "UTN-" + format(i, "018x")
            row = {field: "" for field in m.FIELDS}
            source = "Synthetic evidence " + str(i)
            row.update(
                review_row_id=cid, case_id=cid, priority_id="P01",
                requested_evidence_role=role,
                source_text_full_private=source,
                source_text_sha256=m.sha(source.encode("utf-8")),
                source_is_OCR="no_native",
                ocr_literal_quotation_checked="not_applicable",
                entity_type_confirmed={
                    "priority": "policy_priority", "action": "reported_action",
                    "indicator": "reported_metric"
                }[role],
                reported_or_implemented="PLANNED",
            )
            a[cid] = row
            b[cid] = dict(row)
        return a, b

    def test_39_cases_and_no_causal_claims(self):
        a, b = self.sample()
        result = m._build(a, b, "hash_a", "hash_b")
        self.assertEqual(len(result["cases"]), 39)
        self.assertEqual(result["audit"]["verified_policy_action_indicator_triads"], 0)
        self.assertIsNone(result["audit"]["verified_unique_entities"])
        self.assertEqual(result["audit"]["independently_verified_implementation_effects"], 0)

    def test_duplicate_edge_union_and_disagreement(self):
        a, b = self.sample()
        keys = list(a)
        a[keys[0]]["same_entity_as_case_ids"] = keys[1]
        b[keys[0]]["same_entity_as_case_ids"] = keys[2]
        result = m._build(a, b, "", "")
        self.assertEqual(result["audit"]["candidate_duplicate_edges_union"], 2)
        self.assertEqual(result["audit"]["duplicate_edges_shared"], 0)

    def test_cross_role_not_automatically_same(self):
        a, b = self.sample()
        priority = next(k for k, v in a.items() if v["requested_evidence_role"] == "priority")
        action = next(k for k, v in b.items() if v["requested_evidence_role"] == "action")
        b[priority]["same_entity_as_case_ids"] = action
        result = m._build(a, b, "", "")
        self.assertEqual(result["audit"]["cross_role_candidate_duplicate_edges"], 1)

    def test_alias_policy_priority_not_conflict(self):
        a, b = self.sample()
        key = next(iter(b))
        b[key]["entity_type_confirmed"] = "priority"
        self.assertEqual(m._build(a, b, "", "")["audit"]["material_entity_type_conflicts_after_alias"], 0)

    def test_original_evidence_mutation_rejected(self):
        a, b = self.sample()
        original_a = {k: dict(v) for k, v in a.items()}
        original_b = {k: dict(v) for k, v in b.items()}
        key = next(iter(a))
        a[key]["source_text_full_private"] = "tampered"
        with self.assertRaises(ValueError):
            m._valid(a, b, original_a, original_b,
                     {"case_level_grade_A_candidates": 39, "data_private": True})

    def test_unknown_duplicate_id_rejected(self):
        a, b = self.sample()
        key = next(iter(a))
        a[key]["same_entity_as_case_ids"] = "UTN-" + "a" * 18
        with self.assertRaises(ValueError):
            m._edges(a)

    def test_private_output_and_no_overwrite(self):
        a, b = self.sample()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private"
            result = m._build(a, b, "", "")
            m._output(result, path)
            self.assertTrue((path / "UTN_PEDLAB_FASE33_ADJUDICADOR_PRIVADO.zip").exists())
            self.assertNotIn("UTN-", (path / "AUDITORIA_PRELIMINAR_PRIVADA.json").read_text())
            with self.assertRaises(FileExistsError):
                m._output(result, path)

    def test_csv_formula_injection_escaped(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "safe.csv"
            m._write_csv(path, [{"text": "=2+2"}], ["text"])
            self.assertIn("'=2+2", path.read_text(encoding="utf-8-sig"))

    def test_read_csv_requires_39_unique_rows(self):
        a, _ = self.sample()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            m._write_csv(path, list(a.values())[:38], m.FIELDS)
            with self.assertRaises(ValueError):
                m._csv(path)

if __name__ == "__main__":
    unittest.main()
