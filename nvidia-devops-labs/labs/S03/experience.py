"""Trois tâches fictives et rejeu indépendant d'un démarrage AKS archivé."""
import json
import math
from datetime import datetime
from pathlib import Path
from statistics import mean

ARCHIVE = Path(__file__).resolve().parents[3] / "results/2026-12-27-aks-t4/mesures.json"


def file(quota, cartes=2, preparation=15, calcul=45):
    if any(type(x) is not int or x <= 0 for x in (quota, cartes, preparation, calcul)):
        raise ValueError("Capacités et durées entières positives requises")
    # Les quotas restent réservés entre admission et fin, y compris si aucun nœud ne convient.
    places = [0] * quota
    gpu = [0] * cartes
    for job in "ABC":
        q = places.index(min(places))
        admission = places[q]
        g = gpu.index(min(gpu))
        placement = max(admission, gpu[g])
        fin = placement + preparation + calcul
        places[q] = gpu[g] = fin
        yield dict(type="simulation", quota=quota, job=job, carte=g,
                   arrivee_s=0, admission_s=admission, placement_s=placement,
                   debut_calcul_s=placement + preparation, fin_s=fin)


def facture_fictive(lignes, cartes, tarif):
    if (type(cartes) is not int or cartes <= 0 or type(tarif) not in (int, float)
            or not math.isfinite(tarif) or tarif < 0 or not lignes):
        raise ValueError("Paramètres de coût invalides")
    disponible = cartes * max(r["fin_s"] for r in lignes)
    reserve = sum(r["fin_s"] - r["placement_s"] for r in lignes)
    utile = sum(r["fin_s"] - r["debut_calcul_s"] for r in lignes)
    if not 0 <= utile <= reserve <= disponible:
        raise ValueError("Durées incohérentes")
    return dict(disponible_gpu_s=disponible, reserve_gpu_s=reserve,
                calcul_gpu_s=utile, cout_usd=disponible * tarif / 3600)


def instant(iso):
    date = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if not date.tzinfo:
        raise ValueError("Fuseau manquant")
    return date


def rejeu(d):
    if len(d["direct"]) != 2 or len({p["node"] for p in d["direct"]}) != 2:
        raise ValueError("Deux nœuds distincts attendus")
    modele_taille = set()
    for nom, pod in zip("AB", d["direct"]):
        candidats = [e for e in d["timing"] if e["name"] == pod["pod"] and e["node"] == pod["node"]]
        if len(candidats) != 1 or len(pod["requests"]) != 2:
            raise ValueError("Transition ambiguë ou appel absent")
        events = candidats[0]["events"]
        dates = [d["start"], events["PodScheduled"], events["main_start"], events["Ready"], pod["begin"]]
        t = [instant(s) for s in dates]
        if t != sorted(t):
            raise ValueError("Transitions inversées")
        for i, appel in enumerate(pod["requests"], 1):
            ttft = appel["ttft_s"]
            if not (math.isfinite(appel["total_s"]) and 0 <= ttft <= appel["total_s"]):
                raise ValueError("Durée invalide")
            modele_taille.add((appel["model"], appel["tokens"]))
            yield dict(type="archive", carte=nom, appel=i, horodatages=dates,
                       vers_placement_s=(t[1] - t[0]).total_seconds(),
                       placement_pret_s=(t[3] - t[1]).total_seconds(),
                       principal_pret_s=(t[3] - t[2]).total_seconds(),
                       tokens=appel["tokens"], ttft_s=ttft, total_s=appel["total_s"],
                       succes=bool(appel["done"] and appel["has_text"]))
    if len(modele_taille) != 1:
        raise ValueError("Modèle ou taille différents")


def analyser(observations, parametres):
    def ligne(q):
        return next(d for d in observations if d.get("quota") == q and d.get("job") == "C")
    def cout(q):
        lot = [d for d in observations if d.get("quota") == q and d.get("job")]
        return facture_fictive(lot, parametres["cartes"], parametres["tarif_fictif_usd_h"])["cout_usd"]
    def premier(i):
        appels = [d for d in observations if d.get("appel") == i]
        if len(appels) != 2 or any(not x["succes"] for x in appels):
            raise ValueError("Paire d'appels absente ou incomplète")
        return mean(x["ttft_s"] for x in appels)
    resultats = []
    for q in (1, 2):
        resultats.append(dict(nom=f"Simulation · début de C, quota {q} puis {q+1}",
            avant=ligne(q)["debut_calcul_s"], apres=ligne(q+1)["debut_calcul_s"],
            unite="s", source=f"job C, debut_calcul_s pour quota {q} puis {q+1}",
            interpretation=("La seconde place autorise deux travaux simultanés." if q == 1
                            else "C attend le placement au lieu de l’admission. Le début reste inchangé."),
            alternative="Une contrainte d’affinité pourrait également réduire le parallélisme.",
            test="Comparer les conditions Admitted des Workloads et PodScheduled des Pods."))
    resultats.append(dict(nom="Coût fictif des deux cartes, quotas 1 puis 2",
        avant=cout(1), apres=cout(2), unite="USD",
        source="2 × max(fin_s) par quota × tarif_fictif_usd_h / 3600",
        interpretation="Une file plus courte réduit ici la durée provisionnée jusqu’à extinction immédiate.",
        alternative="Un pool qui reste allumé toute la journée coûterait autant dans les deux cas.",
        test="Rapprocher les horaires réels des instances avec les quantités facturées par Azure."))
    resultats.append(dict(nom="Archive AKS · moyenne du premier texte, appels 1 puis 2",
        avant=premier(1), apres=premier(2), unite="s",
        source="results/2026-12-27-aks-t4/mesures.json → direct[].requests[].ttft_s, deux cartes par rang",
        interpretation="Le second texte commence plus vite sur ces deux paires.",
        alternative="Ordre de passage, cache du préfixe et tunnels influencent aussi la mesure.",
        test="Alterner préfixe identique et nouveau après mise en température, sur trois séries indépendantes."))
    return resultats


def run(work: Path):
    observations = []
    config = dict(cartes=2, tarif_fictif_usd_h=1, preparation_s=15, calcul_s=45, arrivee_s=0)
    for quota in (1, 2, 3):
        lignes = list(file(quota))
        observations.extend(lignes)
        observations.append(dict(type="coût simulé", quota=quota,
                                 **facture_fictive(lignes, config["cartes"], config["tarif_fictif_usd_h"])))
    observations.extend(rejeu(json.loads(ARCHIVE.read_text(encoding="utf-8"))))
    return dict(type="Simulation FIFO et rejeu indépendant de mesures AKS du 27/12/2026",
        parametres=config, observations=observations, comparaisons=analyser(observations, config),
        conclusion="Le plafond, la capacité et la disponibilité du modèle interviennent à des instants distincts.",
        limites="Aucun contrôleur Kueue ni autoscaler exécuté. Un redémarrage AKS archivé, deux paires de requêtes directes. Taux fictif hors CPU, disques et réseau.")
