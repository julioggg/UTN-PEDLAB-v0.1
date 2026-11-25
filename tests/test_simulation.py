import json
import random
import unittest
from pathlib import Path
from pedlab.simulation import POLICIES, allocate, make_population, run, summarize

class SimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads(Path("configs/pilot.json").read_text(encoding="utf-8"))
        cls.cfg["simulation"]["replicates"] = 3
        cls.cfg["institution"]["instructors"] = 50

    def test_same_seed_same_results(self):
        self.assertEqual(run(self.cfg), run(self.cfg))

    def test_cost_capacity_constraints(self):
        pop = make_population(self.cfg, random.Random(42))
        for i, policy in enumerate(POLICIES):
            assignments, spent, mh, ch = allocate(pop, self.cfg, policy, random.Random(400 + i))
            self.assertLessEqual(spent, self.cfg["institution"]["budget_usd"] + 1e-6)
            self.assertLessEqual(mh, self.cfg["institution"]["mentor_hours_available"] + 1e-6)
            self.assertLessEqual(ch, self.cfg["institution"]["curriculum_hours_available"] + 1e-6)
            self.assertEqual(len(assignments), len(pop))

    def test_all_policies_present_and_status_quo_zero(self):
        rows = run(self.cfg)
        self.assertEqual(set(r["policy"] for r in rows), set(POLICIES))
        summary = summarize(rows)
        self.assertEqual(len(summary), 5)
        p0 = next(r for r in summary if r["policy"] == "P0_status_quo")
        self.assertEqual(p0["illustrative_benefit_index_mean"], 0.0)

if __name__ == "__main__":
    unittest.main()
