"""Evidence, sample, SVG, and safety checks for phase 36b advanced figures."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from pedlab import advanced_figures_v36b as module


class AdvancedFiguresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=module.build()

    def test_1024_joint_scenarios_are_counted_once(self):
        self.assertEqual(sum(self.data["triples"].values()),1024)
        self.assertEqual(len(self.data["scenarios"]),1024)

    def test_exact_winner_distribution(self):
        self.assertEqual(dict(self.data["winners"]),
                         {"P1":235,"P2":159,"P3":295,"P4":335})
        self.assertEqual(sum(self.data["winners"].values()),1024)

    def test_source_and_noise_quartile_margins(self):
        for q in range(1,5):
            by_budget=sum(n for (b,p,d),n in self.data["triples"].items() if b==q)
            by_noise=sum(n for (b,p,d),n in self.data["triples"].items() if d==q)
            self.assertEqual(by_budget,256)
            self.assertEqual(by_noise,256)

    def test_no_institutional_links_in_alluvial(self):
        a=module.three_field(self.data)
        self.assertIn("synthetic",a.lower())
        self.assertIn("benefit-only",a.lower())
        self.assertNotRegex(a,r"UTN-[0-9a-f]{18}")
        self.assertNotIn("policy-action-indicator",a)

    def test_svg_xml_validity(self):
        for name,render in module.FIGURES.items():
            svg=render(self.data)
            root=ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"),name)
            self.assertIn("UTN-PEDLAB",svg)

    def test_bubble_renders_all_public_synthetic_observations(self):
        svg=module.bubble_landscape(self.data)
        self.assertEqual(svg.count('fill-opacity="0.14"'),4096)
        self.assertIn("ASSUMED, NOT OBSERVED",svg)
        self.assertIn("Coverage key",svg)
        self.assertIn("2.5× enlarged",svg)
        for percentage in ("25%","50%","100%"):
            self.assertIn(percentage,svg)

    def test_heatmap_199_cases_and_bibliography_sampling_caution(self):
        self.assertEqual(sum(r["total"] for r in self.data["domains"]),199)
        self.assertIn("199 cases",module.evidence_heatmap(self.data))
        flow=module.literature_path(self.data)
        self.assertIn("SAMPL",flow.upper())
        self.assertIn("not screening exclusions",flow.lower())

    def test_source_hashes_and_generated_artifact_contract(self):
        for name,fingerprint in self.data["source_hashes"].items():
            self.assertEqual(module.sha(name),fingerprint)
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/"advanced"
            result=module.generate(self.data,out)
            names={p.name for p in out.iterdir()}
            self.assertEqual(len(names),8)
            self.assertEqual(sum(p.endswith(".svg") for p in names),4)
            self.assertEqual(sum(p.endswith(".csv") for p in names),2)
            self.assertEqual(set(result["artifact_sha256"]),names-{"audit.json"})
            self.assertFalse(result["read_private_records"])
            self.assertEqual(result["observed_teacher_student_effects"],0)
            self.assertEqual(result["verified_full_P_A_I_triads"],0)
            for name in names:
                raw=(out/name).read_bytes()
                self.assertNotRegex(raw.decode("utf-8-sig"),r"UTN-[0-9a-f]{18}")
                if name.endswith(".svg"):
                    ET.fromstring(raw)
                if name.endswith(".csv"):
                    self.assertNotIn(b"\r",raw)
            with self.assertRaises(FileExistsError):
                module.generate(self.data,out)

    def test_true_three_field_csv_count_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            module.generate(self.data,Path(temp)/"advanced")
            path=Path(temp)/"advanced"/"TABLE_6_JOINT_THREE_FIELD_COUNTS.csv"
            with path.open(newline="",encoding="utf-8-sig") as f:
                rows=list(csv.DictReader(f))
            self.assertLessEqual(len(rows),64)
            self.assertEqual(sum(int(r["synthetic_scenario_count"]) for r in rows),1024)


if __name__=="__main__":
    unittest.main()
