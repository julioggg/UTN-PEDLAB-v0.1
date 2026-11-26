import unittest
from pedlab.prepare_evidence_extraction import (
    build_rows, GROUPS, FIELDS_COMMON, IMPACT_EDITABLE,
)


class EvidenceExtractionV08Tests(unittest.TestCase):
    def fake_source(self):
        counts=[
            ("include_impact_candidate",28),
            ("include_context_candidate",62),
            ("uncertain",22),
            ("exclude",38),
        ]
        adjudicated=[]
        sample=[]
        reviewer=[]
        i=0
        for label,n in counts:
            for j in range(n):
                i+=1
                ident=f"https://openalex.org/W{i}"
                stratum=("high_1_50" if i<=50 else "middle_51_200" if i<=100 else "lower_201_381")
                sample.append({"openalex_id":ident,"e5_rank":str(i),"stratum":stratum})
                adjudicated.append({
                    "openalex_id":ident,"e5_rank":str(i),"stratum":stratum,
                    "decision_final":label,"selected_adjudication_source":"source A/B",
                })
                reviewer.append({
                    "openalex_id":ident,"doi":"https://doi.org/10.0000/test",
                    "title":"Mentoring of university faculty",
                    "publication_year":"2021","type":"article",
                    "abstract_availability":"indexed_openalex",
                    "abstract_text_public_metadata":"Pedagogical mentoring of academic staff.",
                })
        return adjudicated,reviewer,sample

    def test_all_groups_correct_and_editables_empty(self):
        source,reviewer,sample=self.fake_source()
        groups=build_rows(source,reviewer,sample)
        self.assertEqual({k:len(v) for k,v in groups.items()},
                         {"include_impact_candidate":28,"include_context_candidate":62,
                          "uncertain":22})
        self.assertEqual(len(GROUPS["include_impact_candidate"][1]),len(IMPACT_EDITABLE))
        for label,records in groups.items():
            for record in records:
                self.assertTrue(all(field in record for field in FIELDS_COMMON))
                self.assertTrue(all(record[field]=="" for field in GROUPS[label][1]))
                self.assertEqual(record["preliminary_consolidated_label"],label)
                self.assertNotIn("effect_value_verified",record)

    def test_refuse_unmatched_id_and_sample_rank(self):
        source,reviewer,sample=self.fake_source()
        sample[0]["e5_rank"]="999"
        with self.assertRaises(ValueError):
            build_rows(source,reviewer,sample)
        source,reviewer,sample=self.fake_source()
        reviewer[0]["openalex_id"]="W_UNMATCHED"
        with self.assertRaises(ValueError):
            build_rows(source,reviewer,sample)

if __name__=="__main__":
    unittest.main()
