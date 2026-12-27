# S01 · Simulation S01

Campagne 20261227T190720Z-04109332e41e. Du 2026-12-27T19:07:20.030542+00:00 au 2026-12-27T19:07:20.223645+00:00.
Durée de collecte locale ou de rejeu : 0,0591026 s. 12 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Multiplications terminées · repos → calcul | 0 | 102 | 102 | 102 | non défini (base nulle) | matrices/s |
| Activité de la carte · repos → calcul | 0 | 85 | 85 | 85 | non défini (base nulle) | % |
| Mémoire occupée · repos → calcul | 520 | 525 | 5 | 5 | 0,961538 % | Mio |
| Multiplications terminées · calcul → retour | 102 | 0 | -102 | 102 | -100 % | matrices/s |
| Activité de la carte · calcul → retour | 85 | 1 | -84 | 84 | -98,8235 % | % |
| Mémoire occupée · calcul → retour | 525 | 520 | -5 | 5 | -0,952381 % | Mio |

![Comparaisons](comparaisons.svg)

## Chaque relevé du même Pod

Les PID visibles appartiennent à la vue du pilote. Un nombre égal au PID du conteneur ne prouve pas une identité commune. Les opérations de chauffe sont exclues des comparaisons.

| Cycle | Phase | Durée (s) | Opérations | Activité (%) | Mémoire (Mio) | PID visibles | Contrôle |
|---|---|---:|---:|---:|---:|---|---:|
| 1 | repos | 2 | 0 | 0 | 12 | aucun | — |
| 1 | chauffe | 0,5 | 3 | 40 | 520 | 17 | 2048 |
| 1 | calcul | 4 | 400 | 84 | 524 | 17 | 2048 |
| 1 | retour | 2 | 0 | 1 | 520 | 17 | — |
| 2 | repos | 2 | 0 | 0 | 520 | 17 | — |
| 2 | chauffe | 0,5 | 3 | 40 | 520 | 17 | 2048 |
| 2 | calcul | 4 | 408 | 85 | 525 | 17 | 2048 |
| 2 | retour | 2 | 0 | 1 | 520 | 17 | — |
| 3 | repos | 2 | 0 | 0 | 520 | 17 | — |
| 3 | chauffe | 0,5 | 3 | 40 | 520 | 17 | 2048 |
| 3 | calcul | 4 | 416 | 86 | 526 | 17 | 2048 |
| 3 | retour | 2 | 0 | 1 | 520 | 17 | — |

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

Trace synthétique uniquement. Sur trois fenêtres de calcul, 3 présentent uniquement le même numéro de PID que l’application. Les opérations sont terminées et vérifiées durant la charge. 

Un PID numérique peut désigner autre chose dans un autre espace de noms. Pas de part individuelle déduite des compteurs globaux. Les cycles partagent le même processus. Aucun GPU mesuré.
