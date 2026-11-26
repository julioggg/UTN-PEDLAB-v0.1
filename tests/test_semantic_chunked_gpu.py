import unittest
from pedlab.semantic_chunked_gpu import chunks_for_record, compare_ranks
from pedlab.semantic_gpu import metadata_text

class FakeTokenizer:
    def encode(self, text, add_special_tokens=True):
        tokens = text.split()
        return (["[CLS]"] + tokens + ["[SEP]"]) if add_special_tokens else tokens
    def decode(self, tokens, skip_special_tokens=True, clean_up_tokenization_spaces=False):
        return " ".join(tokens)
    def num_special_tokens_to_add(self, pair=False):
        return 2

class ChunkedSemanticTests(unittest.TestCase):
    def test_short_unchanged(self):
        w = {"title": "University faculty development",
             "abstract_inverted_index": {"mentoring":[0],"improves":[1],"practice":[2]}}
        parts, info = chunks_for_record(w,FakeTokenizer(),512)
        self.assertEqual(parts,[metadata_text(w)])
        self.assertEqual(info["chunk_count"],1)
        self.assertEqual(info["abstract_tokens_uncovered"],0)

    def test_long_covers_all_without_truncation(self):
        w = {"title":"Faculty mentoring",
             "abstract_inverted_index": {("word"+str(i)):[i] for i in range(140)}}
        parts,info = chunks_for_record(w, FakeTokenizer(),128,overlap=12)
        self.assertGreater(len(parts),1)
        self.assertEqual(info["abstract_tokens_uncovered"],0)
        self.assertTrue(all(len(FakeTokenizer().encode(p))<=128 for p in parts))
        self.assertEqual(info["chunk_count"],len(parts))
        self.assertTrue(all(p.startswith("passage: Faculty mentoring ") for p in parts))

    def test_long_title_without_abstract_flags_error(self):
        w={"title":" ".join(["x"]*140),"abstract_inverted_index":None}
        with self.assertRaises(ValueError):
            chunks_for_record(w,FakeTokenizer(),64)

    def test_rank_overlap(self):
        ids=["A","B","C"]
        old={"A":{"faculty_development":"0.9"},"B":{"faculty_development":"0.8"},
             "C":{"faculty_development":"0.1"}}
        new={"A":{"faculty_development":"0.1"},"B":{"faculty_development":"0.9"},
             "C":{"faculty_development":"0.8"}}
        comparison,old_rank,new_rank=compare_ranks(old,new,ids)
        self.assertEqual(comparison["top_10_overlap"],3)
        self.assertEqual(old_rank["A"],1)
        self.assertEqual(new_rank["B"],1)

if __name__=="__main__":
    unittest.main()
