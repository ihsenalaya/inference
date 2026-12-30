# Module 2, partie B · Où mesurer : client, passerelle ou moteur

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Partie A : choisir l’indicateur](02-classes-de-charge-et-sli.md)

> **La question du module.** « Le client annonce 5,7 secondes, la passerelle 9 secondes. Lequel faut-il croire ? »

| Fiche du module | |
|---|---|
| Niveau | Intermédiaire, après la partie A |
| Durée | Environ 45 min |
| Vous saurez | Choisir l’endroit où mesurer, lire un histogramme Prometheus, écrire un SLI en PromQL |
| Vous y gagnez | Vous expliquez un écart entre deux outils au lieu de perdre une journée à chercher une panne qui n’existe pas |

## 1. Pourquoi ce module existe

Le même essai de chat a été chronométré à trois endroits. Voici le p95 de la durée totale.

| Où | p95 de la durée totale |
|---|---:|
| Client (le banc de charge) | 5,66 s |
| Passerelle LiteLLM | 8,96 s |
| Moteur vLLM | 8,92 s |

Le premier réflexe est de penser que la passerelle ajoute 3 secondes. **C’est faux**, et ce module vous montre pourquoi. En production, cette erreur envoie des équipes entières sur une fausse piste.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Prometheus** | Outil qui relève les mesures du service à intervalles réguliers et les conserve. | Il interroge vLLM et LiteLLM. |
| **Métrique** | Une mesure qui porte un nom. | `vllm:num_requests_waiting` |
| **Étiquette (label)** | Information attachée à une métrique pour la filtrer. | `api_key_alias="lab-rag"` |
| **PromQL** | Langage pour interroger Prometheus. | `rate(...[5m])` |
| **Fenêtre** | Période sur laquelle on calcule. | Les 5 dernières minutes. |
| **Code HTTP** | Nombre qui résume le résultat d’une requête. | 200 : réussie. 400 : demande refusée. 500 : panne du service. |

<a id="client-serveur"></a>
## 3. Étape 1 · Trois endroits, trois points de vue

| Endroit | Ce qu’il voit | Ce qu’il ne voit pas | À utiliser pour |
|---|---|---|---|
| **Client** | L’attente réelle, réseau compris, requête par requête | Ce qui se passe dans le serveur | Les tests, le vécu exact |
| **Passerelle** (LiteLLM) | Toutes les requêtes, avec leur classe | Le trajet entre elle et l’utilisateur | Les indicateurs de service en continu |
| **Moteur** (vLLM) | La file d’attente, le cache, le GPU | La classe d’usage, les requêtes bloquées avant lui | Le diagnostic |

**Pourquoi le lab mesure ses indicateurs à la passerelle.** Toutes les requêtes y passent, et elle connaît l’usage grâce à la clé d’accès du client. C’est le meilleur compromis entre « proche de l’utilisateur » et « mesuré en permanence ».

> **Référence.** Google rappelle qu’une mesure prise au serveur peut manquer un problème visible chez l’utilisateur : [*SRE Book*, chapitre 4, « Collecting Indicators »](https://sre.google/sre-book/service-level-objectives/).

## 4. Étape 2 · Les trois sortes de mesures

Prometheus ne conserve pas chaque requête. Il conserve trois sortes de nombres.

| Sorte | Comparaison avec une voiture | Dans le lab |
|---|---|---|
| **Compteur** | Le compteur kilométrique : il ne fait que monter. | Nombre total de réponses réussies |
| **Jauge** | Le compteur de vitesse : il monte et descend. | Nombre de requêtes en attente maintenant |
| **Histogramme** | Un tri par tranches : combien de trajets de moins de 5 km, de moins de 10 km… | Nombre de réponses finies en moins de 5 s, en moins de 10 s… |

#### Équation 2.4 · Le rythme d’un compteur

**À quoi elle sert.** Un compteur seul ne dit rien : « 121 réponses » depuis quand ? On regarde de combien il a augmenté.

```math
\text{rythme} = \frac{\text{valeur à la fin} - \text{valeur au début}}{\text{durée}}
```

**Avec les chiffres du lab.** Pendant un essai de 120 secondes, le compteur de réponses d’une copie du modèle passe de 3 à 121. Elle a servi 121 − 3 = 118 réponses, soit 118 ÷ 120 ≈ **0,98 réponse par seconde**. En PromQL, la fonction `rate` fait ce calcul.

**Ce qu’on y gagne.** Un rythme se compare d’une heure à l’autre, même si le compteur tourne depuis des mois. Et si le programme redémarre, le compteur repart de zéro : `rate` le détecte et corrige.

## 5. Étape 3 · Comment un histogramme fabrique un p95

C’est ici que se cache l’explication des 9 secondes.

LiteLLM ne note pas « cette réponse a pris 5,31 secondes ». Il augmente des compteurs rangés par tranches, appelés **seaux** (*buckets*). Chaque seau compte les réponses finies **en moins de** sa borne. Voici ce que donnent les 600 durées de notre essai.

| Borne du seau | Réponses finies dans ce délai |
|---:|---:|
| 1 s | 169 |
| 2 s | 238 |
| 5 s | 476 |
| 10 s | 600 |

Le p95 correspond à la 570ᵉ réponse, car 600 × 0,95 = 570. Elle se trouve entre 476 et 600, donc dans le seau de 5 à 10 secondes. Mais **où** dans ce seau ? Prometheus ne le sait pas. Il fait une supposition : les 124 réponses du seau sont réparties régulièrement entre 5 et 10 secondes.

#### Équation 2.5 · Le percentile estimé dans un seau

**À quoi elle sert.** Comprendre d’où vient le chiffre affiché par Grafana, et pourquoi il peut être loin de la réalité.

```math
v = b_{\text{bas}} + \frac{\text{rang} - C_{\text{bas}}}{C_{\text{haut}} - C_{\text{bas}}} \times (b_{\text{haut}} - b_{\text{bas}})
```

| Symbole | Signification | Ici |
|---|---|---|
| b<sub>bas</sub>, b<sub>haut</sub> | Bornes du seau | 5 s et 10 s |
| C<sub>bas</sub>, C<sub>haut</sub> | Réponses comptées à ces bornes | 476 et 600 |
| rang | Place du p95 | 570 |

**Avec les chiffres du lab.** 5 + (570 − 476) ÷ (600 − 476) × 5 = 5 + 0,758 × 5 ≈ **8,79 s**.

![Durées réelles des 600 réponses. Elles s’arrêtent toutes avant 6,3 secondes, alors que le calcul par seaux suppose qu’elles s’étalent jusqu’à 10 secondes.](img/02b-seaux.png)

*Figure 2.2 · En bleu, les vraies durées. En orange, ce que suppose le calcul par seaux.*

**Comment lire le résultat.** Avec les mêmes 600 durées, on obtient 5,66 s en les lisant une par une et 8,79 s en passant par les seaux. La passerelle affiche 8,96 s sur une période légèrement différente. Presque tout l’écart vient donc de la règle graduée, et non de la passerelle.

**Ce qu’on y gagne.** Avant de chercher où se perdent 3 secondes, regardez la largeur des seaux.

> **Référence.** La documentation de Prometheus montre la même erreur : un p95 réel proche de 320 ms est affiché à 443 ms à cause d’un seau trop large ([« Errors of quantile estimation »](https://prometheus.io/docs/practices/histograms/)).

> **Piège.** Soustraire deux percentiles pour trouver « le temps perdu entre les deux » ne marche jamais. Les deux chiffres ne concernent pas forcément les mêmes requêtes, ni la même période, ni la même méthode.

## 6. Étape 4 · Un indicateur exact avec un histogramme

L’histogramme est imprécis pour un p95. Il est **exact** pour compter les réponses sous une borne. Il suffit de placer la limite de service sur une borne existante.

#### Équation 2.6 · Le SLI lu dans un histogramme

**À quoi elle sert.** Obtenir le pourcentage de réponses à temps sans aucune estimation.

```math
\text{SLI} = \frac{\text{réponses comptées dans le seau de la limite}}{\text{toutes les réponses comptées}} \times 100
```

**Exemple.** Avec le tableau ci-dessus et une limite de 5 secondes, 476 ÷ 600 = 79,3 %. Ce chiffre est exact.

**Ce qu’on y gagne.** Une alerte construite sur ce chiffre ne repose sur aucune supposition.

**Une leçon du lab.** La première version de l’objectif du chat fixait le premier mot à 3 secondes. LiteLLM n’a pas de borne à 3 secondes : il propose 1, 2, 5, 10, 30… Le calcul ne renvoyait donc aucune valeur. Une alerte construite dessus serait restée muette pour toujours. L’équipe a choisi 5 secondes.

> **Référence.** Prometheus confirme les deux points : une borne placée sur la limite donne la part exacte, et une borne absente ne renvoie aucun résultat ([*Histograms and summaries*](https://prometheus.io/docs/practices/histograms/)).

Voici la vraie règle du lab pour les questions sur documents. Elle calcule la part de premiers mots **en retard** sur 5 minutes.

```promql
1 - sum(rate(litellm_llm_api_time_to_first_token_metric_bucket{api_key_alias="lab-rag",le="10.0"}[5m]))
  / sum(rate(litellm_llm_api_time_to_first_token_metric_count{api_key_alias="lab-rag"}[5m]))
```

| Morceau | Traduction |
|---|---|
| `_bucket{...,le="10.0"}` | Les premiers mots arrivés en 10 s ou moins (`le` : *less or equal*, inférieur ou égal) |
| `_count{...}` | Tous les premiers mots |
| `api_key_alias="lab-rag"` | Seulement la classe documents |
| `rate(...[5m])` | Sur les cinq dernières minutes |
| `1 - ...` | On passe de « à temps » à « en retard » |

## 7. Étape 5 · Quelles erreurs compter ?

Une requête peut échouer pour deux raisons très différentes.

| Code | Sens | Exemple du lab | Responsable |
|---|---|---|---|
| 500 à 599 | Le service est en panne. | Le moteur ne répond plus. | Le service |
| 408 | Le délai est dépassé. | La réponse n’est jamais arrivée. | Le service |
| 400 | La demande est refusée. | La conversation dépasse 4 096 tokens. | La demande elle-même |

Le lab compte les codes 500 et 408 dans ses échecs. Il laisse de côté les codes 400 : si un programme envoie n’importe quoi, la disponibilité du service n’a pas baissé.

> **Côté utilisateur.** Dans l’essai de conversation, 6 questions sur 150 ont été refusées avec un code 400, car l’historique était trop long. L’indicateur de disponibilité affiche 100 %. Pourtant, six personnes ont été bloquées sans comprendre pourquoi. Suivez ces refus à part : ils demandent une correction du produit, par exemple résumer l’historique.

**Une faille à connaître.** Dans la règle actuelle du lab, les codes 408 comptent au numérateur, mais tous les codes 400 à 499, 408 compris, sortent du dénominateur. Avec 99 réussites et un code 408, le calcul donne 1 ÷ 99 au lieu de 1 ÷ 100. L’écart est faible ici. Il grandit quand les expirations se multiplient, c’est-à-dire pendant un incident.

## 8. En production

> **En production.** Trois habitudes évitent la plupart des mauvaises surprises.

1. **Placez vos limites sur les bornes des seaux**, ou faites ajouter les bornes dont vous avez besoin.
2. **Écrivez dans le tableau de bord où la mesure est prise** : client, passerelle ou moteur.
3. **Ne comparez deux outils qu’après avoir vérifié trois points** : même période, mêmes requêtes, même méthode de calcul.

## 9. S’entraîner

### Exercice 1 · Estimer un p95 à la main

Sur 200 réponses, 100 finissent en moins de 1 s, 160 en moins de 2 s, 194 en moins de 5 s et 200 en moins de 10 s. Quel p95 affiche Prometheus ?

<details>
<summary>Corrigé de l’exercice 1</summary>

Rang : 200 × 0,95 = 190. Il tombe entre 160 et 194, donc dans le seau de 2 à 5 secondes. Valeur : 2 + (190 − 160) ÷ (194 − 160) × 3 = 2 + 0,882 × 3 ≈ **4,65 s**. La vraie valeur se trouve quelque part entre 2 et 5 secondes.

</details>

### Exercice 2 · Choisir une limite

L’équipe produit veut une limite de 8 secondes pour les documents. Les bornes disponibles sont 5, 10 et 30 secondes. Que proposez-vous ?

<details>
<summary>Corrigé de l’exercice 2</summary>

Deux solutions. Soit on prend 10 secondes, la borne existante la plus proche, et on l’assume avec l’équipe produit. Soit on configure une borne à 8 secondes si l’outil le permet. On évite d’estimer la part à 8 secondes dans le seau de 5 à 10 : le résultat serait une supposition, et une alerte ne doit pas reposer sur une supposition.

</details>

### Exercice 3 · Compteur, jauge ou histogramme ?

Classez ces quatre mesures : nombre de tokens produits depuis le démarrage, température du GPU, durée des réponses, requêtes en attente.

<details>
<summary>Corrigé de l’exercice 3</summary>

Tokens produits : **compteur**. Température : **jauge**. Durée des réponses : **histogramme**. Requêtes en attente : **jauge**. Pour un compteur, on regarde son augmentation. Pour une jauge, on regarde sa valeur. Pour un histogramme, on calcule une part ou un percentile.

</details>

## 10. À retenir

- Le client dit ce que vit une personne. La passerelle suit le service en continu. Le moteur explique.
- Un p95 de Prometheus est une **estimation** à l’intérieur d’un seau.
- La part de réponses sous une borne de seau est **exacte**. Construisez vos indicateurs dessus.
- On ne soustrait pas deux percentiles.
- Un refus 400 ne baisse pas la disponibilité, mais il bloque quand même quelqu’un.

## 11. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Client, p95 de la durée totale : **5,66 s** | `5.663835290000861` | [ligne 19](../../results/2026-11-17-small-fp16-interactive-class/goodput.json#L19) |
| Passerelle : **8,96 s** | `8.9598` | [ligne 23](../../results/2026-11-17-small-fp16-interactive-class/server_window.json#L23) |
| Moteur : **8,92 s** | `8.9198` | [ligne 20](../../results/2026-11-17-small-fp16-interactive-class/server_window.json#L20) |

**Calculés dans le cours, donc absents des fichiers :** le nombre de réponses par seau (169, 238, 476, 600) et l’estimation de 8,79 s.

**Les fichiers complets :**
<!-- lignes:fin -->

- p95 du client : [goodput.json](../../results/2026-11-17-small-fp16-interactive-class/goodput.json). p95 de la passerelle et du moteur : [server_window.json](../../results/2026-11-17-small-fp16-interactive-class/server_window.json).
- Les 600 durées : [requests.csv](../../results/2026-11-17-small-fp16-interactive-class/requests.csv), 300 dernières secondes d’envoi.
- Les règles Prometheus : [slo.yaml](../../gitops/observability/config/templates/slo.yaml).
- L’histoire de la limite à 3 secondes : [décision D-31](../DECISIONS.md).

[Suite : module 3](03-slo-et-budget-derreur.md)
