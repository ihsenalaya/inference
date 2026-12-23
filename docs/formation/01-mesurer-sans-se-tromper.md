# Module 1 · Mesurer sans se tromper

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-1) · [Glossaire](../sre/GLOSSAIRE.md)

**20 min avec les exercices · Hors ligne · Papier et calculatrice**

« Le service produit 5,5 % de texte en plus par seconde. On peut annoncer que le chat répond plus vite ! » Avant de relayer ce message, vous ouvrez les résultats. Le nombre de réponses terminées a-t-il augmenté ? Les personnes qui attendaient le plus longtemps ont-elles vu leur réponse commencer plus tôt ?

**Votre objectif** est de rendre un avis en trois lignes. Vous devrez préciser les conditions de l’essai, donner un chiffre sur l’attente et expliquer ce qu’il reste à vérifier avant de parler d’amélioration.

## 1. Que veut dire « répondre plus vite » ?

Vous envoyez une question à 14 h 00 min 00 s. Les premiers mots apparaissent à 14 h 00 min 02 s. La réponse se termine à 14 h 00 min 12 s. Avez-vous attendu 2 secondes ou 12 secondes ? Cela dépend du moment qui vous intéresse.

Un modèle de langage produit des fragments de texte appelés **tokens**. Un token peut être un mot ou une partie de mot. Pour cette réponse, supposons que le modèle ait produit 101 tokens.

| Ce que vous observez | Nom de la mesure | Calcul sur cet exemple |
|---|---|---|
| Le délai avant le premier fragment de réponse | **TTFT** (*Time To First Token*) | 2 s après l’envoi |
| Le temps moyen entre deux tokens, une fois la réponse commencée | **TPOT** (*Time Per Output Token*) | 10 s pour 100 intervalles, soit 0,10 s ou 100 ms |
| La durée de toute la requête | **Latence de bout en bout** | 12 s après l’envoi, attente initiale comprise |

Le **débit** mesure combien de travail le service accomplit par seconde. On peut compter les requêtes terminées par seconde (req/s) ou les tokens de sortie par seconde (tokens/s). Si le modèle produit des réponses plus longues pour autant de personnes dans le même temps, le nombre de tokens par seconde augmente.

**Choisissez le critère avant de regarder les résultats.** Dans ce cours, vous cherchez à réduire l’attente des personnes qui restent le plus longtemps devant un écran vide. Vous suivrez donc le délai avant le premier token, en portant une attention particulière aux réponses lentes.

### Comment rendre visibles les attentes longues ?

Imaginez 100 personnes rangées du délai le plus court au plus long.

- Le **p50**, ou médiane, situe le milieu du groupe. Environ la moitié a attendu moins longtemps.
- Le **p95**, ou 95ᵉ percentile, situe le délai sous lequel se trouvent environ 95 personnes. Environ 5 ont attendu encore plus longtemps.

Si le p95 vaut 2 secondes, vous ignorez encore le temps d’attente maximal. Certaines personnes ont pu attendre beaucoup plus longtemps. Parmi les 95 premières, beaucoup ont pu recevoir le début de leur réponse bien avant 2 secondes.

## 2. Reconstruire l’essai avant de comparer

Le 17 novembre 2026, un programme a simulé des utilisateurs. On l’appelle le **banc de charge**. Il a répété trois fois le même plan de mesure, ou **protocole**.

| Question à poser | Réponse dans les archives |
|---|---|
| Quel modèle ? | Qwen 7B, environ sept milliards de paramètres, sur une carte NVIDIA T4. |
| Quel chemin ? | Le banc passe par LiteLLM, une passerelle qui transmet les demandes au moteur du modèle. |
| Quel texte ? | Le [profil `steady`](../../gitops/bench/profiles/steady.yaml) demande des entrées de 128 à 1 024 tokens et des réponses de 64 à 256 tokens. Les longueurs varient. |
| Quel rythme ? | Une requête par seconde en moyenne. |
| Quelle durée ? | 60 s d’échauffement, puis 300 s d’envoi pour la mesure. |

### Pourquoi le rythme d’envoi compte

En **boucle ouverte**, le banc planifie les envois indépendamment des réponses. Si le service ralentit, de nouvelles questions continuent d’arriver. Elles peuvent s’accumuler dans une file d’attente. C’est le mode utilisé ici. Vérifiez que le banc lui-même a pu suivre la cadence prévue.

En **boucle fermée**, chaque client attend la fin de sa réponse avant de poser sa question suivante. Avec dix clients et des réponses de deux secondes, on obtient environ cinq envois par seconde. Si les réponses prennent cinq secondes, le rythme tombe à deux envois par seconde. La demande s’adapte au ralentissement du service. Ce mode convient pour étudier un nombre fixe de conversations simultanées.

### Quel fichier ouvrir ?

Le démarrage du moteur et le remplissage de ses mémoires temporaires peuvent changer les premières mesures. L’**échauffement** laisse au service du temps pour se stabiliser. Ici, les résultats de cette phase sont conservés à part. La [configuration de l’essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml) indique deux étapes sous `load` puis `stages`.

| Fichier de l’essai 1 | Ce qu’il contient | À utiliser pour ce cours ? |
|---|---|---|
| [`stage_0_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_0_lifecycle_metrics.json) | 60 requêtes d’échauffement | Non |
| [`stage_1_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json) | 300 requêtes de mesure | **Oui** |
| [`summary_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/summary_lifecycle_metrics.json) | Les 360 requêtes des deux étapes | Non |

Le premier numéro est zéro. Dans un autre essai sans échauffement, `stage_0` peut donc être la mesure elle-même. Lisez le plan d’envoi avant de choisir.

### Retrouvez votre premier chiffre

Ouvrez le fichier de mesure de l’essai 1. Un fichier **JSON** range les valeurs par noms et par groupes. Utilisez la recherche de votre éditeur pour trouver `time_to_first_token`, puis lisez le champ `p95` **dans ce groupe**.

```text
successes                  requêtes réussies
  latency                  délais
    time_to_first_token    attente avant le premier token
      p95                  1.651653312549479
```

Le fichier emploie le point décimal. Vous pouvez écrire **1,652 s** dans votre carnet. Sur 300 requêtes, environ `300 × 5 ÷ 100 = 15` ont attendu encore plus longtemps. Les délais de ces fichiers concernent les réussites. Vérifiez aussi combien d’envois ont échoué.

<details>
<summary>Vérifier la cadence dans le même fichier</summary>

Le [fichier de l’essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json) donne trois débits.

1. `load_summary.requested_rate` indique la consigne de **1 req/s**.
2. `load_summary.achieved_rate` indique **1,003 envoi/s**. Le banc compte 300 envois sur 299,02 s entre le premier et le dernier.
3. `successes.throughput.requests_per_sec` indique **0,979 réussite/s**. Le banc attend aussi les dernières réponses et mesure 306,55 s au total. On retrouve `300 ÷ 306,55 ≈ 0,979`.

Les 300 requêtes ont réussi. L’écart entre 1 et 0,979 ne représente donc pas un taux d’erreur. Quand le rythme demandé dépasse franchement les possibilités du banc ou du service, les trois valeurs peuvent diverger davantage. Vous le vérifierez dans le [module 2](02-classes-de-charge-et-sli.md).

</details>

## 3. Enquêter sur les 5,5 % annoncés

Voici les trois mesures dans leur ordre réel. Chaque lien ouvre le palier de mesure, échauffement exclu. Les valeurs sont arrondies pour faciliter la lecture.

| Essai | Succès / envois | TTFT p50 | TTFT p95 | Tokens de sortie/s | Réussites/s |
|---|---:|---:|---:|---:|---:|
| [1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json) | 300 / 300 | 0,653 s | 1,652 s | 146,0 | 0,979 |
| [2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json) | 300 / 300 | 0,666 s | 1,954 s | 140,9 | 0,977 |
| [3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json) | 300 / 300 | 0,786 s | 2,855 s | 148,7 | 0,980 |

### Étape A · Refaire le calcul annoncé

Entre les essais 2 et 3, la différence de débit vaut `148,7 − 140,9 = 7,8 tokens/s`. Pour l’exprimer en pourcentage, divisez l’écart par la valeur de départ.

**7,8 ÷ 140,9 × 100 ≈ 5,5 %**. Le chiffre annoncé correspond bien au débit de texte. Les deux essais ont pourtant servi pratiquement le même nombre de requêtes par seconde.

### Étape B · Regarder ce que les utilisateurs ont reçu

Le champ `successes.output_len.mean` donne une longueur moyenne de 144,24 tokens par réponse dans l’essai 2 et de 151,72 dans l’essai 3. Vous pouvez retrouver ces moyennes en divisant les tokens de sortie par seconde par les réponses réussies par seconde, avec les valeurs non arrondies.

- L’essai 2 compte 43 273 tokens en 307,14 s, soit **140,9 tokens/s**.
- L’essai 3 compte 45 515 tokens en 306,11 s, soit **148,7 tokens/s**.

Les réponses de l’essai 3 contiennent en moyenne environ **5,2 % de tokens de plus**. Un même profil de charge autorise des longueurs différentes. On peut ainsi produire plus de texte par seconde avec très peu de changement dans le nombre de réponses servies.

### Étape C · Revenir à la question de départ

Pour les attentes les plus longues, le p95 passe de 1,954 à 2,855 s. L’écart vaut **0,901 s de plus**, soit `0,901 ÷ 1,954 × 100 ≈ 46 %`. La médiane augmente aussi.

**Votre verdict** peut déjà être précis. Le débit de texte a augmenté entre deux essais, tandis que le début des réponses lentes s’est fait attendre davantage. Il s’agit de répétitions de la même référence. Aucune variante optimisée n’a été testée dans cette série.

### Que nous apprend le troisième chiffre ?

Reprenez les trois p95. Le plus bas vaut 1,652 s, le plus haut 2,855 s. L’écart entre les deux atteint **1,203 s**. La valeur du milieu est **1,954 s**. C’est la médiane de trois p95 calculés séparément. Pour connaître le p95 de toutes les requêtes réunies, il faudrait leurs délais individuels ou une distribution suffisamment détaillée.

Cette variation entre répétitions d’un même protocole s’appelle le **bruit de mesure**. Les textes et les instants d’arrivée peuvent varier. L’état du serveur, de ses mémoires temporaires et du réseau peut aussi jouer. Les fichiers ne permettent pas d’isoler la contribution de chaque cause.

<details>
<summary>Contrôler la comparabilité des trois essais dans les archives</summary>

Comparez les fichiers `config.yaml` des [essais 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml), [2](../../results/2026-11-17-baseline-7b-steady-noise-r2/config.yaml) et [3](../../results/2026-11-17-baseline-7b-steady-noise-r3/config.yaml). La cible, le profil, les durées et les cadences concordent. La valeur `base_seed`, qui initialise les tirages aléatoires, change. Les moyennes des entrées évoluent aussi, de 509,45 à 514,01 puis 522,12 tokens.

La révision Git consignée dans [les métadonnées de l’essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/meta.json) diffère de celle des [essais 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/meta.json) et [3](../../results/2026-11-17-baseline-7b-steady-noise-r3/meta.json). Entre ces révisions, le dépôt ajoute notamment le [script de répétition](../../tests/repeat_steady.sh). Les profils de charge et la configuration de service comparés restent identiques. Une référence Git locale ne suffit pas à vérifier tout l’état de la machine pendant l’essai.

Pour reproduire le calcul des tokens/s, utilisez `successes.output_len.mean × successes.count ÷ benchmark_time_seconds`. Le champ voisin `output_tokens.mean` donne des valeurs légèrement différentes. Pour comparer à l’indicateur du banc, vérifiez toujours votre résultat contre `successes.throughput.output_tokens_per_sec`.

</details>

## 4. Décider si un changement a un effet (doc, calcul)

Vous proposez maintenant une vraie comparaison. La configuration actuelle sera **A**, la référence. Vous changez un seul réglage et appelez cette version **B**, la variante. Par exemple, `max-num-seqs` limite le nombre de séquences que le moteur peut traiter ensemble.

Avant de lancer un nouvel essai, écrivez votre décision à l’avance.

1. **Quel résultat serait utile ?** Par exemple, diminuer d’au moins 0,3 s la moyenne des p95 du premier token. Ce chiffre est une hypothèse pédagogique. En pratique, choisissez-le avec les personnes qui utilisent le service.
2. **Que faut-il préserver ?** Surveillez aussi les erreurs, le nombre de réponses servies et la durée totale. Un p95 calculé uniquement sur les réussites peut baisser si les requêtes lentes se mettent à échouer.
3. **Que faut-il garder identique ?** Même modèle, machine, trajet, texte ou tirages comparables, rythme, échauffement, durée et méthode de calcul. Consignez ce qui peut varier.
4. **Comment recueillir les mesures ?** Prévoyez plusieurs essais de chaque côté. Répartissez les essais A et B dans le temps pour limiter le risque de confondre l’effet du réglage avec un changement de la machine en cours de séance.
5. **Comment juger ?** Calculez la différence entre les moyennes des deux séries. Estimez aussi l’incertitude de cette différence à partir des deux séries. Si les données restent compatibles avec une dégradation comme avec une amélioration, le verdict reste ouvert.

### Lire une conclusion sans connaître les formules

Un **intervalle de confiance** permet d’exprimer l’incertitude autour d’un écart mesuré. Prenez la moyenne de B moins celle de A. Pour un délai, une valeur négative correspond à une amélioration.

Les trois exemples ci-dessous sont **fictifs**. Le gain utile choisi est toujours de 0,3 s. Essayez de décider avant de lire la dernière colonne.

| Intervalle estimé pour B − A | Ce que les valeurs permettent encore | Décision prudente |
|---|---|---|
| De −0,8 à +0,2 s | Une baisse ou une hausse du délai | L’effet reste incertain. |
| De −0,5 à −0,1 s | Une baisse qui pourrait se limiter à 0,1 s | L’amélioration paraît réelle, mais son utilité reste incertaine. |
| De −0,7 à −0,4 s | Une baisse d’au moins 0,4 s sur tout l’intervalle | L’objectif de 0,3 s est soutenu par les données. Vérifiez aussi les erreurs et le débit. |

Notre série actuelle ne contient que A. Elle aide à préparer la comparaison. Il manque encore les mesures de B.

<details>
<summary>Approfondir · Calculer la dispersion avec les trois p95</summary>

La **moyenne** des trois p95 vaut environ 2,153 s. Le calcul suivant utilise davantage de décimales que le tableau affiché.

1. Soustrayez cette moyenne à chacune des trois valeurs. Vous obtenez environ −0,502 s, −0,200 s et +0,701 s.
2. Élevez ces écarts au carré, additionnez-les et divisez par `3 − 1 = 2` pour estimer la variance sur cet échantillon.
3. Prenez la racine carrée. L’**écart-type** est d’environ **0,626 s**. Il exprime la dispersion dans la même unité que le délai.
4. Rapportez l’écart-type à la moyenne. Le **coefficient de variation**, abrégé CV, vaut `100 × 0,626 ÷ 2,153 ≈ 29,1 %`.

Ces 29,1 % mesurent la dispersion de **trois valeurs de p95**. Ils ne donnent ni la part des réponses lentes ni le gain minimal nécessaire pour retenir B.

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

Un CV exige une moyenne non nulle. Il est donc indéfini pour les échecs. Les deux séries diffèrent par le modèle, le format des poids, le débit demandé et l’installation. L’écart de dispersion n’est pas attribuable à la seule taille du modèle. La proximité d’une saturation pourrait amplifier les variations de la file d’attente. Il faudrait l’étudier sous des charges comparables.

</details>

<details>
<summary>Approfondir · Calculer une marge à 95 % et planifier les répétitions</summary>

Une méthode possible repose sur la loi de Student pour deux échantillons indépendants. Elle suppose ici une dispersion comparable des deux versions et des valeurs approximativement normales d’un essai à l’autre. Avec trois répétitions, on vérifie mal ces hypothèses. Si vous avez apparié les essais, par exemple en rejouant exactement les mêmes requêtes par paire, l’analyse doit tenir compte de cet appariement.

Avec `n` essais de chaque côté, notez `sA` et `sB` les écarts-types des répétitions. Pour l’indicateur choisi, vous disposez d’une valeur par essai.

```text
écart-type commun = √((sA² + sB²) / 2)
marge à 95 % = coefficient de Student × √(2 / n) × écart-type commun
intervalle = (moyenne B − moyenne A) ± marge
```

Avec trois essais de chaque côté, les quatre degrés de liberté donnent un coefficient d’environ 2,776. Le facteur total vaut `2,776 × √(2 ÷ 3) ≈ 2,27`. En supposant provisoirement que B varie comme A, la marge prévue pour le TTFT p95 vaut `2,27 × 0,626 ≈ 1,42 s`, soit environ **66 %** de la moyenne de référence. C’est large face au gain de 0,3 s envisagé. Il faudrait recalculer la marge avec les deux écarts-types réellement observés.

| Répétitions A et B | Facteur approximatif | Marge prévue pour le TPOT p50 du 7B | Marge prévue pour le TTFT p95 du 7B |
|---|---:|---:|---:|
| 3 et 3 | 2,27 | 5,3 % | 65,9 % |
| 5 et 5 | 1,46 | 3,4 % | 42,4 % |
| 10 et 10 | 0,94 | 2,2 % | 27,3 % |
| 20 et 20 | 0,64 | 1,5 % | 18,6 % |

Ces chiffres aident à prévoir l’effort. Ils ne garantissent pas qu’un effet sera détecté. Avec une seule répétition de B, on ne peut même pas estimer sa dispersion propre. Dix répétitions de chaque côté représentent déjà deux heures d’envoi prévu, hors démarrage et attente des dernières réponses.

Les p95 varient davantage ici que le temps médian par token. Si le problème des utilisateurs porte sur le premier token, gardez cet indicateur. Vous pouvez prévoir davantage de répétitions ou tester des essais plus longs en mesurant à nouveau la dispersion des deux côtés. Pour l’[expérience V1 sur les textes longs](../sre/EXPERIENCE-V1.md), il faut établir une nouvelle référence.

</details>

## 5. Un piège rencontré dans le lab

Un [ancien essai du 7B](../../results/2026-11-17-baseline-7b-steady/stage_0_lifecycle_metrics.json) affiche **49,2 ms** entre deux tokens en médiane. Les trois nouveaux essais donnent **69,6 ms** au milieu de leurs trois médianes. On pourrait croire à un ralentissement important.

Ouvrez l’[ancien plan d’envoi](../../results/2026-11-17-baseline-7b-steady/config.yaml). L’essai durait 180 s sans palier d’échauffement. Dans les nouveaux essais, l’envoi mesuré dure 300 s après 60 s d’échauffement. Plusieurs conditions ont changé. La cause de l’écart reste inconnue. Pour isoler l’effet d’un réglage, il faudrait mesurer les deux versions selon le même protocole.

## 6. Mise en pratique SRE

Quand vous êtes chargé de la fiabilité du service, une annonce de performance doit aider l’équipe à prendre une décision. Avant de la diffuser, vérifiez trois points.

- **Le problème de départ.** Mesurez-vous l’attente avant le début, la fluidité de la suite ou le temps nécessaire pour tout recevoir ?
- **La qualité de la comparaison.** Les envois correspondent-ils au plan, les échecs ont-ils été comptés et les périodes sont-elles comparables ?
- **La conclusion autorisée.** Avez-vous deux versions réellement testées et assez de répétitions pour distinguer l’effet utile de la variabilité ?

Une vérification simple consiste à essayer d’écrire votre conclusion sans le mot « plus rapide ». Vous devrez nommer ce qui a changé et pour qui.

## 7. Exercices hors ligne

### Exercice 1 · Trouver le bon p95

Vous recevez deux chiffres pour l’essai 3 du 7B, 2,763 s et 2,855 s. Ouvrez le [résumé global](../../results/2026-11-17-baseline-7b-steady-noise-r3/summary_lifecycle_metrics.json) et le [palier de mesure](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json). Quel chiffre retenez-vous pour la comparaison ? Combien de requêtes ont été écartées et pourquoi ?

<details>
<summary>Corrigé · Justifier le choix du fichier</summary>

Le champ `successes.latency.time_to_first_token.p95` vaut environ **2,855 s** dans le palier de mesure. Le résumé global donne **2,763 s** sur 360 réussites. Le palier n’en compte que 300. Les 60 autres appartiennent à l’échauffement. Utilisez le même périmètre pour les trois essais. Soustraire deux percentiles ne permettrait pas de retirer l’échauffement du résumé global.

</details>

### Exercice 2 · Vérifier une affirmation différente

Une personne prend maintenant l’essai 1 comme référence et l’essai 3 comme résultat final. Calculez la variation en pourcentage du débit de texte et celle du TTFT p95. Pourquoi n’obtenez-vous plus les 5,5 % annoncés ? Votre décision change-t-elle ?

<details>
<summary>Corrigé · Identifier la référence choisie</summary>

Le débit passe de 146,0 à 148,7 tokens/s. Avec les chiffres arrondis, `(148,7 − 146,0) ÷ 146,0 × 100 ≈ 1,8 %`. Le TTFT p95 passe de 1,652 à 2,855 s, soit `(2,855 − 1,652) ÷ 1,652 × 100 ≈ 72,8 %` de hausse.

La phrase initiale comparait les essais 2 et 3. En choisissant un autre point de départ, vous obtenez un autre écart. La conclusion ne change pas. Ces trois mesures décrivent la variabilité de la référence et aucune ne démontre l’effet d’une optimisation.

</details>

### Exercice 3 · Prendre une décision avec une incertitude

Cas fictif. Une variante diminue la moyenne des p95 de 0,4 s. L’équipe a estimé une marge de 0,25 s de part et d’autre. Elle avait fixé comme objectif une baisse d’au moins 0,3 s. Calculez les bornes de l’intervalle pour B − A, puis rédigez une décision en une phrase.

<details>
<summary>Corrigé · Séparer la direction et l’ampleur de l’effet</summary>

Le changement mesuré vaut −0,4 s. La borne basse vaut `−0,4 − 0,25 = −0,65 s`. La borne haute vaut `−0,4 + 0,25 = −0,15 s`. L’intervalle est entièrement négatif, mais reste compatible avec une baisse de seulement 0,15 s.

Vous pouvez écrire « Les résultats soutiennent une réduction de l’attente, mais nous avons besoin d’une estimation plus précise avant d’annoncer un gain d’au moins 0,3 s. »

</details>

## Dans votre carnet

Complétez la fiche du [module 1](CARNET.md#module-1) avec **trois lignes** sur la série réelle du 7B.

1. Donnez le profil, le rythme, l’échauffement, la durée de mesure et le nombre de répétitions.
2. Notez les trois p95 du premier token en secondes. Indiquez à quel indicateur se rapportent les 5,5 %.
3. Donnez votre verdict et la comparaison qui manque pour conclure sur une optimisation.

Votre note est prête si un collègue peut retrouver les chiffres, savoir ce que les utilisateurs ont attendu et comprendre pourquoi vous gardez une réserve.

<details>
<summary>Après rédaction · Comparer votre note à un exemple</summary>

> Les trois essais du 7B utilisent le profil `steady` à 1 req/s, avec 60 s d’échauffement puis 300 s de mesure.
>
> Les p95 du premier token valent 1,652 s, 1,954 s et 2,855 s. Les 5,5 % concernent le débit de texte entre les essais 2 et 3, où les réponses sont aussi plus longues en moyenne.
>
> Je n’annoncerais pas une réduction de l’attente. Pour évaluer une optimisation, il faut répéter les mesures avec une variante et estimer l’incertitude de l’écart entre les deux séries.

</details>

<details>
<summary>Sources et lectures facultatives</summary>

- Le [profil steady](../../gitops/bench/profiles/steady.yaml), la [décision D-29](../DECISIONS.md) et le [calcul de la dispersion](../../tests/noise.py) documentent la méthode du lab.
- L’[étude de cas sur le bruit](../sre/ETAT-DES-LIEUX.md#3-bruit-de-mesure) permet de retrouver les résultats des deux modèles.
- Le [manuel statistique du NIST et de SEMATECH](https://itl.nist.gov/div898/handbook/prc/section3/prc31.htm) présente la comparaison de deux moyennes. Sa [section sur les écarts-types](https://itl.nist.gov/div898/handbook/prc/section2/prc261.htm) donne des repères sur la dispersion.
- A. Georges, D. Buytaert et L. Eeckhout, [Statistically Rigorous Java Performance Evaluation](https://dri.es/files/oopsla07-georges.pdf), OOPSLA 2007, étudient l’incertitude des comparaisons de performance.

</details>

[Réviser ce module dans l’atelier](atelier.html#module-1) · [Suivant · Choisir le bon indicateur pour chaque usage](02-classes-de-charge-et-sli.md)
