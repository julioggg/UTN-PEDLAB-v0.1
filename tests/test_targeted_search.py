import unittest
from pedlab.targeted_search import duplicate_indicators, normalize_title, validate_spec


class TargetedSearchTests(unittest.TestCase):
    def test_query_spec(self):
        base = {
            "search_field": "search.title_and_abstract",
            "start_date": "2016-01-01", "end_date": "2026-11-25",
            "per_page": 50, "pages_per_query": 1,
            "queries": [{"id": "a", "query": "(\"faculty development\" AND university)"}],
        }
        self.assertEqual(validate_spec(base), base)
        with self.assertRaises(ValueError):
            validate_spec({**base, "queries": [{"id": "a", "query": "x"},
                                               {"id": "a", "query": "y"}]})

    def test_dedup_detected_not_removed(self):
        w = [
            {"openalex_id": "W1", "doi": "https://doi.org/10.1/abc",
             "title": "Peer Observation: A Review"},
            {"openalex_id": "W2", "doi": "https://doi.org/10.1/def",
             "title": "Peer observation - a review"},
        ]
        groups = duplicate_indicators(w)
        self.assertEqual(groups["duplicate_title_group_count"], 1)
        self.assertEqual(groups["duplicate_doi_group_count"], 0)
        self.assertEqual(len(w), 2)

    def test_title_normalization(self):
        self.assertEqual(normalize_title("A:  Lab?"), "a lab")


if __name__ == "__main__":
    unittest.main()
