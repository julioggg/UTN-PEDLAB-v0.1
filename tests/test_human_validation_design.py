import csv
import tempfile
import unittest
from pathlib import Path
from pedlab.human_validation_design import (
    STRATA, REVIEW_FIELDS, PUBLIC_FIELDS, select_sample,
    compile_packet, write_csv, digest,
)


class HumanReviewDesignTests(unittest.TestCase):
    def test_deterministic_sampling_and_probabilities(self):
        ranks=[
            {"openalex_id":"https://openalex.org/W"+str(i),
             "chunked_rank":str(i),"was_long_input":"0"}
            for i in range(1,382)
        ]
        a=select_sample(ranks,20261126)
        b=select_sample(list(reversed(ranks)),20261126)
        self.assertEqual(a,b)
        self.assertEqual(len(a),150)
        self.assertEqual(
            [sum(label==name for label,_,_ in a) for name,_,_,_ in STRATA],
            [50,50,50]
        )
        self.assertEqual({int(r["chunked_rank"]) for _,r,_ in a[:50]},set(range(1,51)))
        self.assertAlmostEqual(a[0][2],1.0)
        self.assertTrue(all(0 < prob <= 1 for _,_,prob in a))
        self.assertEqual(len({r["openalex_id"] for _,r,_ in a}),150)

    def test_bad_ranks_refused(self):
        wrong=[
            {"openalex_id":"W"+str(i),"chunked_rank":str(i)}
            for i in range(1,381)
        ]
        with self.assertRaises(ValueError):
            select_sample(wrong,1)

    def test_blinded_forms_have_empty_human_fields(self):
        r=[{"openalex_id":"W1","chunked_rank":"1","was_long_input":"0",
            "title":"University study"}]
        m=[{"openalex_id":"W1","title":"University study","doi":"doi:abc",
            "type":"article","publication_year":"2023",
            "possible_title_version_group":""}]
        raw=[{"openalex_id":"W1","abstract_inverted_index":
              {"university":[0],"faculty":[1],"mentoring":[2]}}]
        public, private=compile_packet(r,m,[("high_1_50",r[0],1)],raw)
        self.assertEqual(len(public),1)
        self.assertEqual(len(private),1)
        self.assertNotIn("abstract_text_public_metadata",public[0])
        self.assertEqual(private[0]["abstract_text_public_metadata"],"university faculty mentoring")
        self.assertNotIn("chunked_rank",private[0])
        self.assertNotIn("faculty_development",private[0])
        for name in ("eligibility_decision","eligibility_reason_code",
                     "empirical_intervention_comparator","reviewer_notes"):
            self.assertEqual(private[0][name],"")
        self.assertNotIn("eligibility_decision",public[0])

    def test_csv_writes_header(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"q.csv"
            write_csv(path,("a","b"),[{"a":"1","b":"2"}])
            self.assertTrue(path.exists())
            with path.open(newline="",encoding="utf-8") as f:
                self.assertEqual(next(csv.DictReader(f)),{"a":"1","b":"2"})
            self.assertEqual(len(digest(path.read_bytes())),64)

if __name__=="__main__":
    unittest.main()
