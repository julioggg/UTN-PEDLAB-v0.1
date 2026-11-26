import json
import tempfile
import unittest
from pathlib import Path

from pedlab.public_utn_alignment_v12 import (
    read_registry, page_chunks, words, lexical_scores, make_queue,
    relation_time, report_aggregates, collect
)
from unittest.mock import patch

class PublicUTNAlignmentTests(unittest.TestCase):
    def config(self):
        return {
            "cutoff_date":"2026-11-26",
            "sources":[
                {"id":"MODEL2026","url":"https://legislacion.utn.edu.ec/path.pdf",
                 "reference_year":2026,"roles":["priority"]},
                {"id":"REPORT2025","url":"https://www.utn.edu.ec/foo.pdf",
                 "reference_year":2025,"roles":["reported_action","observed_indicator"]},
                {"id":"REPORT2024","url":"https://transparencia.utn.edu.ec/bar.pdf",
                 "reference_year":2024,"roles":["reported_action","observed_indicator"]},
            ],
            "priorities":[
                {"id":"P1","name":"Active learning","adopted_year":2026,
                 "query":"metodologías activas aprendizaje docentes"},
                {"id":"P2","name":"Training","adopted_year":2025,
                 "query":"capacitación docente"}
            ]
        }

    def test_registry_rejects_non_utn_domains(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"reg.json"
            data=self.config()
            path.write_text(json.dumps(data))
            self.assertEqual(len(read_registry(path)["sources"]),3)
            data["sources"][1]["url"]="https://evil.example.com/x.pdf"
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError): read_registry(path)

    def test_chunks_cover_all_words(self):
        text=" ".join("word%d"%i for i in range(243))
        blocks=page_chunks(text,110,16)
        self.assertGreaterEqual(len(blocks),3)
        self.assertEqual(blocks[0][1],0)
        self.assertEqual(blocks[-1][0].split()[-1],"word242")

    def test_time_gates_pre_2026_model_actions(self):
        p=self.config()["priorities"][0]
        self.assertIn("historical_pre_adoption",relation_time(p,2025))
        self.assertNotIn("historical_pre_adoption",relation_time(p,2026))

    def test_retrieval_never_claims_verified_links(self):
        cfg=self.config()
        pieces=[
          {"source_id":"MODEL2026","year":2026,"roles":["priority"],
           "page":1,"word_offset":0,"text":"metodologías activas de aprendizaje"},
          {"source_id":"REPORT2025","year":2025,"roles":["reported_action","observed_indicator"],
           "page":22,"word_offset":25,
           "text":"capacitación docente metodologías activas aprendizaje 114 talleres"},
          {"source_id":"REPORT2024","year":2024,"roles":["reported_action","observed_indicator"],
           "page":12,"word_offset":25,
           "text":"recursos financieros generales y demás contenidos"},
        ]
        scores=lexical_scores([p["query"] for p in cfg["priorities"]],
                             [p["text"] for p in pieces])
        q=make_queue(cfg,pieces,scores,"lexical",k=2)
        self.assertTrue(q)
        self.assertTrue(all(x["decision_status"]=="PENDING_HUMAN_VALIDATION" for x in q))
        self.assertTrue(all(x["human_rater_A"]=="" and x["human_rater_B"]=="" for x in q))
        self.assertTrue(any("historical_pre_adoption" in x["temporal_interpretation"] for x in q))
        stats=[{"id":s["id"],"state":"ok","pages":2,"chunks":1} for s in cfg["sources"]]
        with tempfile.TemporaryDirectory() as tmp:
            with patch("pedlab.public_utn_alignment_v12.REGISTRY",Path(tmp)/"stub.json"):
                Path(tmp,"stub.json").write_text("{}")
                r=report_aggregates(cfg,pieces,stats,q,"lexical",root=Path(tmp)/"private",
                                    report=Path(tmp)/"report")
                self.assertEqual(r["verified_pairs"],0)
                self.assertEqual(r["measured_classroom_quality_effects"],0)
                self.assertFalse(r["privacy"]["pdfs_or_page_text_published"])
                serialized=Path(tmp,"report","audit_lexical.json").read_text()
                self.assertNotIn("114 talleres",serialized)
                self.assertNotIn("methodologías activas de aprendizaje",serialized)

    def test_pdf_collection_accepts_only_pdf_signature(self):
        cfg=self.config()
        with tempfile.TemporaryDirectory() as d:
            cfgpath=Path(d)/"config.json"; cfgpath.write_text(json.dumps(cfg))
            with patch("pedlab.public_utn_alignment_v12.pull_pdf",
                       side_effect=lambda src:b"%PDF-1.6\n"+src["id"].encode()):
                result=collect(cfgpath,Path(d)/"out")
            self.assertEqual(len(result["sources"]),3)
            self.assertTrue(all(x["status"]=="downloaded" for x in result["sources"]))
            self.assertTrue((Path(d)/"out/pdf/MODEL2026.pdf").exists())

if __name__=="__main__":
    unittest.main()
