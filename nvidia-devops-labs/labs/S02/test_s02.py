import runpy
import unittest
from pathlib import Path

D = Path(__file__).parent
e = runpy.run_path(str(D / "experience.py"))
pod = runpy.run_path(str(D / "manifestes.py"))["pod"]


class Placement(unittest.TestCase):
    def test_interactions(self):
        c = e["candidats"]
        self.assertEqual(c(True, False, False), ["cpu", "t4"])
        self.assertEqual(c(False, True, False), [])
        self.assertEqual(c(False, False, True), [])
        self.assertEqual(c(True, True, True, libre=False), [])
        self.assertEqual(c(True, True, True), ["t4"])

    def test_pods(self):
        self.assertNotEqual(pod()["metadata"]["name"], pod()["metadata"]["name"])
        for t in (False, True):
            for a in (False, True):
                for g in (False, True):
                    spec = pod(t, a, g)["spec"]
                    self.assertEqual("affinity" in spec, a)
                    self.assertEqual("tolerations" in spec, t)
                    self.assertEqual("nvidia.com/gpu" in spec["containers"][0]["resources"]["limits"], g)
                    self.assertEqual(spec["activeDeadlineSeconds"], 90)

    def test_archives(self):
        resultats = [e["archive"](m) for m in e["ARCHIVES"]]
        self.assertEqual([r["requetes"] for r in resultats], [300, 600])
        self.assertEqual([round(r["tokens_utiles_s"], 1) for r in resultats], [129.8, 283.6])
