import unittest
from experience import cout, seuil, run


class Budget(unittest.TestCase):
    def test_extremes(self):
        self.assertEqual(cout(2,30,240,30),720000)
        self.assertEqual(cout(2,30,1440,40),5760000)
        self.assertEqual(cout(2,30,255,35),892500)

    def test_bornes(self):
        for r in run(None)["parametres"]["seuils"]:
            n = r["incidents_min"]
            self.assertLess((n-1)*2000,r["seuil_usd"])
            self.assertGreaterEqual(n*2000,r["seuil_usd"])
        self.assertEqual(seuil(0,0),0)
        self.assertIsNone(seuil(1,0))
        self.assertEqual(seuil(201,200),2)

    def test_invalide(self):
        for valeur in (0,-1,None,1441,True,1.2):
            with self.assertRaises(ValueError):
                cout(2,30,valeur,30)
        with self.assertRaises(ValueError):
            seuil(100,-100)
        with self.assertRaises(ValueError):
            cout(1,1,1,1)
