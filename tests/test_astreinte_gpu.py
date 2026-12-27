"""Teste les règles GPU du chart local avec des séries simulées, sans cluster."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml
from gen_runbooks import GPU

RACINE = Path(__file__).resolve().parents[1]
INVENTAIRE = {"LabGPUMissing", "LabGPUInventoryIncomplete"}


def rendre(scenario, gpu, env="azure"):
    sortie = subprocess.check_output([
        "helm", "template", "lab", "gitops/observability/config",
        "--show-only", "templates/rules.yaml",
        "-f", f"gitops/scenarios/{scenario}.yaml", "--set", f"env={env},gpuNodes={gpu}"
    ], cwd=RACINE, text=True)
    return {d["metadata"]["name"]: {"groups": d["spec"]["groups"]} for d in yaml.safe_load_all(sortie) if d}


class PiecesDuDiagnostic(unittest.TestCase):
    def test_trace_xid_archivee(self):
        source = RACINE / "results/session-gpu-2026-11-17/prometheus"
        with (source / "series-gpu.csv").open(newline="", encoding="utf-8") as flux:
            lignes = [r for r in csv.DictReader(flux) if "17:25:30" <= r["time_utc"][11:19] <= "17:27:00"]
        self.assertEqual([r["xid_errors"] for r in lignes], ["79"] * 7)
        self.assertEqual([r["alerts_gpu_firing"] for r in lignes], list("1100001"))
        self.assertEqual(lignes[4]["gpu_util"], "97")
        self.assertEqual(lignes[4]["vllm_running"], "")
        alertes = json.loads((source / "alerts-final.json").read_text(encoding="utf-8"))["data"]["alerts"]
        xid = next(a for a in alertes if a["labels"]["alertname"] == "LabGPUXidError")
        self.assertTrue(xid["activeAt"].startswith("2026-11-17T17:25:48"))
        self.assertEqual(xid["labels"]["namespace"], "gpu-operator")

    def test_fiches_gpu_a_jour(self):
        for nom, texte in GPU.items():
            with self.subTest(nom=nom):
                fichier = RACINE / "docs/runbooks" / f"{nom}.md"
                self.assertEqual(fichier.read_text(encoding="utf-8"), texte)


@unittest.skipUnless(shutil.which("helm") and shutil.which("promtool"), "Helm et promtool requis")
class AstreinteGPU(unittest.TestCase):
    def test_incidents_deux_t4(self):
        """Les neuf scénarios passent sur les règles réellement rendues par Helm."""
        with tempfile.TemporaryDirectory() as dossier:
            rendu = rendre("baseline-7b", 2)
            alertes = [r for g in rendu["lab-alerts"]["groups"] for r in g["rules"]
                       if r["alert"].startswith("LabGPU")]
            self.assertEqual(set(GPU), {r["alert"] for r in alertes})
            for alerte in alertes:
                nom = alerte["alert"]
                self.assertTrue(alerte["annotations"]["runbook_url"].endswith(f"/{nom}.md"))
                self.assertIn(f"`{alerte['labels']['severity']}`", GPU[nom])
            for nom, regles in rendu.items():
                (Path(dossier) / (nom + ".yml")).write_text(yaml.safe_dump(regles), encoding="utf-8")
            shutil.copyfile(RACINE / "tests/promtool/gpu/astreinte.yml", Path(dossier) / "astreinte.yml")
            subprocess.run(["promtool", "test", "rules", "astreinte.yml"], cwd=dossier, check=True)

    def test_sources_attendues(self):
        """Un simulateur, une pause ou un GPU dédié au diagnostic ont des attentes différentes."""
        for scenario, gpu, env, inventaire, dcgm, vllm in [
                ("kind-mock", 0, "kind", False, False, True),
                ("baseline-7b", 0, "azure", False, False, False),
                ("baseline-7b", 1, "azure", True, True, True),
                ("gpu-health-diag", 1, "azure", True, True, False),
                ("gpu-sharing", 1, "azure", False, True, True)]:
            with self.subTest(scenario=scenario, gpu=gpu):
                groupes = rendre(scenario, gpu, env)["lab-alerts"]["groups"]
                alertes = {r["alert"]: r["expr"] for g in groupes for r in g["rules"]}
                self.assertEqual(INVENTAIRE.intersection(alertes), INVENTAIRE if inventaire else set())
                collecte = alertes["LabScrapeTargetMissing"]
                self.assertEqual("dcgm" in collecte, dcgm)
                self.assertEqual("kserve-workload-svc" in collecte, vllm)
                self.assertIn("litellm", collecte)


if __name__ == "__main__":
    unittest.main()
