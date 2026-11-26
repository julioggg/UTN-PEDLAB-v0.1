import unittest
from pedlab.verify_primary_pdf_sources_v10 import verify_numeric_outcomes,build_summary

class PrimaryPDFVerificationTests(unittest.TestCase):
 def rows(self):
  base={"standard_error_of_change":"NOT AVAILABLE","causal_effect_certified":"NO"}
  return [
    dict(base,study_id="A",mean_experimental_pre="5.06",mean_experimental_post="5.62",
      mean_control_pre="",mean_control_post="",experimental_change_post_minus_pre="0.56",
      difference_of_changes_descriptive=""),
    dict(base,study_id="B",mean_experimental_pre="12.92857143",
      mean_experimental_post="15.35714286",mean_control_pre="13.33333333",
      mean_control_post="13.28571429",experimental_change_post_minus_pre="2.428571",
      difference_of_changes_descriptive="2.476190"),
    dict(base,study_id="B",mean_experimental_pre="42.54761905",
      mean_experimental_post="54.42857143",mean_control_pre="40.95238095",
      mean_control_post="41.11904762",experimental_change_post_minus_pre="11.880952",
      difference_of_changes_descriptive="11.714286"),
    dict(base,study_id="C",mean_experimental_pre="",mean_experimental_post="",
      mean_control_pre="",mean_control_post="",experimental_change_post_minus_pre="",
      difference_of_changes_descriptive=""),
   ]

 def test_descriptive_arithmetic_and_counts(self):
  c=verify_numeric_outcomes(self.rows())
  self.assertEqual(c,{"pre_post_only_outcomes":1,
                      "two_group_descriptive_changes":2,
                      "outcomes_without_numeric_contrast":1,
                      "certified_causal_effects":0})
 def test_bad_contrast_is_rejected(self):
  d=self.rows()
  d[1]["difference_of_changes_descriptive"]="7.0"
  with self.assertRaises(ValueError):
   verify_numeric_outcomes(d)

 def test_causal_claim_rejected(self):
  d=self.rows()
  d[0]["causal_effect_certified"]="YES"
  with self.assertRaises(ValueError):
   verify_numeric_outcomes(d)

 def test_public_report_has_only_aggregate_scientific_counts(self):
  summary=build_summary(verify_numeric_outcomes(self.rows()),"a"*64)
  self.assertEqual(summary["n_accepted_causal_policy_coefficients"],0)
  self.assertFalse(summary["primary_source_files_published"])
  self.assertNotIn("NOBEN2021",str(summary))
  self.assertNotIn("https://doi.org/",str(summary))
if __name__=="__main__": unittest.main()
