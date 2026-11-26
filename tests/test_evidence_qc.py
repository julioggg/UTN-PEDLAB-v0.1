import unittest
from pedlab.evidence_qc import summarize
from pedlab.openalex import merge_records

class EvidenceQCTests(unittest.TestCase):
    def test_query_provenance_kept_after_deduplication(self):
        records = [
            {"openalex_id": "https://openalex.org/W1", "matched_queries": ["A"]},
            {"openalex_id": "https://openalex.org/W1", "matched_queries": ["B"]},
            {"openalex_id": "https://openalex.org/W2", "matched_queries": ["A"]},
        ]
        merged = merge_records(records)
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0]["matched_queries"], ["A", "B"])

    def test_aggregates_no_titles(self):
        records = [
            {
                "openalex_id": "W1", "title": "A title", "doi": "10.100/a",
                "publication_year": 2024, "type": "article",
                "matched_queries": ["A", "B"],
                "abstract_inverted_index": {"hello": [0]},
                "open_access": {"is_oa": True},
            },
            {
                "openalex_id": "W2", "title": "Other title", "doi": None,
                "publication_year": 2025, "type": "review",
                "matched_queries": ["B"], "open_access": {"is_oa": False}
            }
        ]
        manifest = {
            "unique_records": 2, "raw_records_before_deduplication": 3,
            "retrieved_utc": "2026-11-25T00:00:00Z", "queries": ["A", "B"],
            "start_date": "2016-01-01", "end_date": "2026-11-25",
            "sha256_jsonl": "hash"
        }
        result = summarize(records, manifest)
        self.assertEqual(result["unique_records"], 2)
        self.assertEqual(result["deduplicated_overlap_count"], 1)
        self.assertEqual(result["with_doi_count"], 1)
        self.assertEqual(result["matched_queries_after_deduplication"]["B"], 2)
        self.assertNotIn("A title", str(result))

    def test_reject_duplicate_ids(self):
        manifest = {
            "unique_records": 2, "raw_records_before_deduplication": 2,
            "retrieved_utc": "2026-11-25T00:00:00Z",
            "queries": ["A"], "start_date": "2016-01-01",
            "end_date": "2026-11-25", "sha256_jsonl": "hash",
        }
        with self.assertRaises(ValueError):
            summarize([{"openalex_id": "W1"}, {"openalex_id": "W1"}], manifest)

if __name__ == "__main__":
    unittest.main()
