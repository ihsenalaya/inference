"""Vérifie les chiffres qui changent l’interprétation des exemples de formation."""
import csv
import unittest

from gen_resultats import ROOT, archives


def requetes(dossier):
    with (ROOT / "results" / dossier / "requests.csv").open(newline="", encoding="utf-8") as flux:
        return list(csv.DictReader(flux))


def p95(valeurs):
    """Interpolation linéaire entre les deux rangs entourant le centile."""
    valeurs = sorted(valeurs)
    position = (len(valeurs) - 1) * 0.95
    i = int(position)
    return valeurs[i] + (position - i) * (valeurs[min(i + 1, len(valeurs) - 1)] - valeurs[i])


class LectureDesResultats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.essais = {a["id"]: a for a in archives()}

    def test_population_du_p95(self):
        dernier = self.essais["paliers"]["paliers"][-1]
        self.assertEqual(dernier["n"] - dernier["erreurs"], 15)
        vide = self.essais["paliers-petit"]["paliers"][0]
        self.assertEqual(vide["erreurs"], vide["n"])
        self.assertIsNone(vide["debut"])
        self.assertIsNone(vide["fin"])

    def test_seuil_rag(self):
        essai = self.essais["rag"]
        lignes = sorted(requetes(essai["dossier"]), key=lambda r: float(r["start"]))
        durees = sorted(float(r["end"]) - float(r["start"]) for r in lignes[-150:])
        self.assertEqual(sum(v <= 30 for v in durees), 142)
        self.assertAlmostEqual(p95(durees), essai["paliers"][1]["fin"])
        self.assertAlmostEqual(p95(durees), 29.9985, places=4)
        self.assertAlmostEqual(durees[142], 30.0367, places=4)
        self.assertEqual(essai["client"]["good"], 137)

    def test_trois_periodes(self):
        for nom, attendus in {"rag-7b": [(15, 21), (16, 16), (22, 23)],
                              "conversation": [(51, 51), (46, 46), (31, 53)],
                              "lot": [(39, 207), (31, 103), (121, 121)]}.items():
            with self.subTest(essai=nom):
                tiers = self.essais[nom]["client"]["tiers"]
                self.assertEqual([(t["ok"], sum(t.values())) for t in tiers], attendus)

    def test_routage_apres_vingt_secondes(self):
        for nom, effectif, delai in [("llmd", 202, 0.250), ("direct", 206, 0.414)]:
            lignes = requetes(self.essais[nom]["dossier"])
            origine = min(float(r["start"]) for r in lignes)
            attentes = [float(r["ttft"]) for r in lignes if float(r["start"]) - origine >= 20]
            self.assertEqual(len(attentes), effectif)
            self.assertAlmostEqual(p95(attentes), delai, places=3)

    def test_gpu_essai_entier_echauffement_compris(self):
        for cle, bons, total in [("gpu-1.5", 212, 270), ("gpu-2.5", 33, 450), ("gpu-lgc900", 79, 270)]:
            lignes = requetes(self.essais[cle]["dossier"])
            conformes = sum(r["error"] == "0" and float(r["ttft"]) <= 5
                            and float(r["end"]) - float(r["start"]) <= 30 for r in lignes)
            self.assertEqual((conformes, len(lignes)), (bons, total))


if __name__ == "__main__":
    unittest.main()
