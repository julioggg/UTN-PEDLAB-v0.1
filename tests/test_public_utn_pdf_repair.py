import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from pedlab.public_utn_alignment_v12 import extract

class FailedPDFExtractionTests(unittest.TestCase):
    def test_extract_fails_loudly_and_records_errors(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            cfg={"cutoff_date":"2026-11-26",
                 "sources":[
                     {"id":i,"url":f"https://www.utn.edu.ec/{i}.pdf",
                      "reference_year":2025,"roles":["reported_action","observed_indicator"]}
                     for i in ("A","B","C")],
                 "priorities":[{"id":"P","query":"aprendizaje",
                               "name":"Aprendizaje","adopted_year":2025}]}
            registry=base/"registry.json"
            registry.write_text(json.dumps(cfg))
            root=base/"results"
            (root/"pdf").mkdir(parents=True)
            for src in ("A","B","C"):
                (root/"pdf"/(src+".pdf")).write_bytes(b"%PDF-1.4\n")
            with patch("pedlab.public_utn_alignment_v12.extract_pdf_pages",
                       side_effect=RuntimeError("backend missing")):
                with self.assertRaisesRegex(RuntimeError,"All documents failed extraction"):
                    extract(registry,root)
            audit=json.loads((root/"extraction.json").read_text())
            self.assertEqual(audit["n_chunks"],0)
            self.assertTrue(all(x.get("error")=="backend missing" for x in audit["source_stats"]))

if __name__=="__main__":
    unittest.main()
