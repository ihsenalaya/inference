# S06 · Réanalyse d’une archive GPU et maquette locale CPU séparée

Campagne 20261227T185726Z-166032e01f86. Du 2026-12-27T18:57:26.096261+00:00 au 2026-12-27T18:57:26.335319+00:00.
Durée de collecte locale ou de rejeu : 0,178469 s. 102 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| AllReduce de 8 Kio à 1 Mio | 0,625868 | 3,01504 | 2,38917 | 2,38917 | 381,738 % | ms |
| AllReduce de 1 à 16 Mio | 3,01504 | 37,668 | 34,6529 | 34,6529 | 1149,33 % | ms |
| Débit logique de 1 à 16 Mio | 0,347782 | 0,445397 | 0,0976159 | 0,0976159 | 28,0682 % | Go/s |

![Comparaisons](comparaisons.svg)

## AllReduce de 8 Kio à 1 Mio

Source : `brut.json`, aks-allreduce-20261227.json, detail[].ns → observations.ns, médiane de 15 maxima par tour, 8192 puis 1048576 octets

Le délai croît avec le volume sur cette paire.

**Autre explication.** Les tailles ont été essayées dans un ordre fixe, un voisin bruyant peut intervenir.

**Pour trancher.** Alterner les tailles sur trois lancements et comparer les durées des deux rangs.

## AllReduce de 1 à 16 Mio

Source : `brut.json`, aks-allreduce-20261227.json, detail[].ns → observations.ns, médiane de 15 maxima par tour, 1048576 puis 16777216 octets

Le délai croît avec le volume sur cette paire.

**Autre explication.** Les tailles ont été essayées dans un ordre fixe, un voisin bruyant peut intervenir.

**Pour trancher.** Alterner les tailles sur trois lancements et comparer les durées des deux rangs.

## Débit logique de 1 à 16 Mio

Source : `brut.json`, aks-allreduce-20261227.json, observations.block_B / médiane des maxima de observations.ns

Le volume utile par seconde inclut les frais de synchronisation.

**Autre explication.** Le protocole de communication peut changer avec la taille.

**Pour trancher.** Relever les traces de sélection NCCL et les octets transmis sur chaque interface.

## Portée de la décision

Archive des deux T4 vérifiée. Maquette de non-participation conforme.

Une session PyTorch archivée. Les sockets locales ne testent ni NCCL ni la liaison Azure. Nouveau test nccl-tests et RDMA en attente.
