import unittest
from pedlab.merge_screening import merge, titlekey, safe


class MasterQueueTests(unittest.TestCase):
    def test_normalize_and_formula_safety(self):
        self.assertEqual(titlekey("Éducation: Pedagogy!"), "education pedagogy")
        self.assertEqual(safe("=1+1"), "'=1+1")

    def test_overlap_and_candidate_versions(self):
        first = [
            {"openalex_id": "W1", "title": "Teacher Training A",
             "type": "article", "reading_priority": "A_review_first",
             "matched_queries": "Q1"},
            {"openalex_id": "W2", "title": "Separate Paper",
             "type": "peer-review", "reading_priority": "C_review_third",
             "matched_queries": "Q1"},
        ]
        second = [
            {"openalex_id": "W1", "title": "Teacher Training A",
             "type": "article", "reading_priority": "B_review_second",
             "matched_queries": "Q2"},
            {"openalex_id": "W3", "title": "Teacher-Training A",
             "type": "article", "reading_priority": "A_review_first",
             "matched_queries": "Q2"},
        ]
        master, groups, overlap = merge([("initial",first), ("targeted",second)])
        self.assertEqual(len(master), 3)
        self.assertEqual(overlap, 1)
        self.assertEqual(len(groups), 1)
        self.assertTrue(all(row["human_screening_status"] == "PENDING" for row in master))
        self.assertEqual(groups[0]["human_version_decision"], "")
        w1 = next(row for row in master if row["openalex_id"] == "W1")
        self.assertIn("Q1", w1["matched_queries"])
        self.assertIn("Q2", w1["matched_queries"])


if __name__ == "__main__":
    unittest.main()
