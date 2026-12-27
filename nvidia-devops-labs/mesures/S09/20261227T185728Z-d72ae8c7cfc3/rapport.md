# S09 · Recalcul des archives de novembre et simulation distincte, aucun nouveau GPU

Campagne 20261227T185728Z-d72ae8c7cfc3. Du 2026-12-27T18:57:28.472166+00:00 au 2026-12-27T18:57:28.562810+00:00.
Durée de collecte locale ou de rejeu : 0,030611 s. 767 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Archive interactive, succès seuls puis tous les envois | 100 | 100 | 0 | 0 | 0 % | % |
| Archive batch, succès seuls puis tous les envois | 98,9637 | 44,3155 | -54,6482 | 54,6482 | -55,2204 % | % |
| Premier jeton médian | 11 | 2 | -9 | 9 | -81,8182 % | s |
| Retard médian du batch | 0 | 3 | 3 | 3 | non défini (base nulle) | s |
| Chats à temps | 0 | 100 | 100 | 100 | non défini (base nulle) | % |
| Lots à temps | 100 | 50 | -50 | 50 | -50 % | % |

![Comparaisons](comparaisons.svg)

## Archive interactive, succès seuls puis tous les envois

Source : `brut.json`, 2026-11-17-baseline-7b-interactive-class/requests.csv, 300 départs sur 300 s, 0 erreurs, 300 conformes

Le second dénominateur inclut les erreurs. Les délais des demandes restent identiques.

**Autre explication.** Une capture incomplète pourrait encore sous-estimer les échecs.

**Pour trancher.** Réconcilier chaque envoi avec les journaux côté client avant de fixer le SLO.

## Archive batch, succès seuls puis tous les envois

Source : `brut.json`, 2026-11-17-baseline-7b-batch-class/requests.csv, 431 départs sur 300 s, 238 erreurs, 191 conformes

Le second dénominateur inclut les erreurs. Les délais des demandes restent identiques.

**Autre explication.** Une capture incomplète pourrait encore sous-estimer les échecs.

**Pour trancher.** Réconcilier chaque envoi avec les journaux côté client avant de fixer le SLO.

## Premier jeton médian

Source : `brut.json`, experience.py, simuler, origine=simulation, interactive, commun/dedie, ttft_s

Une file dédiée retire les longues tâches devant le chat.

**Autre explication.** Une autre durée de batch ou un ordonnanceur préemptif changerait la file.

**Pour trancher.** Réduire batch_s dans les deux bras, conserver chaque identifiant et comparer à nouveau.

## Retard médian du batch

Source : `brut.json`, experience.py, simuler, origine=simulation, batch, commun/dedie, retard_s

Avec une seule file batch dédiée, deux lots attendent leur tour.

**Autre explication.** Une autre durée de batch ou un ordonnanceur préemptif changerait la file.

**Pour trancher.** Réduire batch_s dans les deux bras, conserver chaque identifiant et comparer à nouveau.

## Chats à temps

Source : `brut.json`, experience.py, simuler, origine=simulation, interactive, commun/dedie, bon

Les deux limites sont testées sur chaque chat.

**Autre explication.** Une autre durée de batch ou un ordonnanceur préemptif changerait la file.

**Pour trancher.** Réduire batch_s dans les deux bras, conserver chaque identifiant et comparer à nouveau.

## Lots à temps

Source : `brut.json`, experience.py, simuler, origine=simulation, batch, commun/dedie, bon

Une capacité réservée au chat ne travaille plus pour le batch.

**Autre explication.** Une autre durée de batch ou un ordonnanceur préemptif changerait la file.

**Pour trancher.** Réduire batch_s dans les deux bras, conserver chaque identifiant et comparer à nouveau.

## Portée de la décision

Comparer les deux classes séparément et négocier les priorités avant de dédier un serveur.

Archives de charges différentes. Simulation FIFO sans partage matériel, batching continu, chauffe ni panne. Aucune prévision de production.
