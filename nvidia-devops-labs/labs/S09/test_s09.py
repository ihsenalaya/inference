import unittest
from experience import historique, simuler, valide, analyser


class Fiabilite(unittest.TestCase):
    def test_population(self):
        for classe, n, erreurs, bons in (("interactive",300,0,300), ("batch",431,238,191)):
            lignes, bilan = historique(classe)
            self.assertEqual((len(lignes), bilan["errors"], bilan["good"]), (n, erreurs, bons))
            self.assertFalse(any(r["bon"] and r["erreur"] for r in lignes))

    def test_paires(self):
        a,b = simuler("commun"), simuler("dedie")
        def identite(rows):
            return [(r["vague"],r["demande"],r["classe"],r["depart_s"],r["duree_s"]-r["attente_s"]) for r in rows]
        self.assertEqual(identite(a),identite(b))
        self.assertEqual(len(a), 18)
        self.assertEqual([sum(r["bon"] for r in rows) for rows in (a,b)], [6,15])
        self.assertEqual(max(r["retard_s"] for r in b),6)
        self.assertTrue(all(r["bon"] for r in simuler("dedie", 9)))

    def test_validation(self):
        for valeur in ("", "nan", -1, "inf"):
            with self.assertRaises(ValueError):
                valide(valeur)
        with self.assertRaises(ValueError):
            simuler("inconnu")

    def test_denominators(self):
        rows, bilan = historique("batch")
        inputs = rows + simuler("commun") + simuler("dedie")
        raw = analyser(inputs, {"archives":[bilan]})
        c = raw["comparaisons"][0]
        self.assertAlmostEqual(c["avant"], 100*191/193)
        self.assertAlmostEqual(c["apres"], 100*191/431)
        with self.assertRaises(ValueError):
            analyser(inputs[:-1], {"archives":[bilan]})
