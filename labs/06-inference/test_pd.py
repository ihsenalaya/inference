"""Tests CPU du Job. Les jetons sont des fixtures, jamais une mesure GPU."""
import ast
import json
from pathlib import Path
import runpy
import sys
import types
import unittest
from unittest.mock import patch


LAB = runpy.run_path(str(Path(__file__).with_name("pd.py")))


class PrefillTests(unittest.TestCase):
    def test_isolation(self):
        rendered = LAB["render"]()
        job = rendered["spec"]
        self.assertTrue(job["suspend"])
        self.assertEqual(job["backoffLimit"], 0)
        self.assertLessEqual(job["activeDeadlineSeconds"], 1200)
        pod = job["template"]["spec"]
        self.assertFalse(pod["automountServiceAccountToken"])
        app = pod["containers"][0]
        self.assertTrue(app["image"].startswith("example.invalid/"))
        self.assertEqual(app["resources"]["limits"]["nvidia.com/gpu"], "2")
        self.assertTrue(pod["volumes"][0]["persistentVolumeClaim"]["readOnly"])
        self.assertIn({"name": "HF_HUB_OFFLINE", "value": "1"}, app["env"])
        for bad in ["unepage:latest", "vllm@sha256:abc"]:
            with self.assertRaises(ValueError):
                LAB["render"](image=bad)
        with self.assertRaises(ValueError):
            LAB["render"](pvc="../model")

    def test_embedded_worker(self):
        # Le bootstrap embarque un seul fichier, sans import GPU à la lecture.
        pod = LAB["render"]()["spec"]["template"]["spec"]
        tree = ast.parse(pod["containers"][0]["command"][-1])
        code = next(n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call)
                    and getattr(n.func, "attr", "") == "write_text")
        scope = {"__name__": "test_only"}
        exec(compile(code, "<pd>", "exec"), scope)
        self.assertEqual(scope["VERSION"], "0.20.0")
        recorded, rows = [], {}

        class FakeLLM:
            def __init__(self, **options):
                self.options = options

            def generate(self, prompts, params, use_tqdm):
                recorded.append((self.options, prompts[0]["prompt_token_ids"], params["max_tokens"]))
                output = types.SimpleNamespace(token_ids=list(range(params["max_tokens"])))
                return [types.SimpleNamespace(outputs=[output], num_cached_tokens=0)]

        module = types.SimpleNamespace(LLM=FakeLLM, SamplingParams=dict)
        mods = {"vllm": module, "vllm.config": types.SimpleNamespace(KVTransferConfig=dict)}
        with patch.dict(sys.modules, mods), patch.object(Path, "write_text", autospec=True,
                         side_effect=lambda p, v: rows.update({p.name: json.loads(v)})), \
                patch.object(Path, "read_text", return_value='{"tokens": [42]}'):
            for stage in ("base", "prefill", "decode"):
                scope["worker"](stage)
        self.assertEqual([x[2] for x in recorded], [9, 1, 8])
        self.assertNotIn("kv_transfer_config", recorded[0][0])
        self.assertEqual(recorded[1][0], recorded[2][0])
        self.assertEqual(recorded[1][0]["kv_transfer_config"]["kv_connector"], "ExampleConnector")
        self.assertEqual(recorded[2][1], recorded[1][1] + [42])
        self.assertEqual(len(recorded[1][1]), 65)
        self.assertEqual(len(rows), 3)

    def test_bounded_profile(self):
        cfg = {"model_type": "llama", "vocab_size": 1024, "hidden_size": 1024,
               "num_hidden_layers": 8, "max_position_embeddings": 256}
        LAB["check_model"](cfg)
        for override in [{"model_type": "other"}, {"quantization_config": {"type": "x"}},
                         {"num_hidden_layers": 200}, {"sliding_window": 256}]:
            with self.assertRaises(ValueError):
                LAB["check_model"]({**cfg, **override})

    def test_no_silent_fallback(self):
        outputs = [{"tokens": list(range(9)), "cached": 0, "ms": 10},
                   {"tokens": [0], "cached": 0, "ms": 5},
                   {"tokens": list(range(1, 9)), "cached": 64, "ms": 8}]
        self.assertEqual(LAB["verdict"](outputs, 1000)["status"], "PASSED")
        with self.assertRaises(ValueError):
            LAB["verdict"](outputs, 0)
        outputs[2]["cached"] = 0
        with self.assertRaises(ValueError):
            LAB["verdict"](outputs, 1000)
        outputs[2].update(cached=64, tokens=list(range(2, 10)))
        with self.assertRaises(ValueError):
            LAB["verdict"](outputs, 1000)
