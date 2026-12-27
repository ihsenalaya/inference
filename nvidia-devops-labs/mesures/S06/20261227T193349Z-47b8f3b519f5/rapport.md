# S06 · Mesure GPU sur deux T4 par PyTorch et NCCL, défaut limité aux processus

Campagne 20261227T193349Z-47b8f3b519f5. Du 2026-12-27T19:33:49.009667+00:00 au 2026-12-27T19:34:07.315453+00:00.
Durée de collecte locale ou de rejeu : 18,2811 s. 22 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| AllReduce 8 Kio, témoin et retour | 0,419252 | 0,51327 | 0,094018 | 0,094018 | 22,4252 % | ms |
| AllReduce 1 Mio, témoin et retour | 2,56085 | 2,56284 | 0,001986 | 0,001986 | 0,0775523 % | ms |
| AllReduce 16 Mio, témoin et retour | 35,9059 | 31,3668 | -4,53908 | 4,53908 | -12,6416 % | ms |
| Durée de 1 à 16 Mio, temoin | 2,56085 | 35,9059 | 33,345 | 33,345 | 1302,11 % | ms |
| Débit logique de 1 à 16 Mio, temoin | 0,409464 | 0,467255 | 0,0577916 | 0,0577916 | 14,114 % | Go/s |
| Durée de 1 à 16 Mio, retour | 2,56284 | 31,3668 | 28,804 | 28,804 | 1123,91 % | ms |
| Débit logique de 1 à 16 Mio, retour | 0,409146 | 0,534872 | 0,125725 | 0,125725 | 30,7287 % | Go/s |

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

La sélection de l’interface inexistante a empêché le groupe de terminer la somme. Les rangs ont de nouveau calculé 23 après retrait de cette sélection. Observations des rangs 0 et 1 pendant le défaut : interface_absente, pair_interrompu.

Transport Socket, une paire de machines et deux groupes sains. Les quinze tours sont internes à chaque taille. Aucun test de nccl-tests, de RDMA ni du chat.
