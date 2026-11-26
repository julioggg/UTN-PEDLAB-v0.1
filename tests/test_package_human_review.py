import csv
import tempfile
import unittest
import zipfile
from pathlib import Path

from pedlab.package_human_review import (
    FIELD_HELP, EXPECTED, create_packages, read_reviewer_csv,
    DECISIONS, REASONS,
)

class PrivateReviewerPackageTests(unittest.TestCase):
    def make_forms(self, folder):
        cols=[x[0] for x in FIELD_HELP]
        ids=["https://openalex.org/W"+str(i) for i in range(1,EXPECTED+1)]
        for rev,order in (("A",ids),("B",list(reversed(ids)))):
            with (folder/f"reviewer_{rev}_PRIVATE.csv").open("w",encoding="utf-8",newline="") as f:
                wr=csv.DictWriter(f,fieldnames=cols)
                wr.writeheader()
                for k in order:
                    wr.writerow({
                        "openalex_id":k,"title":"Faculty mentoring in universities",
                        "doi":"https://doi.org/10.1111/example",
                        "publication_year":"2023","type":"article",
                        "abstract_text_public_metadata":"University faculty intervention context.",
                        "abstract_availability":"indexed_openalex",
                    })

    def test_packages_include_guides_and_blinded_150_rows(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            inputs=root/"private";inputs.mkdir()
            self.make_forms(inputs)
            destination=root/"downloads"
            audit=create_packages(inputs,destination)
            self.assertEqual(audit["records_per_reviewer"],150)
            self.assertTrue(audit["matching_openalex_id_sets"])
            for rev in ("A","B"):
                path=destination/f"PEDLAB_VALIDACION_REVISOR_{rev}.zip"
                self.assertTrue(path.exists())
                with zipfile.ZipFile(path) as z:
                    members=z.namelist()
                    self.assertIn("01_LEER_PRIMERO_GUIA_ES.html",members)
                    self.assertIn(f"02_FORMULARIO_REVISOR_{rev}.csv",members)
                    self.assertIn("03_CATALOGO_CODIGOS_ES.csv",members)
                    guide=z.read("01_LEER_PRIMERO_GUIA_ES.html").decode("utf-8")
                    for code in DECISIONS + REASONS:
                        self.assertIn(code,guide)
                    csv_text=z.read(f"02_FORMULARIO_REVISOR_{rev}.csv").decode("utf-8")
                    self.assertEqual(len(csv_text.splitlines()),151)
                    self.assertNotIn("faculty_development,",csv_text.splitlines()[0])
                    self.assertNotIn("e5_rank",csv_text.splitlines()[0])
            self.assertTrue((destination/"AUDITORIA_LOCAL_NO_PUBLICAR.json").exists())

    def test_reject_existing_archives_and_nonblank_labels(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);inputs=root/"private";inputs.mkdir()
            self.make_forms(inputs)
            dest=root/"export"
            create_packages(inputs,dest)
            with self.assertRaises(FileExistsError):
                create_packages(inputs,dest)
            name=inputs/"reviewer_A_PRIVATE.csv"
            txt=name.read_text(encoding="utf-8")
            rows=list(csv.DictReader(txt.splitlines()))
            rows[0]["eligibility_decision"]="exclude"
            with name.open("w",encoding="utf-8",newline="") as f:
                wr=csv.DictWriter(f,fieldnames=[x[0] for x in FIELD_HELP])
                wr.writeheader();wr.writerows(rows)
            with self.assertRaises(ValueError):
                read_reviewer_csv(name)

if __name__=="__main__":
    unittest.main()
