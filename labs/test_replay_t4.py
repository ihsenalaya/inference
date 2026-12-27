"""Vérification de la capture et essai de la sonde sans Azure ni processus kubectl."""
import base64
from contextlib import contextmanager
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch


def module(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, Path(__file__).parent / path)
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    return source


replay = module("replay_t4.py")
probe = module("06-inference/probe_t4.py")
STREAM = (b'data: {"choices":[{"delta":{"role":"assistant"}}]}\n\n'
          b'data: {"choices":[{"delta":{"content":"Un fragment"}}]}\n'
          b'data: {"usage":{"completion_tokens":2},"choices":[]}\n'
          b'data: [DONE]\n')


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.data = replay.load()

    def test_archive(self):
        result = replay.analyze(self.data)
        self.assertEqual(result["ready_both_s"], 802)
        self.assertEqual([o["placement_to_ready_s"] for o in result["pods"]], [190, 190])
        self.assertEqual([o["final_counter"] for o in result["pods"]], [3, 2])
        self.assertEqual(result["streams"], 5)
        self.assertIsNone(result["xid"])
        self.assertEqual(result["stop_check_s"], 118)

    def test_offline_browser_matches(self):
        self.assertEqual(replay.BROWSER.read_text(encoding="utf-8"), replay.javascript(self.data))
        self.assertEqual(self.data["exercise"]["prompt"], probe.PROMPT)

    def test_negative_cases(self):
        for path, key, wrong in [
            (("shutdown",), "gpu_instances", 1),
            (("direct", 0), "after", 1),
            (("gateway",), "done", False),
            (("direct", 0, "requests", 0), "ttft_s", 500),
            (("dcgm", 0), "pods", []),
            (("prom", "requests", 0), "v", 8),
            (("direct", 1), "node", self.data["direct"][0]["node"]),
            (("cuda", 1), "log", []),
        ]:
            with self.subTest(path=path, key=key), self.assertRaises(ValueError):
                data = replay.load()
                target = data
                for part in path:
                    target = target[part]
                target[key] = wrong
                replay.analyze(data)

    def test_stream(self):
        result = probe.measure(io.BytesIO(STREAM), 9, iter([10, 11]).__next__)
        self.assertEqual((result["ttft_s"], result["total_s"], result["tokens"]), (1, 2, 2))
        for bad in [STREAM.split(b"[DONE]")[0], b"data: [DONE]\n", b'data: {"error":true}\n']:
            with self.assertRaises(ValueError):
                probe.measure(io.BytesIO(bad), 0)

    def test_five_probes(self):
        status = dict(conditions=[dict(type="Ready", status="True")], allocatable={"nvidia.com/gpu": "1"})
        nodes = [dict(metadata=dict(name=row["node"], labels={"nvidia.com/gpu.product": "Tesla-T4",
                      "nvidia.com/gpu.sharing-strategy": "none"}), status=status) for row in self.data["direct"]]
        container = dict(resources=dict(limits={"nvidia.com/gpu": "1"}))
        pods = [dict(metadata=dict(name=row["pod"]), status=status,
                     spec=dict(nodeName=row["node"], containers=[container])) for row in self.data["direct"]]
        counters = {"8001": 0, "8002": 0, "4000": 0}

        def get(*args):
            if "secret" in args:
                return base64.b64encode(b"dummy")
            return json.dumps({"items": nodes if "nodes" in args else pods}).encode()

        @contextmanager
        def tunnel(ns, target, port):
            if ns == "gateway":
                self.assertEqual((target, port), ("svc/litellm", 4000))
            else:
                self.assertEqual(port, 8000)
                port += 1 if target == "pod/" + pods[0]["metadata"]["name"] else 2
            yield f"http://127.0.0.1:{port}"

        def http(req, timeout):
            if isinstance(req, str):
                if req.endswith("/v1/models"):
                    return io.BytesIO(json.dumps({"data": [{"id": probe.MODEL}]}).encode())
                n = counters[req.split(":")[-1].split("/")[0]]
                return io.BytesIO(f'vllm:request_success_total{{reason="stop"}} {n}.0\n'.encode())
            port = req.host.split(":")[-1]
            self.assertEqual(req.get_header("Authorization"), "Bearer dummy" if port == "4000" else None)
            self.assertEqual(json.loads(req.data)["model"], probe.ALIAS if port == "4000" else probe.MODEL)
            counters[port] += 1
            return io.BytesIO(STREAM)

        app = probe.Probe("local-simulation")
        with patch.object(app, "get", get), patch.object(app, "tunnel", tunnel), patch.object(app.http, "open", http):
            self.assertTrue(app.run()["direct_counters_match"])
        self.assertEqual(counters, {"8001": 2, "8002": 2, "4000": 1})
        nodes[0]["metadata"]["labels"]["nvidia.com/gpu.sharing-strategy"] = "time-slicing"
        with self.assertRaises(ValueError):
            probe.targets(pods, nodes)
