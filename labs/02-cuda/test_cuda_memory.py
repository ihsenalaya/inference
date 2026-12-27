"""Contrats hors GPU du laboratoire de gestion de la mémoire."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("memory.py")


class MemoryLab(unittest.TestCase):
    def command(self, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), *args],
                              capture_output=True, text=True, timeout=90)

    def test_strict_bounds(self):
        for args in [["--batch", "1024"], ["--isolated-oom"], ["--allocator-demo"],
                     ["--device", "cuda", "--allocator-demo", "--isolated-oom"]]:
            with self.subTest(args=args):
                self.assertEqual(self.command(*args).returncode, 2)

    @unittest.skipUnless(importlib.util.find_spec("torch"), "PyTorch absent")
    def test_same_loss_and_gradient(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "profil"
            result = self.command("--device", "cpu", "--artifacts", str(folder))
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["cuda_metrics"], "NOT TESTED")
            self.assertGreater((folder / "trace.json").stat().st_size, 0)
            rows = report["runs"]
            self.assertEqual([(r["micro"], r["checkpoint"]) for r in rows],
                             [(32, False), (8, False), (32, True)])
            for row in rows:
                self.assertIsNone(row["memory"])
                for key in ["loss", "last_grad_norm"]:
                    self.assertAlmostEqual(row[key], rows[0][key], delta=1e-6)


if __name__ == "__main__":
    unittest.main()
