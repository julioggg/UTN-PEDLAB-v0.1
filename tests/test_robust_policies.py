import copy
import json
import random
import unittest
from pathlib import Path
from pedlab import robust_policies as r

class RobustTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = json.loads(Path("configs/pilot.json").read_text(encoding="utf-8"))
        cls.base["institution"]["instructors"] = 35

    def test_latin_hypercube_bounds_and_seed(self):
        scenarios = r.latin_hypercube(12, 4)
        self.assertEqual(scenarios, r.latin_hypercube(12, 4))
        for s in scenarios:
            for key, (lo, hi) in r.DIMS.items():
                self.assertGreaterEqual(s[key], lo)
                self.assertLessEqual(s[key], hi)

    def test_determinism(self):
        cfg = r.scenario_config(self.base, r.latin_hypercube(1, 17)[0])
        self.assertEqual(r.simulate_replicate(cfg, 42), r.simulate_replicate(cfg, 42))

    def test_capacity_constraints(self):
        cfg = r.scenario_config(self.base, r.latin_hypercube(1, 3)[0])
        result = r.simulate_replicate(cfg, 77)
        for m in result.values():
            self.assertLessEqual(m["cost_usd"], cfg["institution"]["budget_usd"] + 1e-6)
            self.assertLessEqual(m["mentor_hours"], cfg["institution"]["mentor_hours_available"] + 1e-6)
            self.assertLessEqual(m["curriculum_hours"], cfg["institution"]["curriculum_hours_available"] + 1e-6)

    def test_no_true_need_leakage_into_allocation(self):
        cfg = r.scenario_config(self.base, r.latin_hypercube(1, 19)[0])
        pop = r.make_population(cfg, random.Random(888))
        noisy = [0.25 + (i % 7) / 15 for i in range(len(pop))]
        changed = copy.deepcopy(pop)
        for p in changed:
            p["need"] = 1 - p["need"]
            p["syllabus_need"] = 1 - p["syllabus_need"]
        for policy in r.POLICIES:
            self.assertEqual(
                r.allocate(pop, cfg, policy, noisy, noisy, noisy, 9),
                r.allocate(changed, cfg, policy, noisy, noisy, noisy, 9)
            )

    def test_scenario_worker_deterministic(self):
        scenario = r.latin_hypercube(1, 4)[0]
        job = (self.base, scenario, 2, 123)
        self.assertEqual(r.scenario_worker(job), r.scenario_worker(job))

if __name__ == "__main__":
    unittest.main()
