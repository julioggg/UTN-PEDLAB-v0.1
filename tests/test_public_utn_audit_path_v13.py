"""Regression checks for path rendering after successful lexical extraction."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from pedlab import public_utn_alignment_v12 as mod

class PrintableAuditPathTests(unittest.TestCase):
    def test_lexical_finishes_with_valid_report_path(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"results"
            root.mkdir()
            parts=[
                {"source_id":"RC2025","year":2025,
                 "roles":["reported_action","observed_indicator"],"page":2,
                 "word_offset":0,"text":"capacitación docente plan de formación institucional"},
            ]
            (root/"pages.jsonl").write_text(
                "\n".join(json.dumps(p) for p in parts)+"\n",encoding="utf-8")
            (root/"extraction.json").write_text(
                json.dumps({"source_stats":[{"id":"RC2025","state":"ok",
                  "pages":3,"chunks":1}]}),encoding="utf-8")
            registry=Path(d)/"registry.json"
            registry.write_text("{}")
            cfg={"cutoff_date":"2026-11-26",
                 "sources":[{"id":"RC2025","roles":["reported_action","observed_indicator"],
                             "reference_year":2025}],
                 "priorities":[{"id":"P1","name":"Capacitación",
                                "query":"capacitación docente","adopted_year":2025}]}
            import sys
            output=io.StringIO()
            with patch.object(mod,"ROOT",root), \
                 patch.object(mod,"REPORT",Path(d)/"reports"), \
                 patch.object(mod,"REGISTRY",registry), \
                 patch.object(mod,"read_registry",return_value=cfg), \
                 patch.object(sys,"argv",["module","lexical","--k","1"]), \
                 redirect_stdout(output):
                mod.main()
            self.assertIn("SUCCESS: candidate documentary links",output.getvalue())
            self.assertIn("audit_lexical.json",output.getvalue())
            self.assertTrue((Path(d)/"reports"/"audit_lexical.json").exists())
            self.assertTrue((root/"link_candidates_lexical.csv").exists())
if __name__=="__main__":
    unittest.main()
