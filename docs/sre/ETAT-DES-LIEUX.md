# État des lieux · Comment reconnaître une vraie amélioration ?

[Accueil SRE](README.md) · [Journal des séances](SEANCES.md) · [Glossaire](GLOSSAIRE.md) · 10 minutes · hors ligne

Le premier essai donne un délai de **1,65 s** avant le premier morceau de réponse pour 95 % des requêtes. Au troisième essai, il faut **2,85 s** pour atteindre la même proportion. Le réglage du serveur est identique. Comment saurez-vous si une optimisation fonctionne, alors que le résultat varie déjà autant ?

C’est la question de la première séance, le **17 novembre 2026**. Vous pouvez refaire les calculs avec les fichiers du dépôt, sans compte Azure ni GPU.

## 1. Ce que le cluster était au départ

Un utilisateur envoie une question. La passerelle **LiteLLM** la transmet au serveur **vLLM**, qui utilise une carte de calcul NVIDIA T4 pour produire sa réponse. Ces programmes tournent sur un groupe de machines, le **cluster**, géré par Kubernetes sur Azure (AKS).

Le lab teste deux tailles du modèle Qwen2.5. Le **7B** a environ sept milliards de paramètres, les valeurs apprises pendant son entraînement. Le **1,5B** en a environ un milliard et demi. Le premier utilise des poids compressés sur 4 bits (AWQ), le second des poids sur 16 bits (FP16). Les deux différences comptent quand on compare les résultats.

Avant de mesurer les délais, il faut vérifier que le service répond et que les outils enregistrent les résultats. Les [contrôles du premier cluster](../BASELINE.md#10-critères-dacceptation) ont donné neuf succès sur neuf. Prometheus, qui collecte les mesures, pouvait joindre ses 36 sources. Les 59 graphiques contrôlés dans Grafana le 16 novembre affichaient des données.

<details>
<summary>Retrouver la configuration et les contrôles techniques du 17 novembre</summary>

- **Machines.** AKS 1.34 dans la région `eastus`, une T4 sur la machine `Standard_NC4as_T4_v3` et une machine système `D4as_v7`. GPU Operator v26.7.2 a installé le pilote NVIDIA 580.95.05.
- **Traitement des requêtes.** LiteLLM v1.109.1, Istio 1.30.8, KServe v0.21.0 et llm-d v0.10.0. Les [journaux de vLLM v0.32.0](../BASELINE.md#2-backend-dattention-de-vllm-sur-t4) indiquent `TRITON_ATTN` pour le calcul d’attention et `MarlinLinearKernel` pour les poids compressés. Ces noms ne suffisent pas à expliquer les délais.
- **Exploitation.** Argo CD v3.6.1, KEDA 2.21.1, Prometheus v3.16.0, Grafana 13.3.1 et Loki 3.7.10. Le [guide des services](../services/00-index.md) explique leur rôle.
- **Processeur de la machine (CPU).** Sur les essais par classe, vLLM a utilisé en moyenne environ 0,16 à 0,36 cœur sur les quatre disponibles. Cela rend peu probable une saturation durable du processeur pendant ces mesures. Les [moyennes](../formation/05-lire-un-gpu.md) peuvent toutefois masquer des pics.

</details>

## 2. Comment lire un essai

Le **banc de charge** est un programme qui joue le rôle des utilisateurs. Le [profil `steady`](../../gitops/bench/profiles/steady.yaml) lui donne une cadence cible. Il planifie les envois sans attendre la réponse précédente. C’est une **boucle ouverte**.

Pour chaque modèle, le banc a répété trois fois le même protocole.

1. Pendant **60 secondes**, laisser le système se stabiliser. C’est l’échauffement.
2. Pendant **300 secondes**, demander une requête par seconde pour le 7B, deux pour le 1,5B.
3. Vérifier les succès et les erreurs avant de comparer les délais. Sur chaque répétition, le banc a obtenu **300 succès sur 300** pour le 7B et **600 sur 600** pour le 1,5B.

La réponse s’affiche par petits morceaux appelés **tokens**. Pour l’utilisateur, trois temps ont un sens différent.

| Question | Indicateur |
|---|---|
| Combien de temps avant de voir la réponse commencer ? | **TTFT**, délai avant le premier token |
| À quelle vitesse la suite s’affiche-t-elle ? | **TPOT**, délai moyen entre deux tokens d’une réponse |
| Quand la réponse est-elle terminée ? | **Durée totale**, de l’envoi à la fin de la réponse |

Le **débit** mesure une quantité par seconde. On peut compter les requêtes terminées ou les tokens produits. Un débit élevé peut aller de pair avec une longue attente.

## 3. Bruit de mesure

Trois fois de suite, le même modèle 7B reçoit une requête par seconde pendant cinq minutes, après une minute d’échauffement. Imaginez les 300 requêtes d’un essai classées par délai avant le premier morceau de réponse (le **TTFT**). Le **p50**, ou médiane, coupe la liste en deux. Le **p95** est le délai sous lequel se situent environ 95 % des requêtes. Environ 15 requêtes sur 300 attendent encore plus longtemps.

Voici les trois essais du 7B. Chaque lien ouvre le fichier de mesure, échauffement exclu.

| Essai | TTFT p50 | TTFT p95 | Tokens produits par seconde |
|---|---:|---:|---:|
| [1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json) | 0,653 s | 1,652 s | 146,0 |
| [2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json) | 0,666 s | 1,954 s | 140,9 |
| [3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json) | 0,786 s | 2,855 s | 148,7 |

L’essai 3 produit le plus de tokens par seconde **et** donne le p95 le plus lent. Si votre objectif est de réduire l’attente, le seul débit vous aurait conduit à préférer le mauvais essai.

### Mesurer la dispersion

Les variations entre répétitions d’un même protocole forment le **bruit de mesure**. Pour l’évaluer, prenons les trois p95 du tableau.

- Leur **moyenne** vaut environ 2,153 s.
- Leur **écart-type** est de 0,626 s. Il mesure à quel point ces valeurs s’écartent de la moyenne.
- Leur **coefficient de variation** (CV) rapporte cet écart-type à la moyenne. Ici, `100 × 0,626 / 2,153 ≈ 29,1 %`.

Ces 29,1 % décrivent la variation des **trois p95**. Ils ne donnent aucune proportion de requêtes en retard. Pour le débit de sortie, le même calcul donne seulement 2,7 %.

<details>
<summary>Comparer les six essais et les autres indicateurs</summary>

Le tableau résume six essais. Dans chaque colonne « médiane », on retient la valeur du milieu parmi les trois répétitions. Par exemple, la médiane des trois p95 du 7B vaut 1,954 s. Calculer le p95 de toutes les requêtes regroupées répondrait à une autre question.

| Indicateur | 7B à 1 req/s, médiane | CV | 1,5B à 2 req/s, médiane | CV |
|---|---:|---:|---:|---:|
| TTFT p50 | 0,666 s | 10,5 % | 0,200 s | 2,0 % |
| TTFT p95 | 1,954 s | 29,1 % | 0,416 s | 6,9 % |
| TPOT p50 | 69,6 ms | 2,3 % | 25,6 ms | 0,7 % |
| TPOT p95 | 130,6 ms | 18,7 % | 35,9 ms | 4,9 % |
| Durée totale p95 | 23,5 s | 22,0 % | 7,73 s | 2,3 % |
| Tokens produits par seconde | 146,0 | 2,7 % | 283,1 | 0,7 % |
| Requêtes réussies par seconde | 0,979 | 0,2 % | 1,975 | 0,2 % |

Le banc inclut le temps de finir les réponses, d’où les débits servis légèrement inférieurs aux cadences demandées. Le 1,5B varie moins dans cette série. La taille, le format des poids, le débit demandé et l’installation diffèrent entre les deux séries. L’effet de la taille seule reste inconnu.

</details>

<details>
<summary>Facultatif · Refaire le calcul à partir des fichiers du dépôt</summary>

Ouvrez le fichier de l’essai 1. Suivez `successes` → `latency` → `time_to_first_token` → `p95`. Vous trouverez 1,65165… s. Le fichier `stage_1_lifecycle_metrics.json` correspond à la mesure. Ici `stage_0` contient l’échauffement et `summary` réunit les deux.

Avec Python 3, depuis la racine du dépôt, ces commandes lisent les six fichiers locaux et affichent les statistiques. Sous Windows, utilisez `python` si c’est le nom de votre interpréteur.

```bash
python3 -B tests/noise.py 'results/2026-11-17-baseline-7b-steady-noise-r[123]'
python3 -B tests/noise.py 'results/2026-11-17-small-fp16-steady-noise-r[123]'
```

Le [script de calcul](../../tests/noise.py) utilise l’écart-type d’échantillon et les valeurs avant arrondi. Vérifiez que chaque commande annonce trois répétitions.

</details>

## 4. Quand peut-on conclure ?

**Exercice.** Quelqu’un compare l’essai 3 à l’essai 1 et annonce « le temps d’attente a baissé de 42 % ». Quel chiffre a-t-il utilisé ? Peut-on attribuer cette baisse à une optimisation ?

<details>
<summary>Voir le corrigé</summary>

Il a pris le TTFT p95 et calculé `(2,855 − 1,652) / 2,855 ≈ 42 %`. Il a choisi le pire et le meilleur essai de la **même configuration**, en inversant même leur ordre. Le calcul décrit l’écart entre deux résultats. Aucun réglage n’a changé.

</details>

**À retenir.** Choisissez d’abord ce que vous voulez améliorer et de combien. Gardez les mêmes types de requêtes, la même cadence, la même durée et le même échauffement. Répétez les essais avant et après le changement, puis examinez toutes les valeurs et la dispersion des **deux** séries.

Sur un essai antérieur du 7B de trois minutes sans échauffement, le TPOT médian valait 49 ms. Ici, il vaut environ 70 ms. La cause de l’écart reste inconnue. Le [module 1](../formation/01-mesurer-sans-se-tromper.md#4-décider-si-un-changement-a-un-effet-doc-calcul) explique comment estimer l’incertitude lorsque les protocoles sont comparables.

## 5. Quelles pistes tester ensuite ?

La priorité est de comprendre l’attente sur les **longs prompts**, les textes que l’utilisateur envoie au modèle. Leur lecture initiale s’appelle le *prefill*. Le protocole [V1](EXPERIENCE-V1.md), préparé le 23 décembre 2026, prévoit de comparer deux versions de vLLM. Il faudra mesurer à nouveau le bruit sur ces longs textes.

<details>
<summary>Plan initial et temps de GPU estimé par expérience</summary>

Les codes ci-dessous permettent de retrouver les autres pistes du plan de novembre. Les durées sont des estimations initiales en heures de GPU. Le [journal](SEANCES.md) indique ce qui a réellement été fait.

| Question | Piste | Estimation initiale |
|---|---|---:|
| La version de vLLM change-t-elle le délai de lecture des longs textes ? | V1 | 2 à 3 h |
| Quels calculs occupent le processeur et le GPU ? | V7, G1 | 1 h |
| Combien de requêtes et de tokens traiter ensemble ? | V3, V4 | 3 à 4 h |
| Quelle part de la mémoire GPU réserver au moteur ? | V2 | 1 à 2 h |
| Quel modèle et quel format préservent la qualité des réponses ? | M1, M2 | 3 à 4 h |
| Quelle longueur maximale autoriser pour une conversation ? | M3 | 1 à 2 h |
| Comment réduire le démarrage à froid ? | A3 | 1,5 h |
| Comment répartir les conversations entre deux GPU ? | R1 | 2 à 3 h |
| Quand ajouter ou retirer une seconde copie du modèle ? | A1 | 2 à 3 h |

</details>

Pour poursuivre, lisez [les objectifs de service par usage](SLO.md) ou revenez à l’[accueil SRE](README.md).
