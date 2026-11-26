import csv
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from pedlab import prepare_utn_document_review_v16 as m

class UTNDocumentReviewPhase27Tests(unittest.TestCase):
    def fixtures(self):
        cfg={
          "cutoff_date":"2026-11-26",
          "sources":[
            {"id":"S_MODEL","title":"Official 2026 model","url":"https://www.utn.edu.ec/model.pdf",
             "reference_year":2026,"roles":["priority"]},
            {"id":"S_REPORT","title":"Official annual report","url":"https://www.utn.edu.ec/report.pdf",
             "reference_year":2025,"roles":["reported_action","observed_indicator"]},
            {"id":"S_HIST","title":"Official historical model","url":"https://www.utn.edu.ec/history.pdf",
             "reference_year":2020,"roles":["historical_framework"]},
          ],
          "priorities":[{"id":"P%02d"%i,"name":"Domain %d"%i,
                         "query":"pedagogical policy","adopted_year":2026 if i%2==0 else 2025}
                        for i in range(1,7)]
        }
        pieces=[]
        for sid,year,roles in [("S_MODEL",2026,["priority"]),
                                ("S_REPORT",2025,["reported_action","observed_indicator"])]:
            for i in range(12):
                pieces.append({"source_id":sid,"year":year,"roles":roles,
                               "page":1+i//3,"word_offset":i*30,
                               "text":"Official source passage %d on instructional support"%i,
                               "source_method":"Spanish OCR; awaiting human page verification" if sid=="S_MODEL" else ""})
        lookup={(x["source_id"],x["page"],x["word_offset"]):x for x in pieces}
        engines={}
        for engine in m.EXPECTED_ENGINES:
            rows=[]
            for p in cfg["priorities"]:
                for role,docrole in m.ROLE_TO_DOCROLE.items():
                    eligible=[x for x in pieces if docrole in x["roles"]]
                    selected=eligible[0:5] if engine=="lexical" else eligible[2:7]
                    for rank,part in enumerate(selected,1):
                        rows.append({"priority_id":p["id"],"candidate_role":role,
                                    "source_id":part["source_id"],"page":str(part["page"]),
                                    "word_offset":str(part["word_offset"]),
                                    "rank":str(rank),"retrieval_engine":engine,
                                    "similarity_retrieval_score":"0.47"})
            engines[engine]=rows
        return cfg,pieces,lookup,engines

    def test_deduplication_and_controls_are_deterministic(self):
        cfg,pieces,lookup,engines=self.fixtures()
        a,overlap,controls=m.merge_and_controls(cfg,pieces,lookup,engines)
        b,overlap2,controls2=m.merge_and_controls(cfg,pieces,lookup,engines)
        self.assertEqual([x["case_id"] for x in a],[x["case_id"] for x in b])
        self.assertEqual(overlap,overlap2)
        self.assertEqual(controls,controls2)
        self.assertEqual(sum(overlap.values()),54)
        self.assertEqual(sum(controls.values()),36)
        self.assertEqual(len(a),162)
        self.assertEqual(len({x["case_id"] for x in a}),162)
        self.assertEqual(sum(x["retrieved_lexical"] for x in a),90)
        self.assertEqual(sum(x["retrieved_e5"] for x in a),90)

    def test_review_is_blinded_and_all_labels_empty(self):
        cfg,pieces,lookup,engines=self.fixtures()
        a,_,_=m.merge_and_controls(cfg,pieces,lookup,engines)
        forms=m.reviewer_rows(a)
        self.assertEqual(len(forms),len(a))
        for form in forms:
            self.assertEqual(set(form),set(m.REVIEW_FIELDS))
            self.assertTrue(all(form[k]=="" for k in m.EDITABLE_FIELDS))
            self.assertNotIn("e5_score",form)
            self.assertNotIn("retrieved_lexical",form)
            self.assertNotIn("audit_control",form)
        self.assertEqual(set(m.GRADES),set("ABCDU"))
        self.assertIn("No se muestra el motor",m.review_guide("A",10))

    def test_package_zip_hides_scores_and_preserves_same_ids(self):
        cfg,pieces,lookup,engines=self.fixtures()
        a,overlap,controls=m.merge_and_controls(cfg,pieces,lookup,engines)
        with tempfile.TemporaryDirectory() as tmp:
            private=Path(tmp)/"private";download=Path(tmp)/"download"
            packages,mp=m.build_packages(a,private,download)
            self.assertEqual(len(packages),2)
            self.assertTrue(mp.exists())
            orders=[]
            for rev in ("A","B"):
                path=Path(packages[rev]["path"])
                with ZipFile(path) as z:
                    self.assertIsNone(z.testzip())
                    forms=[x for x in z.namelist() if x.endswith(".csv")]
                    self.assertEqual(len(forms),1)
                    rows=list(csv.DictReader(io.StringIO(z.read(forms[0]).decode("utf-8-sig"))))
                    self.assertEqual(len(rows),162)
                    orders.append([x["case_id"] for x in rows])
                    self.assertNotIn("e5_score",rows[0])
                    self.assertEqual(set(rows[0]),set(m.REVIEW_FIELDS))
                    self.assertTrue(all(row["grade"]=="" for row in rows))
            self.assertNotEqual(orders[0],orders[1])
            self.assertEqual(set(orders[0]),set(orders[1]))
            with self.assertRaises(FileExistsError):
                m.build_packages(a,private,download)
            pub=m.public_aggregate(a,overlap,controls,"x"*64,"y"*64,packages)
            self.assertEqual(pub["unique_retrieved_union"],126)
            self.assertEqual(pub["overlap_lexical_and_e5"],54)
            self.assertEqual(pub["control_sample_size"],36)
            self.assertEqual(pub["n_lexical_retrievals"],90)
            self.assertEqual(pub["n_e5_retrievals"],90)
            self.assertEqual(pub["num_verified_links"],0)
            self.assertNotIn("Official source passage",json.dumps(pub))
            self.assertEqual(pub["records_referencing_unverified_ocr"],54)

    def test_formula_injection_guard(self):
        for cell in ("=NOW()","+1+2","-2+3","@SUM(A1)","\t=foo"):
            self.assertTrue(m.safe_excel_cell(cell).startswith("'"))
        self.assertEqual(m.safe_excel_cell("Quality of teaching"),"Quality of teaching")

    def test_csv_refuses_duplicate_or_missing_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"candidates.csv"
            p.write_text("wrong,headers\nA,B\n",encoding="utf8")
            with self.assertRaises(ValueError):
                m.read_csv(p)

    def test_candidate_key_stable_across_engines(self):
        cfg,pieces,lookup,engines=self.fixtures()
        l=engines["lexical"][0]
        e=engines["e5"][0]
        self.assertNotEqual(m.case_key(l),m.case_key(e))
        copy=dict(l)
        copy["retrieval_engine"]="e5"
        self.assertEqual(m.case_key(l),m.case_key(copy))
        self.assertEqual(m.case_id(m.case_key(l)),m.case_id(m.case_key(copy)))

    def test_source_hash_mismatch_prevents_packet_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"results";root.mkdir()
            (root/"pages.jsonl").write_text('{"source_id":"BAD"}\n',encoding="utf8")
            (root/"extraction.json").write_text(json.dumps({"pages_jsonl_sha256":"nope"}))
            audit=Path(tmp)/"report";audit.mkdir()
            (audit/"audit_ocr_v1.5.json").write_text(json.dumps({"merged_pages_jsonl_sha256":"other"}))
            cfg=self.fixtures()[0]
            reg=Path(tmp)/"registry.json"
            reg.write_text(json.dumps(cfg))
            with self.assertRaisesRegex(ValueError,"SHA256"):
                m.validate_inputs(root,reg,audit)
if __name__=="__main__":
    unittest.main()
