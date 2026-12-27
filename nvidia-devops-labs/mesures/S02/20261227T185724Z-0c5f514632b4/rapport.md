# S02 · Simulation de placement et calculs sur archives T4 du 17/11/2026

Campagne 20261227T185724Z-0c5f514632b4. Du 2026-12-27T18:57:24.552097+00:00 au 2026-12-27T18:57:24.648806+00:00.
Durée de collecte locale ou de rejeu : 0,0215629 s. 10 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Nœuds éligibles avec affinité et limite GPU, ajout de la tolérance | 0 | 1 | 1 | 1 | non défini (base nulle) | nœuds |
| Archives 7B puis 1,5B · activité | 94,4444 | 100 | 5,5556 | 5,5556 | 5,8824 % | % |
| Archives 7B puis 1,5B · débit utile | 129,77 | 283,63 | 153,86 | 153,86 | 118,564 % | tokens/s |

![Comparaisons](comparaisons.svg)

## Nœuds éligibles avec affinité et limite GPU, ajout de la tolérance

Source : `brut.json`, Grille synthétique, candidats des lignes 4 et 8

La tolérance ouvre le filtre du taint dans la simulation.

**Autre explication.** Une autre demande peut déjà réserver la carte.

**Pour trancher.** Relancer candidats(True, True, True, libre=False) et vérifier le filtre de capacité.

## Archives 7B puis 1,5B · activité

Source : `brut.json`, Observations 9 et 10, activite_pct sous les deux chemins source. server_window.json, gpu_util

Le second essai montre une activité et un débit utile supérieurs.

**Autre explication.** Modèle, précision et rythme envoyé diffèrent. Les fenêtres client et serveur aussi.

**Pour trancher.** Fixer le modèle, rejouer les mêmes prompts à deux rythmes et aligner les fenêtres UTC.

## Archives 7B puis 1,5B · débit utile

Source : `brut.json`, Observations 9 et 10, tokens_utiles_s sous les deux chemins source. requests.csv, output_tokens dans les délais divisés par goodput.json, window_s

Le second essai montre une activité et un débit utile supérieurs.

**Autre explication.** Modèle, précision et rythme envoyé diffèrent. Les fenêtres client et serveur aussi.

**Pour trancher.** Fixer le modèle, rejouer les mêmes prompts à deux rythmes et aligner les fenêtres UTC.

## Portée de la décision

Le placement filtre les nœuds. Le client permet de vérifier le travail utile.

Aucun Pod créé. Un résumé par essai, sans jointure temporelle par requête. Voir les CSV d’origine pour chaque appel.
