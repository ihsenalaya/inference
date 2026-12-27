import os
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

D = Path(__file__).parent
e = runpy.run_path(str(D / "experience.py"))
autoriser = e["autoriser"]


class Decision(unittest.TestCase):
    def test_variantes(self):
        decisions = [autoriser(x) for x in e["cas_fictifs"]()]
        self.assertEqual(decisions[0], "poursuite conditionnelle")
        self.assertEqual(decisions.count(decisions[0]), 1)

    def test_bornes(self):
        inventaire = runpy.run_path(str(D / "inventaire.py"))
        raw = json.loads(inventaire["ARCHIVE"].read_text(encoding="utf-8"))
        preuve = list(inventaire["extraire"](raw))
        self.assertEqual([x["pilote"] for x in preuve], ["580.95.05"] * 2)
        self.assertTrue(all(x["preuve_cuda"] == "succès documenté" for x in preuve))
        raw["smi"]["gpus"].pop()
        with self.assertRaises(ValueError):
            list(inventaire["extraire"](raw))
        bon = next(e["cas_fictifs"]())
        for defaut in ({"pilote": None}, {"erreurs": False}, {"restant_rps": float("nan")},
                       {"candidat": []}, {"reference":[99, 94, 98]}, {"candidat":[101, 99, 99]}):
            self.assertNotEqual(autoriser(bon | defaut), autoriser(bon))
        self.assertEqual(autoriser(bon | {"candidat":[97, 97, 96]}), autoriser(bon))

    @unittest.skipUnless(shutil.which("terraform"), "Terraform absent")
    def test_plan_isole(self):
        # Aucun backend distant. Isoler la configuration de l'utilisateur et les variables TF_*.
        with tempfile.TemporaryDirectory() as work:
            shutil.copyfile(D / "terraform" / "main.tf", Path(work) / "main.tf")
            cfg = Path(work) / "local.tfrc"
            cfg.write_text("disable_checkpoint = true\n", encoding="utf-8")
            env = {k:v for k,v in os.environ.items() if not k.startswith(("TF_", "TFC_", "HCP_"))}
            env.update(CHECKPOINT_DISABLE="1", TF_CLI_CONFIG_FILE=str(cfg))
            for valeur, code in ((6, 0), (5, 1)):
                resultat = subprocess.run(["terraform", "plan", "-input=false", "-refresh=false",
                                           "-no-color", f"-var=restant_rps={valeur}"],
                                          cwd=work, env=env, capture_output=True, timeout=30)
                self.assertEqual(resultat.returncode, code, resultat.stderr.decode(errors="replace"))
                if code:
                    self.assertIn(b"20 %", resultat.stderr)
