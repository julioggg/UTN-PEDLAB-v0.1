import unittest
from pedlab.import_adjudication import (
    STRATA, kappa_and_confusion, stratified_rates, produce_report, ALLOWED_LABELS,
)

class AdjudicationReportTests(unittest.TestCase):
    @staticmethod
    def cases():
        rows=[]
        labels=[
            "include_context_candidate","include_impact_candidate",
            "exclude","uncertain"
        ]
        seq=0
        for stratum,(_,n) in STRATA.items():
            for _ in range(n):
                label=labels[seq%4]
                rows.append({
                    "openalex_id":f"https://openalex.org/W{seq+1}",
                    "stratum":stratum,
                    "e5_rank":str(seq+1),
                    "decision_a":label,
                    "decision_b":label if seq%5 else "exclude",
                    "decision_final":label,
                    "conflict_between_books":"Sí" if seq in (3,12) else "No",
                })
                seq+=1
        return rows

    def test_agreement_is_bounded(self):
        rows=self.cases()
        got=kappa_and_confusion(rows)
        self.assertEqual(got["n"],150)
        self.assertEqual(got["exact_matches"]+got["discrepancies"],150)
        self.assertLessEqual(got["observed_agreement"],1)
        self.assertGreaterEqual(got["cohen_kappa_nominal"],-1)
        self.assertLessEqual(got["cohen_kappa_nominal"],1)
        self.assertEqual(set(got["categories"]),ALLOWED_LABELS)

    def test_design_weighted_proportions(self):
        rates=stratified_rates(self.cases())
        keys=[
            "estimated_share_impact_candidate",
            "estimated_share_context_candidate",
            "estimated_share_excluded",
            "estimated_share_uncertain",
        ]
        self.assertAlmostEqual(sum(rates[k] for k in keys),1,places=5)
        self.assertLessEqual(
            rates["estimated_relevant_lower_uncertain_as_not_relevant"],
            rates["estimated_relevant_upper_uncertain_as_relevant"],
        )

    def test_report_is_aggregate_only(self):
        rows=self.cases()
        report=produce_report(
            rows,
            {"source_sha256":{"PEDLAB_labels_adjudicados_150_PRIVATE.csv":"f"*64}},
            "a"*64,"b"*64
        )
        self.assertEqual(report["n_sample"],150)
        self.assertEqual(sum(report["top50_classification_counts"].values()),50)
        self.assertFalse(report["data_protection"]["row_level_labels_exported"])
        text=str(report)
        self.assertNotIn("https://openalex.org/W",text)

if __name__=="__main__":
    unittest.main()
