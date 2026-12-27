"""Tests locaux. Les données en mémoire ne sont jamais des jetons d'attestation."""
import pathlib
import runpy
import unittest
from unittest.mock import patch


DIR = pathlib.Path(__file__).resolve().parent
LAB = runpy.run_path(str(DIR / "confidential.py"))


class ConfidentialTests(unittest.TestCase):
    def test_status_is_not_attestation(self):
        inspect = LAB["inspect"]
        for status, ready, passed in [
                ("ON", "Ready", True), ("OFF", "Ready", False),
                ("DevTools", "Ready", False), ("ON", "Not Ready", False)]:
            responses = ["NVIDIA H100 NVL, 595.91.07, 94000", "CC status: " + status,
                         "CC GPUs Ready State : " + ready, ""]
            with patch.dict(inspect.__globals__, probe=lambda *args: responses.pop(0),
                            secure_boot=lambda: "actif"):
                result = inspect()
                self.assertEqual(result["status"] == "PASSED", passed)
                self.assertFalse(result["release_allowed"])
                self.assertEqual(result["attestation"], "NOT TESTED")

    def test_refusal(self):
        self.assertFalse(LAB["demo"]()["review"]["release_allowed"])
        docs = {key: {"session": "A", "workload": "toy", "issued": 10, "expires": 500,
                      "verified_by_service": True, "session_binding": True, **dict.fromkeys(fields, True)}
                for key, fields in LAB["REQUIRED"].items()}
        def review(now=200):
            result = LAB["review"](docs, "A", "toy", now)
            self.assertFalse(result["release_allowed"])
            return result
        self.assertEqual(review()["status"], "NOT TESTED")
        for now in [9, 311, 500]:
            self.assertIn("cpu date invalide ou expirée", review(now)["blockers"])
        docs["gpu"]["session"] = "B"
        docs["runtimeguard"]["policy_enforced"] = "true"
        docs["cpu"]["secure_boot"] = False
        self.assertEqual(len(review()["blockers"]), 3)

    def test_paired_runs(self):
        profile = dict.fromkeys(LAB["PROFILE"], "même")
        profile.update(batch=1, input_tokens=128, output_tokens=64, concurrency=2,
                       power_limit=350, warmup_s=0, window_s=120)
        pair = {"reference": dict(profile, cc=False, ttft_p95_ms=[7, 10, 12], tokens_s=[1, 5, 6]),
                "confidentiel": dict(profile, cc=True, ttft_p95_ms=[13, 12, 9], tokens_s=[3, 5, 4])}
        result = LAB["compare"](pair)["medians"]
        self.assertEqual(result["ttft_p95_ms"]["delta_pct"], 20)
        self.assertEqual(result["tokens_s"]["delta_pct"], -20)
        pair["reference"]["kernel"] = "autre"
        with self.assertRaises(ValueError):
            LAB["compare"](pair)
        pair["reference"]["kernel"] = "même"
        pair["reference"]["batch"] = True
        with self.assertRaises(ValueError):
            LAB["compare"](pair)
        pair["reference"]["batch"] = 1
        for doc in pair.values():
            doc["tokens_s"].append(4)
        with self.assertRaises(ValueError):
            LAB["compare"](pair)
        for doc in pair.values():
            doc["tokens_s"].pop()
        pair["confidentiel"]["tokens_s"][0] = float("nan")
        with self.assertRaises(ValueError):
            LAB["compare"](pair)
