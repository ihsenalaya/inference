"""Extrait uniquement les champs du dossier de preuves, sans afficher les noms d'hôtes."""
from pathlib import Path
import json

ARCHIVE = Path(__file__).resolve().parents[3] / "results/2026-12-27-aks-t4/mesures.json"


def extraire(donnees):
    gpu = donnees["smi"]["gpus"]
    noeuds = [n for n in donnees["cluster"]["nodes"] if n.get("gpu") == "1"]
    if not noeuds or len({n["node"] for n in noeuds}) != len(noeuds):
        raise ValueError("Inventaire vide ou nœud dupliqué")
    if len(gpu) != len(noeuds) or {n["node"] for n in gpu} != {n["node"] for n in noeuds}:
        raise ValueError("Rapprochement ambigu")
    for index, noeud in enumerate(noeuds, 1):
        carte = next(n for n in gpu if n["node"] == noeud["node"])
        calculs = [x["log"] for x in donnees["cuda"] if x["node"] == noeud["node"]]
        verifie = len(calculs) == 1 and "Test PASSED" in calculs[0]
        if not all([carte["driver"], noeud["kernel"], noeud["kubelet"], carte["name"]]):
            raise ValueError("Version manquante")
        yield {"repere": index, "lecture_smi_utc": donnees["smi"]["time"],
               "produit": carte["name"], "pilote": carte["driver"],
               "kubelet": noeud["kubelet"], "noyau": noeud["kernel"],
               "preuve_cuda": "succès documenté" if verifie else "à revoir"}


if __name__ == "__main__":
    print(json.dumps(list(extraire(json.loads(ARCHIVE.read_text(encoding="utf-8")))), indent=2))
