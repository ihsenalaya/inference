"""Relecture et file d'attente simulée. Ne mélange pas les populations."""
import csv
import json
import math
from pathlib import Path
from statistics import median

ARCHIVES = Path(__file__).resolve().parents[3] / "results"


def valide(x):
    v = float(x)
    if not math.isfinite(v) or v < 0:
        raise ValueError("Mesure manquante ou invalide")
    return v


def historique(classe):
    dossier = ARCHIVES / f"2026-11-17-baseline-7b-{classe}-class"
    with (dossier / "requests.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    hi = max(valide(r["start"]) for r in rows) + 1e-6
    observations = []
    for num, r in enumerate(rows, start=2):
        debut = valide(r["start"])
        if debut < hi - 300:
            continue
        if r["error"] not in ("0", "1"):
            raise ValueError("Indicateur d'erreur absent")
        echec = r["error"] == "1"
        ttft = valide(r["ttft"]) if r["ttft"] else None
        fin = valide(r["end"])
        duree = valide(fin-debut)
        ok = not echec and (duree <= 300 if classe == "batch" else
                              duree <= 30 and ttft is not None and ttft <= 5)
        observations.append(dict(origine="archive", classe=classe, ligne=num, depart_s=debut,
                                 duree_s=duree, ttft_s=ttft, erreur=echec, bon=ok))
    ref = json.loads((dossier / "goodput.json").read_text(encoding="utf-8"))
    bilan = dict(requests=len(observations), errors=sum(r["erreur"] for r in observations),
                 good=sum(r["bon"] for r in observations), window_s=300)
    if any(v != ref[k] for k,v in bilan.items()):
        raise ValueError("Archives et décompte divergent, examiner la fenêtre et les seuils")
    delais = [r["ttft_s"] for r in observations if not r["erreur"] and r["ttft_s"] is not None]
    bilan.update(classe=classe, fichier=dossier.name + "/requests.csv", fin_exclue_s=hi,
                 ttft_n=len(delais), ttft_mediane_s=median(delais) if delais else None,
                 hors_fenetre=len(rows)-len(observations), a_heure_pct=100*bilan["good"]/len(observations))
    return observations, bilan


def simuler(mode, batch_s=12):
    if mode not in ("commun", "dedie") or not 0 < valide(batch_s) <= 120:
        raise ValueError("Mode ou durée invalide")
    libre = [0, 0]
    traces = []
    for vague in range(3):
        for i in range(6):
            chat = i >= 2
            arrivee = vague*40 + (i - 1 if chat else 0)
            serveur = int(chat) if mode == "dedie" else min(range(2), key=libre.__getitem__)
            debut = max(libre[serveur], arrivee)
            libre[serveur] = debut + (2 if chat else batch_s)
            duree = libre[serveur] - arrivee
            ttft = debut - arrivee + .5 if chat else None
            retard = max(0, duree - (30 if chat else 18))
            traces.append(dict(origine="simulation", mode=mode, vague=vague+1, demande=i,
                               classe="interactive" if chat else "batch", depart_s=arrivee,
                               attente_s=debut-arrivee, duree_s=duree, ttft_s=ttft, retard_s=retard,
                               erreur=False, bon=retard == 0 and (not chat or ttft <= 5)))
    return traces


def run(work: Path):
    observations, archives = [], []
    for classe in ("interactive", "batch"):
        lignes, bilan = historique(classe)
        observations.extend(lignes)
        archives.append(bilan)
    commun, dedie = simuler("commun"), simuler("dedie")
    observations.extend(commun + dedie)
    return analyser(observations, {"archives":archives, "simulation":{"intervalle_arrivees_s":[0,120],
                  "vagues":3,"batch_s":12,"chat_s":2,"seuil_batch_s":18,"seuil_chat_s":[5,30]}})


def analyser(observations, parametres):
    comparaisons = []
    for bilan in parametres["archives"]:
        classe = bilan["classe"]
        rows = [r for r in observations if r["origine"] == "archive" and r["classe"] == classe]
        if not rows or len(rows) != bilan["requests"]:
            raise ValueError("Population historique incomplète")
        # Le témoin ici est une méthode de calcul erronée, jamais une autre campagne.
        n = len(rows)
        succes = [r for r in rows if not r["erreur"]]
        bons = sum(valide(r["duree_s"]) <= 300 if classe == "batch" else
                   valide(r["duree_s"]) <= 30 and r["ttft_s"] is not None and valide(r["ttft_s"]) <= 5
                   for r in succes)
        if not succes or bons != bilan["good"] or n-len(succes) != bilan["errors"]:
            raise ValueError("Agrégat historique incohérent")
        comparaisons.append(dict(nom=f"Archive {classe}, succès seuls puis tous les envois",
            avant=100*bons/len(succes), apres=100*bons/n, unite="%",
            source=f"{bilan['fichier']}, {n} départs sur 300 s, {n-len(succes)} erreurs, {bons} conformes",
            interpretation="Le second dénominateur inclut les erreurs. Les délais des demandes restent identiques.",
            alternative="Une capture incomplète pourrait encore sous-estimer les échecs.",
            test="Réconcilier chaque envoi avec les journaux côté client avant de fixer le SLO."))
    commun, dedie = [[r for r in observations if r.get("mode") == mode] for mode in ("commun","dedie")]
    def identites(lignes):
        return [(r["vague"],r["demande"],r["classe"],r["depart_s"]) for r in lignes]
    if not commun or identites(commun) != identites(dedie):
        raise ValueError("Demandes non appariées")

    def mesure(classe, nom, champ, unite, interpretation):
        def calc(lignes):
            vals = [r[champ] for r in lignes if r["classe"] == classe]
            if champ == "bon":
                return 100 * sum(vals) / len(vals)
            return median(valide(v) for v in vals)
        comparaisons.append(dict(nom=nom, avant=calc(commun), apres=calc(dedie), unite=unite,
            source=f"experience.py, simuler, origine=simulation, {classe}, commun/dedie, {champ}",
            interpretation=interpretation, alternative="Une autre durée de batch ou un ordonnanceur préemptif changerait la file.",
            test="Réduire batch_s dans les deux bras, conserver chaque identifiant et comparer à nouveau."))
    mesure("interactive","Premier jeton médian","ttft_s","s","Une file dédiée retire les longues tâches devant le chat.")
    mesure("batch","Retard médian du batch","retard_s","s","Avec une seule file batch dédiée, deux lots attendent leur tour.")
    mesure("interactive","Chats à temps","bon","%","Les deux limites sont testées sur chaque chat.")
    mesure("batch","Lots à temps","bon","%","Une capacité réservée au chat ne travaille plus pour le batch.")
    return dict(type="Recalcul des archives de novembre et simulation distincte, aucun nouveau GPU",
                parametres=parametres,
                observations=observations, comparaisons=comparaisons,
                conclusion="Comparer les deux classes séparément et négocier les priorités avant de dédier un serveur.",
                limites="Archives de charges différentes. Simulation FIFO sans partage matériel, batching continu, chauffe ni panne. Aucune prévision de production.")
