# S01 · Mesure CUDA sur T4

Campagne 20261227T192930Z-b8b4192331c3. Du 2026-12-27T19:29:30.347713+00:00 au 2026-12-27T19:30:15.692211+00:00.
Durée de collecte locale ou de rejeu : 45,3143 s. 12 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Multiplications terminées · repos → calcul | 0 | 331,678 | 331,678 | 331,678 | non défini (base nulle) | matrices/s |
| Activité de la carte · repos → calcul | 0 | 100 | 100 | 100 | non défini (base nulle) | % |
| Mémoire occupée · repos → calcul | 183 | 199 | 16 | 16 | 8,74317 % | Mio |
| Multiplications terminées · calcul → retour | 331,678 | 0 | -331,678 | 331,678 | -100 % | matrices/s |
| Activité de la carte · calcul → retour | 100 | 0 | -100 | 100 | -100 % | % |
| Mémoire occupée · calcul → retour | 199 | 199 | 0 | 0 | 0 % | Mio |

![Comparaisons](comparaisons.svg)

## Chaque relevé du même Pod

Les PID visibles appartiennent à la vue du pilote. Un nombre égal au PID du conteneur ne prouve pas une identité commune. Les opérations de chauffe sont exclues des comparaisons.

| Cycle | Phase | Durée (s) | Opérations | Activité (%) | Mémoire (Mio) | PID visibles | Contrôle |
|---|---|---:|---:|---:|---:|---|---:|
| 1 | repos | 2,05977 | 0 | 0 | 0 | aucun | — |
| 1 | chauffe | 0,03388 | 3 | 0 | 183 | 41180 | 2048.0 |
| 1 | calcul | 4,01974 | 1368 | 100 | 183 | 41180 | 2048.0 |
| 1 | retour | 2,07101 | 0 | 0 | 183 | 41180 | — |
| 2 | repos | 2,09044 | 0 | 0 | 183 | 41180 | — |
| 2 | chauffe | 0,0181899 | 3 | 0 | 199 | 41180 | 2048.0 |
| 2 | calcul | 4,00388 | 1328 | 100 | 199 | 41180 | 2048.0 |
| 2 | retour | 2,04464 | 0 | 0 | 199 | 41180 | — |
| 3 | repos | 2,06118 | 0 | 0 | 199 | 41180 | — |
| 3 | chauffe | 0,0181923 | 3 | 0 | 199 | 41180 | 2048.0 |
| 3 | calcul | 4,00999 | 1304 | 100 | 199 | 41180 | 2048.0 |
| 3 | retour | 2,09062 | 0 | 0 | 199 | 41180 | — |

Matériel : Tesla T4. Pilote 580.95.05, PyTorch 2.13.0+cu130, CUDA 13.0. CPU et GPU sont observés depuis le même Pod. PID interne 1.
Les identités du Pod et du nœud ont été vérifiées à la collecte, puis remplacées par des alias. L’UUID du GPU est représenté par une empreinte stable sur les douze relevés.

## Multiplications terminées · repos → calcul

Source : `brut.json`, observations, médiane de operations / duree_s par phase, cycles 1 à 3, hors chauffe

Le compteur attend la fin du calcul et contrôle deux cellules.

**Autre explication.** Un lot très petit ferait surtout apparaître le coût de lancement.

**Pour trancher.** Refaire avec une autre taille de lot, durée fixe.

## Activité de la carte · repos → calcul

Source : `brut.json`, observations, médiane de gpu_pct par phase, cycles 1 à 3, hors chauffe

Un échantillon indique une occupation dans la fenêtre du pilote.

**Autre explication.** Un voisin peut avoir exécuté un noyau.

**Pour trancher.** Croiser PID, cgroup et UUID côté hôte sur une carte isolée.

## Mémoire occupée · repos → calcul

Source : `brut.json`, observations, médiane de mem_mio par phase, cycles 1 à 3, hors chauffe

La mémoire est observée sur la carte entière.

**Autre explication.** Le contexte et le cache peuvent persister au repos.

**Pour trancher.** Observer après sortie du processus et contrôler les autres clients.

## Multiplications terminées · calcul → retour

Source : `brut.json`, observations, médiane de operations / duree_s par phase, cycles 1 à 3, hors chauffe

Le compteur attend la fin du calcul et contrôle deux cellules.

**Autre explication.** Un lot très petit ferait surtout apparaître le coût de lancement.

**Pour trancher.** Refaire avec une autre taille de lot, durée fixe.

## Activité de la carte · calcul → retour

Source : `brut.json`, observations, médiane de gpu_pct par phase, cycles 1 à 3, hors chauffe

Un échantillon indique une occupation dans la fenêtre du pilote.

**Autre explication.** Un voisin peut avoir exécuté un noyau.

**Pour trancher.** Croiser PID, cgroup et UUID côté hôte sur une carte isolée.

## Mémoire occupée · calcul → retour

Source : `brut.json`, observations, médiane de mem_mio par phase, cycles 1 à 3, hors chauffe

La mémoire est observée sur la carte entière.

**Autre explication.** Le contexte et le cache peuvent persister au repos.

**Pour trancher.** Observer après sortie du processus et contrôler les autres clients.

## Portée de la décision

Sur trois fenêtres de calcul, 0 présentent uniquement le même numéro de PID que l’application. Les opérations sont terminées et vérifiées durant la charge. Les UUID CUDA et NVIDIA concordent. Les tenseurs de ce processus occupent une médiane de 40.12 Mio en calcul. L’intervalle médian entre événements CUDA est de 4010.22 ms. 

Un PID numérique peut désigner autre chose dans un autre espace de noms. Pas de part individuelle déduite des compteurs globaux. Les cycles partagent le même processus. Un intervalle entre événements CUDA inclut les éventuels temps morts du flux. Il ne mesure pas l’activité exclusive des unités de calcul.
