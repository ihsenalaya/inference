"""Contrôle du jeu de rôle. Aucune notation humaine."""
from pathlib import Path
import csv


def check(rows):
    return ([r["q"] for r in rows]==list(range(1,15))
            and all(r["round"]==(1 if r["q"]<=6 else 2 if r["q"]<=11 else 3) for r in rows)
            and all(r["distinct"] and r["indices"]==2 and r["minutes"]>0 for r in rows)
            and [sum(r["minutes"] for r in rows if r["round"]==n) for n in (1,2,3)]==[45,45,30])


def analyser(observations,parametres):
    rows=observations
    before=rows[:-1]
    if check(before) or not check(rows):
        raise ValueError("Séquence incohérente")
    return dict(type="Contrôle local des scénarios, sans candidat",observations=rows,parametres=parametres,
        comparaisons=[dict(nom="Questions disponibles après restauration du dernier cas",avant=len(before),
             apres=len(rows),unite="cas",source="observations, q distincts issus de entretiens/cas.csv",
             interpretation="Le contrôle rejette la copie incomplète et accepte le jeu entier.",
             alternative="Deux formulations distinctes pourraient tester exactement le même raisonnement.",
             test="Faire reformuler la décision sur la variante sans montrer le premier passage.")],
        conclusion="Le jeu comporte trois entretiens et deux formulations par question.",
        limites="Seule la structure est testée. Les 14 réponses, l’anglais et la capacité à conseiller restent non évalués.")


def run(work):
    with (Path(__file__).resolve().parents[2]/"entretiens"/"cas.csv").open(encoding="utf-8-sig",newline="") as f:
        obs=[dict(q=int(r["q"]),round=int(r["round"]),minutes=int(r["minutes"]),
                  distinct=bool(r["a"] and r["b"] and r["a"]!=r["b"]),
                  indices=sum(bool(r[k]) for k in ("indice1","indice2"))) for r in csv.DictReader(f,delimiter=";")]
    return analyser(obs,dict(source="entretiens/cas.csv",temoin="retrait du dernier cas en mémoire"))
