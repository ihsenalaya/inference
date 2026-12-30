#!/usr/bin/env python3
"""Recalcule les chiffres du cours tirés du rejeu : température, plafond, questions longues.

Usage, depuis la racine du dépôt :
    python3 tests/rejeu/lecture.py results/2026-12-30-aks-t4-rejeu-bc

Le programme lit les CSV de la séance et n'écrit aucun fichier.
"""
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from statistics import fmean, median

FENETRE = 299  # secondes entre le premier et le dernier envoi mesuré


def lire(chemin):
    with chemin.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, skipinitialspace=True))


def carte(dossier):
    """Relevés nvidia-smi : heure UTC, température (°C), fréquence (MHz)."""
    lignes = []
    for r in lire(dossier / "carte.csv"):
        heure = datetime.strptime(r["timestamp"], "%Y/%m/%d %H:%M:%S.%f").replace(tzinfo=timezone.utc)
        lignes.append((heure.timestamp(), float(r["temperature.gpu"]), float(r["clocks.current.sm [MHz]"])))
    return lignes


def debut_mesure(serveur):
    """Premier relevé avec du travail en cours après la fin des 60 échauffements."""
    depart = float(serveur[0]["request_success_total"])
    fini = False
    for r in serveur:
        fini = fini or float(r["request_success_total"]) >= depart + 60
        if fini and float(r["num_requests_running"]) > 0:
            return float(r["utc_epoch"])
    raise SystemExit("Début de la mesure introuvable")


def par_token(r):
    return (float(r["total_s"]) - float(r["ttft_s"])) / (int(r["output_tokens"]) - 1)


def droite(x, y):
    mx, my = fmean(x), fmean(y)
    pente = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    return my - pente * mx, pente


def main(dossier):
    ordre = json.loads((dossier / "seance.json").read_text(encoding="utf-8"))["passages"]
    releves = carte(dossier)
    mesures, debuts = {}, {}

    print("Passage  Temp. moy.  Fréquence  Durée moy.  > 1 s  λ × W  vLLM en cours")
    for nom in ordre:
        m = {r["id"]: r for r in lire(dossier / f"{nom}.csv") if r["phase"] == "measure"}
        serveur = lire(dossier / f"{nom}-serveur.csv")
        t0 = debut_mesure(serveur)
        mesures[nom], debuts[nom] = m, t0
        g = [r for r in releves if t0 <= r[0] <= t0 + FENETRE]
        duree = fmean(float(r["total_s"]) for r in m.values())
        cours = fmean(float(r["num_requests_running"]) for r in serveur
                      if t0 + 20 <= float(r["utc_epoch"]) <= t0 + FENETRE)
        tard = sum(float(r["ttft_s"]) > 1 for r in m.values())
        print(f"{nom:7}  {fmean(r[1] for r in g):7.1f} °C  {fmean(r[2] for r in g):5.0f} MHz"
              f"  {duree:8.2f} s  {tard:5}  {duree:5.1f}  {cours:6.1f}")

    print("\nC02 comparé à C01, mêmes questions, même réglage")
    a, b = mesures["c01"], mesures["c02"]
    for i in range(5):
        ids = [k for k in a if 60 * i <= float(a[k]["offset_s"]) < 60 * (i + 1)]
        lent = median(par_token(b[k]) / par_token(a[k]) for k in ids)
        t = [fmean(r[1] for r in releves if debuts[n] + 60 * i <= r[0] < debuts[n] + 60 * (i + 1))
             for n in ("c01", "c02")]
        print(f"  minute {i + 1} : +{t[1] - t[0]:.1f} °C, temps par token {100 * (lent - 1):+.1f} %")

    lentes = {k for m in mesures.values() for k, r in m.items() if float(r["ttft_s"]) > 1}
    longueur = {k: int(r["prompt_tokens"]) for k, r in mesures[ordre[0]].items()}
    longues = sorted(longueur, key=longueur.get, reverse=True)[:len(lentes)]
    print("\nQuestions ayant dépassé une seconde au moins une fois :", sorted(longueur[k] for k in lentes), "tokens")
    print("Ce sont les plus longues de la liste :", lentes == set(longues))

    points = [(int(r["prompt_tokens"]), float(r["ttft_s"])) for n in ("b01", "b02", "b03") for r in mesures[n].values()]
    fixe, pente = droite(*zip(*points))
    print(f"\nAttente du premier mot, réglage B : {fixe:.2f} s + tokens lus ÷ {1 / pente:.0f} par seconde"
          f" ({len(points)} réponses, de {min(p[0] for p in points)} à {max(p[0] for p in points)} tokens)")

    print("\nRelances du moteur, du lancement au modèle prêt")
    vues = set()
    for nom in ordre:
        e = json.loads((dossier / f"{nom}.json").read_text(encoding="utf-8"))["engine"]
        if e["start"] not in vues:
            vues.add(e["start"])
            print(f"  avant {nom} : {e['ready'] - e['start']:.0f} s")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
