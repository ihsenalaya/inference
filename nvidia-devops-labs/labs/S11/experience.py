"""Budgets fictifs. Temps entier en minutes et argent exact en centimes."""
from pathlib import Path


def cout(cartes, jours, minutes, tarif):
    if any(type(n) != int or n <= 0 for n in (cartes, jours, minutes, tarif)) or minutes > 1440:
        raise ValueError("Entiers positifs uniquement, au plus 1440 minutes par jour")
    centimes, reste = divmod(cartes*jours*minutes*tarif*100,60)
    if reste:
        raise ValueError("Définir une règle d'arrondi pour les fractions de centime")
    return centimes


def seuil(delta, perte):
    if any(type(n) != int or n < 0 for n in (delta, perte)):
        raise ValueError("Centimes entiers non négatifs requis")
    if delta == 0:
        return 0
    return (delta + perte - 1) // perte if perte else None


def run(work: Path):
    hypotheses = [dict(gpu=2, jours=30, minutes_base=240, minutes_chaud=1440,
                       supplement_minutes=extra, tarif_usd_gpu_h=prix, perte_evitable_usd=2000)
                  for prix in (30,35,40) for extra in (0,15)]
    return analyser(hypotheses, {"tarifs":"fictifs", "devise":"USD", "periode":"30 jours"})


def analyser(observations, parametres):
    comparaisons, seuils = [], []
    for i, r in enumerate(observations, 1):
        gpu, jours, prix = r["gpu"], r["jours"], r["tarif_usd_gpu_h"]
        supp = r["supplement_minutes"]
        if type(supp) != int or supp < 0:
            raise ValueError("Supplément invalide")
        base = r["minutes_base"]+supp
        a, b = [cout(gpu, jours, m, prix) for m in (base,r["minutes_chaud"])]
        n = seuil(b-a, r["perte_evitable_usd"]*100)
        seuils.append(dict(observation=i, heures_base=gpu*jours*base/60,
                           heures_chaud=gpu*jours*r["minutes_chaud"]/60,
                           seuil_usd=(b-a)/100, incidents_min=n))
        label = f"{n} incidents évitables pour couvrir la différence." if n is not None else "Aucun seuil fini."
        comparaisons.append(dict(nom=f"Planifié +{supp} min ou continu à {prix} USD/GPU-h",
            avant=a/100, apres=b/100, unite="USD",
            source=f"experience.py, hypothèse {i}, gpu × jours × minutes quotidiennes / 60 × tarif_usd_gpu_h",
            interpretation=f"Le surcoût est de {(b-a)/100:g} USD. {label}",
            alternative="Une capacité maintenue chaude pourrait aussi tomber en panne.",
            test="Mesurer la perte réellement évitée avec deux calendriers sur un trafic comparable."))
    return dict(type="Calcul déterministe sur hypothèses tarifaires fictives", observations=observations,
                parametres={**parametres, "seuils":seuils}, comparaisons=comparaisons,
                conclusion="Comparer la perte réellement évitable au surcoût. À égalité, les deux budgets se valent.",
                limites="Ni devis Azure, ni historique de demande, ni preuve de disponibilité. Aucune dépense engagée.")
