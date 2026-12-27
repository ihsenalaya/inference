import unittest
from experience import lire, bilan, alerte, run


class Cout(unittest.TestCase):
    def setUp(self):
        self.a = [r for r in lire() if r["jour"] == "A"]

    def test_succes_distincts(self):
        self.a[2]["job"] = "j1"
        self.assertEqual(bilan(self.a)["reserve_par_succes_h"], 6)

    def test_invalide(self):
        for changement in (dict(debut_s=-1), dict(duree_s=0), dict(actif_s=99999),
                           dict(etat="autre"), dict(job=""), dict(segment="a3")):
            with self.assertRaises(ValueError):
                bilan([dict(self.a[0], **changement)] + self.a[1:])
        with self.assertRaises(ValueError):
            bilan(self.a + [dict(self.a[0], segment="nouveau")])

    def test_sans_succes(self):
        a = bilan([dict(self.a[0], etat="echec")])
        self.assertIsNone(a["reserve_par_succes_h"])
        self.assertEqual(alerte(a,a), "AUCUN_SUCCES")

    def test_signal(self):
        a,b,c = run(None)["parametres"]["bilans"]
        self.assertEqual(alerte(a,a), "NORMAL")
        self.assertEqual(alerte(a,b), "VERIFIER_CAPACITE")
        self.assertEqual((b["relances"], b["avec_pid_h"]), (2,3))
        self.assertEqual((a["parc_h"], b["parc_h"], c["parc_h"]), (8,16,16))
        self.assertEqual(c["inactif_reserve_h"], 1)
        self.assertEqual(alerte(a,dict(b,parc_h=12,libre_h=3)), "VERIFIER_CAPACITE")
        self.assertEqual(alerte(a,dict(b,parc_h=12,libre_h=2.99)), "NORMAL")
