"""Phase 35 controls: only public aggregate reports are accessed."""
from __future__ import annotations

import copy
import json
import re
import tempfile
import unittest
from pathlib import Path

from pedlab import integrate_public_evidence_v35 as mod


class Phase35PublicEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audits, cls.hashes = mod.load()

    def test_existing_public_reports_cross_validate(self):
        self.assertTrue(mod.validate(self.audits))

    def test_39_direct_cases_must_match_entity_review(self):
        a = copy.deepcopy(self.audits)
        a["entities"]["sample_case_count"] = 38
        with self.assertRaisesRegex(ValueError, "phase-34"):
            mod.validate(a)

    def test_zero_triads_is_not_automatic_causal_evidence(self):
        a = copy.deepcopy(self.audits)
        a["entities"]["verified_complete_policy_action_indicator_triads"] = 1
        with self.assertRaises(ValueError):
            mod.validate(a)

    def test_primary_pdf_gaps_cannot_disappear(self):
        a = copy.deepcopy(self.audits)
        a["primary"]["n_candidates_missing_pdf"] = 0
        with self.assertRaises(ValueError):
            mod.validate(a)

    def test_qualified_causal_coefficients_must_be_zero(self):
        a = copy.deepcopy(self.audits)
        a["primary"]["n_qualified_causal_policy_coefficients"] = 1
        with self.assertRaises(ValueError):
            mod.validate(a)

    def test_literature_sample_population_separate(self):
        a = copy.deepcopy(self.audits)
        a["literature"]["n_sample"] = 381
        with self.assertRaises(ValueError):
            mod.validate(a)

    def test_synthetic_winners_sum_and_match(self):
        a = copy.deepcopy(self.audits)
        a["simulation"]["wins_by_mean_policy"]["P3_integrated_lab"] += 1
        with self.assertRaises(ValueError):
            mod.validate(a)

    def test_synthetic_contrast_crosschecks(self):
        a = copy.deepcopy(self.audits)
        a["decisions"]["paired_contrasts"]["P3_minus_P1_paired"]["mean"] += .01
        with self.assertRaises(ValueError):
            mod.validate(a)

    def test_output_has_no_case_ids_and_no_overwrite(self):
        rows, winners, contrasts, summary = mod.rows_and_summary(
            self.audits, self.hashes)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "public"
            mod.write_report(rows, winners, contrasts, summary, output)
            expected = {
                "audit.json", "README.md", "TABLE_1_EVIDENCE_LAYERS.csv",
                "TABLE_2_SYNTHETIC_WINNERS.csv",
                "TABLE_3_SYNTHETIC_PAIRED_CONTRASTS.csv",
            }
            self.assertEqual(set(p.name for p in output.iterdir()), expected)
            combined = "\n".join(p.read_text(encoding="utf-8-sig")
                                 for p in output.iterdir())
            self.assertIsNone(re.search(r"UTN-[a-f0-9]{18}", combined))
            self.assertNotIn("source_text_full_private", combined)
            self.assertFalse(summary["methodological_gates"]["P_A_I_chain_verified"])
            with self.assertRaises(FileExistsError):
                mod.write_report(rows, winners, contrasts, summary, output)

    def test_aggregate_table_labels_preserve_noncausal_scope(self):
        rows, winners, contrasts, summary = mod.rows_and_summary(
            self.audits, self.hashes)
        self.assertEqual(sum(w["scenario_benefit_only_wins"] for w in winners),
                         1024)
        self.assertTrue(all("NOT empirical CI" in c["interpretation"]
                            for c in contrasts))
        self.assertEqual(summary["evidence_layers"]["qualified_causal_coefficients"], 0)
        self.assertEqual(summary["evidence_layers"]["distinct_entities_within_selected_A_cases"], 31)
        self.assertFalse(summary["methodological_gates"]["systematic_review_PRISMA_claim_allowed"])

    def test_generated_csv_tables_use_lf_line_endings(self):
        rows, winners, contrasts, _ = mod.rows_and_summary(
            self.audits, self.hashes)
        for records in (rows, winners, contrasts):
            data = mod.csv_bytes(records, list(records[0]))
            self.assertNotIn(b"\r", data)
            self.assertTrue(data.endswith(b"\n"))

    def test_negative_synthetic_contrasts_remain_numeric_in_csv(self):
        rows, winners, contrasts, _ = mod.rows_and_summary(
            self.audits, self.hashes)
        data = mod.csv_bytes(contrasts, list(contrasts[0])).decode("utf-8-sig")
        self.assertIn("-0.009399458609560528", data)
        self.assertNotIn("'-0.009399458609560528", data)
        self.assertNotIn("'-0.0015846275336703164", data)
        formula = mod.csv_bytes([{"formula": "=HYPERLINK(\"http://example.org\")"},
                                 {"formula": "-2.75"}], ["formula"]).decode("utf-8-sig")
        self.assertIn("'=HYPERLINK", formula)
        self.assertIn("\n-2.75\n", formula)

    def test_read_only_inputs_are_not_rewritten(self):
        before = {
            path: (Path(path).stat().st_mtime_ns, Path(path).read_bytes())
            for path in mod.REPORTS.values()
        }
        mod.validate(self.audits)
        for path in before:
            self.assertEqual(before[path], (
                Path(path).stat().st_mtime_ns, Path(path).read_bytes()
            ))


if __name__ == "__main__":
    unittest.main()
