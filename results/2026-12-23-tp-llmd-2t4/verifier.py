"""Recalcule les résultats du TP avec la bibliothèque standard, sans réseau."""

import csv
import json
import math
import statistics
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent


def lire(chemin):
    return json.loads(chemin.read_text(encoding="utf-8"))


def verifier(trajet, heure):
    archive = DOSSIER.parent / f"2026-12-23-baseline-7b-shared-prefix-{trajet}-tp-llmd-{heure}"
    releve = lire(DOSSIER / f"{trajet}.json")
    rapport = lire(archive / "stage_0_lifecycle_metrics.json")
    with (archive / "requests.csv").open(encoding="utf-8", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
    succes = [r for r in lignes if r["error"] == "0"]
    assert len(lignes) == releve["requests"] == rapport["load_summary"]["count"]
    assert len(succes) == releve["successes"] == rapport["successes"]["count"]
    print(f"\n{trajet} — {len(succes)} réussites sur {len(lignes)} envois")

    # Un compteur peut déjà contenir les tests de chat du démarrage.
    pods = list(releve["pods"].values())
    assert len({p["node"] for p in pods}) == 2
    for p in pods:
        assert p["restarts_before"] == p["restarts_after"] == 0
        for compteur in ("request_success_total", "prefix_cache_hits_total", "prefix_cache_queries_total"):
            assert p[compteur] == p["after_" + compteur] - p["before_" + compteur]
    par_pod = [int(p["request_success_total"]) for p in pods]
    assert sum(par_pod) == len(succes)
    choix = releve["epp_total_after"] - releve["epp_total_before"]
    assert choix == releve["epp_attempts_delta"] == (len(lignes) if trajet == "gateway" else 0)
    reutilises = sum(p["prefix_cache_hits_total"] for p in pods)
    consultes = sum(p["prefix_cache_queries_total"] for p in pods)
    print(f"Réponses A / B = {par_pod[0]} / {par_pod[1]} · Sélections llm-d = {choix:.0f}")
    print(f"Tokens retrouvés en cache = {reutilises / consultes:.2%}")

    debuts = [float(r["ttft"]) for r in succes]
    durees = [float(r["end"]) - float(r["start"]) for r in succes]
    for cle, nom, valeurs in (("time_to_first_token", "TTFT", debuts), ("request_latency", "Durée", durees)):
        mediane = statistics.median(valeurs)
        p95 = statistics.quantiles(valeurs, n=100, method="inclusive")[94]
        reference = rapport["successes"]["latency"][cle]
        assert math.isclose(mediane, reference["median"])
        assert math.isclose(p95, reference["p95"])
        print(f"{nom} · médiane {mediane:.3f} s · p95 {p95:.3f} s")

    # Les seuils sont ceux de la classe interactive à la date du TP.
    conformes = sum(t <= 5 and d <= 30 for t, d in zip(debuts, durees))
    assert conformes == lire(archive / "goodput.json")["good"]
    premier = min(float(r["start"]) for r in lignes)
    lentes = [float(r["start"]) - premier for r, d in zip(succes, durees) if d > 10]
    print(f"Réponses dans les deux délais = {conformes} sur {len(lignes)}")
    print(f"Durée supérieure à 10 s = {len(lentes)}, dont {sum(t < 20 for t in lentes)} envois avant 20 s")

    tokens_csv = sum(int(r["output_tokens"]) for r in succes)
    tokens_rapport = rapport["successes"]["output_tokens"]["total"]
    if tokens_csv != tokens_rapport:
        print(f"Comptage à vérifier · CSV {tokens_csv} tokens · rapport {tokens_rapport:.0f} tokens")


if __name__ == "__main__":
    verifier("gateway", "154340")
    verifier("direct", "154746")
