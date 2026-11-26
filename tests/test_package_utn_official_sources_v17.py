import hashlib
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from pedlab import package_utn_official_sources_v17 as mod

class OfficialUTNSourcePackagingTests(unittest.TestCase):
    def fixture(self,tmp):
        root=Path(tmp)/"corpus"
        (root/"pdf").mkdir(parents=True)
        sources=[]
        inventory=[]
        fake_specs=[]
        for sid,arcname,nbytes,npages in mod.SOURCES:
            fake=b"%PDF-" + (sid.encode()*((nbytes-5)//len(sid)+1))[:nbytes-5]
            path=root/"pdf"/(sid+".pdf")
            path.write_bytes(fake)
            digest=hashlib.sha256(fake).hexdigest()
            sources.append({"id":sid,"title":"Oficial "+sid,
                            "reference_year":2026 if sid=="MODELO_2026" else 2025,
                            "url":"https://www.utn.edu.ec/"+sid+".pdf"})
            inventory.append({"id":sid,"sha256":digest,"bytes":nbytes})
            fake_specs.append((sid,arcname,nbytes,2))
        reg=Path(tmp)/"registry.json"
        reg.write_text(json.dumps({"sources":sources}),encoding="utf8")
        (root/"inventory.json").write_text(json.dumps({"sources":inventory}),encoding="utf8")
        return root,reg,fake_specs

    def test_correct_five_file_zip_and_hash_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,reg,specs=self.fixture(tmp)
            out=Path(tmp)/"exports"/"sources.zip"
            class FakeReader:
                def __init__(self,*args,**kwargs):
                    self.pages=[object(),object()]
            mock_pypdf=types.SimpleNamespace(PdfReader=FakeReader)
            def own_hash(path):
                return hashlib.sha256(Path(path).read_bytes()).hexdigest()
            with patch.dict("sys.modules",{"pypdf":mock_pypdf}),\
                 patch.object(mod,"PINNED_MODEL_SHA256",own_hash(root/"pdf/MODELO_2026.pdf")):
                exported,manifest=mod.generate(root,reg,out,specs)
            self.assertEqual(exported,out)
            self.assertEqual(manifest["number_of_pdf_documents"],5)
            self.assertEqual(manifest["total_pdf_physical_pages"],10)
            with ZipFile(out) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(sum(n.endswith(".pdf") for n in z.namelist()),5)
                self.assertEqual(len(z.namelist()),8)
                for rec in manifest["source_files"]:
                    self.assertEqual(hashlib.sha256(z.read(rec["archivo_en_zip"])).hexdigest(),rec["sha256"])
                guide=z.read("LEER_PRIMERO_VALIDADORES.txt").decode("utf8")
                self.assertIn("formulario A o B",guide)
                self.assertNotIn("e5_score",guide)
            with patch.dict("sys.modules",{"pypdf":mock_pypdf}):
                with self.assertRaises(FileExistsError):
                    mod.generate(root,reg,out,specs)

    def test_source_tampering_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,reg,specs=self.fixture(tmp)
            path=root/"pdf/RC_2025.pdf"
            path.write_bytes(path.read_bytes()+b"altered")
            with patch.dict("sys.modules",{"pypdf":types.SimpleNamespace(PdfReader=lambda *a,**k:types.SimpleNamespace(pages=[object(),object()]))}):
                with self.assertRaisesRegex(ValueError,"PDF mismatch"):
                    mod.generate(root,reg,Path(tmp)/"export.zip",specs)

    def test_missing_official_pdf_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,reg,specs=self.fixture(tmp)
            (root/"pdf/PEDI_2025_2029.pdf").unlink()
            with patch.dict("sys.modules",{"pypdf":types.SimpleNamespace(PdfReader=lambda *a,**k:types.SimpleNamespace(pages=[object(),object()]))}):
                with self.assertRaises(FileNotFoundError):
                    mod.generate(root,reg,Path(tmp)/"export.zip",specs)

if __name__=="__main__":
    unittest.main()
