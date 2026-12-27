"""Vérifie les ressources réellement déployées, sans modifier le cluster."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
GPU = "nvidia.com/gpu"


class EnAttente(Exception):
    """État susceptible de changer pendant le démarrage."""


def objets(ressource, namespace=None):
    commande = ["kubectl", "--request-timeout=12s", "get", ressource, "-o", "json"]
    if namespace:
        commande.extend(["-n", namespace])
    try:
        sortie = subprocess.check_output(commande, stderr=subprocess.PIPE, timeout=16)
        elements = json.loads(sortie)["items"]
        if not isinstance(elements, list):
            raise ValueError
        return elements
    except (subprocess.SubprocessError, ValueError, KeyError, TypeError) as exc:
        cible = f"{namespace}/{ressource}" if namespace else ressource
        raise EnAttente(f"Lecture de {cible} impossible. Vérifiez l’accès à l’API Kubernetes.") from exc


def nom(objet):
    return objet["metadata"]["name"]


def pret(objet):
    return any(c["type"] == "Ready" and c["status"] == "True"
               for c in objet.get("status", {}).get("conditions", []))


def applications(apps, composants):
    index = {nom(a): a for a in apps}
    if "root" not in index:
        raise EnAttente("Argo CD ne voit pas encore l’application root.")
    parametres = index["root"].get("spec", {}).get("source", {}).get("helm", {}).get("parameters", [])
    params = {p["name"]: p.get("value", "") for p in parametres}
    env = params.get("env")
    if env not in ("azure", "kind"):
        raise EnAttente("L’environnement de l’application root est inconnu.")
    exclus = set(params.get("disable", "").split(","))
    attendues = {"root"} | {c["name"] for c in composants
                            if env in c.get("envs", ["azure", "kind"]) and c["name"] not in exclus}
    manquantes = attendues - index.keys()
    problemes = [f"{n} absente" for n in sorted(manquantes)]
    for n in sorted(attendues & index.keys()):
        etat = index[n].get("status", {})
        sync = etat.get("sync", {}).get("status", "Unknown")
        sante = etat.get("health", {}).get("status", "Unknown")
        if (sync, sante) != ("Synced", "Healthy"):
            problemes.append(f"{n} {sync}/{sante}")
    if problemes:
        raise EnAttente("Argo CD attend " + ", ".join(problemes) + ". Voir bash lab.sh status.")
    return params, attendues


def capacite(noeuds, params, minimum):
    indisponibles = [nom(n) for n in noeuds if not pret(n) or n.get("spec", {}).get("unschedulable")]
    if not noeuds or indisponibles:
        raise EnAttente("Nœuds indisponibles — " + (", ".join(indisponibles) or "aucun nœud visible"))
    if params["env"] == "kind":
        return {}
    cible = max(minimum, int(params.get("gpuNodes", 1)))
    gpu = {nom(n): int(n["status"].get("allocatable", {}).get(GPU, 0)) for n in noeuds
           if n["metadata"].get("labels", {}).get("workload") == "inference"}
    actifs = sum(v > 0 for v in gpu.values())
    if cible == 0:
        raise ValueError("Aucun nœud GPU demandé. La vérification du chat nécessite une T4.")
    if actifs < cible or actifs != len(gpu):
        raise EnAttente(f"{actifs}/{max(cible, len(gpu))} nœuds annoncent un GPU. "
                        "Vérifiez les pilotes et le device plugin dans gpu-operator.")
    return gpu


def modeles(services, pods, deploiements, gpu):
    if not services:
        raise EnAttente("Aucun LLMInferenceService dans le namespace inference.")
    charges = [p for p in pods if p["metadata"].get("labels", {}).get("kserve.io/component") == "workload"
               and not p["metadata"].get("deletionTimestamp")
               and p.get("status", {}).get("phase") == "Running" and pret(p)]
    cibles = {nom(d): d["spec"].get("replicas", 1) for d in deploiements}
    occupation = {}
    bilan = []
    for service in services:
        modele, spec = nom(service), service["spec"]
        if spec.get("scaling"):
            # La valeur courante du Deployment suit le HPA. Le maximum KEDA
            # indique seulement la limite autorisée lors d'un pic.
            if modele + "-kserve" not in cibles:
                raise EnAttente(f"{modele} attend son Deployment KServe.")
            cible = max(spec["scaling"].get("minReplicas", 1), cibles[modele + "-kserve"])
        else:
            cible = spec.get("replicas", 1)
        if cible == 0:
            raise ValueError(f"{modele} demande zéro réplica. Le test de chat est désactivé pour ce scénario.")
        actifs = [p for p in charges if p["metadata"]["labels"].get("app.kubernetes.io/name") == modele]
        message = f"{modele} {len(actifs)}/{cible} réplicas prêts"
        if len(actifs) < cible or not pret(service):
            etat = "prêt" if pret(service) else "en attente"
            raise EnAttente(f"{message} (KServe {etat}). Consultez les pods du namespace inference.")
        for pod in actifs:
            noeud = pod["spec"].get("nodeName")
            occupation[noeud] = occupation.get(noeud, 0) + 1
            if gpu and occupation[noeud] > gpu.get(noeud, 0):
                raise EnAttente(f"{modele} — vérifiez le placement GPU sur {noeud}.")
        bilan.append(message)
    return ", ".join(bilan)


def verifier(composants, minimum):
    apps = objets("applications.argoproj.io", "argocd")
    params, attendues = applications(apps, composants)
    gpu = capacite(objets("nodes"), params, minimum)
    services = objets("llminferenceservices", "inference")
    # Un service entier peut manquer pendant une transition multi-modèle.
    declares = {r["name"] for app in apps if nom(app) == "serving"
                for r in app.get("status", {}).get("resources", []) if r.get("kind") == "LLMInferenceService"}
    absents = declares - {nom(s) for s in services}
    if absents:
        raise EnAttente("Services attendus par Argo CD encore absents — " + ", ".join(sorted(absents)))
    pods = objets("pods", "inference")
    deploiements = objets("deployments.apps", "inference") if any(s["spec"].get("scaling") for s in services) else []
    bilan = modeles(services, pods, deploiements, gpu)
    groupes = {"inference": pods, "gateway": objets("pods", "gateway")}
    if "kube-prometheus-stack" in attendues:
        groupes["monitoring"] = objets("pods", "monitoring")
    for ns, liste in groupes.items():
        # Les Jobs de mesure terminés, y compris les échecs historiques,
        # ne disent rien sur l'état actuel du service.
        vivants = [p for p in liste if not p["metadata"].get("deletionTimestamp")
                   and p.get("status", {}).get("phase") != "Succeeded"
                   and "lab/bench" not in p["metadata"].get("labels", {})]
        en_attente = [nom(p) for p in vivants if p.get("status", {}).get("phase") != "Running" or not pret(p)]
        if not vivants or en_attente:
            raise EnAttente(f"{ns} en attente — " + (", ".join(en_attente) or "aucun pod actif"))
    return [f"Argo CD — {len(attendues)} applications attendues, synchronisées et saines",
            f"AKS — {len(gpu)} nœud(s) GPU disponible(s)" if gpu else "kind — simulateur sans GPU",
            f"KServe — {bilan}"]


def attendre(delai, minimum):
    composants = yaml.safe_load((ROOT / "gitops/root/values.yaml").read_text(encoding="utf-8"))["components"]
    fin = time.monotonic() + delai
    while True:
        try:
            for ligne in verifier(composants, minimum):
                print("[OK]", ligne)
            return 0
        except EnAttente as exc:
            reste = fin - time.monotonic()
            if reste <= 0:
                print("[ERR]", exc, file=sys.stderr)
                return 1
            print(f"[INFO] {exc} Nouvelle vérification dans {min(20, int(reste))} s.", file=sys.stderr)
            time.sleep(min(20, reste))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait", type=int, default=0)
    parser.add_argument("--gpu-min", type=int, default=0)
    args = parser.parse_args()
    try:
        sys.exit(attendre(args.wait, args.gpu_min))
    except (KeyError, ValueError, OSError, yaml.YAMLError) as exc:
        sys.exit(f"[ERR] Vérification impossible — {exc}")
