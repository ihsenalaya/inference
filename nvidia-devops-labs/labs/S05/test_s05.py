import json
import runpy
import tempfile
import unittest
from pathlib import Path

exp = runpy.run_path(str(Path(__file__).with_name("experience.py")))


class CheckpointTests(unittest.TestCase):
    def test_three_paired_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = exp["run"](Path(tmp))
            rows = report["observations"]
            self.assertEqual(len(rows), 12)
            self.assertTrue(all(x["equivalent"] for x in rows))
            self.assertEqual([x["repeated_examples"] for x in rows], [0,16,16]*4)
            self.assertEqual([x["post_restart_peak"] for x in rows], [16,16,4]*4)
            self.assertTrue(all(x["final_mse"] < x["trace"][0]["mse"] for x in rows))

    def test_invalid_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "incomplete.json"
            for bad in [{}, dict(seed=1, step=6, cursor=92, schema="linear-v1", weight=1.0, velocity=0.0),
                        dict(seed=1, step=6, cursor=96, schema="linear-v1", weight=float("nan"), velocity=0.0)]:
                file.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaises(ValueError):
                    exp["load_state"](file, 1)

    def test_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            exp["train"](Path(tmp), 1, "reprise4")
            with self.assertRaises(FileExistsError):
                exp["train"](Path(tmp), 1, "reprise4")

    def test_incomplete_batch(self):
        for size in (0, 3, 5, True, 32):
            with self.assertRaises(ValueError):
                exp["step"]({}, [], size)
