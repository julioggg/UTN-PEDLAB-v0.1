import unittest
from pedlab.export_robust import FIELDS
from pedlab.robust_policies import POLICIES

class RobustExportTests(unittest.TestCase):
    def test_allowlist(self):
        self.assertIn("scenario_id", FIELDS)
        self.assertIn("P3_minus_P4_paired", FIELDS)
        self.assertNotIn("teacher_id", FIELDS)
        self.assertNotIn("email", FIELDS)
        self.assertEqual(len(FIELDS), len(set(FIELDS)))

    def test_policy_columns(self):
        self.assertEqual(
            sum(k.endswith("_benefit_index") for k in FIELDS),
            len(POLICIES)
        )

if __name__ == "__main__":
    unittest.main()
