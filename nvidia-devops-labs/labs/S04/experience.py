"""Exercice de décision hors ligne. Aucune opération sur les pilotes."""
import math
from pathlib import Path


def autoriser(cas):
    """Refus par défaut. Les nombres sont des comptes de réponses sur 100."""
    if cas.get("proprietaire") not in ("operator", "aks", "image"):
        return "propriétaire ambigu"
    if cas.get("repli") is not True:
        return "repli non vérifié"
    charge = [cas.get(k) for k in ("pointe_rps", "restant_rps")]
    if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in charge):
        return "débit absent"
    if charge[1] < charge[0] * 1.2:
        return "marge insuffisante"
    for signal in ("pilote", "plugin", "cuda"):
        if cas.get(signal) is not True:
            return signal + " indisponible"
    for signal in ("xid_nouveaux", "erreurs"):
        if type(cas.get(signal)) is not int or cas[signal] != 0:
            return signal + " à examiner"
    for serie in ("reference", "candidat"):
        valeurs = cas.get(serie)
        if (not isinstance(valeurs, list) or len(valeurs) != 3 or
                any(type(x) is not int or not 0 <= x <= 100 for x in valeurs)):
            return "série invalide"
    if min(cas["reference"]) < 95:
        return "témoin instable"
    for avant, apres in zip(cas["reference"], cas["candidat"]):
        if apres < 95 or avant - apres > 2:
            return "service dégradé"
    return "poursuite conditionnelle"


def cas_fictifs():
    reference = dict(proprietaire="operator", repli=True, pointe_rps=5, restant_rps=6,
                     pilote=True, plugin=True, cuda=True, xid_nouveaux=0, erreurs=0,
                     reference=[99, 99, 98], candidat=[99, 98, 98])
    for nom, delta in [
            ("témoin", {}), ("conflit", {"proprietaire": "aks+operator"}),
            ("restauration", {"repli": False}), ("pointe", {"restant_rps": 5}),
            ("plugin", {"plugin": False}), ("calcul", {"cuda": False}),
            ("santé", {"xid_nouveaux": 1}), ("réponse", {"erreurs": 1}),
            ("latence", {"candidat": [99, 96, 98]}), ("trou", {"candidat": [99, None, 98]})]:
        yield dict(nom=nom, **(reference | delta))


def analyser(observations, parametres):
    def unique(nom):
        (cas,) = [x for x in observations if x["nom"] == nom]
        return cas
    ok = unique("témoin")
    lent = unique("latence")
    return [dict(nom="Deuxième fenêtre du scénario lent · réponses à temps",
                 avant=lent["reference"][1], apres=lent["candidat"][1],
                 unite="réponses sur 100", source="latence, reference[1] et candidat[1]",
                 interpretation="Le seuil absolu tient, la baisse dépasse la tolérance de deux points.",
                 alternative="La distribution des longueurs de réponse pourrait avoir changé.",
                 test="Rejouer les mêmes entrées et sorties bornées sur témoin et candidat après chauffe."),
            dict(nom="Capacité disponible après retrait de la carte témoin",
                 avant=ok["restant_rps"], apres=unique("pointe")["restant_rps"], unite="req/s",
                 source="témoin puis pointe, restant_rps avec pointe_rps fixé à 5",
                 interpretation="La réserve de 20 % disparaît dans le second scénario.",
                 alternative="Une réduction temporaire de la charge pourrait rétablir la marge.",
                 test="Mesurer le débit utile du pool restant au trafic prévu et contrôler le SLO.")]


def run(work: Path):
    obs = [dict(x, decision=autoriser(x)) for x in cas_fictifs()]
    params = dict(chauffe_exclue=20, fenetres=3, demandes_fenetre=100, marge_pct=20,
                  seuil_pct=95, recul_points_max=2, ttft_max_s=5, e2e_max_s=30)
    return dict(type="Étude de conception, fenêtres synthétiques de mise à jour",
                observations=obs, parametres=params, comparaisons=analyser(obs, params),
                conclusion="Le test CUDA ne suffit pas pour garantir la continuité de service.",
                limites="Hypothèses pédagogiques. Aucun entraînement interrompu, changement d’hôte ou test de pilote réel.")
