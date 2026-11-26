import unittest
from pathlib import Path

class GPUEnvironmentScripts(unittest.TestCase):
    def test_install_guarded_by_explicit_mode(self):
        script = Path("hpc/12_prepare_gpu_env.sh").read_text()
        self.assertIn('MODE="check"', script)
        self.assertIn('"$MODE" == "check"', script)
        self.assertIn("python3 -m venv", script)
        self.assertNotIn("pip install --user", script)
        self.assertNotIn("sudo", script)
        self.assertIn("torch==2.5.1", script)
        self.assertIn("https://download.pytorch.org/whl/cu121", script)
        self.assertIn("torch==2.5.1+cu121", script)
        self.assertIn("--index-url https://pypi.org/simple", script)
        self.assertIn("--extra-index-url https://download.pytorch.org/whl/cu121", script)
        self.assertIn("flit-core>=3.11,<4", script)
        self.assertIn('"$PY" -m pip check', script)
        self.assertNotIn("--index-url https://download.pytorch.org/whl/cu121", script.replace("--extra-index-url https://download.pytorch.org/whl/cu121", ""))
    def test_semantic_requires_cuda_smoke(self):
        script = Path("hpc/13_run_semantic_gpu_env.sh").read_text()
        self.assertLess(script.index("-m pedlab.gpu_smoke"),script.index("-m pedlab.semantic_gpu"))
        self.assertIn("data/raw/openalex_targeted_v0.2.jsonl",script)
if __name__ == "__main__":
    unittest.main()
