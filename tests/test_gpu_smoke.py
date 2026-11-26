import unittest
from pedlab.gpu_smoke import run_cuda_test

class GPUSmokeTests(unittest.TestCase):
    def test_reject_no_job(self):
        state = {"slurm_job_present": False, "packages": {"torch": False}}
        self.assertEqual(run_cuda_test(state), 2)
        self.assertEqual(state["result"], "fail_missing_slurm_allocation")

    def test_reject_no_torch(self):
        state = {"slurm_job_present": True, "packages": {"torch": False}}
        self.assertEqual(run_cuda_test(state), 3)
        self.assertEqual(state["result"], "fail_missing_pytorch")
