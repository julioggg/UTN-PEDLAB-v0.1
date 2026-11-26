import unittest
from pedlab.semantic_gpu import CONCEPTS, metadata_text

class SemanticGPUTests(unittest.TestCase):
    def test_abstract_inverted_index(self):
        row = {"title": "Example", "abstract_inverted_index": {"faculty": [0], "training": [1]}}
        self.assertEqual(metadata_text(row), "passage: Example faculty training")
    def test_title_only(self):
        self.assertEqual(metadata_text({"title": "Test"}), "passage: Test")
    def test_concepts_present(self):
        self.assertGreaterEqual(len(CONCEPTS), 4)
        self.assertIn("student_only", CONCEPTS)
if __name__ == "__main__":
    unittest.main()
