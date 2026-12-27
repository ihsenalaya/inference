# S04 · Étude de conception, fenêtres synthétiques de mise à jour

Campagne 20261227T185725Z-51f3911c17ed. Du 2026-12-27T18:57:25.299226+00:00 au 2026-12-27T18:57:25.382599+00:00.
Durée de collecte locale ou de rejeu : 0,0106606 s. 10 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Deuxième fenêtre du scénario lent · réponses à temps | 99 | 96 | -3 | 3 | -3,0303 % | réponses sur 100 |
| Capacité disponible après retrait de la carte témoin | 6 | 5 | -1 | 1 | -16,6667 % | req/s |

![Comparaisons](comparaisons.svg)

## Deuxième fenêtre du scénario lent · réponses à temps

Source : `brut.json`, latence, reference[1] et candidat[1]

Le seuil absolu tient, la baisse dépasse la tolérance de deux points.

**Autre explication.** La distribution des longueurs de réponse pourrait avoir changé.

**Pour trancher.** Rejouer les mêmes entrées et sorties bornées sur témoin et candidat après chauffe.

## Capacité disponible après retrait de la carte témoin

Source : `brut.json`, témoin puis pointe, restant_rps avec pointe_rps fixé à 5

La réserve de 20 % disparaît dans le second scénario.

**Autre explication.** Une réduction temporaire de la charge pourrait rétablir la marge.

**Pour trancher.** Mesurer le débit utile du pool restant au trafic prévu et contrôler le SLO.

## Portée de la décision

Le test CUDA ne suffit pas pour garantir la continuité de service.

Hypothèses pédagogiques. Aucun entraînement interrompu, changement d’hôte ou test de pilote réel.
