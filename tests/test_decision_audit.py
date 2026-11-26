import unittest
from pedlab.decision_audit import dominates, nondominated_codes, analyze, quantile, pearson

class DecisionAuditTests(unittest.TestCase):
    def test_pareto_direction(self):
        a = (0.3,0.9,100.0,0.0)
        b = (0.2,0.8,120.0,0.1)
        self.assertTrue(dominates(a,b))
        self.assertFalse(dominates(b,a))
        # Explicit tradeoff: no domination
        self.assertFalse(dominates((0.3,0.5,100,0.1),(0.2,0.9,100,0.1)))

    def test_p0_baseline_and_cost_tradeoff(self):
        row={}
        for k,(ben,coverage,cost,gap) in {
            "P0":(0,0,0,0),"P1":(.1,1,100,0),
            "P2":(.1,.5,90,.2),"P3":(.2,.5,110,.2),
            "P4":(.19,.5,115,.2)
        }.items():
            row[k+"_benefit_index"]=str(ben)
            row[k+"_covered"]=str(coverage)
            row[k+"_cost_usd"]=str(cost)
            row[k+"_coverage_context_gap"]=str(gap)
        front=nondominated_codes(row)
        self.assertIn("P0",front)
        self.assertNotIn("P4",front)
        self.assertIn("P1",front)

    def test_statistics(self):
        self.assertEqual(quantile([1,2,3,4,5],0.5),3)
        self.assertAlmostEqual(pearson([1,2,3],[3,5,7]),1.0)

    def test_four_quartiles_and_all_winners_accounted(self):
        rows=[]
        for i in range(8):
            row={
                "scenario_id":str(i), "budget_mult":str((i+1)/10),
                "highest_mean_policy":"P1_general_workshop" if i<4 else "P4_reassessed_lab",
                "P3_minus_P1_paired":str(.1*i),
                "P3_minus_P4_paired":str(-.01*i),
            }
            for k in ("budget_mult","mentor_hours_mult","curriculum_hours_mult",
                      "diagnostic_noise_sd","syllabus_diagnostic_noise_sd",
                      "workshop_effect_mult","mentoring_effect_mult","redesign_effect_mult"):
                row.setdefault(k,str(i+.01))
            for p in ("P0","P1","P2","P3","P4"):
                row.update({p+"_benefit_index":".01",
                            p+"_covered":".5",p+"_cost_usd":"100",
                            p+"_coverage_context_gap":".1"})
            rows.append(row)
        summary=analyze(rows)
        self.assertEqual(summary["scenario_count"],8)
        self.assertEqual(len(summary["budget_quartiles"]),4)
        self.assertEqual(sum(q["n_scenarios"] for q in summary["budget_quartiles"]),8)
        self.assertEqual(sum(summary["win_count_benefit_only"].values()),8)

if __name__ == "__main__":
    unittest.main()
