import unittest
from experience import origine, router, appel, essai, analyser


class Bascule(unittest.TestCase):
    def test_sondes(self):
        with origine(False, True, []) as a, origine(False, True, []) as b:
            self.assertEqual(router([a,b]), (None,[503,503]))
            self.assertEqual(appel(b,"/live")[0],200)
            self.assertEqual(appel(a,"/chat","req-1")[0],503)
            b.pret = True
            self.assertEqual(router([a,b])[0],1)
            a.pret = True
            self.assertEqual(router([a,b])[0],0)

    def test_stream(self):
        for protection in (True,False):
            r = essai(1,protection)
            self.assertTrue(r["tronque"] and r["complet"] and r["retour_a"])
            self.assertEqual((r["extrait"],r["recu"]),("bon","bonjour"))
            self.assertEqual(r["effets"],1 if protection else 2)
            self.assertGreater(r["reprise_ms"],0)

    def test_perte_de_mesure(self):
        r = analyser([dict(protection=True, erreur="timeout")], {"repetitions":3})
        self.assertIn("ÉCHEC",r["conclusion"])
        self.assertFalse(r["comparaisons"])
