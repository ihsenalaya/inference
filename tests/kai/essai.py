"""Soumet deux pods CUDA dans le namespace du TP et vérifie leur exécution en série.

Le cluster et KAI doivent déjà être prêts. Ce script ne démarre aucune VM.
Il crée uniquement ses deux pods et les supprime à la fin de la mesure.
"""

import datetime as dt
import json
import pathlib
import subprocess
import sys
import time


NAMESPACE = "inflab-kai"
FILE = "inflab-batch"
IMAGE = "vllm/vllm-openai@sha256:befccf0e7e4089aa23926bb6f887a85c0d46c2a99e6de5c5ffdf5cb7957c5b34"
CALCUL = """
import json, sys, time, torch
assert torch.cuda.device_count() == 1
x = torch.ones((1024, 1024), device="cuda", dtype=torch.float16)
fin = time.monotonic() + int(sys.argv[1])
n = 0
while time.monotonic() < fin:
    y = x @ x
    torch.cuda.synchronize()
    n += 1
    time.sleep(0.25)
assert y[0, 0].item() == 1024
print(json.dumps(dict(gpu=torch.cuda.get_device_name(0), produits=n, valeur=y[0, 0].item())))
"""


def kubectl(*args, manifeste=None):
    return subprocess.check_output(
        ["kubectl", "--request-timeout=20s", "-n", NAMESPACE, *args],
        input=json.dumps(manifeste) if manifeste else None, text=True, timeout=30
    ).strip()


def lire(*args):
    return json.loads(kubectl("get", *args, "-o", "json"))


def exiger(condition, message):
    if not condition:
        raise RuntimeError(message)


def creer(nom, secondes):
    pod = {
        "apiVersion": "v1", "kind": "Pod",
        "metadata": {"name": nom, "labels": {"kai.scheduler/queue": FILE}},
        "spec": {
            "schedulerName": "kai-scheduler", "priorityClassName": "inflab-kai-formation", "restartPolicy": "Never",
            "activeDeadlineSeconds": 180, "automountServiceAccountToken": False,
            "nodeSelector": {"workload": "inference"},
            "tolerations": [{"key": "sku", "operator": "Equal", "value": "gpu", "effect": "NoSchedule"}],
            "securityContext": {"runAsNonRoot": True, "runAsUser": 1000, "seccompProfile": {"type": "RuntimeDefault"}},
            "containers": [{
                "name": "calcul", "image": IMAGE, "imagePullPolicy": "IfNotPresent",
                "command": ["python3", "-u", "-c", CALCUL, str(secondes)],
                "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                "resources": {"requests": {"cpu": "250m", "memory": "1Gi", "nvidia.com/gpu": "1"},
                              "limits": {"memory": "4Gi", "nvidia.com/gpu": "1"}}
            }]
        }
    }
    return kubectl("create", "-f", "-", "-o", "jsonpath={.metadata.uid}", manifeste=pod)


def photo(nom):
    p = lire("pod", nom)
    etat = p["status"]
    condition = next((c for c in etat.get("conditions", []) if c["type"] == "PodScheduled"), {})
    return {"phase": etat["phase"], "noeud": p["spec"].get("nodeName"),
            "ordonnanceur": p["spec"]["schedulerName"], "file": p["metadata"]["labels"]["kai.scheduler/queue"],
            "motif": condition.get("reason"), "cree": p["metadata"]["creationTimestamp"],
            "place": condition.get("lastTransitionTime") if condition.get("status") == "True" else None}


def attendre(nom, phase, delai):
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        p = photo(nom)
        if p["phase"] == phase:
            return p
        exiger(p["phase"] not in ("Failed", "Succeeded"), f"{nom} se termine avant la phase attendue {phase}")
        time.sleep(2)
    raise TimeoutError(f"{nom} n'a pas atteint {phase} en {delai} s")


def bilan(nom):
    p = attendre(nom, "Succeeded", 180)
    statut = lire("pod", nom)["status"]["containerStatuses"][0]["state"]["terminated"]
    p.update(debut=statut["startedAt"], fin=statut["finishedAt"], code=statut["exitCode"])
    p["cuda"] = json.loads(kubectl("logs", nom, "--tail=1").splitlines()[-1])
    return p


def essai(sortie):
    exiger(not sortie.exists(), "Le fichier de résultats existe déjà")
    exiger(kubectl("config", "current-context") == "inflab-aks", "Contexte inattendu")
    exiger(lire("namespace", NAMESPACE)["metadata"]["labels"].get("inflab-kai") == "exercice",
           "Vérifier le label du namespace du TP")
    file_gpu = lire("queues.scheduling.run.ai", FILE)["spec"]["resources"]["gpu"]
    exiger(float(file_gpu["limit"]) == 1, "Le plafond de la file doit être de 1 GPU")
    a, b = "calcul-a", "calcul-b"
    crees = {}
    try:
        crees[a] = creer(a, 45)
        print("A soumis, attente du démarrage sur une T4", flush=True)
        attendre(a, "Running", 150)
        crees[b] = creer(b, 5)
        time.sleep(7)
        observation = {nom: photo(nom) for nom in (a, b)}
        observation["utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        groupes = lire("podgroups.scheduling.run.ai")["items"]
        observation["groupes"] = [
            {"nom": g["metadata"]["name"], "file": g["spec"].get("queue"),
             "conditions": [{k: c.get(k) for k in ("type", "status", "reason", "message")}
                            for c in g.get("status", {}).get("conditions", [])]}
            for g in groupes
        ]
        etat_file = lire("queues.scheduling.run.ai", FILE).get("status", {})
        observation["ressources"] = {k: etat_file.get(k) for k in ("requested", "allocated")}
        print(json.dumps(observation), flush=True)
        exiger(observation[a]["phase"] == "Running" and observation[b]["phase"] == "Pending"
               and not observation[b]["noeud"], "Attente sans affectation non observée")
        exiger(len(groupes) == 2, "Les deux groupes KAI ne sont pas visibles")
        resultat = {"plafond_gpu": file_gpu["limit"], "observation": observation, a: bilan(a), b: bilan(b)}
        for nom in (a, b):
            p = resultat[nom]
            exiger(p["ordonnanceur"] == "kai-scheduler" and p["file"] == FILE, "Routage inattendu")
            exiger("T4" in p["cuda"]["gpu"] and p["code"] == 0 and p["cuda"]["valeur"] == 1024, "Calcul CUDA invalide")
        exiger(resultat[a]["noeud"] == resultat[b]["noeud"], "Les deux pods ont utilisé des nœuds différents")
        exiger(resultat[b]["debut"] >= resultat[a]["fin"], "Les calculs se chevauchent")
        with sortie.open("x", encoding="utf-8") as f:
            json.dump(resultat, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"Deux calculs CUDA terminés sur la même T4. Relevé dans {sortie}")
    finally:
        for nom, uid in crees.items():
            courant = kubectl("get", "pod", nom, "--ignore-not-found", "-o", "jsonpath={.metadata.uid}")
            if courant and courant == uid:
                kubectl("delete", "pod", nom, "--wait=false")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Utilisation sous WSL — python3 tests/kai/essai.py <résultat.json>")
    essai(pathlib.Path(sys.argv[1]))
