# Mesures de référence de l’inférence sur AKS · Une ou deux T4

**En une phrase.** Le point de départ chiffré du lab : ce que le cluster sait faire avant toute optimisation, avec les mesures réelles.

<!-- mots: ttft, tpot, percentile, saturation, cold start, cache kv -->
> **Mots à connaître**
> - **TTFT** : *Time To First Token* : attente avant le premier token de la réponse. C'est ce que l'utilisateur ressent en premier.
> - **TPOT** : *Time Per Output Token* : durée moyenne entre deux tokens de la réponse. C'est la « fluidité » du texte qui s'affiche.
> - **Percentile (p50, p95, p99)** : p95 = 95 % des requêtes vont plus vite que cette valeur. Le p50 est la médiane. Le p95 montre les cas lents.
> - **Saturation / plateau** : Point où le serveur ne peut plus servir davantage : le débit n'augmente plus et la file grossit.
> - **Cold start** : Délai de démarrage à froid. Sur le 1,5B, 721 s se sont écoulées entre la création du nœud GPU et le passage du pod vLLM à `Ready`.
> - **Cache KV** : Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU.
> - Tous les mots : [glossaire](sre/GLOSSAIRE.md).
<!-- /mots -->

**Combien de requêtes peut-on accepter ?** Le 7B répond aux 180 envois du palier à 2 requêtes par seconde. Pourtant, le délai de réponse complète atteint **94,54 s au p95**. Si vous exploitez un chat, vérifier uniquement que le modèle répond peut vous faire accepter une charge trop élevée.

Commencez par [les paliers de charge](#sweep-paliers-de-charge) ou [le guide de lecture des résultats](../results/README.md). Les sections 1 à 4 décrivent la plateforme et les démarrages. Les sections 5 à 8 expliquent les mesures et leurs limites. Les deux dernières sections distinguent les pistes à tester des contrôles déjà effectués.

Ces observations viennent des installations du **16 et du 17 novembre 2026** en région `eastus`. Les comparaisons de [démarrage](formation/06-demarrage-a-froid.md), les [répétitions](formation/01-mesurer-sans-se-tromper.md) et les [classes de service](sre/SLO.md) n’ont pas toutes utilisé le même cluster. Le [TP de décembre](formation/tp-llmd-2t4.md) teste encore un autre trajet.

## 1. Versions exactes déployées

| Composant | Version |
|---|---|
| AKS | 1.34 (tier Free), Ubuntu 22.04.5, noyau 5.15.0-1126-azure, pas de mise à jour automatique |
| Pools | système `Standard_D4as_v7` (4 vCPU, 16 Gio), GPU `Standard_NC4as_T4_v3` (1 T4 16 Go, 4 vCPU, 28 Gio) |
| NVIDIA GPU Operator | v26.7.2, driver **580.95.05** (modules propriétaires), CUDA 13.0, DCGM exporter 4.6.1 |
| KServe `LLMInferenceService` | v0.21.0 (`serving.kserve.io/v1alpha2`), llm-d router (EPP) v0.10.0 |
| vLLM | **v0.32.0** (`vllm/vllm-openai@sha256:befccf0e...`), PyTorch/CUDA 13.0.2 |
| Istio | 1.30.8 (istiod seul, Gateway API v1.5.1, GIE v1.5.0) |
| LiteLLM | v1.109.1 (image par digest), PostgreSQL 16 |
| KEDA | 2.21.1 ; LeaderWorkerSet 0.8.0 ; cert-manager v1.17.4 |
| kube-prometheus-stack | 93.3.0 ; Loki 3.7.10 (chart 21.2.3) ; Alloy v1.22.0 |
| Argo CD | v3.6.1 (chart 10.18.0) ; inference-perf v0.7.0 |
| Terraform | azurerm 5.14.0, helm 3.3.0, kubernetes 3.5.0 |

Liste complète et sources : `gitops/root/versions.yaml` ; écarts avec le prompt : `docs/DECISIONS.md`.

## 2. Backend d'attention de vLLM sur T4

Relevé dans les logs du pod (vLLM v0.32.0) :

```
Using TRITON_ATTN attention backend out of potential backends: ['TRITON_ATTN', 'FLEX_ATTENTION'].
Cannot use FA version 2 is not supported due to FA2 is only supported on devices with compute capability >= 8
Using MarlinLinearKernel for AutoAWQMarlinLinearMethod
```

- Dans cette image sur T4 (sm_75), les journaux citent `TRITON_ATTN` et `FLEX_ATTENTION` comme candidats et signalent que FlashAttention 2 exige sm_80 ou plus.
- La baisse d'utilisation des tensor cores par certains noyaux Triton sur Turing est une piste pour expliquer les délais de prefill (issue vLLM #60821). Ces journaux ne suffisent pas à attribuer les latences à un noyau précis.
- Lors du relevé de novembre, la PR #55380 (« Restore flashinfer support for SM75 ») restait ouverte et son correctif était absent de v0.32.0 et de v0.33.0rc3.
- `--max-model-len 4096` est conservé pour la base. L'image `llm-d-cuda:v0.9.0` fournie par KServe est compilée sans sm_75 : non utilisable (D-03).
- **Expérience envisagée en novembre.** La première piste était de tester une image intégrant cette PR, sous réserve d'accord pour un fork. Le [protocole V1 du 23/12](sre/EXPERIENCE-V1.md), préparé et encore à exécuter, compare plutôt deux images publiées, v0.32.0 et v0.23.0. Il vise le RAG à 0,1 req/s. Les 102 s de TTFT médian du §5 proviennent d'une surcharge à 0,5 req/s.

## 3. Cold start (déploiement depuis zéro)

Déploiement **entièrement automatique** depuis un groupe de ressources vide (`./lab.sh up`, aucune action manuelle),
mesuré sur la seconde installation (après `down`), 1 nœud T4, modèle `qwen-7b-awq` :

| Phase | Durée |
|---|---|
| `terraform apply` (groupe de ressources, AKS, pool GPU, Argo CD, secrets, application racine) | 575 s (AKS 5 min 00, pool GPU 1 min 54) |
| Convergence Argo CD des 19 applications de cette installation, jusqu'à l'état Synced/Healthy | ~10 min 30 |
| Pods prêts (driver, modèle, vLLM) | à 03:51:41 |
| **Total `lab.sh up` jusqu'à `smoke` 9/9 vert** | **28 min 46 s** |

Détail du cold start GPU (nœud GPU créé -> vLLM prêt), lu dans les objets Kubernetes (`tests/coldstart.py`) :

```
Étape                                              Durée
nœud GPU créé -> driver NVIDIA démarré (attente Argo CD + GPU Operator)    590 s
installation du driver (compilation des modules noyau)                  191 s
nœud GPU créé -> disponibilité estimée du GPU (validateur CUDA)         804 s
pod vLLM planifié -> modèle téléchargé (storage-initializer)             41 s
modèle téléchargé -> conteneur vLLM démarré (pull image ~9 Go)          215 s
conteneur démarré -> Ready (chargement + compilation + graphes CUDA)    154 s
nœud GPU créé -> vLLM Ready (total)                                    1228 s

vLLM : poids 21.69 s ; modèle 5.29 GiB ; torch.compile 19.79 s ; init moteur 72.75 s ; cache KV 130,512 tokens
backend d'attention : TRITON_ATTN ; noyau linéaire : MarlinLinearKernel
```

Lecture :
- Le driver n'est compilé qu'après **~10 min** d'attente : le GPU Operator est en vague 3 d'Argo CD, derrière cert-manager et kube-prometheus-stack
  (piste : le passer en vague 1 pour compiler le driver en parallèle).
- La compilation du driver prend ~3 min 11 (modules propriétaires ; les modules ouverts ne compilent pas sur ce noyau, D-18).
- L'image vLLM (~9 Go) est tirée **après** le téléchargement du modèle (3 min 35), car l'init container précède le conteneur principal
  (piste : pré-tirer l'image par un DaemonSet dès que le nœud est prêt).
- vLLM : poids 21,7 s, torch.compile 19,8 s, graphes CUDA ~28 s, initialisation du moteur 72,8 s ; cache KV 130 512 tokens.
- Redémarrage après `lab.sh stop` : `az aks start` 5 min 13, puis ~11 min de pods (les nœuds sont recréés : nouveau driver, nouvelle image).
- Lors de l’ajout manuel d’un nœud T4, le nœud a été prêt en 1 min 49 et l’installation du pilote a pris environ 3 min. L’essai KEDA de la section 7 commence avec les deux nœuds déjà présents.

### 3 bis. Même mesure sur le second cluster (17/11/2026), après les deux améliorations

La seconde configuration associe GPU Operator en vague 1, pré-tirage de l'image et modèle 1,5B FP16. Les deux premiers écarts concordent avec les optimisations. La comparaison globale mélange aussi les tailles de modèle et les conditions de démarrage.

| Étape | 16/11 (7B) | 17/11 (1,5B) |
|---|---|---|
| Nœud GPU créé -> driver NVIDIA démarré | 590 s | **317 s** |
| Modèle téléchargé -> conteneur vLLM démarré (pull de l'image) | 215 s | **1 s** |
| Nœud GPU créé -> vLLM Ready | 1 228 s | **721 s** |
| Début de Terraform → fin du smoke en A, pod vLLM prêt en B (bornes distinctes) | 28 min 46 s | **18 min 55 s** |

Détail, calculs et réserves : [module 6 de la formation](formation/06-demarrage-a-froid.md).

## 4. Mémoire GPU par modèle

| Modèle | Mémoire GPU utilisée | Détail |
|---|---|---|
| `Qwen2.5-7B-Instruct-AWQ` (4 bits, Marlin) | **14 447 MiB** | Poids de 5,29 Gio, cache KV de 6,97 Gio (130 512 tokens), graphes CUDA de 0,35 Gio. |
| `Qwen2.5-1.5B-Instruct` (FP16) | **14 860 MiB** | vLLM réserve aussi une grande partie de la mémoire pour le cache KV. |

La mémoire occupée diffère de seulement **413 MiB** sur ces T4 de 16 Go nominaux. Les deux configurations utilisent `gpu-memory-utilization=0.90`. Une partie de cette mémoire reste réservée au cache même lorsqu’aucune requête ne s’exécute. Pour savoir si les demandes se bloquent faute de place, comparez le remplissage réel du cache, la file et les délais sur la même période. Le [lot 7B](sre/SLO.md#3-ce-que-les-mesures-disent) donne un exemple.

## 5. Résultats

Le banc `inference-perf` v0.7.0 tourne sur le pool système. Les essais ci-dessous passent par LiteLLM, sauf les lignes `gateway` qui commencent à la passerelle Istio. Les tailles des textes varient selon le profil. Comparez deux essais de même profil avant d’attribuer un écart au modèle ou au routage.

<details>
<summary>Tableau technique des 14 essais initiaux, tous paliers réunis</summary>

[`collect_baseline.py`](../tests/collect_baseline.py) utilise le résumé complet. Les latences portent sur les succès. Le débit servi divise les succès par la durée du test, dernières réponses comprises. La [mesure du débit utile](sre/SLO.md) tient aussi compte des délais fixés par classe.

Le coût indicatif par million de tokens de sortie vaut `nombre de GPU × 0,526 ÷ (tokens de sortie/s × 3 600) × 1 000 000`, hors nœud système. Les tokens par joule divisent le débit par la puissance moyenne. La puissance et les accès au cache viennent de requêtes Prometheus agrégées sur le cluster, sur une période estimée à partir de la date de collecte. Le script suppose un GPU si le comptage manque. **Sans Prometheus, relancer le script ne reproduit donc pas les colonnes GPU, énergie et cache** de ces relevés.

| Scénario | Profil | Cible | TTFT p50 (s) | TTFT p95 (s) | TPOT p50 (s) | TPOT p95 (s) | tok/s sortie | req/s | erreurs | GPU | $/M tokens | tokens/J | hit cache préfixes | W moyen | run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline-7b-keda | burst | litellm | 17.112 | 58.750 | 0.613 | 0.72 | 288.70 | 1.92 | 0 | 2.00 | 1.01 | 2.84 | 0.00 | 101.63 | 2026-11-17-baseline-7b-keda-burst |
| baseline-7b-load-only | shared-prefix | litellm | 0.142 | 0.322 | 0.032 | 0.04 | 288.70 | 1.98 | 0 | 2.00 | 1.01 | 2.38 | 0.98 | 121.14 | 2026-11-17-baseline-7b-load-only-shared-prefix-2replicas-load-only |
| baseline-7b | long-prompt | litellm | 102.110 | 228.811 | 3.146 | 3.25 | 3.38 | 0.13 | 71 | 1.00 | 43.20 | 0.06 | 0.00 | 60.52 | 2026-11-17-baseline-7b-long-prompt |
| baseline-7b | shared-prefix | litellm | 0.142 | 0.608 | 0.032 | 0.07 | 140.97 | 0.99 | 0 | 1.00 | 1.04 | 2.16 | 0.99 | 65.28 | 2026-11-17-baseline-7b-shared-prefix |
| baseline-7b | shared-prefix | litellm | 0.137 | 0.311 | 0.031 | 0.04 | 284.58 | 1.98 | 0 | 2.00 | 1.03 | 2.27 | 0.99 | 125.49 | 2026-11-17-baseline-7b-shared-prefix-2replicas-default |
| baseline-7b | smoke | litellm | 0.108 | 1.278 | 0.022 | 0.09 | 16.54 | 0.80 | 0 | 1.00 | 8.83 | 0.56 | - | 29.52 | 2026-11-17-baseline-7b-smoke |
| baseline-7b | steady | litellm | 0.628 | 1.571 | 0.049 | 0.07 | 145.95 | 0.96 | 0 | 1.00 | 1.00 | 2.28 | 0.00 | 64.14 | 2026-11-17-baseline-7b-steady |
| baseline-7b | steady | gateway | 0.578 | 1.346 | 0.058 | 0.10 | 139.52 | 0.96 | 0 | 1.00 | 1.05 | 2.20 | 0.00 | 63.42 | 2026-11-17-baseline-7b-steady-gateway |
| baseline-7b | sweep | litellm | 2.459 | 32.176 | 0.317 | 1.48 | 129.15 | 0.92 | 345 | 1.00 | 1.13 | 2.14 | 0.00 | 60.25 | 2026-11-17-baseline-7b-sweep |
| small-fp16 | long-prompt | litellm | 2.843 | 6.979 | 0.142 | 0.91 | 20.27 | 0.50 | 0 | 1.00 | 7.21 | 0.37 | 0.00 | 55.48 | 2026-11-17-small-fp16-long-prompt |
| small-fp16 | shared-prefix | litellm | 0.112 | 0.172 | 0.024 | 0.03 | 380.52 | 2.98 | 0 | 1.00 | 0.38 | 5.87 | 0.99 | 64.88 | 2026-11-17-small-fp16-shared-prefix |
| small-fp16 | steady | litellm | 0.226 | 0.463 | 0.034 | 0.05 | 435.93 | 2.97 | 0 | 1.00 | 0.34 | 6.90 | 0.00 | 63.22 | 2026-11-17-small-fp16-steady |
| small-fp16 | steady | gateway | 0.201 | 0.480 | 0.030 | 0.04 | 422.76 | 2.94 | 0 | 1.00 | 0.35 | 6.91 | 0.00 | 61.22 | 2026-11-17-small-fp16-steady-gateway |
| small-fp16 | sweep | litellm | 25.375 | 33.514 | 0.320 | 0.39 | 621.47 | 4.18 | 130 | 1.00 | 0.24 | 11.24 | 0.00 | 55.29 | 2026-11-17-small-fp16-sweep |

</details>

### Sweep (paliers de charge)

On augmente la cadence par étapes. Chaque lien de la première colonne ouvre le rapport du palier. Le banc utilise des entrées de 128 à 1 024 tokens et des sorties de 64 à 256 tokens. Pour explorer ces chiffres, ouvrez le [lecteur hors ligne](formation/resultats.html#paliers) dans votre copie du dépôt.

- **Demandées** indique la consigne du banc. **Envoyées** divise le nombre d’envois par le temps nécessaire pour les émettre.
- **Succès/s** inclut le temps de finir les réponses. L’écart entre envois/s et succès/s peut exister même sans erreur.
- **Début** mesure le temps avant le premier token (TTFT). **Fin** inclut toute l’attente jusqu’à la réponse complète. Le p95 décrit ici les réponses réussies. Les deux p95 peuvent correspondre à des requêtes différentes.

#### 7B AWQ · À quel palier le chat devient-il lent ?

| Demandées/s | Envoyées/s | Succès / envois | Succès/s | Début p95 | Fin p95 |
|---:|---:|---:|---:|---:|---:|
| [0,5](../results/2026-11-17-baseline-7b-sweep/stage_0_lifecycle_metrics.json) | 0,50 | 45 / 45 | 0,47 | 1,63 s | 12,00 s |
| [1](../results/2026-11-17-baseline-7b-sweep/stage_1_lifecycle_metrics.json) | 1,01 | 90 / 90 | 0,94 | 2,19 s | 16,63 s |
| [1,5](../results/2026-11-17-baseline-7b-sweep/stage_2_lifecycle_metrics.json) | 1,51 | 135 / 135 | 1,30 | 3,38 s | 44,30 s |
| [2](../results/2026-11-17-baseline-7b-sweep/stage_3_lifecycle_metrics.json) | 2,01 | 180 / 180 | 1,47 | 4,21 s | 94,54 s |
| [3](../results/2026-11-17-baseline-7b-sweep/stage_4_lifecycle_metrics.json) | 3,06 | 270 / 270 | 1,54 | 39,19 s | 151,02 s |
| [4](../results/2026-11-17-baseline-7b-sweep/stage_5_lifecycle_metrics.json) | 4,01 | 15 / 360 | 0,13 | 6,55 s | 110,95 s |

**La fin se dégrade en premier.** En prenant les [repères du chat](sre/SLO.md) de 5 s pour le début et de 30 s pour la fin, les deux p95 restent sous ces bornes à 1 req/s. Dès 1,5 req/s, la fin atteint 44,30 s. À 2 req/s, le premier token arrive encore en 4,21 s au p95, alors que le p95 total dépasse une minute et demie.

**Entre 2 et 3 req/s**, demander 50 % de plus rapporte seulement 0,07 succès/s de plus. Le p95 de début est multiplié par 9,3. Au dernier palier, il semble redescendre à 6,55 s. Il reste seulement **15 succès sur 360**. Les 345 autres demandes se répartissent en 233 erreurs de réception du contenu et 112 erreurs de connexion.

**Décision à tester.** Resserrer les paliers entre 1 et 1,5 req/s avec le véritable profil de chat. Compter les requêtes à temps et suivre la file avant de fixer une limite. Le test synthétique donne une zone à explorer, sans établir le respect d’un objectif mensuel.

#### 1,5B FP16 · Le banc a-t-il vraiment envoyé 24 req/s ?

| Demandées/s | Envoyées/s | Succès / envois | Succès/s | Début p95 | Fin p95 |
|---:|---:|---:|---:|---:|---:|
| [2](../results/2026-11-17-small-fp16-sweep/stage_0_lifecycle_metrics.json) | 2,05 | 0 / 120 | 0,00 | — | — |
| [4](../results/2026-11-17-small-fp16-sweep/stage_1_lifecycle_metrics.json) | 4,01 | 230 / 240 | 3,50 | 5,59 s | 23,26 s |
| [8](../results/2026-11-17-small-fp16-sweep/stage_2_lifecycle_metrics.json) | 8,02 | 480 / 480 | 5,05 | 15,17 s | 71,14 s |
| [12](../results/2026-11-17-small-fp16-sweep/stage_3_lifecycle_metrics.json) | 7,49 | 720 / 720 | 5,17 | 33,28 s | 95,56 s |
| [16](../results/2026-11-17-small-fp16-sweep/stage_4_lifecycle_metrics.json) | 6,87 | 960 / 960 | 5,11 | 33,34 s | 113,23 s |
| [24](../results/2026-11-17-small-fp16-sweep/stage_5_lifecycle_metrics.json) | 6,07 | 1440 / 1440 | 5,03 | 34,98 s | 117,02 s |

À la dernière consigne, le banc devait envoyer 1 440 demandes en 60 s. Il a mis **237,34 s** à les émettre et **286,05 s** à terminer. De 8 à 24 req/s demandées, il sert autour de 5 succès/s. Le rythme réel d’envoi baisse de 8,02 à 6,07 req/s. Il faut vérifier le retard du générateur de charge en même temps que la file du serveur.

Au premier palier, les 120 demandes ont reçu une erreur HTTP 503. Le journal de séance rapporte un redémarrage de LiteLLM à ce moment. Au deuxième, neuf erreurs 503 et une erreur de connexion subsistent. Le [test à débit constant](../results/2026-11-17-small-fp16-steady/stage_0_lifecycle_metrics.json) à 3 req/s a donné 2,97 succès/s et un TTFT p95 de 0,463 s dans d’autres conditions. **Rejouer les premiers paliers sur une plateforme stable** permettrait de mieux situer la limite.

Pendant les balayages, l’activité du moteur graphique atteint 78 à 84 %, celle de la DRAM 16 à 22 %, et vLLM utilise au plus 1,1 cœur selon les relevés. Ces moyennes suggèrent d’étudier le calcul sur le GPU. Elles ne permettent pas d’identifier à elles seules le noyau limitant.

## 6. Que change le passage par LiteLLM ?

Les deux trajets empruntent Istio et le routeur. Le premier ajoute LiteLLM. Les écarts ci-dessous soustraient les mesures brutes de la passerelle à celles de LiteLLM, avant arrondi.

| Charge | Début médian via LiteLLM | Via Istio sans LiteLLM | Écart des médianes | Écart des p95 |
|---|---:|---:|---:|---:|
| 7B, 1 req/s | [627,7 ms](../results/2026-11-17-baseline-7b-steady/stage_0_lifecycle_metrics.json) | [578,4 ms](../results/2026-11-17-baseline-7b-steady-gateway/stage_0_lifecycle_metrics.json) | +49 ms | +225 ms |
| 1,5B, 3 req/s | [226,3 ms](../results/2026-11-17-small-fp16-steady/stage_0_lifecycle_metrics.json) | [200,6 ms](../results/2026-11-17-small-fp16-steady-gateway/stage_0_lifecycle_metrics.json) | +26 ms | −17 ms |

**Le signe de l’écart dépend de la mesure.** Sur le 1,5B, la médiane est supérieure via LiteLLM et le p95 légèrement inférieur. Le 7B produit plus de tokens par seconde via LiteLLM (146 contre 140) pour un débit de réponses presque identique (0,962 contre 0,965 succès/s). Les réponses y sont aussi plus longues en moyenne, 152 tokens contre 145.

Chaque trajet n’a été mesuré qu’une fois. Sur le 1,5B, les durées étaient même différentes (5 et 3 minutes). Pour isoler le coût de LiteLLM, rejouez les mêmes entrées et longueurs de sortie, avec un échauffement commun, en alternant l’ordre des trajets. Les [trois répétitions à configuration stable](sre/ETAT-DES-LIEUX.md) montrent pourquoi la dispersion compte.

## 7. KEDA (`baseline-7b-keda`, 1 à 2 réplicas, 2 nœuds T4)

Le [profil du pic](../results/2026-11-17-baseline-7b-keda-burst/config.yaml) prévoyait 1 req/s pendant 60 s, 4 req/s pendant 240 s, puis 1 req/s pendant 120 s. Le [palier central](../results/2026-11-17-baseline-7b-keda-burst/stage_1_lifecycle_metrics.json) compte **960 succès sur 960**. L’envoi a pris 279,66 s et le palier complet 368,67 s. Le débit servi descend à 2,60 succès/s et le p95 atteint **58,99 s pour commencer, 195,94 s pour finir**.

**La seconde copie arrive-t-elle à temps ?** Après la décision, il lui faut 411 s pour être prête. Même une décision dès le début du pic aurait été trop tardive pour ses 240 s prévues avec ce temps de démarrage. Pour un pic annoncé, tester la mise en route préalable et compter les réponses à temps pendant le pic.

Chronologie UTC reconstruite à partir des événements Kubernetes et de Prometheus.

| Instant | Événement | Délai |
|---|---|---|
| 00:56:32 | démarrage du job de charge | 0 |
| 00:59:00-00:59:45 | file d'attente par pod : 0 -> 42 | |
| **00:59:29** | **décision de scale-out** (HPA : « New size: 2 ») | ~1-2 min après le début du pic |
| 01:00:13 | modèle téléchargé sur le 2e nœud (40 s) | |
| 01:03:44 | image vLLM (9 Go) tirée sur ce nœud pour la 1re fois (3 min 31) | |
| **01:06:20** | **2e pod Ready** (chargement + compilation 2 min 36) | **+6 min 51 après la décision** |
| **01:06:30** | Le script détecte au moins deux séries avec `vllm:request_success_total > 0` | +10 s après Ready |
| 01:09:15 | retour à 1 réplica (« All metrics below target ») | |

Les deux nœuds étaient déjà présents. Le téléchargement de l'image représente 3 min 31 s sur les 6 min 51 s entre la décision et le pod prêt. Le [script de suivi](../tests/keda_timeline.sh) compte les séries positives du namespace sans les regrouper par pod. L’ancien message « premier token » désignait ce décompte. Il ne permet ni d’identifier le réplica ni de dater son premier token.

Argo CD déploie [KEDA](services/keda.md). KServe crée le `ScaledObject` et KEDA crée le HPA qui ajuste le nombre de réplicas. Le [scénario](../gitops/scenarios/baseline-7b-keda.yaml) conserve au moins un réplica. Pour comprendre le retour de deux à un, consulter les événements du HPA. Le seul paramètre `cooldownPeriod: 300` ne suffit pas à en déduire le délai.

## 8. Routage (2 réplicas, `shared-prefix`, 2 req/s, 5 min)

| EPP | TTFT p50 | TTFT p95 | hit cache de préfixes (pod A / pod B) | requêtes servies A / B |
|---|---|---|---|---|
| profil par défaut de novembre | 0,137 s | 0,311 s | 97,9 % / 98,1 % | 277 / 299 |
| charge seule (`token-load-scorer`) | 0,142 s | 0,322 s | 96,4 % / 95,4 % | 304 / 311 |

**Vérifiez les totaux avant de commenter la répartition.** Le client compte 600 succès [par défaut](../results/2026-11-17-baseline-7b-shared-prefix-2replicas-default/stage_0_lifecycle_metrics.json) et 600 [avec la charge seule](../results/2026-11-17-baseline-7b-load-only-shared-prefix-2replicas-load-only/stage_0_lifecycle_metrics.json). Les compteurs par pod donnent 576 et 615. Ils montrent que les deux pods travaillent. Il faut réaligner les périodes et le trafic inclus avant d’en déduire la part exacte des 600 requêtes de chaque essai.

Avec quatre préfixes qui tiennent en cache sur les deux pods, les deux trajets donnent 1,98 succès/s. La médiane diffère de 5 ms et le p95 de 11 ms. Le taux de réutilisation augmente de 1,5 point sur le pod A et de 2,7 points sur le pod B avec le profil par défaut. Une seule paire d’essais ne suffit pas à attribuer un gain au cache.

Le [relevé du 23 décembre](../results/2026-12-23-tp-llmd-2t4/configuration.json) montre que llm-d v0.10.0 a utilisé `prefix-cache-scorer` alors que le modèle de configuration KServe ne le mentionnait pas. Les arguments du routeur de novembre restent à confirmer. Pour tester l’effet du cache, on pourrait augmenter le nombre de préfixes jusqu’à dépasser la capacité d’un pod, en conservant les mêmes autres critères de routage.

## 9. Anomalies observées et pistes à vérifier

1. **Lecture des textes longs.** Sur les [150 envois du 7B à 0,5 req/s](../results/2026-11-17-baseline-7b-long-prompt/stage_0_lifecycle_metrics.json), 71 requêtes expirent. Le délai médian de début est de 102 s sur les 79 succès. Les 370,17 tokens/s rapportés additionnent 366,78 tokens d’entrée et 3,38 de sortie par seconde, avec un écart d’arrondi. Le calcul porte sur 596,95 s, attente comprise. Pour étudier le préremplissage seul, il faudrait mesurer cette phase dans le moteur. L’[expérience V1](sre/EXPERIENCE-V1.md) vise une charge de 0,1 req/s.
2. **Saturation du 7B.** À 4 req/s demandées, 95,8 % des envois échouent. Pour mesurer l’apport d’un deuxième réplica, rejouer les mêmes paliers avec une puis deux copies prêtes en conservant le même profil. Les essais à préfixes communs du §8 posent une autre question.
3. **LiteLLM OOMKilled** à 3-4 req/s (limite 1,25 Gio, ~1 Gio au repos) : limite portée à 2 Gio (D-24). Piste : mesurer l'empreinte mémoire par flux, plusieurs workers.
4. **Capacité du cache KV.** Les 130 512 tokens correspondent à environ 31,9 contextes de 4 096 tokens. La concurrence réelle dépend de la longueur et du partage des préfixes. Le [test de lot du 7B](sre/SLO.md) a ensuite atteint 99,9 % d'occupation. Vérifier la file et l'occupation par classe avant de relever `max-num-seqs` ou `max-model-len`.
5. **Pool système juste** : `D4as_v7` à 75 % des requests CPU et 51 % des requests mémoire, mais les limites mémoire sont en sur-allocation de 267 % (OOM du nœud observé une fois). Piste : `D8as_v7` (+0,18 $/h) si l'on ajoute des composants, ou réduire Prometheus/LiteLLM.
6. **Mémoire GPU.** Le 1,5B occupe 14 860 MiB avec `gpu-memory-utilization=0.90`. Le scénario expérimental [gpu-sharing](../gitops/scenarios/gpu-sharing.yaml) prévoit 0,45 pour Qwen et 0,40 pour BGE-M3. Le fichier `values-sharing.yaml` annoncé pour activer le partage temporel du GPU Operator est absent du dépôt. Le scénario seul ne permet donc pas de reproduire cet essai sur un T4.
7. **Efficacité énergétique** : ~60-65 W en charge (plafond 70 W), 2,2 tokens/J pour le 7B, 6,9 pour le 1,5B ; le coût par million de tokens de sortie vaut ≈ 1,0 $ (7B) et 0,34 $ (1,5B) à ~1 et 3 req/s.
   Au tarif de cette séance, un nœud inactif coûte 0,526 $/h. Par défaut, [LabGPUIdleCost](runbooks/LabGPUIdleCost.md) exige que la moyenne sur 30 min de l'activité GPU reste sous 1 % pendant 30 min. Après une charge soutenue, le délai peut approcher une heure.
8. **Ajout d'un deuxième pod.** Le délai de 6 min 51 s du §7 inclut le téléchargement de l'image de 9 Go. Lors d'une [autre installation](formation/06-demarrage-a-froid.md) avec pré-tirage, le délai entre la fin du téléchargement du modèle et le démarrage du conteneur est passé de 215 s à 1 s. Le gain sur le scénario KEDA reste à mesurer.
9. **Démarrage après `stop`** : les nœuds sont recréés (noms `vmss000002` / `000001`), donc driver recompilé et image retirée : ~16 min au total (`az aks start` 5 min 13).
10. **inference-perf v0.7.0** : le sweep automatique échoue (`index out of bounds`) ; le générateur synthétique n'accepte que `/v1/completions` ; pas de bloc `observability` (D-23).
11. **Faux positif de configuration** : l'image `llm-d-cuda:v0.9.0` livrée par KServe v0.21.0 n'a pas de noyau sm_75 (D-03), le driver ouvert (`kernel-open`) ne compile pas sur le noyau AKS 5.15 (D-18).

## 10. Critères d'acceptation

| # | Critère | État |
|---|---|---|
| 1 | `nvidia-smi` sur chaque T4, `nvidia.com/gpu: 1` par nœud | validé (2 nœuds) |
| 2 | Applications Argo CD Synced/Healthy ; self-heal | validé (scale à 0 annulé en 4 s) |
| 3 | `LLMInferenceService` Ready, Gateway Programmed, chat via LiteLLM (stream et non), test B5 | validé (`lab.sh smoke`) |
| 4 | Cibles Prometheus UP (DCGM, vLLM, EPP, Istio, LiteLLM, KEDA) | validé (36 cibles) |
| 5 | Jointure GPU / pod vLLM (labels du pod sur DCGM) | validé (`honorLabels`) |
| 6 | Aucun panneau vide après `bench steady` | validé (`tests/check_panels.py` : 59/59 le 16/11 ; 72 panneaux sur 74 le 17/11, les 2 vides étant des panneaux « budget consommé » de classes sans trafic récent) |
| 7 | promtool, alerte de test jusqu'au récepteur, alerte de file | 10 tests lors de la séance SLO, dont 5 sur le burn rate. Le fichier contient ensuite 18 cas avec les tests GPU. Le récepteur a reçu les alertes TTFT/inter-token/GPU inactif le 16/11 puis `LabSLOBurnSlow` le 17/11. L'alerte rapide a été testée sur données synthétiques. |
| 8 | Logs vLLM et événements dans Loki/Grafana | validé sur kind (Loki) ; dashboard 05 |
| 9 | KEDA 1 -> 2 -> 1 avec délais | validé (section 7) |
| 10 | Routage et cache | Deux politiques observées. L’effet propre de l’affinité reste à isoler (§8). |
| 11 | `stop`, `start`, `smoke` ; `down` ne laisse rien | validé ; `down` vérifié (groupes `inflab-rg` et `inflab-aks-nodes` supprimés) |
| 12 | Contrôle gitleaks | Des clés virtuelles LiteLLM figuraient dans d'anciens résultats. Le banc masque désormais la clé. Le 23/12, les détections historiques connues ont été acceptées dans `.gitleaksignore`, sans réécriture de l'historique ([D-47](DECISIONS.md)). Les journaux `*.log` restent locaux. |

Corrections apportées pendant le déploiement : voir `docs/DECISIONS.md` (D-17 à D-26).
