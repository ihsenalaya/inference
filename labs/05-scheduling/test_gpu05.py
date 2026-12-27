"""Tests hors ligne des objets réellement proposés au laboratoire."""
import pathlib
import runpy
import unittest

import yaml


DIR = pathlib.Path(__file__).resolve().parent
LAB = runpy.run_path(str(DIR / "scheduling.py"))
GPU = LAB["GPU"]


class SchedulingTests(unittest.TestCase):
    def test_quota_and_priority(self):
        self.assertEqual(LAB["demo"]()["quota_GPU"], 1)
        docs = LAB["queues"]()
        classes = {x["metadata"]["name"]: x for x in docs if x["kind"] == "PriorityClass"}
        values = []
        for team in ("alpha", "beta"):
            job = LAB["render"](team)[0]
            self.assertTrue(job["spec"]["suspend"])
            queue = next(x for x in docs if x["kind"] == "LocalQueue" and
                         x["metadata"]["namespace"] == job["metadata"]["namespace"])
            self.assertEqual(queue["metadata"]["name"], job["metadata"]["labels"][LAB["QUEUE"]])
            self.assertEqual(queue["spec"]["clusterQueue"], "gpu05")
            spec = job["spec"]["template"]["spec"]
            priority = classes[spec["priorityClassName"]]
            self.assertEqual(priority["preemptionPolicy"], "Never")
            values.append(priority["value"])
            resources = spec["containers"][0]["resources"]
            self.assertEqual(resources["requests"][GPU], resources["limits"][GPU])
            self.assertEqual(spec["tolerations"][0]["effect"], "NoSchedule")
        self.assertLess(values[0], values[1])

    def test_filters(self):
        row = {"metadata": {"labels": LAB["T4"].copy(), "name": "east"},
               "status": {"allocatable": {GPU: "1"}, "conditions": [{"type": "Ready", "status": "True"}]},
               "spec": {"taints": [{"key": "sku", "value": "gpu", "effect": "NoSchedule"}]}}
        def exclusions():
            return LAB["diagnose"]({"items": [row]})[0]["exclusions"]
        self.assertEqual(exclusions(), [])
        row["spec"]["taints"][0]["effect"] = "NoExecute"
        row["metadata"]["labels"]["workload"] = "other"
        row["status"]["allocatable"][GPU] = "2"
        self.assertEqual(len(exclusions()), 3)

    def test_other_mechanisms(self):
        claim, pod = LAB["render"]("dra")
        spec = pod["spec"]
        self.assertEqual(claim["metadata"]["name"], spec["resourceClaims"][0]["resourceClaimTemplateName"])
        resources = spec["containers"][0]["resources"]
        self.assertNotIn(GPU, resources["limits"])
        self.assertEqual(resources["claims"][0]["name"], spec["resourceClaims"][0]["name"])
        gang = LAB["render"]("volcano")[0]["spec"]
        self.assertEqual(gang["minAvailable"], gang["tasks"][0]["replicas"])
        self.assertEqual(gang["minAvailable"], 2)

    def test_sharing_and_nap(self):
        profiles = yaml.safe_load((DIR / "partage.yaml").read_text(encoding="utf-8"))["data"]
        for key in ("alternance", "mps"):
            sharing = yaml.safe_load(profiles[key])["sharing"]
            self.assertEqual(len(sharing), 1)
            mode = sharing["timeSlicing" if key == "alternance" else "mps"]
            self.assertEqual(mode["resources"], [{"name": GPU, "replicas": 2}])
            self.assertTrue(mode["renameByDefault"])
        pool = yaml.safe_load((DIR / "nap-study.yaml").read_text(encoding="utf-8"))
        self.assertEqual(pool["spec"]["template"]["spec"]["nodeClassRef"]["name"],
                         "gpu05-ne-pas-provisionner")
