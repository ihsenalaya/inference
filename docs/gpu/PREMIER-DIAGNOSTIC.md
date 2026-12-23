# Premier diagnostic · Le chat ralentit sans renvoyer d’erreur

[Accueil GPU](README.md) · [Glossaire](../sre/GLOSSAIRE.md) · 10 minutes · hors ligne

Une équipe augmente le nombre de questions envoyées à son modèle. Les **450 requêtes** du dernier essai ont toutes reçu une réponse. Pourtant, le début de la réponse paraît beaucoup plus lent.

**Votre mission** est de décrire le problème avec deux chiffres et de choisir la prochaine vérification. Il suffit de lire les tableaux ci-dessous. Les liens permettent de contrôler chaque valeur dans les fichiers du lab.

## 1. Partir de ce que voit l’utilisateur

Le 17 novembre 2026, un programme appelé **banc de charge** a joué le rôle des utilisateurs. Il envoyait des questions directement à **vLLM**, le logiciel qui fait tourner le modèle Qwen 7B sur le GPU NVIDIA T4.

Les deux essais diffèrent par la cadence demandée. Une cadence de 1,5 requête par seconde (req/s) correspond en moyenne à trois questions toutes les deux secondes.

| Ce que le banc a mesuré | [Essai A · 1,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json) | [Essai B · 2,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/summary_lifecycle_metrics.json) |
|---|---:|---:|
| Réponses réussies / questions envoyées | 270 / 270 | 450 / 450 |
| Attente médiane avant le premier token | 0,79 s | 8,65 s |
| Attente au 95ᵉ percentile | 2,63 s | 81,96 s |
| Réponses terminées par seconde | 1,23 | 1,37 |

Le **premier token** est le premier morceau de texte généré. Le délai avant son arrivée s’appelle le **TTFT**. Pour lire les deux lignes d’attente, imaginez les requêtes classées de la plus rapide à la plus lente.

- La **médiane**, ou **p50**, est le délai du milieu. Elle décrit une requête typique.
- Le **p95** est le délai sous lequel se situent environ 95 % des requêtes. Les 5 % restantes ont attendu encore plus longtemps.

**À vous.** Pendant l’essai B, un utilisateur dit avoir attendu plus d’une minute avant le premier mot. Est-ce compatible avec les chiffres ? Que diriez-vous à quelqu’un qui regarde seulement le nombre d’erreurs ?

<details>
<summary>Vérifier votre interprétation</summary>

Oui. Le p95 approche 82 s, soit 1 min 22 s. Cette attente concerne le **début** du texte. Il faut encore attendre la suite de la réponse.

Pour compter les cas exacts, ouvrez [les requêtes de B](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/requests.csv). En filtrant la colonne `ttft` sur les valeurs supérieures à 60, vous trouverez **68 requêtes sur 450**, soit 15,1 %. Dans [l’essai A](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/requests.csv), aucune des 270 requêtes n’a attendu une minute.

Les deux essais ont zéro erreur. Pourtant, l’attente médiane a été multipliée par environ **11** (8,65 ÷ 0,79). Le compteur d’erreurs à lui seul passerait à côté de la dégradation.

</details>

## 2. Regarder ce qui se passe sur le serveur

La **file d’attente** contient les questions qui attendent que le moteur les prenne en charge. Le **cache KV** est une zone de mémoire où il garde des calculs sur le texte déjà lu pour les réutiliser pendant la génération.

| Mesure côté serveur | [Essai A](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json) | [Essai B](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/server_window.json) |
|---|---:|---:|
| Requêtes en attente en moyenne (`waiting`) | 0 | 38,1 |
| Requêtes déjà en cours en moyenne (`running`) | 30 | 143,3 |
| Pic d’occupation du cache KV (`kv_usage`) | 27,3 % | 99,6 % |
| Temps où le GPU est actif (`gpu_util`) | 87,5 % | 100 % |
| Part des relevés où le GPU limite sa puissance (`sw_power_cap_part`) | 100 % | 100 % |

Le moteur rapporte `kv_usage` sous forme de fraction. Dans l’essai B, `0.9963 × 100 = 99,63 %` du cache. Cela ne donne pas le pourcentage de mémoire totale utilisé sur la carte.

**À vous.** Quel changement explique le mieux pourquoi l’essai B mérite une investigation ? La limite de puissance suffit-elle à départager A et B ?

<details>
<summary>Comparer votre raisonnement au diagnostic</summary>

L’indice le plus direct est la **file**. On passe de zéro à environ 38 requêtes en attente en moyenne. En parallèle, le cache frôle sa capacité maximale et le délai avant le premier token augmente fortement.

La limitation de puissance apparaît dans tous les relevés des deux essais, y compris quand la file est vide. Sa seule présence n’explique donc pas pourquoi B se dégrade autant.

Ces mesures sont compatibles avec une **saturation du service**. À ce rythme, les demandes s’accumulent. Il reste à déterminer ce qui limite le moteur. Un pic de cache à 99,6 % ne prouve ni que le cache était plein en permanence ni que la carte est défectueuse.

</details>

## 3. Comprendre pourquoi le débit affiché est de 1,37 req/s

L’essai B demandait 2,5 req/s. Le banc a envoyé 450 requêtes en deux phases prévues sur 180 s, dont 30 s pour laisser le moteur se stabiliser. Il a ensuite attendu les dernières réponses.

| Question | Calcul | Résultat |
|---|---|---:|
| Combien de questions étaient prévues ? | 2,5 × (30 + 150) | 450 |
| Combien de temps s’est écoulé jusqu’à la fin de l’essai ? | Champ `benchmark_time_seconds` du résumé | 328,54 s |
| Combien de réponses ont abouti par seconde sur tout l’essai ? | 450 ÷ 328,54 | **1,37 req/s** |

La cadence demandée a augmenté de **67 %** de A à B. Le débit de réponses terminées a progressé d’environ **11 %**. Ces calculs décrivent deux essais courts. Ils ne donnent pas la capacité maximale à promettre à des utilisateurs.

<details>
<summary>Pourquoi le serveur et le banc donnent-ils parfois des chiffres différents ?</summary>

Les fichiers `summary_lifecycle_metrics.json` couvrent tout l’essai, échauffement et fin de traitement compris. Ils portent sur **219,20 s** pour A et **328,54 s** pour B.

Les fichiers `server_window.json` résument chacun **120 s** de mesures du serveur. L’outil [run_window.py](../../tests/run_window.py) estime la fin de cette période à partir de l’heure de collecte des résultats. En particulier, il peut observer une partie du temps pendant lequel le moteur finit les dernières demandes.

Les tableaux aident à repérer une piste. Pour attribuer un retard précis à une file ou à un manque de mémoire, il faudrait aligner les horaires des mesures et des requêtes.

</details>

## 4. Rédiger votre diagnostic

Essayez de répondre en trois phrases. Quelle gêne l’utilisateur a-t-il constatée ? Quel indice sur le serveur va dans le même sens ? Quel essai permettrait d’en savoir plus ?

<details>
<summary>Lire une proposition de compte rendu</summary>

> Sur un T4 avec Qwen 7B, quand le débit demandé passe de 1,5 à 2,5 req/s, l’attente médiane du premier token passe de 0,79 à 8,65 s malgré l’absence d’erreurs. La file moyenne passe de zéro à 38 requêtes et le cache KV atteint un pic de 99,6 %, ce qui suggère une saturation. Je testerais des débits intermédiaires, par exemple 1,8 et 2,1 req/s, en répétant chaque essai et en suivant ensemble la file et le p95.

Les deux débits intermédiaires sont **des propositions d’essai**. Pour fixer une capacité acceptable, il faut aussi connaître le délai exigé par les utilisateurs et compter les réponses qui le respectent.

</details>

<details>
<summary>Facultatif · Refaire les calculs avec Python 3, sans installer de bibliothèque</summary>

Ouvrez Python 3 depuis la racine du dépôt. Collez le bloc ci-dessous. Il lit quatre fichiers locaux et affiche les résultats. Les points sont les séparateurs décimaux de Python.

```python
import csv
import json
from pathlib import Path

for rythme in ("1.5", "2.5"):
    dossier = Path("results") / f"2026-11-17-gpu-health-steady-direct-escalier-r{rythme}"
    client = json.loads((dossier / "summary_lifecycle_metrics.json").read_text())
    serveur = json.loads((dossier / "server_window.json").read_text())
    lignes = csv.DictReader((dossier / "requests.csv").read_text().splitlines())
    longues = sum(1 for ligne in lignes if float(ligne["ttft"]) > 60)
    delai = client["successes"]["latency"]["time_to_first_token"]
    debit = client["successes"]["count"] / client["benchmark_time_seconds"]
    print(f"{rythme} demandé | {debit:.2f} servi | p50 {delai['median']:.2f} s | "
          f"p95 {delai['p95']:.2f} s | file {serveur['waiting']:.1f} | "
          f"cache {serveur['kv_usage']:.1%} | plus de 60 s : {longues}")
```

Résultat attendu après la ligne vide qui termine la boucle dans la console Python.

```text
1.5 demandé | 1.23 servi | p50 0.79 s | p95 2.63 s | file 0.0 | cache 27.3% | plus de 60 s : 0
2.5 demandé | 1.37 servi | p50 8.65 s | p95 81.96 s | file 38.1 | cache 99.6% | plus de 60 s : 68
```

</details>

**Pour continuer** · [Apprendre à lire les compteurs du GPU](01-signaux-du-gpu.md) ou [voir les trois niveaux de charge sur les graphiques](07-resultats-seance.md#5-escalier-de-charge).
