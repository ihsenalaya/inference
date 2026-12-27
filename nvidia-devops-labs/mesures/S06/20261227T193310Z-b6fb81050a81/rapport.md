# S06 · Mesure GPU sur deux T4 par PyTorch et NCCL, défaut limité aux processus

Campagne 20261227T193310Z-b6fb81050a81. Du 2026-12-27T19:33:10.052142+00:00 au 2026-12-27T19:33:27.508956+00:00.
Durée de collecte locale ou de rejeu : 17,4369 s. 22 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| AllReduce 8 Kio, témoin et retour | 0,464998 | 0,520323 | 0,055325 | 0,055325 | 11,8979 % | ms |
| AllReduce 1 Mio, témoin et retour | 3,80164 | 2,55598 | -1,24566 | 1,24566 | -32,7663 % | ms |
| AllReduce 16 Mio, témoin et retour | 35,3793 | 34,7769 | -0,602365 | 0,602365 | -1,70259 % | ms |
| Durée de 1 à 16 Mio, temoin | 3,80164 | 35,3793 | 31,5776 | 31,5776 | 830,632 % | ms |
| Débit logique de 1 à 16 Mio, temoin | 0,275822 | 0,47421 | 0,198388 | 0,198388 | 71,9261 % | Go/s |
| Durée de 1 à 16 Mio, retour | 2,55598 | 34,7769 | 32,2209 | 32,2209 | 1260,61 % | ms |
| Débit logique de 1 à 16 Mio, retour | 0,410244 | 0,482424 | 0,0721803 | 0,0721803 | 17,5945 % | Go/s |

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
