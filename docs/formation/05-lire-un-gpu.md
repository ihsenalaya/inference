# Module 5 · Lire un GPU et repérer une file d’attente

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-5) · [Glossaire](../sre/GLOSSAIRE.md)

**20 min avec les exercices · Hors ligne · Papier et calculatrice**

Imaginez que votre équipe dispose d’une seule carte de calcul NVIDIA T4, le **GPU** du lab. En journée, elle répond aux questions du chat. La nuit, elle traite des demandes en groupe, par **lot**. On vous demande si cette carte peut rendre **2 100 résultats en cinq minutes**.

Un collègue s’inquiète du chat, où la carte affiche 100 % d’activité. Une autre personne pense que le lot passera facilement, car la carte y affiche seulement 83 %. Qui a regardé le bon chiffre ?

Votre mission est de rédiger un avis en quelques lignes. Vous pouvez le faire avec les tableaux de cette page. Les liens permettent de contrôler chaque chiffre dans les archives.

## Premier repère sur une vraie T4

Le 27 décembre sur AKS, nous avons fait calculer à un programme des produits de matrices, c’est-à-dire des multiplications de tableaux de nombres. Comparons trois périodes du [même Pod sur la même carte](../../nvidia-devops-labs/mesures/S01/20261227T192930Z-b8b4192331c3/rapport.md).

```mermaid
flowchart LR
    A["Chauffe · 3 produits<br/>0 % lu · 183 Mio"] --> B["Calcul · 1 368 produits<br/>100 % lu · 183 Mio"]
    B --> C["Pause · 0 produit<br/>0 % lu · 183 Mio"]
```

- **La mémoire** indique la place occupée par les données et le programme. Les trois périodes affichent le même nombre de Mio. Impossible de les départager ainsi.
- **L’activité** indique si des calculs occupaient la carte pendant la fenêtre observée. Le relevé pris après les trois produits de chauffe a pu les manquer. Deux lectures à 0 % correspondent ici à deux situations différentes.
- **Le débit** indique ce qui a été fait par seconde. Pour le chat ou le lot, il faut encore choisir ce qu’on compte. Une réponse arrivée après l’échéance est-elle utile au client ?

[Revoir ces quatre phases, repos initial compris](../../nvidia-devops-labs/cas-aks.html#cuda) · [Comprendre le calcul CUDA et son résultat](../../nvidia-devops-labs/labs/S01/README.md)

## 1. Quand démarre le chronomètre ?

Le 17 novembre 2026, le lab a testé le même modèle, **Qwen 1,5B**, dans deux situations distinctes. Le nom indique qu’il utilise environ 1,5 milliard de paramètres. Un programme, le **banc de charge**, envoie des requêtes à la place des utilisateurs.

| Usage | Demande au banc | Ce qu’on attend d’une réponse réussie |
|---|---:|---|
| [Chat](../../results/2026-11-17-small-fp16-interactive-class/config.yaml) | 2 requêtes par seconde | Le texte commence en 5 s ou moins et se termine en 30 s ou moins. |
| [Lot](../../results/2026-11-17-small-fp16-batch-class/config.yaml) | 7 requêtes par seconde | Le résultat complet arrive en 300 s ou moins après l’envoi de **sa** requête. |

Les délais viennent des [objectifs du lab](../sre/SLO.md). Pour cet exercice, on vous pose une question supplémentaire. L’équipe veut le **dernier résultat du lot** au plus tard 300 secondes après le début du traitement.

Imaginez une requête envoyée à la seconde 280 et terminée à la seconde 340. Le client a attendu **340 − 280 = 60 s**. Cette requête respecte donc son délai individuel. Pourtant, le lot a déjà dépassé l’heure de livraison de **340 − 300 = 40 s**.

**Gardez les deux chronomètres en tête.** Un résumé par requête répond à la première question. La durée du traitement complet répond à la seconde.

## 2. Suivre une requête jusqu’au dernier token

Un **token** est un morceau de texte. Le délai entre l’envoi et l’arrivée du premier morceau s’appelle le **TTFT**. La durée totale, ou **E2E**, inclut cette attente et la suite de la réponse.

Reprenez la requête du chat étudiée au [module 0](00-premiers-pas.md) et comparez-la à une requête du lot. Chaque ligne des fichiers `requests.csv` représente une requête. Les nombres `start` et `end` sont des lectures du chronomètre du banc, en secondes. Les valeurs du tableau sont arrondies.

| Requête | Départ `start` | Fin `end` | Premier token `ttft` | Erreur `error` |
|---|---:|---:|---:|---:|
| [Chat](../../results/2026-11-17-small-fp16-interactive-class/requests.csv) | 18 374,164 | 18 376,890 | 0,216 s | 0 |
| [Lot](../../results/2026-11-17-small-fp16-batch-class/requests.csv) | 20 841,781 | 20 916,545 | 43,518 s | 0 |

**Faites le calcul pour le chat.** La colonne `error` vaut 0, donc l’envoi a réussi. Le premier token arrive en 0,216 s, soit 216 millisecondes. La réponse complète prend **18 376,890 − 18 374,164 = 2,726 s**. Les deux délais sont respectés.

### Exercice 1 · À vous de chronométrer la requête du lot

1. Calculez sa durée totale. Combien de temps s’écoule encore après le premier token ?
2. La réponse respecte-t-elle les délais du lot ? Et si la même attente se produisait dans le chat ?
3. Pourriez-vous déduire le temps passé en file d’attente de cette seule ligne ?

<details>
<summary>Corrigé · Distinguer l’attente du premier token et la durée totale</summary>

1. **20 916,545 − 20 841,781 = 74,764 s** de bout en bout. Le premier token arrive après 43,518 s. Il reste donc **74,764 − 43,518 = 31,246 s** jusqu’à la fin. Ajouter le TTFT à la durée totale compterait deux fois la première attente.
2. Le lot accepte cette réponse réussie en moins de 300 s. Dans le chat, les deux limites seraient dépassées, 43,518 s avant le premier token au lieu de 5 s au plus et 74,764 s au total au lieu de 30 s au plus.
3. Le TTFT comprend aussi le trajet de la requête et le traitement du texte d’entrée par le modèle. Pour isoler le temps en file, il faut une mesure du serveur.

**Pour retrouver les lignes**, cherchez `18374.163805445` et `20841.780989406` dans les deux fichiers. Le point sert de virgule décimale. Les requêtes peuvent se terminer dans un ordre différent de celui des envois.

</details>

## 3. Regarder la file pendant que le GPU travaille

Le serveur **vLLM** gère plusieurs requêtes à la fois. Celles qu’il a déjà prises en charge apparaissent dans `running`. Les autres attendent leur tour dans `waiting`. Le GPU peut être actif dans les deux situations.

Ouvrez les deux relevés ci-dessous. Le champ `window_s` vaut 270 dans chacun. Il s’agit d’une **fenêtre de mesure** de 4 min 30 s.

| Mesure du serveur | [Chat](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) | [Lot](../../results/2026-11-17-small-fp16-batch-class/server_window.json) |
|---|---:|---:|
| Part du temps avec au moins un calcul en cours, `gpu_util` | 100 % | 83,3 % |
| Requêtes en cours en moyenne, `running` | 5,1 | 199,6 |
| Requêtes en attente en moyenne, `waiting` | 0 | 89,4 |
| Part maximale du cache occupée, `kv_usage` | 0,0074 | 0,5175 |

Le **cache KV** est la mémoire que vLLM réserve pour réutiliser les calculs des requêtes en cours. Dans le lot, la fraction `0.5175` donne **0,5175 × 100 = 51,75 %**. Le cache reste donc en dessous de sa limite dans les relevés. Une file peut se former alors qu’il reste de la place dans le cache.

### Exercice 2 · Estimer combien de requêtes sont présentes

Pour chaque usage, additionnez les moyennes `running` et `waiting`. Où voyez-vous le plus de travail en cours ou en attente ? Quelle mesure contredit l’idée qu’un GPU à 83 % pourrait automatiquement accepter 17 % de demandes supplémentaires ?

<details>
<summary>Corrigé · Lire ensemble les trois premiers champs</summary>

- Chat · **5,1 + 0 = 5,1** requêtes en moyenne. Le GPU exécute au moins un calcul sur toutes les périodes observées. Les échantillons ne montrent aucune file chez vLLM.
- Lot · **199,6 + 89,4 ≈ 289** requêtes en moyenne. Près de 89 attendent déjà leur tour alors que `gpu_util` vaut 83,3 %.

Ces deux moyennes portent sur les mêmes instants dans chaque essai, ce qui permet de les additionner. La somme décrit le nombre moyen de requêtes présentes dans le moteur. Vous ne pouvez en déduire ni le nombre total de réponses ni le temps d’attente de chacune.

L’**utilisation** indique quand la carte travaille. La **saturation** se manifeste quand le traitement ne suit plus la demande et que du travail s’accumule. Pour juger la marge restante, suivez la file et les délais quand la charge augmente.

</details>

## 4. Lecture guidée

Le lot peut-il finir en cinq minutes ? Vérifiez d’abord ce qui arrive à chaque requête, puis la durée du travail complet.

### Vérification A · Quels délais les utilisateurs ont-ils vus ?

Le banc commence par un échauffement de 60 s pour mettre le service en charge. Pour les deux essais ci-dessous, le calcul côté client sélectionne les requêtes des **300 dernières secondes d’envoi**. Il conserve leur résultat même si elles se terminent plus tard. Cette sélection diffère de la fenêtre serveur de 270 s. Une réponse est **conforme** si elle a réussi et respecté les délais de son usage.

| Mesure du client | [Chat](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) | [Lot](../../results/2026-11-17-small-fp16-batch-class/goodput.json) |
|---|---:|---:|
| Réponses conformes / envois retenus | 600 / 600 | 1 112 / 1 112 |
| Attente médiane du premier token, `ttft_p50` | 0,121 s | 39,22 s |
| Durée totale au 95ᵉ percentile, `e2e_p95` | 5,66 s | 146,43 s |
| Tokens de sortie des réponses conformes par seconde | 283,6 | 933,4 |

L’attente **médiane**, ou p50, partage les requêtes en deux moitiés. Pour le lot, environ la moitié des réponses commencent en 39,22 s ou moins. Le **p95** porte ici sur la réponse complète. Environ 95 % des réponses du lot arrivent en 146,43 s ou moins.

Le débit de sortie du lot est **933,4 ÷ 283,6 ≈ 3,3 fois celui du chat** sur la fenêtre client. Pourtant, les réponses commencent beaucoup plus tard. Le serveur avance sur de nombreuses demandes en parallèle. Le débit total et l’attente d’une personne décrivent deux expériences différentes.

### Vérification B · Où sont passées les 2 100 requêtes ?

Le **palier de mesure** désigne ici la partie de l’essai qui suit l’échauffement. Comparez les 300 s prévues dans la [configuration](../../results/2026-11-17-small-fp16-batch-class/config.yaml) aux durées du [compte rendu de ce palier](../../results/2026-11-17-small-fp16-batch-class/stage_1_lifecycle_metrics.json). Le débit se lit en requêtes par seconde (req/s).

| Question | Chiffres à rapprocher | Calcul |
|---|---|---|
| Quelle était la consigne ? | 2 100 requêtes prévues en 300 s | **2 100 ÷ 300 = 7 req/s** |
| À quelle cadence le banc les a-t-il envoyées ? | `load_summary.count` et `send_duration` | **2 100 ÷ 504,62 ≈ 4,16 req/s** |
| À quel rythme le service a-t-il terminé le travail ? | `successes.count` et `benchmark_time_seconds` | **2 100 ÷ 578,63 ≈ 3,63 req/s** |

Le banc n’a pas tenu la consigne de sept requêtes par seconde sur cet essai. Les envois se sont étalés sur plus de huit minutes. Il a fallu attendre encore **578,63 − 504,62 ≈ 74 s** pour terminer le palier.

**Quelle preuve donner à l’équipe ?** Les 2 100 requêtes ont toutes réussi, et même la plus lente a pris environ 152 s après son envoi (`successes.latency.request_latency.max`). Le travail complet a pris **9 min 39 s**, soit **4 min 39 s de plus** que prévu. Cet essai ne permet donc pas de promettre la livraison en cinq minutes.

<details>
<summary>Pourquoi le débit utile du lot vaut-il 3,707 req/s alors que le palier donne 3,63 ?</summary>

Le [calcul du débit utile](../../tests/goodput.py), ou *goodput*, sélectionne les envois par l’heure de départ `start`. Dans le [CSV du lot](../../results/2026-11-17-small-fp16-batch-class/requests.csv), le plus grand `start` vaut environ 20 842,534 s. En remontant de 300 s, vous arrivez à 20 542,534 s. Le fichier contient 1 112 départs dans cette période, tous conformes. **1 112 ÷ 300 ≈ 3,707 req/s**.

Pour le palier, on compte les 2 100 succès sur les 578,63 s nécessaires jusqu’à la dernière réponse. Le choix du groupe et de la durée explique pourquoi on peut obtenir deux chiffres différents pour le même essai. Voir [les quatre débits d’un même lot](../sre/SLO.md#quatre-débits-pour-un-même-lot).

</details>

## 5. Passer du constat à une hypothèse

Vous avez établi le retard et repéré deux endroits où chercher son origine.

- **Côté envoi**, le banc n’a pas tenu sa cadence. Le champ `load_summary.schedule_delay.median` indique environ **79,6 s** de retard médian par rapport à l’horaire prévu. Ce retard se produit avant le départ de la requête.
- **Côté serveur**, de nombreuses requêtes restent en attente. L’hypothèse d’une limite de traitement du moteur mérite un essai à débit réduit. L’unique moyenne de la file ne permet pas de localiser cette limite dans la carte.

N’additionnez pas le retard médian d’envoi et l’attente médiane du premier token pour prédire un délai individuel. Ils concernent des étapes et des groupes de requêtes différents.

<details>
<summary>Approfondissement · Comment chercher une limite du GPU ou du processeur ?</summary>

Commencez par vérifier la collecte. **DCGM**, l’outil NVIDIA de suivi des cartes, publie ses mesures par un exporteur. Le [GPU Operator](../../gitops/platform/gpu-operator/values.yaml) configure les champs publiés. Le premier cluster du lab a peut-être conservé une ancienne liste, [hypothèse devenue invérifiable](../sre/SEANCES.md) après sa destruction. Une courbe vide mérite un contrôle de la collecte avant toute conclusion sur l’activité. Les chiffres ci-dessous viennent des relevés serveur du [chat](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) et du [lot](../../results/2026-11-17-small-fp16-batch-class/server_window.json).

| Signal | Chat | Lot | Question à approfondir |
|---|---:|---:|---|
| `sm_active` | 0,88 | 0,81 | Les unités de calcul, appelées SM, ont-elles du travail en cours ? |
| `dram` | 0,70 | 0,21 | Quelle fraction des cycles de la mémoire sert à transférer des données ? |
| `tensor` | 0,086 | 0,141 | Les unités spécialisées en multiplications de matrices sont-elles actives ? |
| `vllm_cpu_cores` | 0,364 | 0,356 | Combien de cœurs du processeur de la machine vLLM utilise-t-il en moyenne ? |

L’activité mémoire est plus forte dans le chat. Pour vérifier si la lecture des données freine la génération, comparez le temps par token à plusieurs débits en gardant la longueur des textes comparable. Le [chapitre sur les compteurs](../gpu/01-signaux-du-gpu.md) détaille les limites de ces indicateurs.

Sur les huit essais de classe, la consommation moyenne de vLLM varie entre [0,16 cœur pour le 7B avec des documents](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/server_window.json) et 0,36 cœur pour le chat 1,5B, sur les quatre du nœud. Un manque durable de processeur côté vLLM semble donc peu probable. Vérifiez aussi les pointes et les ressources du banc. Le [script de lecture du serveur](../../tests/run_window.py) calcule des moyennes qui peuvent masquer un épisode bref.

</details>

<details>
<summary>Approfondissement · Les longs textes ralentissent-ils les autres utilisateurs ?</summary>

Le temps par token après le premier, ou **TPOT**, décrit le rythme auquel le texte continue d’apparaître. Sur le 1,5B, sa médiane passe de [19,7 ms en chat](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) à [203 ms avec de longs textes](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json). Le deuxième profil simule des questions sur documents, appelées RAG. Ces essais ont eu lieu séparément à 2 et 0,5 req/s.

Le rapport **203 ÷ 19,7 ≈ 10** compare deux usages. Pour mesurer une gêne entre utilisateurs, il faudrait rejouer le même chat seul, puis avec des requêtes RAG en parallèle. Comparez alors le TPOT et le TTFT du **chat uniquement**, en répétant chaque cas.

Le [test de lecture et de génération du 7B](../gpu/07-resultats-seance.md#4-decode-pur-contre-prefill-pur) illustre aussi la différence entre le traitement initial du texte (*prefill*) et la production de la réponse (*décodage*). Le trajet et la cadence des requêtes changent entre ces deux essais.

</details>

## 6. Exercice 3 · À vous de décider, en autonomie

L’équipe propose deux solutions. La première consiste à ajouter un GPU parce que le chat atteint 100 %. La seconde consiste à garder le lot à 7 req/s parce que le client affiche 100 % de réponses conformes. Vous pouvez aussi proposer une troisième voie.

1. Choisissez ce que vous recommandez pour le chat et pour le lot. Appuyez-vous sur au moins un délai et une mesure du serveur pour chacun.
2. Donnez une hypothèse pour le retard du lot et un essai permettant de la vérifier. Quel résultat vous ferait changer d’avis ?
3. **Pour aller plus loin**, ouvrez le [lot du modèle 7B](../../results/2026-11-17-baseline-7b-batch-class/server_window.json). Avec `waiting` et `kv_usage`, quelle vérification remonte dans vos priorités ?

<details>
<summary>Corrigé · Justifier une décision et préciser ce qui la ferait évoluer</summary>

**Chat.** Sur cet essai, le premier token arrive en 0,121 s en médiane et les 600 réponses respectent les délais. La file moyenne est nulle malgré 100 % d’activité. Je conserverais la configuration au débit testé. Avant une hausse de trafic, je mesurerais à quel palier la file et les délais augmentent.

**Lot.** Je ne promettrais pas 2 100 résultats en cinq minutes. Le palier dure 578,63 s, avec environ 89 requêtes en attente sur la fenêtre serveur. À 83 % d’activité, la file est déjà importante. La conformité individuelle des 1 112 envois retenus ne garantit aucune heure de livraison pour le groupe entier.

**Essai proposé.** Si le moteur ne suit plus le rythme, réduire le débit demandé devrait faire baisser la file et les délais. Je garderais le même modèle, les mêmes longueurs de texte et le même chemin. À chaque palier, je comparerais la cadence demandée, les envois réels, la file et les réponses terminées. Si les envois restent très en retard alors que la file est vide, j’examinerais d’abord le banc et le trajet des requêtes. La baisse de charge sert ici à comprendre le retard. Pour valider la livraison, il faudra ensuite chronométrer de nouveau les 2 100 résultats.

**Variante 7B.** La file atteint 92,8 requêtes en moyenne avec un maximum de 99,9 % du cache, contre 51,75 % sur le 1,5B. Vérifiez si le cache reste plein et si vLLM doit interrompre des requêtes pour libérer de l’espace. Le [résultat du client](../../results/2026-11-17-baseline-7b-batch-class/goodput.json) donne 238 échecs sur 431 envois. Il faut relier les erreurs à la chronologie du cache avant de lui attribuer ces échecs.

</details>

## Dans votre carnet

Complétez la fiche du [module 5](CARNET.md#module-5). Pour le chat et le lot 1,5B, indiquez **l’activité GPU, la file moyenne et un délai client**. Ajoutez votre réponse sur les cinq minutes, une hypothèse et la prochaine mesure à relever. Votre collègue doit pouvoir retrouver le calcul à partir du fichier que vous citez.

<details>
<summary>Vérifier votre note avant de la transmettre</summary>

- Avez-vous indiqué que la file est une moyenne sur 270 s et que le délai client concerne les envois des 300 dernières secondes ?
- Avez-vous utilisé la durée du palier complet pour juger les cinq minutes ?
- Pourrait-on obtenir un résultat qui contredise votre hypothèse au prochain essai ? Si oui, écrivez lequel.

</details>

[Réviser ce module dans l’atelier](atelier.html#module-5) · [Suivant · Combien de temps avant de pouvoir servir une requête ?](06-demarrage-a-froid.md)
