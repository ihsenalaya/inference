"""Cas de démarrage du lab. Tous les appels au cluster sont simulés."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import readiness as r

COMPOSANTS = yaml.safe_load((ROOT / "gitops/root/values.yaml").read_text(encoding="utf-8"))["components"]


def objet(nom, **spec):
    return {"metadata": {"name": nom}, "spec": spec,
            "status": {"conditions": [{"type": "Ready", "status": "True"}]}}


def applications(env="azure", exclus=""):
    params = {"env": env, "disable": exclus, "gpuNodes": "2"}
    noms = ["root"] + [c["name"] for c in COMPOSANTS
                       if env in c.get("envs", ["azure", "kind"]) and c["name"] not in exclus.split(",")]
    apps = [objet(n) for n in noms]
    for app in apps:
        app["status"] = {"health": {"status": "Healthy"}, "sync": {"status": "Synced"}}
    apps[0]["spec"]["source"] = {"helm": {"parameters": [{"name": k, "value": v} for k, v in params.items()]}}
    return apps


def noeud(nom, gpu=1):
    n = objet(nom)
    if gpu:
        n["metadata"]["labels"] = {"workload": "inference"}
        n["status"]["allocatable"] = {r.GPU: str(gpu)}
    return n


def pod(nom, modele="", machine="cpu"):
    p = objet(nom, nodeName=machine)
    p["status"]["phase"] = "Running"
    if modele:
        p["metadata"]["labels"] = {"kserve.io/component": "workload", "app.kubernetes.io/name": modele}
    return p


class Demarrage(unittest.TestCase):
    def setUp(self):
        self.apps = applications()
        self.services = [objet("qwen", replicas=2)]
        self.pods = [pod("a", "qwen", "t4-a"), pod("b", "qwen", "t4-b"), pod("epp")]
        self.noeuds = [noeud("cpu", 0), noeud("t4-a"), noeud("t4-b")]
        self.donnees = {
            ("applications.argoproj.io", "argocd"): self.apps,
            ("nodes",): self.noeuds,
            ("llminferenceservices", "inference"): self.services,
            ("pods", "inference"): self.pods,
            ("pods", "gateway"): [pod("litellm")],
            ("pods", "monitoring"): [pod("prometheus")],
        }

    def verifier(self, minimum=0):
        with patch.object(r, "objets", side_effect=lambda *args: self.donnees[args]):
            return r.verifier(COMPOSANTS, minimum)

    def test_deux_t4_et_ancien_job_en_echec(self):
        job = pod("ancien-bench")
        job["metadata"]["labels"] = {"lab/bench": "true"}
        job["status"]["phase"] = "Failed"
        self.pods.append(job)
        self.assertIn("qwen 2/2", self.verifier()[-1])

    def test_root_ou_application_absente(self):
        with self.assertRaisesRegex(r.EnAttente, "root"):
            r.applications([], COMPOSANTS)
        self.apps[:] = [a for a in self.apps if r.nom(a) != "serving"]
        with self.assertRaisesRegex(r.EnAttente, "serving absente"):
            self.verifier()

    def test_argo_en_cours(self):
        self.apps[0]["status"]["sync"]["status"] = "OutOfSync"
        with self.assertRaisesRegex(r.EnAttente, "root OutOfSync"):
            self.verifier()

    def test_kind_allege_sans_gpu(self):
        self.apps[:] = applications("kind", "loki,alloy")
        self.noeuds[:] = [noeud("cpu", 0)]
        self.assertIn("kind", self.verifier()[1])

    def test_gpu_non_annonce(self):
        del self.noeuds[-1]["status"]["allocatable"]
        with self.assertRaisesRegex(r.EnAttente, "1/2"):
            self.verifier()

    def test_maintenance(self):
        self.noeuds[-1]["spec"]["unschedulable"] = True
        with self.assertRaisesRegex(r.EnAttente, "t4-b"):
            self.verifier()

    def test_ready_kserve_ne_suffit_pas(self):
        for etat in ("absent", "pending", "terminaison", "non-pret", "epp"):
            with self.subTest(etat=etat):
                p = pod("b", "qwen", "t4-b")
                if etat == "absent":
                    del p["status"]
                elif etat == "pending":
                    p["status"]["phase"] = "Pending"
                elif etat == "terminaison":
                    p["metadata"]["deletionTimestamp"] = "2026-12-23T12:00:00Z"
                elif etat == "non-pret":
                    p["status"]["conditions"] = []
                else:
                    p["metadata"]["labels"]["kserve.io/component"] = "scheduler"
                self.pods[1] = p
                with self.assertRaisesRegex(r.EnAttente, "qwen 1/2"):
                    self.verifier()

    def test_deux_modeles_ne_se_compensent_pas(self):
        self.services[0]["spec"]["replicas"] = 1
        self.services.append(objet("petit", replicas=1))
        with self.assertRaisesRegex(r.EnAttente, "petit 0/1"):
            self.verifier()
        self.services.pop()
        serving = next(a for a in self.apps if r.nom(a) == "serving")
        serving["status"]["resources"] = [{"name": "petit", "kind": "LLMInferenceService"}]
        with self.assertRaisesRegex(r.EnAttente, "petit"):
            self.verifier()

    def test_placement_et_partage(self):
        self.pods[1]["spec"]["nodeName"] = "t4-a"
        with self.assertRaisesRegex(r.EnAttente, "placement GPU"):
            self.verifier()
        self.noeuds[1] = noeud("t4-a", 2)
        self.assertIn("qwen 2/2", self.verifier()[-1])

    def test_keda_suit_la_demande_courante(self):
        self.services[0]["spec"] = {"scaling": {"minReplicas": 1, "maxReplicas": 2}}
        self.pods.pop(1)
        deploiement = objet("qwen-kserve", replicas=1)
        self.donnees["deployments.apps", "inference"] = [deploiement]
        self.assertIn("qwen 1/1", self.verifier()[-1])
        deploiement["spec"]["replicas"] = 2
        with self.assertRaisesRegex(r.EnAttente, "qwen 1/2"):
            self.verifier()

    def test_scenario_a_zero_replica(self):
        self.services[0]["spec"]["replicas"] = 0
        with self.assertRaisesRegex(ValueError, "zéro réplica"):
            self.verifier()

    def test_gateway_vide(self):
        self.donnees["pods", "gateway"] = []
        with self.assertRaisesRegex(r.EnAttente, "gateway"):
            self.verifier()

    def test_lecture_api_transitoire(self):
        erreurs = io.StringIO()
        with patch.object(subprocess, "check_output", side_effect=subprocess.CalledProcessError(1, ["kubectl"])), \
                contextlib.redirect_stderr(erreurs):
            self.assertEqual(r.attendre(0, 0), 1)
        self.assertIn("argocd", erreurs.getvalue())
        with patch.object(r, "verifier", side_effect=[r.EnAttente("API"), ["prêt"]]), \
                patch.object(r.time, "sleep") as pause, contextlib.redirect_stderr(erreurs), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(r.attendre(60, 0), 0)
        pause.assert_called_once()


if __name__ == "__main__":
    unittest.main()
