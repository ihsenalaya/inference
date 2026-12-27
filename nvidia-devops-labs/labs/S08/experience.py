"""Bilan déterministe sur des segments fictifs sans recouvrement."""
import csv
from collections import Counter
from pathlib import Path


def lire():
    with Path(__file__).with_name("intervalles.csv").open(encoding="utf-8", newline="") as fichier:
        return [{k: int(v) if k.endswith("_s") or k == "pid_residuel" else v
                 for k, v in ligne.items()} for ligne in csv.DictReader(fichier)]


def bilan(lignes, prix=10):
    if not lignes or len({r["jour"] for r in lignes}) != 1:
        raise ValueError("Une journée non vide à la fois")
    if type(prix) != int or prix <= 0:
        raise ValueError("Prix entier positif attendu")
    segments = set()
    fins = {}
    essais = Counter()
    succes = set()
    durees = Counter()
    for r in sorted(lignes, key=lambda x: x["debut_s"]):
        carte, seg, job, etat = (r[k] for k in ("carte", "segment", "job", "etat"))
        debut, d, actif, pid = (r[k] for k in ("debut_s", "duree_s", "actif_s", "pid_residuel"))
        if any(type(x) != int for x in (debut, d, actif, pid)) or not (d > 0 and 0 <= actif <= d and pid in (0, 1)):
            raise ValueError("Durée ou indicateur invalide")
        if not seg or not carte or seg in segments or debut < fins.get(carte, 0) or debut + d > 86400:
            raise ValueError("Identifiant ou chronologie invalide")
        if etat not in ("libre", "ok", "echec") or bool(job) != (etat != "libre") or (job and pid):
            raise ValueError("État incohérent")
        fins[carte] = debut + d
        segments.add(seg)
        durees[etat] += d
        durees["actif"] += actif
        if job:
            essais[job] += 1
            durees["inactif_reserve"] += d - actif
            if etat == "ok":
                succes.add(job)
        if pid:
            durees["residuel"] += d
    alloue = durees["ok"] + durees["echec"]
    parc = alloue + durees["libre"]
    return dict(jour=lignes[0]["jour"], tentatives=essais.total(), relances=essais.total()-len(essais),
                reussis=len(succes), reserve_h=alloue/3600, echec_h=durees["echec"]/3600,
                actif_h=durees["actif"]/3600, inactif_reserve_h=durees["inactif_reserve"]/3600,
                libre_h=durees["libre"]/3600, avec_pid_h=durees["residuel"]/3600,
                parc_h=parc/3600, usd_fictifs=parc*prix/3600,
                reserve_par_succes_h=alloue/(3600*len(succes)) if succes else None)


def alerte(avant, apres):
    # Paramètres pédagogiques, à calibrer avec l'équipe FinOps.
    if not avant["parc_h"]:
        return "REFERENCE_ABSENTE"
    if not apres["reussis"]:
        return "AUCUN_SUCCES"
    if apres["parc_h"] >= 1.5 * avant["parc_h"] and apres["libre_h"] >= 0.25 * apres["parc_h"]:
        return "VERIFIER_CAPACITE"
    return "NORMAL"


def run(work: Path):
    rows = lire()
    rows += [dict(r, jour="C", **({"job": "", "etat": "libre", "actif_s": 0}
                               if r["etat"] == "echec" else {})) for r in rows if r["jour"] == "B"]
    return analyser(rows, {"fenetre_h": 24, "tarif_fictif_usd_gpu_h": 10})


def analyser(observations, parametres):
    rows = observations
    prix = parametres["tarif_fictif_usd_gpu_h"]
    a, b, c = [bilan([r for r in rows if r["jour"] == jour], prix) for jour in "ABC"]

    def compare(x, y, champ, unite, nom, explication, autre, test):
        return dict(nom=nom, avant=x[champ], apres=y[champ], unite=unite,
                    source=f"intervalles.csv, segments {x['jour']}/{y['jour']} ({champ}), C dérivé de B sans échec, duree_s / 3600",
                    interpretation=explication, alternative=autre, test=test)

    return dict(type="Simulation FinOps sur segments fictifs", observations=rows,
                parametres={**parametres, "bilans": [a,b,c],
                            "alertes": [alerte(a,x) for x in (a,b,c)]},
                comparaisons=[
                  compare(a,b,"usd_fictifs","USD","Parc A puis B","Le temps du parc double à prix fixe.",
                          "En réel le tarif ou les remises peuvent changer.","Comparer quantité et prix effectif de la même référence."),
                  compare(a,b,"reserve_par_succes_h","GPU-h/job","Coût en temps des tentatives",
                          "Les échecs augmentent le temps réservé à livraisons constantes.",
                          "Des succès plus longs auraient aussi cet effet.","Séparer les durées par état et par job."),
                  compare(a,b,"libre_h","GPU-h","Parc hors tentatives","Du temps reste alloué sans job.",
                          "Une réserve peut protéger un délai de réponse.","Relier les créneaux à une demande et à un objectif."),
                  compare(b,c,"usd_fictifs","USD","Retrait des échecs seul","La capacité reste allouée.",
                          "Un autre mécanisme pourrait la libérer automatiquement.","Observer la fin de facturation côté fournisseur.")],
                conclusion=f"Signal B : {alerte(a,b)}. Examiner les segments libres et le propriétaire des processus avant toute action.",
                limites="Segments et prix inventés. Le drapeau PID ne prouve ni calcul, ni fuite, ni cause de maintien du nœud.")
