# Module 1 · Refaire les calculs et préparer une comparaison

[Retour au cours](01-mesurer-sans-se-tromper.md) · [Carnet](CARNET.md#module-1)

Cette page est facultative. Pour les trois répétitions, vous pouvez aller directement au [débit de texte et aux 5,5 %](#debit) ou au [calcul des 29,1 %](#variation). Utilisez-la si vous voulez vérifier comment on obtient un percentile à partir d’un tableau, distinguer deux débits ou préparer une expérience avec un nouveau réglage.

<a id="recalculer"></a>
## Recalculer un p95 à partir de 240 attentes

Pour cette vérification, changeons de dossier. **Il s’agit d’un autre essai**, le 23 décembre, à travers la passerelle. Le [fichier de configuration](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/config.yaml#L36-L45) contient un seul palier. On utilisera donc `stage_0`. Dans cet essai, la tâche du banc a conservé le détail des requêtes en convertissant les mesures d’inference-perf en [`requests.csv`](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/requests.csv).

Un **CSV** est un tableau enregistré sous forme de texte. La ligne d’en-tête nomme les colonnes. Chaque ligne suivante représente une question. `error` vaut 0 pour les 240 questions et `ttft` donne le délai en secondes avant le premier texte.

1. Triez numériquement les 240 valeurs de `ttft` de la plus petite à la plus grande. Comptez à partir de 1, sans compter le titre. Les rangs 228 et 229 donnent environ 1,927626691 et 1,955453466 s.
2. Pour retrouver ici le résultat du rapport, répartissez les 240 valeurs entre le rang 1 et le rang 240. Il y a 239 intervalles. Avancez de 95 % du chemin. Vous arrivez au rang **1 + 239 × 0,95 = 228,05**.
3. On se trouve à 5 % du chemin entre la 228ᵉ et la 229ᵉ valeur. Calculez **1,927626691 + 0,05 × (1,955453466 − 1,927626691) ≈ 1,929018 s**. Cette façon de calculer entre deux observations s’appelle une *interpolation*.
4. Vérifiez le résultat dans [`stage_0_lifecycle_metrics.json`](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/stage_0_lifecycle_metrics.json), sous `time_to_first_token` puis `p95`.

Pourquoi [`goodput.json`](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/goodput.json) affiche-t-il environ 1,928 s ? Dans [`tests/goodput.py`](../../tests/goodput.py), la fonction `pct` arrondit l’indice et retient une observation du tableau. Pour comparer deux tests, vérifiez que les percentiles ont été calculés de la même façon.

## Retour au 7B du 17 novembre

### Pourquoi le rythme d’envoi compte

En **boucle ouverte**, le banc planifie les envois indépendamment des réponses. Si le service ralentit, de nouvelles questions continuent d’arriver. Elles peuvent s’accumuler dans une file d’attente. C’est le mode utilisé ici. Vérifiez que le banc lui-même a pu suivre la cadence prévue.

En **boucle fermée**, chaque client attend la fin de sa réponse avant de poser sa question suivante. Avec dix clients et des réponses de deux secondes, on obtient environ cinq envois par seconde. Si les réponses prennent cinq secondes, le rythme tombe à deux envois par seconde. La demande s’adapte au ralentissement du service. Ce mode convient pour étudier un nombre fixe de conversations simultanées.


<details>
<summary>Vérifier la cadence dans le rapport de la première répétition</summary>

Le [fichier de l’essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json) donne trois débits.

1. `load_summary.requested_rate` indique la consigne de **1 req/s**.
2. `load_summary.achieved_rate` indique **1,003 envoi/s**. Le banc compte 300 envois sur 299,02 s entre le premier et le dernier.
3. `successes.throughput.requests_per_sec` indique **0,979 réussite/s**. Le banc attend aussi les dernières réponses et mesure 306,55 s au total. On retrouve `300 ÷ 306,55 ≈ 0,979`.

Les 300 requêtes ont réussi. L’écart entre 1 et 0,979 ne représente donc pas un taux d’erreur. Quand le rythme demandé dépasse franchement les possibilités du banc ou du service, les trois valeurs peuvent diverger davantage. La [fiche du module 2](02-approfondir-les-indicateurs.md#debit) montre pourquoi on doit préciser la durée utilisée pour chaque débit.

</details>

<a id="comparabilite"></a>
<details>
<summary>Contrôler la comparabilité des trois essais dans les archives</summary>

Comparez les fichiers `config.yaml` des [essais 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml), [2](../../results/2026-11-17-baseline-7b-steady-noise-r2/config.yaml) et [3](../../results/2026-11-17-baseline-7b-steady-noise-r3/config.yaml). La cible, le profil, les durées et les cadences concordent. La valeur `base_seed`, qui initialise les tirages aléatoires, change. Les moyennes des entrées évoluent aussi, de 509,45 à 514,01 puis 522,12 tokens.

La révision Git consignée dans [les métadonnées de l’essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/meta.json) diffère de celle des [essais 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/meta.json) et [3](../../results/2026-11-17-baseline-7b-steady-noise-r3/meta.json). Entre ces révisions, le dépôt ajoute notamment le [script de répétition](../../tests/repeat_steady.sh). Les profils de charge et la configuration de service comparés restent identiques. Une référence Git locale ne suffit pas à vérifier tout l’état de la machine pendant l’essai.

Pour reproduire le calcul des tokens/s, utilisez `successes.output_len.mean × successes.count ÷ benchmark_time_seconds`. Le champ voisin `output_tokens.mean` donne des valeurs légèrement différentes. Pour comparer à l’indicateur du banc, vérifiez toujours votre résultat contre `successes.throughput.output_tokens_per_sec`.

</details>

Pour documenter la différence de révision, le [changement entre les deux versions](https://github.com/ihsenalaya/inference/compare/477927a...1c72c8c) porte sur les tableaux de bord, les règles et le script de répétition. On ne peut pas attribuer le premier lancement à ce script d’après sa seule présence dans le dépôt actuel.

<a id="entre-tokens"></a>
## Pourquoi mesurer aussi le temps entre deux tokens ?

Vous envoyez une question à 14 h 00 min 00 s. Les premiers mots apparaissent à 14 h 00 min 02 s. La réponse se termine à 14 h 00 min 12 s. Avez-vous attendu 2 secondes ou 12 secondes ? Cela dépend du moment qui vous intéresse.

Un modèle de langage produit des fragments de texte appelés **tokens**. Un token peut être un mot ou une partie de mot. Pour cette réponse, supposons que le modèle ait produit 101 tokens.

| Ce que vous observez | Nom de la mesure | Calcul sur cet exemple |
|---|---|---|
| Le délai avant le premier fragment de réponse | **TTFT** (*Time To First Token*) | 2 s après l’envoi |
| Le temps moyen entre deux tokens, une fois la réponse commencée | **TPOT** (*Time Per Output Token*) | 10 s pour 100 intervalles, soit 0,10 s ou 100 ms |
| La durée de toute la requête | **Latence de bout en bout** | 12 s après l’envoi, attente initiale comprise |

Le **débit** mesure combien de travail le service accomplit par seconde. On peut compter les requêtes terminées par seconde (req/s) ou les tokens de sortie par seconde (tokens/s). Si le modèle produit des réponses plus longues pour autant de personnes dans le même temps, le nombre de tokens par seconde augmente.

**Choisissez le critère avant de regarder les résultats.** Dans ce cours, vous cherchez à réduire l’attente des personnes qui restent le plus longtemps devant un écran vide. Vous suivrez donc le délai avant le premier token, en portant une attention particulière aux réponses lentes.

<a id="debit"></a>
## Pourquoi parle-t-on aussi de 5,5 % ?

Le [cas pratique du module 1](01-mesurer-sans-se-tromper.md#debit) montre pourquoi on peut produire plus de texte et faire attendre les utilisateurs plus longtemps. Pour vérifier le calcul, ouvrez [le rapport 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L108-L115) et [le rapport 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L108-L115). Dans `successes`, la rubrique `throughput` donne les débits mesurés par le client.

| Qu’a-t-on compté ? | Champ du rapport | Essai 2 | Essai 3 |
|---|---|---:|---:|
| Fragments de texte produits chaque seconde | `output_tokens_per_sec` | 140,9 | 148,7 |
| Réponses terminées avec succès chaque seconde | `requests_per_sec` | 0,977 | 0,980 |
| Nombre moyen de tokens par réponse | `output_len` puis `mean` | 144,24 | 151,72 |
| Délai des débuts de réponse les plus lents, au p95 | `time_to_first_token` puis `p95` | 1,954 s | 2,855 s |

**Pourquoi diviser par 140,9 ?** On cherche ce que représentent les 7,8 tokens supplémentaires par seconde par rapport au point de départ, l’essai 2. On calcule (148,7 − 140,9) ÷ 140,9 × 100 ≈ **+5,5 %**.

### D’où viennent 140,9 et 148,7 ?

Le rapport compte aussi le temps nécessaire pour terminer les réponses après le dernier envoi. Cherchez `benchmark_time_seconds` en haut du fichier pour retrouver cette durée totale. Les cinq minutes du plan concernent les **départs** des questions.

| Calcul à refaire | Essai 2 | Essai 3 |
|---|---:|---:|
| Longueur moyenne (`output_len.mean`) × nombre de réponses (`successes.count`) | 144,24333… × 300 = 43 273 tokens | 151,71666… × 300 = 45 515 tokens |
| Tokens divisés par la durée totale | 43 273 ÷ 307,14 ≈ **140,9 tokens/s** | 45 515 ÷ 306,11 ≈ **148,7 tokens/s** |
| Réponses divisées par cette même durée | 300 ÷ 307,14 ≈ **0,977 réponse/s** | 300 ÷ 306,11 ≈ **0,980 réponse/s** |

Ce calcul reproduit le débit du rapport client. Dans les [contrôles de l’essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/validation.json), inference-perf signale des différences entre son comptage de tokens et celui du serveur. Gardez donc la même convention quand vous comparez les essais.

**Vérification en sens inverse.** Le débit de texte s’obtient aussi en multipliant le nombre de réponses par seconde par leur longueur moyenne. Avec les chiffres arrondis, 0,980 réponse/s × 151,72 tokens/réponse ≈ 148,7 tokens/s.

**Revenons à la personne devant l’écran.** Pour son attente, le calcul utile est 2,855 − 1,954 = **0,901 s de plus au p95**. Le début des réponses lentes s’est fait attendre davantage alors que le débit de texte augmentait. Ces deux observations sont compatibles.

## Préparer une comparaison entre deux réglages

Dans la [séance du 30 décembre](01-mesurer-sans-se-tromper.md#rejeu), la configuration de référence s’appelle **B** et la variante **C**. Seule C fixe `max-num-seqs` à 16 pour limiter le nombre de séquences traitées ensemble. A désigne la séance historique de novembre, avec d’autres demandes.

Avant de lancer un nouvel essai, écrivez votre décision à l’avance.

1. **Quel résultat serait utile ?** Par exemple, diminuer d’au moins 0,3 s la moyenne des p95 du premier token. Ce chiffre est une hypothèse pédagogique. En pratique, choisissez-le avec les personnes qui utilisent le service.
2. **Que faut-il préserver ?** Surveillez aussi les erreurs, le nombre de réponses servies et la durée totale. Un p95 calculé uniquement sur les réussites peut baisser si les requêtes lentes se mettent à échouer.
3. **Que faut-il garder identique ?** Même modèle, machine, trajet, texte ou tirages comparables, rythme, échauffement, durée et méthode de calcul. Consignez ce qui peut varier.
4. **Comment recueillir les mesures ?** Prévoyez plusieurs essais de chaque côté. Alternez B et C pour limiter le risque de confondre l’effet du réglage avec un changement de la machine en cours de séance.
5. **Comment juger ?** Calculez la différence entre les moyennes des deux séries. Estimez aussi l’incertitude de cette différence à partir des deux séries. Si les données restent compatibles avec une dégradation comme avec une amélioration, le verdict reste ouvert.

### Lire une conclusion sans connaître les formules

Un **intervalle de confiance** permet d’exprimer l’incertitude autour d’un écart mesuré. Prenez la moyenne des différences C moins B. Pour un délai, une valeur négative correspond à une amélioration.

Les trois exemples ci-dessous sont **fictifs**. Le gain utile choisi est toujours de 0,3 s. Essayez de décider avant de lire la dernière colonne.

| Intervalle estimé pour C − B | Ce que les valeurs permettent encore | Décision prudente |
|---|---|---|
| De −0,8 à +0,2 s | Une baisse ou une hausse du délai | L’effet reste incertain. |
| De −0,5 à −0,1 s | Une baisse qui pourrait se limiter à 0,1 s | L’amélioration paraît réelle, mais son utilité reste incertaine. |
| De −0,7 à −0,4 s | Une baisse d’au moins 0,4 s sur tout l’intervalle | L’objectif de 0,3 s est soutenu par les données. Vérifiez aussi les erreurs et le débit. |

Sur la T4, [la séance](../../results/2026-12-30-aks-t4-rejeu-bc/README.md) s’est arrêtée après trois paires et un passage isolé. L’intervalle prévu exigeait dix paires. On se limite donc à décrire les différences observées.

<a id="variation"></a>
## Combien représentent les écarts entre les trois p95 en pourcentage ?

Le [calcul du bruit dans le cours](01-mesurer-sans-se-tromper.md#bruit) part des trois p95 arrondis au millième de seconde. La moyenne obtenue à la main vaut environ **2,154 s**. Avec toutes les décimales du JSON, elle vaut **2,15346 s**. Dans les deux cas, le coefficient de variation arrondi à une décimale vaut **29,1 %**.

Le programme [`tests/noise.py`](../../tests/noise.py) lit les trois rapports. Il compare les **trois p95**, un par répétition. On lui demande de résumer leur dispersion pour la comparer à celle d’autres mesures, par exemple le nombre de réponses par seconde.

1. **Chercher un centre.** On additionne les trois p95 et on divise par trois. Gardons cinq décimales pour limiter l’arrondi. (1,65165 + 1,95384 + 2,85488) ÷ 3 ≈ **2,15346 s**.
2. **Mesurer la dispersion autour de ce centre.** L’**écart-type** est une mesure de cette dispersion exprimée ici en secondes. Il vaut **0,626 s**. Ouvrez le calcul ci-dessous pour voir comment on le trouve.
3. **Rapporter la dispersion à la taille de la mesure.** On divise l’écart-type par la moyenne puis on multiplie par 100. On obtient **0,626 ÷ 2,15346 × 100 ≈ 29,1 %**. C’est le **coefficient de variation**, abrégé **CV**.

<details>
<summary>Refaire à la main le calcul de 0,626 s</summary>

Les écarts au centre sont parfois négatifs, parfois positifs. Leur somme s’annule. Pour mesurer leur taille, on multiplie chaque écart par lui-même. Les chiffres ci-dessous sont arrondis après calcul.

| Essai | p95 en s | p95 moins moyenne, en s | Écart multiplié par lui-même, en s² |
|---|---:|---:|---:|
| 1 | 1,65165 | −0,50180 | 0,25181 |
| 2 | 1,95384 | −0,19962 | 0,03985 |
| 3 | 2,85488 | +0,70142 | 0,49200 |

- La somme des carrés vaut environ **0,78365 s²**.
- Nous avons trois observations pour estimer la variation de futurs essais. Le programme utilise l’écart-type d’échantillon. On divise par **3 − 1 = 2**, car on a déjà utilisé les données pour estimer le centre. Dès que la moyenne et deux écarts sont fixés, le troisième est imposé. On obtient environ 0,39183 s².
- La racine carrée ramène aux secondes. √0,39183 ≈ **0,626 s**.

Pour refaire ce calcul hors ligne, avec Python 3 depuis la racine du dépôt, lisez seulement les trois dossiers existants.

```bash
python3 tests/noise.py "results/2026-11-17-baseline-7b-steady-noise-r[123]"
```

Sur la ligne `TTFT p95 (s)`, la première colonne de résultat indique **1,954**. C’est la **médiane**, la valeur du milieu parmi les trois p95. Le programme utilise la **moyenne** pour calculer le CV. Il ne l’affiche pas dans cette colonne.

</details>

**Comment l’interpréter ?** La variation relative des p95 atteint 29,1 %, contre environ 0,2 % pour le nombre de réponses terminées par seconde. Le service peut donc terminer presque autant de réponses à chaque essai tout en faisant attendre davantage certaines personnes. Les 29,1 % ne comptent aucune personne en retard. Ils ne donnent pas non plus une marge d’erreur de ±29,1 %. Trois essais donnent un premier repère fragile.

<details>
<summary>Comparer la dispersion du 7B et du 1,5B</summary>

Le [calcul du dépôt](../../tests/noise.py) porte sur les valeurs avant arrondi. Le tableau compare les trois essais du 7B aux trois essais du modèle plus petit, le [1,5B, essai 1](../../results/2026-11-17-small-fp16-steady-noise-r1/stage_1_lifecycle_metrics.json), [essai 2](../../results/2026-11-17-small-fp16-steady-noise-r2/stage_1_lifecycle_metrics.json) et [essai 3](../../results/2026-11-17-small-fp16-steady-noise-r3/stage_1_lifecycle_metrics.json). Chaque médiane est la valeur du milieu parmi les trois répétitions.

| Indicateur | 7B à 1 req/s, médiane | CV | 1,5B à 2 req/s, médiane | CV |
|---|---:|---:|---:|---:|
| TTFT p50 | 0,666 s | 10,5 % | 0,200 s | 2,0 % |
| TTFT p95 | 1,954 s | 29,1 % | 0,416 s | 6,9 % |
| TPOT p50 | 69,6 ms | 2,3 % | 25,6 ms | 0,7 % |
| TPOT p95 | 130,6 ms | 18,7 % | 35,9 ms | 4,9 % |
| Durée totale p95 | 23,5 s | 22,0 % | 7,73 s | 2,3 % |
| Tokens de sortie/s | 146,0 | 2,7 % | 283,1 | 0,7 % |
| Réussites/s | 0,979 | 0,2 % | 1,975 | 0,2 % |
| Échecs | 0 | Indéfini | 0 | Indéfini |

**Pourquoi « indéfini » pour les échecs ?** Trois essais à zéro échec donnent une moyenne de zéro. Diviser par zéro est impossible. Le script `noise.py` affiche 0,0 % sur cette ligne car il remplace la moyenne nulle par 1 dans sa formule. Retenez simplement qu’aucun échec n’a été observé.

Les deux séries diffèrent par le modèle, le format des poids, le débit demandé et l’installation. L’écart de dispersion n’est pas attribuable à la seule taille du modèle. La proximité d’une saturation pourrait amplifier les variations de la file d’attente. Il faudrait l’étudier sous des charges comparables.

</details>

<details>
<summary>Approfondir · Calculer une marge à 95 % et planifier les répétitions</summary>

Cet exercice de planification utilise la dispersion de novembre pour imaginer deux séries **indépendantes**, X et Y. La méthode suppose une dispersion comparable des deux versions et des valeurs approximativement normales d’un essai à l’autre. Avec trois répétitions, on vérifie mal ces hypothèses. Pour les [paires B et C de décembre](../../tests/rejeu/README.md), on travaille directement sur les différences au sein des paires.

Avec `n` essais de chaque côté, notez `sX` et `sY` les écarts-types des répétitions. Pour l’indicateur choisi, vous disposez d’une valeur par essai.

```text
écart-type commun = √((sX² + sY²) / 2)
marge à 95 % = coefficient de Student × √(2 / n) × écart-type commun
intervalle = (moyenne Y − moyenne X) ± marge
```

Avec trois essais de chaque côté, les quatre degrés de liberté donnent un coefficient d’environ 2,776. Le facteur total vaut `2,776 × √(2 ÷ 3) ≈ 2,27`. En supposant que les deux séries varient comme en novembre, la marge prévue pour le TTFT p95 vaut `2,27 × 0,626 ≈ 1,42 s`, soit environ **66 %** de la moyenne de référence. C’est large face au gain de 0,3 s envisagé. Il faudrait recalculer la marge avec les deux écarts-types réellement observés.

| Répétitions X et Y | Facteur approximatif | Marge prévue pour le TPOT p50 du 7B | Marge prévue pour le TTFT p95 du 7B |
|---|---:|---:|---:|
| 3 et 3 | 2,27 | 5,3 % | 65,9 % |
| 5 et 5 | 1,46 | 3,4 % | 42,4 % |
| 10 et 10 | 0,94 | 2,2 % | 27,3 % |
| 20 et 20 | 0,64 | 1,5 % | 18,6 % |

Ces chiffres aident à prévoir l’effort. Ils ne garantissent pas qu’un effet sera détecté. Avec une seule répétition de la variante, on ne peut même pas estimer sa dispersion propre. Dix répétitions de chaque côté représentent déjà deux heures d’envoi prévu, hors démarrage et attente des dernières réponses.

Les p95 varient davantage ici que le temps médian par token. Si le problème des utilisateurs porte sur le premier token, gardez cet indicateur. Vous pouvez prévoir davantage de répétitions ou tester des essais plus longs en mesurant à nouveau la dispersion des deux côtés. Pour l’[expérience V1 sur les textes longs](../sre/EXPERIENCE-V1.md), il faut établir une nouvelle référence.

</details>

<a id="covariance"></a>
## Quand le premier mot tarde, est-ce que la réponse finit tard aussi ?

La **covariance** sert à regarder comment deux mesures varient ensemble. On peut parfaitement calculer le bruit de la section précédente sans elle. Le script `tests/noise.py` calcule le CV. Le calcul qui suit est un exercice séparé.

Pour commencer, prenez l’essai 3. Ses premiers mots tardent davantage que la moyenne des trois essais. Sa réponse complète tarde aussi davantage. C’est le premier indice que les deux mesures vont dans le même sens.

Pour chaque essai, on associe le p95 du premier texte au p95 de la durée totale (`request_latency`). On obtient **trois couples de mesures**, un par essai. Les liens ouvrent le deuxième chiffre dans le rapport.

| Essai | Premier texte au p95 | Fin au p95 |
|---|---:|---:|
| 1 | 1,652 s | [23,477 s](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L28-L40) |
| 2 | 1,954 s | [22,710 s](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L28-L40) |
| 3 | 2,855 s | [33,154 s](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L28-L40) |
| Moyenne arrondie | **2,154 s** | **26,447 s** |

**Pourquoi multiplier ?** On cherche à repérer les essais où les deux délais sont du même côté de leur moyenne. Deux nombres positifs multipliés ensemble donnent un résultat positif. Deux nombres négatifs aussi. Si l’un est positif et l’autre négatif, le résultat devient négatif.

Calculons ensemble la troisième ligne.

1. Début de réponse · 2,855 − 2,154 = **+0,701 s** par rapport à la moyenne des débuts.
2. Fin de réponse · 33,154 − 26,447 = **+6,707 s** par rapport à la moyenne des fins.
3. Les deux délais dépassent leur moyenne. Le produit est donc positif. **0,701 × 6,707 ≈ 4,70 s²**. Les secondes au carré viennent de la multiplication de deux durées.

On fait le même calcul pour les trois lignes.

| Essai | Écart du début × écart de la fin | Produit arrondi |
|---|---|---:|
| 1 | (−0,502) × (−2,970) | +1,49 s² |
| 2 | (−0,200) × (−3,737) | +0,75 s² |
| 3 | (+0,701) × (+6,707) | +4,70 s² |

La covariance de cet échantillon vaut **(1,49 + 0,75 + 4,70) ÷ (3 − 1) ≈ 3,47 s²**.

**Comment lire +3,47 s² ?** Regardez d’abord le signe. Dans les deux premiers essais, les deux délais sont sous leur moyenne respective. Dans le troisième, ils sont tous les deux au-dessus. La covariance est donc positive. Le nombre 3,47 ne correspond pas à un délai supplémentaire de 3,47 secondes.

**Limite.** On n’a que trois paires de p95. À lui seul, le troisième essai apporte 4,70 sur 6,94 dans la somme. On ne peut pas savoir si les mêmes questions ont été lentes au début et à la fin, ni déterminer la cause de ces lenteurs.

[Retour à la décision SRE](01-mesurer-sans-se-tromper.md#4-que-peut-on-conclure-pour-le-chat-)

## Un piège rencontré dans le lab

Un [ancien essai du 7B](../../results/2026-11-17-baseline-7b-steady/stage_0_lifecycle_metrics.json) affiche **49,2 ms** entre deux tokens en médiane. Les trois nouveaux essais donnent **69,6 ms** au milieu de leurs trois médianes. On pourrait croire à un ralentissement important.

Ouvrez l’[ancien plan d’envoi](../../results/2026-11-17-baseline-7b-steady/config.yaml). L’essai durait 180 s sans palier d’échauffement. Dans les nouveaux essais, l’envoi mesuré dure 300 s après 60 s d’échauffement. Plusieurs conditions ont changé. La cause de l’écart reste inconnue. Pour isoler l’effet d’un réglage, il faudrait mesurer les deux versions selon le même protocole.

## Mise en pratique SRE

Quand vous êtes chargé de la fiabilité du service, une annonce de performance doit aider l’équipe à prendre une décision. Avant de la diffuser, vérifiez trois points.

- **Le problème de départ.** Mesurez-vous l’attente avant le début, la fluidité de la suite ou le temps nécessaire pour tout recevoir ?
- **La qualité de la comparaison.** Les envois correspondent-ils au plan, les échecs ont-ils été comptés et les périodes sont-elles comparables ?
- **La conclusion autorisée.** Avez-vous deux versions réellement testées et assez de répétitions pour distinguer l’effet utile de la variabilité ?

Une vérification simple consiste à essayer d’écrire votre conclusion sans le mot « plus rapide ». Vous devrez nommer ce qui a changé et pour qui.


## Exercices complémentaires

### Exercice 1 · Trouver le bon p95

Vous recevez deux chiffres pour l’essai 3 du 7B, 2,763 s et 2,855 s. Ouvrez le [résumé global](../../results/2026-11-17-baseline-7b-steady-noise-r3/summary_lifecycle_metrics.json) et le [palier de mesure](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json). Quel chiffre retenez-vous pour la comparaison ? Combien de requêtes ont été écartées et pourquoi ?

<details>
<summary>Corrigé · Justifier le choix du fichier</summary>

Le champ `successes.latency.time_to_first_token.p95` vaut environ **2,855 s** dans le palier de mesure. Le résumé global donne **2,763 s** sur 360 réussites. Le palier n’en compte que 300. Les 60 autres appartiennent à l’échauffement. Utilisez le même périmètre pour les trois essais. Soustraire deux percentiles ne permettrait pas de retirer l’échauffement du résumé global.

</details>

<a id="reference"></a>
### Exercice 2 · Vérifier une affirmation différente

Une personne prend maintenant l’essai 1 comme référence et l’essai 3 comme résultat final. Calculez la variation en pourcentage du débit de texte et celle du TTFT p95. Pourquoi n’obtenez-vous plus les 5,5 % annoncés ? Votre décision change-t-elle ?

<details>
<summary>Corrigé · Identifier la référence choisie</summary>

Le débit passe de 146,0 à 148,7 tokens/s. Avec les chiffres arrondis, `(148,7 − 146,0) ÷ 146,0 × 100 ≈ 1,8 %`. Le TTFT p95 passe de 1,652 à 2,855 s, soit `(2,855 − 1,652) ÷ 1,652 × 100 ≈ 72,8 %` de hausse.

La phrase initiale comparait les essais 2 et 3. En choisissant un autre point de départ, vous obtenez un autre écart. La conclusion ne change pas. Ces trois mesures décrivent la variabilité de la référence et aucune ne démontre l’effet d’une optimisation.

</details>

### Exercice 3 · Prendre une décision avec une incertitude

Cas fictif. Une variante diminue la moyenne des p95 de 0,4 s. L’équipe a estimé une marge de 0,25 s de part et d’autre. Elle avait fixé comme objectif une baisse d’au moins 0,3 s. Calculez les bornes de l’intervalle pour C − B, puis rédigez une décision en une phrase.

<details>
<summary>Corrigé · Séparer la direction et l’ampleur de l’effet</summary>

Le changement mesuré vaut −0,4 s. La borne basse vaut `−0,4 − 0,25 = −0,65 s`. La borne haute vaut `−0,4 + 0,25 = −0,15 s`. L’intervalle est entièrement négatif, mais reste compatible avec une baisse de seulement 0,15 s.

Vous pouvez écrire « Les résultats soutiennent une réduction de l’attente, mais nous avons besoin d’une estimation plus précise avant d’annoncer un gain d’au moins 0,3 s. »

</details>

<details>
<summary>Sources et lectures facultatives</summary>

- Le [profil steady](../../gitops/bench/profiles/steady.yaml), la [décision D-29](../DECISIONS.md) et le [calcul de la dispersion](../../tests/noise.py) documentent la méthode du lab.
- L’[étude de cas sur le bruit](../sre/ETAT-DES-LIEUX.md#3-bruit-de-mesure) permet de retrouver les résultats des deux modèles.
- Le [manuel statistique du NIST et de SEMATECH](https://itl.nist.gov/div898/handbook/prc/section3/prc31.htm) présente la comparaison de deux moyennes. Sa [section sur les écarts-types](https://itl.nist.gov/div898/handbook/prc/section2/prc261.htm) donne des repères sur la dispersion.
- A. Georges, D. Buytaert et L. Eeckhout, [Statistically Rigorous Java Performance Evaluation](https://dri.es/files/oopsla07-georges.pdf), OOPSLA 2007, étudient l’incertitude des comparaisons de performance.

</details>

[Retour au cours](01-mesurer-sans-se-tromper.md)
