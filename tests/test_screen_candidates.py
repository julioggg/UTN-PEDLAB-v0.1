import unittest
from pedlab.screen_candidates import abstract_local, make_queue, safe_cell


class QueueTests(unittest.TestCase):
    def test_abstract_in_memory(self):
        self.assertEqual(abstract_local({"mentor": [1], "faculty": [0]}), "faculty mentor")

    def test_all_records_stay_pending(self):
        works = [
            {"openalex_id": "W1", "title": "Faculty development evaluation",
             "doi": "https://doi.org/10.1/1", "publication_year": 2023,
             "abstract_inverted_index": {"mentoring": [0]}, "matched_queries": ["Q1"]},
            {"openalex_id": "W2", "title": "Unrelated work",
             "publication_year": 2021, "matched_queries": ["Q2"]},
        ]
        rows = make_queue(works)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["human_screening_decision"] == "" for r in rows))
        self.assertTrue(all("abstract_inverted_index" not in r for r in rows))

    def test_bad_ids_rejected(self):
        with self.assertRaises(ValueError):
            make_queue([{"openalex_id": "W1"}, {"openalex_id": "W1"}])

    def test_csv_formula_protected(self):
        self.assertEqual(safe_cell("=1+1"), "'=1+1")
        self.assertEqual(safe_cell("a\nb"), "a b")


if __name__ == "__main__":
    unittest.main()
