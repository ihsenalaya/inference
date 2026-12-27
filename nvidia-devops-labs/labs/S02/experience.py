"""Trois filtres de placement simplifiés et recalcul des archives. Accès local seul."""
import csv
import json
import math
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GPU = "nvidia.com/gpu"
ARCHIVES = ("baseline-7b", "small-fp16")


def candidats(tolerance, affinite, limite, libre=True):
    """Deux machines uniquement. Aucun score, admission implicite ou autre taint."""
    resultat = []
    for nom, gpu in (("cpu", False), ("t4", True)):
        if gpu and not tolerance:
            continue
        if affinite and not gpu:
            continue
        if limite and not (gpu and libre):
            continue
        resultat.append(nom)
    return resultat


def archive(modele):
    dossier = ROOT / "results" / f"2026-11-17-{modele}-interactive-class"
    serveur, cible, meta = [
        json.loads((dossier / nom).read_text(encoding="utf-8"))
        for nom in ("server_window.json", "goodput.json", "meta.json")]
    for x in (serveur["gpu_util"], serveur["window_s"], cible["window_s"],
              cible["slo"]["ttft_le"], cible["slo"]["e2e_le"]):
        if type(x) not in (int, float) or not math.isfinite(x) or x < 0:
            raise ValueError("Mesure manquante ou invalide")
    if (serveur["gpu_util"] > 100 or min(serveur["window_s"], cible["window_s"]) <= 0
            or serveur["run"] != cible["run"] or cible["run"] != dossier.name):
        raise ValueError("Fenêtres incompatibles")
    utiles = 0
    tokens = 0
    erreurs = 0
    with (dossier / "requests.csv").open(encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
        if not lignes or not all(math.isfinite(float(r["start"])) for r in lignes):
            raise ValueError("Fenêtre vide ou horodatage invalide")
        # Même convention que tests/goodput.py, derniers envois hors préchauffage.
        fin = max(float(r["start"]) for r in lignes) + 1e-6
        cible_debut = fin - cible["window_s"]
        n = 0
        for ligne in lignes:
            if not cible_debut <= float(ligne["start"]) < fin:
                continue
            n += 1
            if ligne["error"] == "1":
                erreurs += 1
                continue
            if ligne["error"] != "0":
                raise ValueError("Statut inconnu")
            ttft = float(ligne["ttft"])
            e2e = float(ligne["end"]) - float(ligne["start"])
            taille = int(ligne["output_tokens"])
            if not (0 <= ttft <= e2e and math.isfinite(e2e) and taille >= 0):
                raise ValueError(f"Requête {n} incohérente")
            if ttft <= cible["slo"]["ttft_le"] and e2e <= cible["slo"]["e2e_le"]:
                utiles += 1
                tokens += taille
    debit = tokens / cible["window_s"]
    if (not n or (n, utiles, erreurs) != (cible["requests"], cible["good"], cible["errors"])
            or not math.isclose(debit, cible["goodput_tok_s"], abs_tol=0.050001)):
        raise ValueError("Rejeu incompatible avec le bilan client")
    return {"source": "results/" + dossier.name, "date": meta["date"],
            "modele": modele, "requetes": n, "erreurs": erreurs, "hors_fenetre": len(lignes) - n,
            "utiles": utiles, "tokens_utiles": tokens, "tokens_utiles_s": debit,
            "activite_pct": serveur["gpu_util"], "serveur_s": serveur["window_s"],
            "client_s": cible["window_s"]}


def analyser(observations, parametres):
    grille, donnees = observations[:8], observations[8:]
    comparaisons = [
        dict(nom="Nœuds éligibles avec affinité et limite GPU, ajout de la tolérance",
             avant=len(grille[3]["candidats"]), apres=len(grille[7]["candidats"]),
             unite="nœuds", source="Grille synthétique, candidats des lignes 4 et 8",
             interpretation="La tolérance ouvre le filtre du taint dans la simulation.",
             alternative="Une autre demande peut déjà réserver la carte.",
             test="Relancer candidats(True, True, True, libre=False) et vérifier le filtre de capacité.")]
    for champ, nom, unite, fichier in [
            ("activite_pct", "Archives 7B puis 1,5B · activité", "%", "server_window.json, gpu_util"),
            ("tokens_utiles_s", "Archives 7B puis 1,5B · débit utile", "tokens/s",
             "requests.csv, output_tokens dans les délais divisés par goodput.json, window_s")]:
        comparaisons.append(dict(nom=nom, avant=donnees[0][champ], apres=donnees[1][champ],
            unite=unite, source=f"Observations 9 et 10, {champ} sous les deux chemins source. {fichier}",
            interpretation="Le second essai montre une activité et un débit utile supérieurs.",
            alternative="Modèle, précision et rythme envoyé diffèrent. Les fenêtres client et serveur aussi.",
            test="Fixer le modèle, rejouer les mêmes prompts à deux rythmes et aligner les fenêtres UTC."))
    return comparaisons


def run(work: Path):
    grille = [{"tolerance": t, "affinite": a, "limite_gpu": int(g),
               "candidats": candidats(t, a, g)}
              for t, a, g in product((False, True), repeat=3)]
    donnees = [archive(m) for m in ARCHIVES]
    config = {"noeuds": ["cpu", "t4"], "ttft_max_s": 5, "e2e_max_s": 30,
              "taint": "sku=gpu:NoSchedule", "combinaisons": 8}
    return dict(type="Simulation de placement et calculs sur archives T4 du 17/11/2026",
        parametres=config, observations=grille + donnees, comparaisons=analyser(grille + donnees, config),
        conclusion="Le placement filtre les nœuds. Le client permet de vérifier le travail utile.",
        limites="Aucun Pod créé. Un résumé par essai, sans jointure temporelle par requête. Voir les CSV d’origine pour chaque appel.")
