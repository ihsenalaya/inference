import json
import runpy
import unittest
from pathlib import Path

d = Path(__file__).parent
e = runpy.run_path(str(d / "experience.py"))
jobs = runpy.run_path(str(d / "taches.py"))["jobs"]


class File(unittest.TestCase):
    def test_plafonds(self):
        lots = [list(e["file"](q)) for q in (1, 2, 3)]
        self.assertEqual([lot[2]["debut_calcul_s"] for lot in lots], [135, 75, 75])
        self.assertEqual([lot[2]["admission_s"] for lot in lots], [120, 60, 0])
        for q, lot in enumerate(lots, 1):
            for t in range(180):
                actifs = [r["carte"] for r in lot if r["placement_s"] <= t < r["fin_s"]]
                self.assertEqual(len(actifs), len(set(actifs)))
                self.assertLessEqual(sum(r["admission_s"] <= t < r["fin_s"] for r in lot), q)
        self.assertEqual(e["facture_fictive"](lots[0], 2, 1)["cout_usd"], .1)

    def test_rejet(self):
        for valeur in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                list(e["file"](valeur))
        with self.assertRaises(ValueError):
            e["facture_fictive"](list(e["file"](1)), 2, float("nan"))

    def test_aks(self):
        donnees = json.loads(e["ARCHIVE"].read_text(encoding="utf-8"))
        appels = list(e["rejeu"](donnees))
        self.assertEqual([r["placement_pret_s"] for r in appels], [190] * 4)
        self.assertEqual([r["principal_pret_s"] for r in appels], [142] * 4)
        donnees["direct"][0]["requests"][0]["ttft_s"] = -1
        with self.assertRaises(ValueError):
            list(e["rejeu"](donnees))

    def test_jobs(self):
        lot = list(jobs("calcul"))
        self.assertEqual(len({j["metadata"]["name"] for j in lot}), 3)
        for job in lot:
            self.assertTrue(job["spec"]["suspend"])
            self.assertEqual(job["spec"]["backoffLimit"], 0)
            c = job["spec"]["template"]["spec"]["containers"][0]
            self.assertEqual(c["resources"]["limits"]["nvidia.com/gpu"], 1)
            compile(c["command"][-1], "<cuda>", "exec")
        with self.assertRaises(ValueError):
            list(jobs("bad/name"))
