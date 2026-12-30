# Module 1, partie A · Résumer 300 attentes en un seul chiffre

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Partie B : savoir si un résultat est solide](01-approfondir-mesures.md) · [Fiche : lire les fichiers](01-lire-les-fichiers.md)

> **La question du module.** « Un test a envoyé 300 questions au chat. Quel chiffre donner à l’équipe ? »

| Fiche du module | |
|---|---|
| Niveau | Débutant, après le module 0 |
| Durée | Environ 50 min |
| Vous saurez | Lire un test de charge, choisir entre moyenne, médiane et p95, calculer un percentile à la main |
| Vous y gagnez | Un chiffre honnête, qui n’oublie pas les personnes qui attendent le plus longtemps |

## 1. Pourquoi ce module existe

En production, le chat produit des milliers de réponses par heure. Personne ne peut les lire une par une. Il faut les résumer. Un mauvais résumé cache des utilisateurs mécontents.

**Un exemple avec dix personnes.** Neuf personnes attendent 1 seconde. La dixième attend 11 secondes. La moyenne vaut (9 × 1 + 11) ÷ 10 = 2 secondes.

- Personne n’a attendu 2 secondes. Le chiffre ne décrit aucune expérience réelle.
- Le problème de la dixième personne a disparu du rapport.

Ce module vous donne un résumé qui garde la trace de cette dixième personne.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Test de charge** | On envoie de fausses questions au service, à un rythme choisi, pour voir comment il se comporte. | Une question par seconde pendant cinq minutes. |
| **Banc de charge** | Le programme qui envoie les questions et chronomètre les réponses. | `inference-perf` dans le lab. |
| **Débit demandé** | Rythme d’envoi des questions, en requêtes par seconde (req/s). | 1 req/s. |
| **Échauffement** | Première période du test, qu’on ne compte pas. | Les 60 premières secondes. |
| **Moyenne** | Somme des valeurs divisée par leur nombre. | 0,776 s. |
| **Médiane (p50)** | Valeur du milieu : la moitié des réponses fait mieux. | 0,653 s. |
| **p95** | Valeur sous laquelle se trouvent environ 95 % des réponses. | 1,652 s. |
| **p99** | Même idée avec 99 %. Il décrit les attentes très longues. | 1,940 s. |

Le p50, le p95 et le p99 sont des **percentiles**. Le mot veut dire : « tant de pour cent des valeurs sont en dessous ».

<a id="collecte"></a>
## 3. L’essai du lab

**Pourquoi cet essai ?** L’équipe voulait savoir combien de temps le modèle Qwen 7B met à commencer sa réponse, sur une carte T4, à un rythme calme et régulier.

**Ce qu’on a fait.** Le 17 novembre 2026, le banc a envoyé en moyenne une question par seconde.

```text
|-- 1 minute --|---------------- 5 minutes ----------------|
  60 questions                 300 questions
  échauffement                 mesure
  (on ne compte pas)           (on compte)
```

**Pourquoi un échauffement ?** Au démarrage, les caches sont vides et le moteur n’a pas encore pris son rythme. Les premières réponses ne représentent pas le service en fonctionnement normal. On les écarte.

**Pourquoi un rythme fixe ?** Un vrai service ne choisit pas quand les gens arrivent. S’il ralentit, les nouveaux utilisateurs continuent d’arriver et la file s’allonge. Un rythme fixe reproduit cela. On parle de **boucle ouverte**.

Dans l’autre méthode, la **boucle fermée**, chaque client simulé attend sa réponse avant de poser la question suivante. Quand le service ralentit, le test ralentit aussi.

#### Équation 1.1 · Le débit d’un test en boucle fermée

**À quoi elle sert.** Comprendre pourquoi un test en boucle fermée peut cacher une panne. On suppose que chaque client pose sa question suivante sans pause.

```math
\text{débit} = \frac{\text{nombre de clients}}{\text{durée d'une réponse}}
```

**Exemple.** Avec 10 clients et des réponses de 2 secondes, le test envoie 10 ÷ 2 = 5 req/s. Si les réponses passent à 5 secondes, il n’en envoie plus que 10 ÷ 5 = 2. La charge a baissé toute seule, au moment où il aurait fallu l’observer.

**Ce qu’on y gagne.** Avant de lire un résultat, vérifiez comment les questions sont parties. Tous les essais de cette formation sont en boucle ouverte.

> **Référence.** B. Schroeder, A. Wierman et M. Harchol-Balter, [*Open Versus Closed: A Cautionary Tale*](https://www.usenix.org/conference/nsdi-06/open-versus-closed-cautionary-tale), NSDI 2006. Avec la même charge, les deux méthodes donnent des résultats très différents.

## 4. Moyenne, médiane, p95 : que choisir ?

Voici les 300 attentes du premier mot, résumées de six façons.

| Résumé | Valeur | Ce qu’il dit | Ce qu’il cache |
|---|---:|---|---|
| Minimum | 0,193 s | Le meilleur cas | Tout le reste |
| Moyenne | 0,776 s | Le total réparti entre tous | Les attentes longues, noyées dans la masse |
| Médiane (p50) | 0,653 s | L’expérience d’une personne ordinaire | La moitié la plus lente |
| **p95** | **1,652 s** | La frontière des 5 % les plus lents | Ce qui se passe au-delà |
| p99 | 1,940 s | La frontière du dernier pour cent | Il bouge beaucoup avec peu de données |
| Maximum | 2,523 s | Le pire cas | Il dépend d’une seule requête |

**La bonne pratique SRE** consiste à donner deux chiffres : la médiane pour l’expérience ordinaire, le p95 pour les personnes mal servies. On ajoute toujours le nombre de requêtes et le taux d’échec.

> **Référence.** Google préfère lui aussi les percentiles à la moyenne, qui peut cacher les réponses lentes : [*SRE Book*, chapitre 4, « Aggregation »](https://sre.google/sre-book/service-level-objectives/).

<a id="recalculer"></a>
## 5. Calculer un p95 à la main

Pour refaire le calcul, il faut le détail de chaque requête. L’essai du 23 décembre 2026 l’a conservé pour 240 questions. Rangeons les 240 attentes de la plus courte à la plus longue.

![240 attentes triées. La courbe reste presque plate jusqu’au rang 200, puis monte brusquement. Douze requêtes dépassent le p95 de 1,929 s.](img/01-percentile.png)

*Figure 1.1 · 240 attentes réelles. La moyenne et la médiane se trouvent dans la partie plate. Le p95 se trouve là où les ennuis commencent.*

#### Équation 1.2 · Le rang du percentile

**À quoi elle sert.** Trouver la place du p95 dans la liste triée.

```math
r = 1 + p \times (n - 1)
```

| Symbole | Signification | Ici |
|---|---|---|
| r | Rang recherché dans la liste triée | à calculer |
| p | Part de réponses voulue sous la valeur | 0,95 |
| n | Nombre de valeurs | 240 |

**Avec les chiffres du lab.** 1 + 0,95 × 239 = **228,05**. Le p95 se trouve juste après la 228ᵉ valeur.

#### Équation 1.3 · La valeur entre deux rangs

**À quoi elle sert.** Obtenir une valeur quand le rang tombe entre deux observations. Cela s’appelle une interpolation.

```math
v = v_{\text{bas}} + f \times (v_{\text{haut}} - v_{\text{bas}})
```

| Symbole | Signification | Ici |
|---|---|---|
| v<sub>bas</sub> | Valeur au rang entier inférieur (228ᵉ) | 1,9276 s |
| v<sub>haut</sub> | Valeur au rang suivant (229ᵉ) | 1,9555 s |
| f | Partie décimale du rang | 0,05 |

**Avec les chiffres du lab.** 1,9276 + 0,05 × (1,9555 − 1,9276) = **1,929 s**. Le rapport du banc donne la même valeur.

**Comment lire le résultat.** 228 personnes sur 240 ont vu le premier mot en 1,93 seconde ou moins. Douze personnes ont attendu plus longtemps, jusqu’à 5,5 secondes.

**Ce qu’on y gagne.** Vous pouvez vérifier vous-même un p95 affiché par un outil, avec un simple tableur. Vous savez aussi combien de personnes se cachent derrière : ici, douze.

> **Piège.** Deux outils peuvent donner deux p95 pour les mêmes données. Un autre programme du lab prend la valeur la plus proche au lieu d’interpoler et affiche 1,928 s. La différence est minuscule ici. Elle devient gênante près d’une limite. Sur un autre essai, une méthode donne 29,9985 s et l’autre 30,0367 s, pour une limite de 30 s. Dans ce cas, on ne discute pas du p95 : on compte les réponses en retard.

## 6. Pourquoi suivre le p95 et non la moyenne

Cinq pour cent, cela paraît peu. Mais un utilisateur ne pose pas une seule question.

#### Équation 1.4 · La chance de tomber sur une réponse lente

**À quoi elle sert.** Traduire un percentile en expérience vécue sur toute une conversation.

```math
P = 1 - p^{\,k}
```

| Symbole | Signification | Exemple |
|---|---|---|
| P | Chance d’avoir au moins une réponse plus lente que le percentile | à calculer |
| p | Percentile écrit comme une part | 0,95 |
| k | Nombre de questions posées | 10 |

**Exemple.** Pour 10 questions, 1 − 0,95¹⁰ ≈ 1 − 0,599 = **40 %**.

| Questions dans la conversation | Au moins une réponse au-delà du p95 | Au-delà du p99 |
|---:|---:|---:|
| 1 | 5 % | 1 % |
| 5 | 23 % | 5 % |
| 10 | 40 % | 10 % |
| 20 | 64 % | 18 % |

**Comment lire le résultat.** Quand les conversations font dix questions, quatre sur dix contiennent au moins une attente longue. Le p95 concerne donc presque tout le monde, tôt ou tard. Le calcul suppose que les lenteurs tombent au hasard, sans lien entre elles. Quand elles arrivent par vagues, comme au module 2, moins de conversations sont touchées, mais elles le sont plus durement. Et parfois, ce sont toujours les mêmes questions qui attendent : la partie C en donne un exemple réel.

**Ce qu’on y gagne.** Un argument que tout le monde comprend. « 5 % de réponses lentes » paraît acceptable. « Quatre conversations sur dix touchées » appelle une décision.

> **Côté utilisateur.** On se souvient de la question qui n’avançait pas. On ne se souvient pas des neuf autres. C’est pour cela qu’un SRE surveille les lenteurs rares.

> **Référence.** J. Dean et L. A. Barroso, [*The Tail at Scale*](https://research.google/pubs/pub40801/), *Communications of the ACM*, 2013. Des lenteurs rares, sans importance dans un petit système, finissent par dominer dans un grand.

<a id="debit"></a>
## 7. Le débit : combien de travail par seconde

#### Équation 1.5 · Le débit

**À quoi elle sert.** Savoir si le service a suivi le rythme demandé.

```math
\text{débit} = \frac{\text{nombre d'éléments terminés}}{\text{durée}}
```

Le piège se trouve dans la durée. Pour le même essai de 300 questions, on obtient deux débits exacts.

| Ce qu’on veut savoir | Calcul | Résultat |
|---|---|---:|
| À quel rythme les questions sont parties | 300 ÷ 299,02 s | 1,003 envoi/s |
| À quel rythme les réponses se sont terminées | 300 ÷ 306,55 s | 0,979 réponse/s |

**Pourquoi deux durées ?** La dernière question part après 299 secondes. Il faut encore 7,5 secondes pour finir les dernières réponses. L’écart entre 1,003 et 0,979 ne signale donc aucune erreur : les 300 questions ont abouti.

**Ce qu’on y gagne.** Si le débit terminé tombe nettement sous le débit demandé, le service ne suit plus. Vous utiliserez ce signe au module 5 pour trouver la limite d’un GPU.

## 8. En production

> **En production.** Un tableau de bord utile montre, pour chaque usage, la médiane, le p95, le nombre de requêtes et la part d’échecs, sur la même période.

### Ne faites jamais la moyenne de deux p95

Dans notre essai, le p95 de l’échauffement vaut 1,703 s et celui de la mesure 1,652 s. La moyenne des deux donne 1,677 s. Le vrai p95 des 360 questions vaut 1,656 s. Le premier groupe compte 60 questions et le second 300 : ils n’ont pas le même poids.

En production, le même piège se présente avec deux copies du modèle. Prometheus permet de l’éviter : on additionne d’abord les comptages de toutes les copies, puis on calcule le percentile.

```promql
histogram_quantile(0.95,
  sum by (le, model_name) (rate(vllm:time_to_first_token_seconds_bucket[5m])))
```

| Morceau | Ce qu’il fait |
|---|---|
| `rate(...[5m])` | Prend ce qui a été compté pendant les cinq dernières minutes. |
| `sum by (le, model_name)` | Additionne les copies d’un même modèle. |
| `histogram_quantile(0.95, ...)` | Calcule le p95 sur l’ensemble. |

Le module 2, partie B, explique ce que contiennent les compteurs `_bucket`.

> **Référence.** La documentation de Prometheus donne la même consigne, avec les requêtes : [*Histograms and summaries*, « Quantiles »](https://prometheus.io/docs/practices/histograms/).

### Méfiez-vous d’un p95 sur peu de requêtes

Avec 20 requêtes, le p95 dépend presque entièrement de la deuxième plus lente. Une seule réponse le fait bouger. Affichez donc toujours le nombre de requêtes à côté du p95.

## 9. S’entraîner

### Exercice 1 · Corriger un collègue

Un collègue lit dans le rapport « p95 = 23,48 s » et annonce : « L’écran reste vide 23 secondes. » Le champ s’appelle `request_latency`. Un autre champ, `time_to_first_token`, donne un p95 de 1,652 s. Que lui répondez-vous ?

<details>
<summary>Corrigé de l’exercice 1</summary>

`request_latency` mesure la durée totale, jusqu’au dernier mot. L’écran vide se lit dans `time_to_first_token`. Environ 95 % des réponses commencent en 1,652 seconde ou moins, et environ 95 % sont complètes en 23,48 secondes ou moins. Attention : les deux p95 peuvent concerner des questions différentes. Leur différence ne donne donc pas la durée d’écriture d’une réponse précise.

</details>

### Exercice 2 · Tout calculer sur vingt valeurs

Voici vingt attentes inventées, en secondes, déjà triées. Calculez la moyenne, la médiane et le p95.

```text
0,4  0,5  0,5  0,6  0,6  0,6  0,7  0,7  0,7  0,8
0,8  0,9  0,9  1,0  1,1  1,2  1,4  1,9  3,0  6,0
```

<details>
<summary>Corrigé de l’exercice 2</summary>

- **Moyenne.** La somme vaut 24,3. On obtient 24,3 ÷ 20 ≈ **1,2 s**.
- **Médiane.** Il y a 20 valeurs, donc on prend le milieu entre la 10ᵉ et la 11ᵉ : (0,8 + 0,8) ÷ 2 = **0,8 s**.
- **p95.** Rang : 1 + 0,95 × 19 = 19,05. Valeur : 3,0 + 0,05 × (6,0 − 3,0) = **3,15 s**.

La moyenne est une fois et demie plus grande que la médiane. Quand cela arrive, quelques valeurs très longues tirent la moyenne vers le haut. Allez les regarder.

</details>

### Exercice 3 · Choisir la bonne période

On vous donne deux p95 pour le même essai : 1,656 s sur 360 questions et 1,652 s sur 300 questions. Lequel utilisez-vous pour comparer cet essai à un autre ?

<details>
<summary>Corrigé de l’exercice 3</summary>

Prenez **1,652 s**, calculé sur les 300 questions de la période de mesure. Le chiffre sur 360 questions contient l’échauffement. Utilisez la même période pour tous les essais que vous comparez.

</details>

### Exercice 4 · Parler à la direction

Votre directeur dit : « 95 % des réponses sont rapides, c’est très bien. » Vos utilisateurs posent en moyenne 20 questions par conversation. Que lui répondez-vous en une phrase ?

<details>
<summary>Corrigé de l’exercice 4</summary>

« Si les lenteurs tombent au hasard, 1 − 0,95²⁰ ≈ 64 % des conversations contiennent au moins une réponse lente : presque deux utilisateurs sur trois rencontrent le problème. »

</details>

## 10. À retenir

- La moyenne cache les attentes longues. Donnez la médiane **et** le p95.
- Le rang du p95 se calcule avec 1 + 0,95 × (n − 1).
- Le p95 concerne beaucoup de monde : 40 % des conversations de dix questions le dépassent au moins une fois.
- On ne fait jamais la moyenne de deux percentiles.
- Un débit n’a de sens qu’avec la durée utilisée pour le calculer.
- Vérifiez toujours l’échauffement, le nombre de requêtes et le nombre d’échecs.

## 11. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Questions mesurées : **300** | `300` | [ligne 26](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L26) |
| Minimum : **0,193 s** | `0.19298102599987033` | [ligne 78](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L78) |
| Moyenne : **0,776 s** | `0.7764195180500125` | [ligne 77](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L77) |
| Médiane : **0,653 s** | `0.653201462999732` | [ligne 85](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L85) |
| p95 : **1,652 s** | `1.651653312549479` | [ligne 88](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L88) |
| p99 : **1,940 s** | `1.9399549804494831` | [ligne 89](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L89) |
| Maximum : **2,523 s** | `2.5233398249993115` | [ligne 79](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L79) |
| Durée des envois : **299,02 s** | `299.02055297100014` | [ligne 21](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L21) |
| Durée jusqu’à la dernière réponse : **306,55 s** | `306.5495499480003` | [ligne 2](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L2) |
| Envois par seconde : **1,003** | `1.0032755174160046` | [ligne 23](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L23) |
| Réponses par seconde : **0,979** | `0.9786346124171076` | [ligne 113](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L113) |
| p95 des 240 attentes du 23 décembre : **1,929 s** | `1.9290180297501134` | [ligne 88](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/stage_0_lifecycle_metrics.json#L88) |

**Calculés dans le cours, donc absents des fichiers :** les rangs 228 et 229 (en triant la colonne `ttft` de `requests.csv`) et le tableau des chances de tomber sur une réponse lente.

**Les fichiers complets :**
<!-- lignes:fin -->

- Résumé des 300 questions : [rapport de mesure de l’essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L91).
- Plan de l’essai : [config.yaml](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L45-L53).
- Les 240 attentes triées : [requests.csv du 23 décembre](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/requests.csv).
- Formule Prometheus : [règles du lab](../../gitops/observability/config/templates/rules.yaml).

[Réviser dans l’atelier interactif](atelier.html#module-1) · [Suite : module 1, partie B](01-approfondir-mesures.md)
