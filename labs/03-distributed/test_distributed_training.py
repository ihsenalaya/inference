"""Comparabilité, bornes et vraie reprise DDP sur CPU avec deux processus."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


def module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


train = module("train")
compare = module("compare").compare


class DistributedLab(unittest.TestCase):
    def test_comparability(self):
        a = dict(strategy="single", batch_per_rank=32, world_size=1, global_batch=32,
                 status="PASSED", resumed_from=0, simulated_slow_rank=None, examples_s=100,
                 model="v1", seed=1, steps=4, device="cpu", gpu=None, backend="gloo",
                 torch_version="2.8", loss=1, checkpoint_ms=None)
        b = dict(a, strategy="ddp", batch_per_rank=16, world_size=2, examples_s=160)
        self.assertEqual(compare(a, b)["scaling_efficiency_pct"], 80)
        for override in [dict(batch_per_rank=32, global_batch=64), dict(device="cuda"),
                         dict(examples_s=0), dict(resumed_from=2), dict(simulated_slow_rank=0)]:
            with self.assertRaises(ValueError):
                compare(a, dict(b, **override))

    def test_injection_is_local_cpu_only(self):
        with patch.dict(os.environ, RANK="0", LOCAL_RANK="0", WORLD_SIZE="2", LOCAL_WORLD_SIZE="1"):
            with self.assertRaises(ValueError):
                train.topology(train.parse(["--slow-rank", "1"]))
        with patch.dict(os.environ, RANK="0", LOCAL_RANK="0", WORLD_SIZE="2", LOCAL_WORLD_SIZE="2"):
            with self.assertRaises(ValueError):
                train.topology(train.parse(["--device", "cuda", "--slow-rank", "1"]))

    @unittest.skipUnless(importlib.util.find_spec("torch") and sys.platform == "linux",
                         "PyTorch avec Gloo sur Linux requis")
    def test_restart_matches_uninterrupted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            checkpoint = str(root / "state")
            def launch(name, steps, *extra):
                out = root / (name + ".json")
                cmd = [sys.executable, "-B", "-m", "torch.distributed.run", "--nnodes=1",
                       "--nproc-per-node=2", "--rdzv-backend=c10d", "--rdzv-endpoint=127.0.0.1:0",
                       str(Path(__file__).with_name("train.py")), "--steps", str(steps),
                       "--device", "cpu", "--report", str(out), *extra]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=150,
                                        env=dict(os.environ, GLOO_SOCKET_IFNAME="lo", OMP_NUM_THREADS="1",
                                                 CUDA_VISIBLE_DEVICES="", PYTHONDONTWRITEBYTECODE="1"))
                self.assertEqual(result.returncode, 0, result.stderr[-2500:])
                return json.loads(out.read_text(encoding="utf-8"))

            ref = launch("ref", 4)
            self.assertEqual(set(ref["collectives"]),
                             {"all_gather", "broadcast", "all_reduce", "reduce_scatter"})
            partial = launch("part", 2, "--checkpoint", checkpoint)
            self.assertGreater(partial["checkpoint_ms"], 0)
            resumed = launch("end", 4, "--resume", checkpoint)
            self.assertEqual(resumed["resumed_from"], 2)
            self.assertAlmostEqual(ref["loss"], resumed["loss"], delta=1e-6)


if __name__ == "__main__":
    unittest.main()
