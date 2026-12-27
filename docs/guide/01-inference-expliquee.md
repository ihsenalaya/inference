# 01 - L'inférence expliquée avec les chiffres du lab

Objectif : comprendre pourquoi les chiffres de `docs/BASELINE.md` sont ce qu'ils sont. Les chiffres viennent du lab (7B AWQ et 1,5B FP16 sur 1 T4) ;
les calculs sont marqués **(calcul)** avec leurs hypothèses.

**L'idée en 30 secondes.** Un modèle de langage écrit un peu comme quelqu'un qui, avant chaque mot, relit tout ce qui précède, avec un marque-page pour ne pas tout refaire (le *cache KV*).
Lire la consigne d'un coup, c'est le *prefill* ; écrire mot après mot, c'est le *decode*. Ce chapitre explique pourquoi ces deux phases ne coûtent pas la même chose, et ce que ça change pour la vitesse et la mémoire.
(L'image est une aide, pas une description exacte du calcul.)

<!-- mots: token, prefill, decode, cache KV, batching continu, ttft, tpot, vram -->
> **Mots à connaître**
> - **Token** : Le morceau de texte que le modèle lit et écrit (un mot courant fait environ 1 à 2 tokens). C'est l'unité de tous les calculs.
> - **Prefill** : Première phase : le modèle lit tout le prompt d'un coup. Plus le prompt est long, plus c'est long.
> - **Decode** : Deuxième phase : le modèle écrit la réponse token par token. Plus la réponse est longue, plus c'est long.
> - **Cache KV** : Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU.
> - **Batching continu** : vLLM traite ensemble les requêtes en cours, token par token ; une nouvelle requête rejoint le groupe sans attendre la fin des autres.
> - **TTFT** : *Time To First Token* : attente avant le premier token de la réponse. C'est ce que l'utilisateur ressent en premier.
> - **TPOT** : *Time Per Output Token* : durée moyenne entre deux tokens de la réponse. C'est la « fluidité » du texte qui s'affiche.
> - **GPU / VRAM** : Le processeur de calcul (ici un NVIDIA T4) et sa mémoire (16 Go). Le modèle et le cache KV doivent y tenir.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## 1. Ce que fait un LLM quand il « répond »

Un LLM ne produit pas une phrase : il produit **un token à la fois**. Un token est un morceau de mot (en moyenne un peu moins qu'un mot en français).
Pour chaque nouveau token, le modèle relit **tout le contexte précédent** (le prompt et ce qu'il a déjà généré) et calcule une distribution de probabilité sur le prochain token ;
un échantillonnage (paramètre `temperature`) en choisit un. On répète jusqu'à la fin ou jusqu'à `max_tokens`.

Une requête a donc **deux phases** qui n'ont pas le même coût :

| Phase | Ce qui se passe | Limitée par | Métrique client | Métrique vLLM |
|---|---|---|---|---|
| **Prefill** | le moteur lit le prompt en parallèle, éventuellement par blocs, et remplit le cache KV | souvent le calcul, surtout pour les prompts longs | TTFT, qui inclut aussi l'attente et le trajet réseau | `vllm:request_prefill_time_seconds`, `vllm:time_to_first_token_seconds` |
| **Decode** | un token à la fois ; chaque étape relit tous les poids du modèle | **la bande passante mémoire** (avec un petit batch) | TPOT / latence inter-token | `vllm:inter_token_latency_seconds`, `vllm:request_decode_time_seconds` |

Latence de bout en bout ≈ TTFT + (nombre de tokens générés - 1) x TPOT **(calcul)**.
Le profil `steady` à 1 req/s via LiteLLM sur le 7B AWQ vise 128 tokens de sortie en moyenne. Le TPOT médian observé est de 0,049 s et le TTFT médian de 0,63 s.
Le calcul donne 0,63 + 127 × 0,049 ≈ 6,9 s, contre une latence médiane mesurée de **7,55 s**. La formule décrit une requête. Combiner une longueur moyenne et deux médianes donne un ordre de grandeur, car ces valeurs peuvent provenir de requêtes différentes.
Remarque : ce TPOT (0,049 s) vient d'un run de 3 minutes sans échauffement ; avec 60 s d'échauffement et 5 minutes, le TPOT p50 du 7B a été de 0,070 s ([module 1](../formation/01-mesurer-sans-se-tromper.md)). Les deux sont des mesures réelles : on ne compare que des runs faits avec le même protocole.

## 2. Le cache KV : la mémoire qui limite la concurrence

Pour ne pas recalculer le contexte à chaque token, vLLM garde les **clés et valeurs d'attention (K, V)** de chaque token déjà vu : le **cache KV**.
Il occupe de la VRAM et grossit avec le nombre de tokens en cours de traitement (toutes requêtes confondues).

Taille par token **(calcul)**, pour Qwen2.5-7B (28 couches, 4 têtes KV, dimension 128 par tête, FP16 ; paramètres du modèle : fiche Hugging Face) :

```
2 (K et V) x 28 couches x 4 têtes x 128 x 2 octets = 57 344 octets par token
```

vLLM a annoncé au démarrage : `Available KV cache memory: 6,97 GiB` et `GPU KV cache size: 130 512 tokens` **(observé)** :
130 512 x 57 344 octets = 7,48 x 10^9 octets = **6,97 GiB**. Le calcul retombe exactement sur la valeur mesurée : le modèle de mémoire est juste.

Conséquence : avec `--max-model-len 4096`, vLLM annonce `Maximum concurrency for 4 096 tokens per request: 31,86x` **(observé)** = 130 512 / 4 096.
Avec ce budget et sans partage de préfixes, le cache peut contenir 31 séquences complètes de 4 096 tokens. Au démarrage suivant, le même modèle a annoncé 113 760 tokens, soit 27 séquences complètes. Vérifier la capacité annoncée à chaque démarrage. Quand le cache est plein, vLLM met des requêtes en attente
ou en **préemption** (`vllm:num_preemptions_total`) : elles sont évincées puis recalculées, ce qui coûte de la latence.

Où va la VRAM d'un T4 (16 Go) avec `--gpu-memory-utilization 0.90` et le 7B AWQ **(observé, logs vLLM)** :

| Poste | Taille |
|---|---|
| Poids du modèle (AWQ 4 bits) | 5,29 GiB |
| Cache KV | 6,97 GiB |
| Activations de pointe (résultats intermédiaires du calcul, 1,45 GiB) + graphes CUDA (calculs GPU préenregistrés pour aller plus vite, 0,22 GiB) + mémoire hors PyTorch (~0,29 GiB) | ~1,96 GiB |
| **Somme indicative** | ~14,2 GiB. La cible de 90 % de 15,56 GiB vaut ~14,0 GiB. Les postes incluent des pointes et des estimations. |

`nvidia-smi` affiche 14 447 MiB utilisés : vLLM **préalloue** presque toute la carte, utilisée ou non. Pour le 1,5B FP16, DCGM a relevé 14 860 MiB, bien que ses poids ne fassent qu'~3 Go
**(observé)**. À réglage identique de `gpu-memory-utilization`, un modèle plus petit peut laisser davantage de place au cache KV tout en affichant une consommation globale de VRAM proche.

## 3. Le batching continu : pourquoi un GPU sert plusieurs requêtes à la fois

Lire 5,3 Gio de poids pour produire **un** token est peu efficace. vLLM regroupe donc, à chaque étape de decode, un token de **chaque requête en cours** : un **batch**.
Les poids ne sont lus qu'une fois pour tout le batch. Le batch change à chaque étape (une requête qui finit est remplacée par une nouvelle : *continuous batching*).

- `vllm:num_requests_running` compte les requêtes en cours et `vllm:num_requests_waiting` celles en file. Pour mesurer les tokens traités par étape, consulter `vllm:iteration_tokens_total`.
- Les réglages qui bornent le batch sont `--max-num-seqs` (nombre de requêtes) et `--max-num-batched-tokens` (nombre de tokens par étape). **Nous ne les avons pas modifiés** (valeurs par défaut de vLLM v0.32.0) : ce sont des leviers de la campagne d'optimisation.

Borne théorique du decode à batch 1 **(calcul)** : lire 5,29 Gio (5,68 x 10^9 octets) à la bande passante d'un T4 (320 Go/s ; la fiche NVIDIA de 2019 indique 300 Go/s, ce qui donnerait 18,9 ms au lieu de 17,7)
=> 17,7 ms par token. Mesuré à faible charge : TPOT p50 = 21,5 ms (smoke, via LiteLLM) **(observé)**. L'ordre de grandeur colle : au repos, le decode est limité par la mémoire.

## 4. Saturation : ce que montre le sweep

Le *sweep* augmente le débit demandé par paliers en boucle ouverte. Le banc planifie les envois à la cadence choisie. Sous forte charge, il peut prendre du retard. Lire séparément le débit demandé, le débit envoyé et le débit servi ([campagne initiale, section 5](../BASELINE.md) et [exemple chiffré du lot](../sre/SLO.md)).

| req/s demandées | 7B AWQ : req/s servies | TTFT p50 | 1,5B FP16 : req/s servies | TTFT p50 |
|---|---|---|---|---|
| 1 | 0,94 | 0,68 s | - | - |
| 2 | 1,47 | 2,4 s | - | - |
| 3 | 1,54 | 19 s | - | - |
| 4 | (effondrement) | - | 3,50 | 0,39 s |
| 8 | - | - | 5,05 | 1,4 s |
| 12 | - | - | 5,17 | 23 s |

Le débit servi atteint un **plateau** autour de 1,5 req/s pour le 7B et de 5 req/s pour le 1,5B sur ces charges. La file peut grandir bien avant les premières erreurs. Sur le 7B à 1,5 req/s demandée, le p95 du premier token reste à 3,38 s mais le p95 total atteint déjà 44,30 s. [Comparer les délais palier par palier](../BASELINE.md#sweep-paliers-de-charge).
En régime stable, la loi de Little relie le nombre moyen de requêtes en vol au débit effectif multiplié par la latence moyenne. À 1 req/s et 7,5 s de latence moyenne, on attend environ 7,5 requêtes en vol. Quand la file croît continuellement, le régime n'est plus stable.
En **boucle ouverte**, le banc vise un rythme d’envoi indépendant des réponses. Il peut lui-même prendre du retard. À 24 req/s demandées au 1,5B, le banc n’en a envoyé que 6,07 par seconde. Vérifiez le débit réellement émis.

Qui est le goulot ? Pendant les sweeps : activité du moteur graphique 78-84 %, activité DRAM 16-22 %, CPU de vLLM <= 1,1 cœur sur 4 **(observé, Prometheus/DCGM)**.
Ces moyennes orientent le diagnostic vers le calcul. Pour le confirmer, comparer l'activité mémoire, la file, les préemptions et les limites de puissance sur chaque palier. Le débit du plateau dépend de la distribution des prompts et des sorties.

## 5. Pourquoi mesurer le prefill long sur T4

Le prefill coûte ~2 x (nombre de paramètres) FLOP (opérations de calcul) par token de prompt **(calcul)** : pour 7,6 milliards de paramètres, ~15 GFLOP (milliards d'opérations) par token.
Dans le [rapport des textes longs](../../results/2026-11-17-baseline-7b-long-prompt/stage_0_lifecycle_metrics.json), les **370,17 tokens/s** regroupent les entrées et les sorties des succès. La partie entrée représente 366,78 tokens/s sur le palier complet, file et génération comprises. Multiplier ce débit par le coût approximatif d’un token ne permet donc pas de déduire les performances du GPU pendant la seule lecture de la question.

**Observé.** Les journaux du 7B AWQ indiquent que vLLM v0.32.0 utilise `TRITON_ATTN`. Sur `long-prompt` à 0,5 req/s, le TTFT médian atteint **102 s** pour le 7B, avec 71 échecs, contre **2,8 s** pour le 1,5B. Le TTFT inclut le temps passé en file. À 0,1 req/s sur le 7B, la [mesure RAG](../sre/SLO.md) donne 4,59 s de médiane et 13,2 s au p95.

**Hypothèse à vérifier.** Le backend d'attention pourrait contribuer au délai, tout comme les calculs liés à la quantification AWQ. Le compteur `PIPE_TENSOR_ACTIVE` atteint 0,28 à 0,32 avec le 7B sur certaines charges. Il agrège tous les noyaux GPU. L'[expérience V1](../sre/EXPERIENCE-V1.md) prévoit de comparer deux versions de vLLM et de vérifier dans les journaux si le backend change.

Sur le 1,5B, le TPOT médian observé est de 0,020 s en interactif à 2 req/s et de 0,20 s en RAG à 0,5 req/s. **Le rapport d'environ dix concerne deux essais séparés.** Il faudrait mesurer une charge mixte pour quantifier l'effet d'un long prefill sur les autres requêtes.

## 6. Le cache de préfixes : ne pas recalculer ce qui est identique

Si deux requêtes commencent par le même texte (prompt système, document), vLLM réutilise le cache KV déjà calculé (`--enable-prefix-caching`, activé dans nos scénarios).
Sur le profil `shared-prefix` (4 préfixes de 1 024 tokens partagés par 16 utilisateurs) **(observé)** :

| | steady (prompts sans préfixe commun) | shared-prefix |
|---|---|---|
| TTFT p50, 7B, 1 req/s | 0,63 s | 0,14 s |
| taux de hit du cache de préfixes | - | 98-99 % |

Tant que le pod conserve les blocs du préfixe, vLLM peut en réutiliser le cache. L'EPP cherche à envoyer les requêtes au bon pod. Les deux profils du tableau ont des distributions de longueur et des API différentes. Pour isoler le gain du cache, il faudrait rejouer le même profil avec le cache activé puis désactivé.

## 7. La quantization : changer de compromis mémoire / calcul

Le 7B en FP16 pèserait ~15 Go (7,6 x 10^9 x 2 octets, **calcul**) : il ne tiendrait pas avec un cache KV dans 16 Go. En **AWQ 4 bits** il pèse 5,29 Gio **(observé)**.
Sur Turing (l'architecture du T4), vLLM utilise le noyau Marlin (un petit programme GPU optimisé pour les poids 4 bits) pour AWQ (`Using MarlinLinearKernel for AutoAWQMarlinLinearMethod`, **observé**). Le T4 ne sait pas faire de bfloat16 ni de FP8 : on impose `--dtype float16`.
L'économie de mémoire rend possible le déploiement du 7B. L'effet d'AWQ sur le débit et la qualité reste à mesurer à taille de modèle égale (expérience M1 du plan de campagne).

## 8. Vocabulaire des métriques de latence

| Terme | Définition | Où le lire |
|---|---|---|
| TTFT | délai entre l'envoi et le 1er token reçu | bench (`time_to_first_token`), vLLM (`vllm:time_to_first_token_seconds`), dashboard 00 |
| TPOT | temps moyen par token de sortie d'une requête | bench |
| ITL (inter-token latency) | délai entre deux tokens consécutifs | vLLM (`vllm:inter_token_latency_seconds`) |
| Latence de bout en bout | durée totale de la requête | `vllm:e2e_request_latency_seconds` |
| Goodput | débit des requêtes qui respectent le SLO | défini par classe de charge dans [SLO.md](../sre/SLO.md) ; calculé par `tests/goodput.py` |
| Débit brut | tokens de sortie par seconde, toutes requêtes | `lab:generation_tokens:rate1m` |

Piège de mesure déjà rencontré **(observé)** : via LiteLLM, le TPOT client est plus bas que via la Gateway directe (0,049 s contre 0,058 s à 1 req/s sur le 7B).
Explication probable (**non vérifiée**) : LiteLLM regroupe ou re-cadence les morceaux du flux de streaming (les « chunks SSE », format d'événements HTTP), ce qui lisse les intervalles vus par le client. Comparer le TPOT **entre deux runs du même chemin**, jamais entre deux chemins.
