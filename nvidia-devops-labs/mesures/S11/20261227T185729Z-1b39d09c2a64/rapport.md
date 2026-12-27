# S11 · Calcul déterministe sur hypothèses tarifaires fictives

Campagne 20261227T185729Z-1b39d09c2a64. Du 2026-12-27T18:57:29.686201+00:00 au 2026-12-27T18:57:29.764643+00:00.
Durée de collecte locale ou de rejeu : 0,0105413 s. 6 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Planifié +0 min ou continu à 30 USD/GPU-h | 7200 | 43200 | 36000 | 36000 | 500 % | USD |
| Planifié +15 min ou continu à 30 USD/GPU-h | 7650 | 43200 | 35550 | 35550 | 464,706 % | USD |
| Planifié +0 min ou continu à 35 USD/GPU-h | 8400 | 50400 | 42000 | 42000 | 500 % | USD |
| Planifié +15 min ou continu à 35 USD/GPU-h | 8925 | 50400 | 41475 | 41475 | 464,706 % | USD |
| Planifié +0 min ou continu à 40 USD/GPU-h | 9600 | 57600 | 48000 | 48000 | 500 % | USD |
| Planifié +15 min ou continu à 40 USD/GPU-h | 10200 | 57600 | 47400 | 47400 | 464,706 % | USD |

![Comparaisons](comparaisons.svg)

## Planifié +0 min ou continu à 30 USD/GPU-h

Source : `brut.json`, experience.py, hypothèse 1, gpu × jours × minutes quotidiennes / 60 × tarif_usd_gpu_h

Le surcoût est de 36000 USD. 18 incidents évitables pour couvrir la différence.

**Autre explication.** Une capacité maintenue chaude pourrait aussi tomber en panne.

**Pour trancher.** Mesurer la perte réellement évitée avec deux calendriers sur un trafic comparable.

## Planifié +15 min ou continu à 30 USD/GPU-h

Source : `brut.json`, experience.py, hypothèse 2, gpu × jours × minutes quotidiennes / 60 × tarif_usd_gpu_h

Le surcoût est de 35550 USD. 18 incidents évitables pour couvrir la différence.

**Autre explication.** Une capacité maintenue chaude pourrait aussi tomber en panne.

**Pour trancher.** Mesurer la perte réellement évitée avec deux calendriers sur un trafic comparable.

## Planifié +0 min ou continu à 35 USD/GPU-h

Source : `brut.json`, experience.py, hypothèse 3, gpu × jours × minutes quotidiennes / 60 × tarif_usd_gpu_h

Le surcoût est de 42000 USD. 21 incidents évitables pour couvrir la différence.

**Autre explication.** Une capacité maintenue chaude pourrait aussi tomber en panne.

**Pour trancher.** Mesurer la perte réellement évitée avec deux calendriers sur un trafic comparable.

## Planifié +15 min ou continu à 35 USD/GPU-h

Source : `brut.json`, experience.py, hypothèse 4, gpu × jours × minutes quotidiennes / 60 × tarif_usd_gpu_h

Le surcoût est de 41475 USD. 21 incidents évitables pour couvrir la différence.

**Autre explication.** Une capacité maintenue chaude pourrait aussi tomber en panne.

**Pour trancher.** Mesurer la perte réellement évitée avec deux calendriers sur un trafic comparable.

## Planifié +0 min ou continu à 40 USD/GPU-h

Source : `brut.json`, experience.py, hypothèse 5, gpu × jours × minutes quotidiennes / 60 × tarif_usd_gpu_h

Le surcoût est de 48000 USD. 24 incidents évitables pour couvrir la différence.

**Autre explication.** Une capacité maintenue chaude pourrait aussi tomber en panne.

**Pour trancher.** Mesurer la perte réellement évitée avec deux calendriers sur un trafic comparable.

## Planifié +15 min ou continu à 40 USD/GPU-h

Source : `brut.json`, experience.py, hypothèse 6, gpu × jours × minutes quotidiennes / 60 × tarif_usd_gpu_h

Le surcoût est de 47400 USD. 24 incidents évitables pour couvrir la différence.

**Autre explication.** Une capacité maintenue chaude pourrait aussi tomber en panne.

**Pour trancher.** Mesurer la perte réellement évitée avec deux calendriers sur un trafic comparable.

## Portée de la décision

Comparer la perte réellement évitable au surcoût. À égalité, les deux budgets se valent.

Ni devis Azure, ni historique de demande, ni preuve de disponibilité. Aucune dépense engagée.
