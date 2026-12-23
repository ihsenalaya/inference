# Baseline du lab d'inférence (AKS, 1 x T4)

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

Mesures du 16-17/11/2026 sur le cluster déployé par `./lab.sh up` (région eastus, abonnement personnel).
Rien n'a été optimisé : ce document décrit l'état initial et liste des pistes, classées par gain potentiel (section 9).

**Comment le lire.** C'est le « point de départ » chiffré du lab : combien de requêtes par seconde il tient, avec quels délais, combien de temps il met à démarrer, ce qui le limite. Les sections 1 à 4 décrivent ce qui tourne ; la 5 donne les résultats ; les 6 à 8 comparent des chemins ou des réglages ; la 9 liste les pistes d'amélioration ; la 10 les critères d'acceptation.
Ces mesures datent du **premier cluster** (16-17/11). Les mesures du **second cluster** (17/11 : démarrage plus rapide, bruit du 1,5B, classes de charge, SLO) sont dans [module 6](formation/06-demarrage-a-froid.md), [module 1](formation/01-mesurer-sans-se-tromper.md) et [SLO.md](sre/SLO.md).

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
- Nœud supplémentaire (KEDA, 2e T4) : nœud prêt en 1 min 49, driver ~3 min, pod Ready ~7 min après la décision (voir section 7).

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
| `Qwen2.5-7B-Instruct-AWQ` (4 bits, Marlin) | **14 447 MiB** / 16 384 | poids 5,29 Gio, cache KV 6,97 Gio (130 512 tokens, 31,9x à 4096), graphes CUDA 0,35 Gio ; `--gpu-memory-utilization 0.90` |
| `Qwen2.5-1.5B-Instruct` (FP16) | **14 860 MiB** / 16 384 | `0.90` réserve l'essentiel de la carte pour le cache KV, même pour un petit modèle |

La mémoire utilisée dépend surtout de `gpu-memory-utilization`, pas du modèle : le 1,5B n'occupe pas moins de GPU, il a juste plus de cache KV (voir la piste 6).

## 5. Résultats

Charge : `inference-perf` v0.7.0 depuis le pool système, via LiteLLM (clé virtuelle `lab-bench`) sauf mention « gateway » (Gateway Istio directe).
Profils synthétiques : prompts 128-1024 tokens (moyenne 512), sorties 64-256 (moyenne 128) ; `shared-prefix` : 4 préfixes de 1024 tokens x 16 utilisateurs ;
`long-prompt` : 2 000 à 3 500 tokens. Le coût indicatif par million de tokens de sortie vaut (nombre de GPU × 0,526 $/h) / (tokens de sortie/s × 3 600) × 10⁶, hors nœud système. Les tokens/J sont estimés à partir du débit et de la puissance GPU moyenne (DCGM).

[`tests/collect_baseline.py`](../tests/collect_baseline.py) lit le résumé complet des essais. Le débit en req/s correspond aux réponses réussies sur la durée du test et les latences aux succès. Pour comparer des paliers, lire leurs résultats séparément. La [mesure du goodput](sre/SLO.md) utilise une autre fenêtre et tient compte des délais fixés par classe.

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

### Sweep (paliers de charge)

**baseline-7b (Qwen2.5-7B-Instruct-AWQ, 1 T4) - prompts 128-1024 tokens (moyenne 512), sorties 64-256 (moyenne 128)**

| Palier (req/s demandées) | Réussies | Échecs | TTFT p50 (s) | TTFT p95 (s) | TPOT p95 (s) | tok/s sortie | req/s servies |
|---|---|---|---|---|---|---|---|
| 0.5 | 45 | 0 | 0.52 | 1.63 | 0.05 | 63 | 0.47 |
| 1.0 | 90 | 0 | 0.68 | 2.19 | 0.14 | 131 | 0.94 |
| 1.5 | 135 | 0 | 1.02 | 3.38 | 0.27 | 186 | 1.30 |
| 2.0 | 180 | 0 | 2.40 | 4.21 | 0.76 | 209 | 1.47 |
| 3.0 | 270 | 0 | 19.19 | 39.19 | 1.54 | 222 | 1.54 |
| 4.0 | 15 | 345 | 4.51 | 6.55 | 1.71 | 8 | 0.13 |

**small-fp16 (Qwen2.5-1.5B-Instruct FP16, 1 T4) - mêmes distributions**

| Palier (req/s demandées) | Réussies | Échecs | TTFT p50 (s) | TTFT p95 (s) | TPOT p95 (s) | tok/s sortie | req/s servies |
|---|---|---|---|---|---|---|---|
| 2.0 | 0 | 120 | - | - | - | 0 | 0.00 |
| 4.0 | 230 | 10 | 0.39 | 5.59 | 0.10 | 542 | 3.50 |
| 8.0 | 480 | 0 | 1.40 | 15.17 | 0.37 | 765 | 5.05 |
| 12.0 | 720 | 0 | 22.95 | 33.28 | 0.41 | 761 | 5.17 |
| 16.0 | 960 | 0 | 26.53 | 33.34 | 0.40 | 754 | 5.11 |
| 24.0 | 1440 | 0 | 29.19 | 34.98 | 0.39 | 746 | 5.03 |


Lecture :
- **7B AWQ.** Le palier à **2 req/s demandées** est le dernier avec un TTFT p95 inférieur à 5 s. Le banc mesure **1,47 succès/s** pour ce palier, en incluant la fin des réponses. À 3 req/s demandées, le débit servi monte à peine (1,54) et le TTFT p95 atteint 39,19 s. Au dernier palier, 345 requêtes sur 360 échouent.
- **1,5B FP16.** Le débit servi plafonne vers 5 req/s (environ 750 tokens/s). Le [palier à 4 req/s](../results/2026-11-17-small-fp16-sweep/stage_1_lifecycle_metrics.json) dépasse le seuil de 5 s (TTFT p95 de **5,59 s**, 10 échecs et 3,50 succès/s). Le premier palier coïncide avec le redémarrage de LiteLLM et échoue entièrement. **Ce balayage ne détermine donc pas la capacité sous 5 s.** L'essai `steady` à 3 req/s a donné 2,97 succès/s et un TTFT p95 de 0,463 s dans d'autres conditions.
- Pendant les balayages, l'activité du moteur graphique atteint 78 à 84 %, celle de la DRAM 16 à 22 %, et vLLM utilise au plus 1,1 cœur selon les relevés. Ces moyennes suggèrent d'étudier le calcul sur le GPU. Elles ne permettent pas d'identifier à elles seules le noyau limitant.

## 6. Surcoût de LiteLLM et de la Gateway

| Scénario | TTFT p50 via LiteLLM | TTFT p50 direct Gateway | Écart | tokens/s sortie (LiteLLM / Gateway) |
|---|---|---|---|---|
| 7B AWQ, 1 req/s, 3 min | 0,628 s | 0,578 s | **+50 ms** | 146 / 140 |
| 1,5B FP16, 3 req/s, 5 min / 3 min | 0,226 s | 0,201 s | **+25 ms** | 436 / 423 |

Les écarts de 50 et 25 ms portent sur un seul essai par trajet. Le 1,5B a même été mesuré sur des durées différentes. Pour estimer le surcoût propre à LiteLLM, répéter sur des durées et échauffements identiques. Le TPOT client plus faible via LiteLLM pourrait venir du regroupement des événements SSE, sans confirmation. LiteLLM consomme environ 1 Gio au repos (anomalie 3).

Le trajet `gateway` passe encore par Istio et le routeur. Le trajet `direct` désormais disponible vise le service de vLLM. Ce tableau ne mesure pas le surcoût d'Istio seul.

## 7. KEDA (`baseline-7b-keda`, 1 à 2 réplicas, 2 nœuds T4)

Profil `burst` (1 req/s pendant 60 s, puis 4 req/s pendant 240 s, puis 1 req/s). Chronologie (UTC, reconstruite depuis les événements Kubernetes et Prometheus) :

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

Les deux nœuds étaient déjà présents. Le téléchargement de l'image représente 3 min 31 s sur les 6 min 51 s entre la décision et le pod prêt. Le [script de suivi](../tests/keda_timeline.sh) compte les séries positives du namespace sans les regrouper par pod. Son message « premier token » ne permet donc ni d'identifier le réplica ni de dater son premier token.

Argo CD déploie [KEDA](services/keda.md). KServe crée le `ScaledObject` et KEDA crée le HPA qui ajuste le nombre de réplicas. Le [scénario](../gitops/scenarios/baseline-7b-keda.yaml) conserve au moins un réplica. Pour comprendre le retour de deux à un, consulter les événements du HPA. Le seul paramètre `cooldownPeriod: 300` ne suffit pas à en déduire le délai.

## 8. Routage (2 réplicas, `shared-prefix`, 2 req/s, 5 min)

| EPP | TTFT p50 | TTFT p95 | hit cache de préfixes (pod A / pod B) | requêtes servies A / B |
|---|---|---|---|---|
| profil par défaut de novembre | 0,137 s | 0,311 s | 97,9 % / 98,1 % | 277 / 299 |
| charge seule (`token-load-scorer`) | 0,142 s | 0,322 s | 96,4 % / 95,4 % | 304 / 311 |

Avec quatre préfixes qui tiennent en cache sur les deux pods, la médiane de TTFT diffère de 5 ms. Le taux de succès du cache augmente de 1,5 point sur le pod A et de 2,7 points sur le pod B. Une seule paire d'essais ne permet pas de confirmer un gain de latence.

Le [relevé du 23 décembre](../results/2026-12-23-tp-llmd-2t4/configuration.json) montre que llm-d v0.10.0 a utilisé `prefix-cache-scorer` alors que le modèle de configuration KServe ne le mentionnait pas. Les arguments du routeur de novembre restent à confirmer. Pour tester l’effet du cache, on pourrait augmenter le nombre de préfixes jusqu’à dépasser la capacité d’un pod, en conservant les mêmes autres critères de routage.

## 9. Anomalies et pistes d'optimisation observées (classées par gain potentiel ; état du 16/11, les points appliqués depuis sont signalés)

1. **Lenteur du prefill sur T4.** Prompts de 2 000 à 3 500 tokens à 0,5 req/s sur le 7B, TTFT p50 de 102 s, 71 erreurs, débit de prefill d'environ 370 tokens/s. Le 1,5B donne un TTFT p50 de 2,8 s. Les pistes incluent l'[expérience V1](sre/EXPERIENCE-V1.md) sur les images, le budget de tokens par lot, le découpage du prefill et le choix du modèle. La cause exacte et le gain potentiel restent à établir.
2. **Saturation brutale du 7B au-delà de 2 req/s** : à 3 req/s TTFT p50 19 s, à 4 req/s 96 % d'erreurs (`ClientPayloadError`, connexions réinitialisées).
   Pistes : `max-num-seqs`, deuxième réplica (`gpu-scale 2` : 2 req/s servis sans file avec TTFT p50 0,14 s en `shared-prefix`, 288 tok/s), limiter la concurrence par équipe dans LiteLLM (rpm/tpm), timeouts.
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
| 10 | Routage : hit ratio avec/sans affinité | validé (section 8) |
| 11 | `stop`, `start`, `smoke` ; `down` ne laisse rien | validé ; `down` vérifié (groupes `inflab-rg` et `inflab-aks-nodes` supprimés) |
| 12 | Contrôle gitleaks | Des clés virtuelles LiteLLM figuraient dans d'anciens résultats. Le banc masque désormais la clé. Le 23/12, les détections historiques connues ont été acceptées dans `.gitleaksignore`, sans réécriture de l'historique ([D-47](DECISIONS.md)). Les journaux `*.log` restent locaux. |

Corrections apportées pendant le déploiement : voir `docs/DECISIONS.md` (D-17 à D-26).
