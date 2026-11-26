import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from pedlab import export_scanned_public_utn_pdfs_v14 as mod

class ScannedDocumentHandoffTests(unittest.TestCase):
    def test_missing_source_cannot_form_a_handoff_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                mod.make_handoff(Path(tmp))
            self.assertFalse((Path(tmp)/mod.OUTPUT).exists())

    def test_archive_has_verified_two_originals_and_provenance(self):
        # Mock only source parser and the expected file hashes, not an OCR claim.
        class Reader:
            def __init__(self,path): self.pages=[self.Page() for _ in range(
                    mod.EXPECTED[Path(path).stem]["pages"])]
            class Page:
                def extract_text(self): return ""
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/"pdf").mkdir()
            for key in mod.EXPECTED:
                (root/"pdf"/(key+".pdf")).write_bytes(b"%PDF-1.5\nSYNTHETIC")
            with patch("pypdf.PdfReader",Reader), \
                 patch.object(mod,"sha_file",side_effect=lambda path:
                              mod.EXPECTED[Path(path).stem]["sha256"]
                              if Path(path).suffix==".pdf" else hashlib.sha256(
                                  Path(path).read_bytes()).hexdigest()):
                path,manifest=mod.make_handoff(root)
            with ZipFile(path) as z:
                self.assertEqual(len(z.namelist()),4)
                self.assertIsNone(z.testzip())
                self.assertEqual(manifest["pages_total"],37)
                self.assertTrue(all(x["ocr_status"].startswith("NOT_STARTED")
                                    for x in manifest["documents"]))

if __name__=="__main__": unittest.main()
