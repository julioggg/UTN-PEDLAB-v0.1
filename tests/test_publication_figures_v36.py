"""Synthetic and public-aggregate integrity tests for manuscript-ready phase 36."""
from __future__ import annotations

import copy
import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from pedlab import publication_figures_v36 as mod


class Phase36PublicationFigureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = mod.build_data()

    def test_documentary_domain_counts(self):
        rows = self.data["domains"]
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(r["total"] for r in rows), 199)
        self.assertEqual(sum(r["grade_A"] for r in rows), 39)
        self.assertEqual(sum(r["grade_B"] for r in rows), 26)
        self.assertEqual(sum(r["grade_C"] for r in rows), 134)

    def test_entity_scope(self):
        self.assertEqual(self.data["entities"],
                         {"priority": 22, "action": 7, "indicator": 2})
        self.assertEqual(sum(self.data["entities"].values()), 31)

    def test_synthetic_budget_winner_totals(self):
        rows = self.data["budget"]
        self.assertEqual([int(x["n_scenarios"]) for x in rows], [256] * 4)
        for p, count in self.data["winner_counts"].items():
            self.assertEqual(sum(int(r[p+"_winner_count"]) for r in rows), count)

    def test_numeric_contrast_integrity_and_zero_crossings(self):
        comparisons = self.data["contrasts"]
        self.assertEqual(len(comparisons), 2)
        self.assertTrue(all(c["p025"] < 0 < c["p975"] for c in comparisons))
        self.assertTrue(all(0 < c["share_positive"] < 1 for c in comparisons))

    def test_all_vector_figures_are_xml_and_scoped(self):
        for name, render in mod.FIGURES.items():
            svg = render(self.data)
            root = ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"), name)
            self.assertIn("UTN-PEDLAB", svg)
            self.assertIn("not", svg.lower())
            self.assertNotRegex(svg, r"UTN-[0-9a-f]{18}")

    def test_editorial_labels_do_not_hide_small_counts(self):
        grades = mod.chart_grade_domains(self.data)
        budget = mod.chart_budget(self.data)
        contrasts = mod.chart_contrasts(self.data)
        self.assertNotIn("…", grades)
        self.assertNotIn("Evaluacion de docencia", grades)
        self.assertIn("Faculty development", grades)
        self.assertIn("and follow-up", grades)
        self.assertIn("Digital skills and AI", grades)
        # Very small grade counts and simulated winner segments are explicit.
        self.assertIn(">1</text>", grades)
        self.assertIn(">2</text>", grades)
        self.assertIn(">2</text>", budget)
        self.assertIn(">3</text>", budget)
        self.assertIn("zero benefit-only wins", budget)
        self.assertNotIn("+0.00", contrasts)

    def test_public_output_contract_and_nonoverwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "publication"
            mod.generate(self.data, output)
            files = {p.name for p in output.iterdir()}
            self.assertEqual(len(files), 8)
            self.assertEqual(
                len([p for p in files if p.endswith(".svg")]), 4)
            self.assertEqual(
                len([p for p in files if p.endswith(".csv")]), 2)
            manifest = json.loads((output / "audit.json").read_text())
            self.assertFalse(manifest["private_information_accessed"])
            self.assertEqual(manifest["scope"]["empirical_effect_coefficients"], 0)
            self.assertEqual(
                set(manifest["figure_and_table_sha256"]),
                files - {"audit.json"},
            )
            for name in files:
                text = (output / name).read_text(encoding="utf-8-sig")
                self.assertNotRegex(text, r"UTN-[0-9a-f]{18}")
                self.assertNotIn("source_text_full_private", text)
            with self.assertRaises(FileExistsError):
                mod.generate(self.data, output)

    def test_source_sha256_manifest_reproducibility(self):
        for path, claimed in self.data["input_sha256"].items():
            self.assertEqual(mod.digest(path), claimed)

    def test_csv_exports_have_lf_and_no_fictitious_intervals(self):
        raw = mod.csv_bytes(self.data["domains"])
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))
        self.assertIn("empirical confidence intervals", mod.CAPTIONS)
        self.assertNotIn("causal educational benefit confirmed", mod.CAPTIONS.lower())


if __name__ == "__main__":
    unittest.main()
