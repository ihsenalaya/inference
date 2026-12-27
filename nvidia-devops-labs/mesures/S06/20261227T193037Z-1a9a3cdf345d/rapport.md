# S06 · Essai incomplet · deux T4 · échec de classification sur le rang 1

Campagne 20261227T193037Z-1a9a3cdf345d. Du 2026-12-27T19:30:37.806175+00:00 au 2026-12-27T19:30:56.836045+00:00.
Durée de collecte locale ou de rejeu : 19,0168 s. 22 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| AllReduce 8 Kio, témoin et retour | 0,568598 | 0,503675 | -0,064923 | 0,064923 | -11,4181 % | ms |
| AllReduce 1 Mio, témoin et retour | 2,91325 | 3,36302 | 0,44977 | 0,44977 | 15,4388 % | ms |
| AllReduce 16 Mio, témoin et retour | 37,7727 | 35,2561 | -2,51663 | 2,51663 | -6,66256 % | ms |
| Durée de 1 à 16 Mio, temoin | 2,91325 | 37,7727 | 34,8594 | 34,8594 | 1196,58 % | ms |
| Débit logique de 1 à 16 Mio, temoin | 0,359933 | 0,444163 | 0,0842293 | 0,0842293 | 23,4014 % | Go/s |
| Durée de 1 à 16 Mio, retour | 3,36302 | 35,2561 | 31,893 | 31,893 | 948,345 % | ms |
| Débit logique de 1 à 16 Mio, retour | 0,311796 | 0,475868 | 0,164072 | 0,164072 | 52,6215 % | Go/s |

![Comparaisons](comparaisons.svg)

## AllReduce 8 Kio, témoin et retour

Source : `brut.json`, observations, kind=measurement, block_B=8192, ns, médiane des 15 maxima des deux rangs

Les deux cartes reçoivent la même somme après réinitialisation du groupe. L’écart de délai reste descriptif.

**Autre explication.** Les processus, les ports de rendez-vous et le trafic ambiant ont changé entre les deux séries.

**Pour trancher.** Répéter plusieurs groupes indépendants à configuration valide et alterner les tailles.

## AllReduce 1 Mio, témoin et retour

Source : `brut.json`, observations, kind=measurement, block_B=1048576, ns, médiane des 15 maxima des deux rangs

Les deux cartes reçoivent la même somme après réinitialisation du groupe. L’écart de délai reste descriptif.

**Autre explication.** Les processus, les ports de rendez-vous et le trafic ambiant ont changé entre les deux séries.

**Pour trancher.** Répéter plusieurs groupes indépendants à configuration valide et alterner les tailles.

## AllReduce 16 Mio, témoin et retour

Source : `brut.json`, observations, kind=measurement, block_B=16777216, ns, médiane des 15 maxima des deux rangs

Les deux cartes reçoivent la même somme après réinitialisation du groupe. L’écart de délai reste descriptif.

**Autre explication.** Les processus, les ports de rendez-vous et le trafic ambiant ont changé entre les deux séries.

**Pour trancher.** Répéter plusieurs groupes indépendants à configuration valide et alterner les tailles.

## Durée de 1 à 16 Mio, temoin

Source : `brut.json`, observations, case=temoin, block_B=1048576 puis 16777216, médiane des maxima de ns

Comparer la variation du délai au facteur 16 du volume.

**Autre explication.** La taille peut faire changer l’algorithme de communication.

**Pour trancher.** Mesurer des tailles intermédiaires et relever les algorithmes pour chaque rang.

## Débit logique de 1 à 16 Mio, temoin

Source : `brut.json`, observations, case=temoin, block_B divisé par la médiane des maxima de ns

Les octets utiles par nanoseconde donnent des Go/s décimaux.

**Autre explication.** Les octets effectivement transportés dépendent du protocole et de la topologie.

**Pour trancher.** Comparer les compteurs d’interface et le volume logique sans supposer leur égalité.

## Durée de 1 à 16 Mio, retour

Source : `brut.json`, observations, case=retour, block_B=1048576 puis 16777216, médiane des maxima de ns

Comparer la variation du délai au facteur 16 du volume.

**Autre explication.** La taille peut faire changer l’algorithme de communication.

**Pour trancher.** Mesurer des tailles intermédiaires et relever les algorithmes pour chaque rang.

## Débit logique de 1 à 16 Mio, retour

Source : `brut.json`, observations, case=retour, block_B divisé par la médiane des maxima de ns

Les octets utiles par nanoseconde donnent des Go/s décimaux.

**Autre explication.** Les octets effectivement transportés dépendent du protocole et de la topologie.

**Pour trancher.** Comparer les compteurs d’interface et le volume logique sans supposer leur égalité.

## Portée de la décision

Témoin et retour numériques vérifiés. L’échec attendu sur l’interface reste indéterminé. Ne pas attribuer une expiration à cette cause sans trace explicite. Observations des rangs 0 et 1 pendant le défaut : interface_absente, non_classe.

Transport Socket, une paire de machines et deux groupes sains. Les quinze tours sont internes à chaque taille. Aucun test de nccl-tests, de RDMA ni du chat.
