# 04 - Observabilité : quoi regarder, où, et comment le lire

Observer un cluster, c'est pouvoir répondre à « que se passe-t-il ? » sans deviner. Trois outils s'en chargent : des **chiffres** dans le temps (métriques), des **textes** (logs) et des **messages d'alerte**.
Grafana les réunit dans des tableaux de bord. Ce chapitre dit où chaque chiffre naît, comment le retrouver et comment le lire.

<!-- mots: métrique, scrape, promql, recording rule, dashboard, percentile, histogramme, alerte -->
> **Mots à connaître**
> - **Métrique** : Un nombre mesuré dans le temps (ex. `vllm:num_requests_waiting`). *Counter* = ne fait que monter ; *gauge* = monte et descend.
> - **Scrape / cible** : Prometheus interroge périodiquement chaque programme exposant `/metrics`.
> - **PromQL** : Langage de requête de Prometheus.
> - **Recording rule** : Requête PromQL précalculée et enregistrée comme nouvelle métrique (nom en `lab:` ou `slo:`).
> - **Dashboard / panneau / annotation** : Page Grafana / un graphique / un repère de temps (début et fin d'un bench).
> - **Percentile (p50, p95, p99)** : p95 = 95 % des requêtes vont plus vite que cette valeur. Le p50 est la médiane. Le p95 montre les cas lents.
> - **Histogramme / seau (bucket)** : Façon de compter les durées par tranches (≤ 1 s, ≤ 2 s, ≤ 5 s...). Les quantiles calculés dessus sont approximatifs.
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## 1. Les trois piliers et leur contenu

| Pilier | Outil | Ce qu'il contient | Rétention (config) |
|---|---|---|---|
| **Métriques** | Prometheus (v3.16.0) | séries numériques : vLLM, EPP, LiteLLM, Envoy, istiod, KEDA, Argo CD, DCGM (GPU), Kubernetes | 7 jours, disque managé 8 Gio |
| **Logs** | Loki (3.7.10) alimenté par Alloy | logs de tous les pods, **événements Kubernetes**, access logs JSON de la Gateway | 7 jours, disque 5 Gio |
| **Alertes** | Alertmanager (v0.35.0) | alertes de Prometheus, regroupées, inhibées, envoyées à un webhook (`alert-sink` par défaut) | - |

Grafana (13.3.1) est le point d'entrée : datasources `Prometheus`, `Loki` et `Alertmanager`, 15 dashboards provisionnés depuis Git (9 « Lab » + 6 importés) (`lab.sh ui` -> http://localhost:3000).
Il n'y a **pas de traces** (OpenTelemetry/Tempo non déployés).

**Persistance.** Les disques persistent après `lab.sh stop` et disparaissent avec `lab.sh down`. Avant la destruction, `./lab.sh snapshot-metrics` exporte par défaut les 12 dernières heures des séries `lab:*` et de certaines métriques DCGM, au pas d'une minute. Cette commande reste à tester sur cluster. Elle laisse de côté les séries `slo:*` et les journaux Loki.

## 2. D'où viennent les métriques (collecte)

Chaque source est déclarée par un `ServiceMonitor` ou un `PodMonitor` (`gitops/observability/config/templates/monitors.yaml`).
Scrape : 15 s pour vLLM, l'EPP, LiteLLM, Envoy ; 30 s par défaut ailleurs.

| Source | Ressource | Port / chemin | Particularité (observé) |
|---|---|---|---|
| vLLM | ServiceMonitor `lab-vllm` | Service `...-workload-svc`, port `http` (8000), `/metrics` | le nom du port a changé entre versions de KServe (`https` en 0.18, `http` en 0.21) |
| EPP llm-d | ServiceMonitor `lab-epp` | port `metrics` (9090) | exige un **jeton** (`bearerTokenFile`) sinon HTTP 401 |
| LiteLLM | ServiceMonitor `lab-litellm` | port `metrics` (9400), chemin **`/metrics/`** avec le `/` final | sans le `/` : redirection 307 ; le port 4000 `/metrics` exige une clé |
| Gateway Istio (Envoy) | PodMonitor `lab-istio-gateway` | port `http-envoy-prom` (15090), `/stats/prometheus` | |
| istiod | ServiceMonitor `lab-istiod` | `http-monitoring` (15014) | |
| GPU (DCGM exporter) | ServiceMonitor du chart GPU Operator | 9400, **intervalle 15 s**, `honorLabels: true` | sans `honorLabels`, `pod` et `namespace` seraient renommés `exported_*` et la jointure GPU/pod vLLM casserait |
| KEDA | ServiceMonitors du chart | 8080 | |
| KServe (contrôleur) | ServiceMonitor `lab-kserve` | HTTPS 8443, jeton | `metricsBindAddress: 0.0.0.0` nécessaire (par défaut 127.0.0.1) |
| cert-manager, Argo CD | ServiceMonitor / PodMonitor | | |
| Kubernetes (kubelet, cAdvisor, kube-state-metrics, node-exporter) | inclus dans kube-prometheus-stack | | scheduler, controller-manager, etcd **désactivés** (plan de contrôle managé AKS) |

Dans Prometheus, ouvrir *Status → Targets*. Sur Azure, 36 cibles `up` ont été observées. Quand le Service Prometheus est présent, `./lab.sh smoke` contrôle les cibles actives dont le groupe contient `lab-`. Une cible absente de cette liste demande une vérification distincte.

## 3. Les règles d'enregistrement `lab:*`

Des requêtes lourdes précalculées (`gitops/observability/config/templates/rules.yaml`), pour que les dashboards restent simples et rapides :

| Règle | Signification |
|---|---|
| `lab:ttft_seconds:p50/p95/p99` | TTFT par modèle (`histogram_quantile` sur `vllm:time_to_first_token_seconds`) |
| `lab:itl_seconds:p50/p95` | latence inter-token |
| `lab:e2e_seconds:p95`, `lab:queue_seconds:p95`, `lab:prefill_seconds:p95`, `lab:decode_seconds:p95` | décomposition de la latence |
| `lab:generation_tokens:rate1m`, `lab:prompt_tokens:rate1m`, `lab:requests:rate1m` | débits |
| `lab:requests_running`, `lab:requests_waiting`, `lab:kv_cache_usage:max`, `lab:preemptions:rate5m` | saturation |
| `lab:prefix_cache_hit_ratio` | hits / requêtes du cache de préfixes |
| `lab:tokens_per_second_per_gpu`, `lab:tokens_per_joule`, `lab:cost_per_million_tokens_usd`, `lab:gpu_idle_ratio` | efficacité et coût des nœuds GPU seuls. `lab:gpu_hourly_price_usd` vaut 0,526 par défaut et se règle via `gpuHourlyPrice` |
| `lab:replica_load_gap`, `lab:epp_decision_seconds:p95`, `lab:litellm_overhead_seconds:p95` | routage et passerelles |
| `lab:vllm_cpu_cores`, `lab:vllm_cpu_throttled_ratio`, `lab:gpu_capacity/allocatable/allocated/used` | CPU et allocation GPU (déployés et alimentés sur le cluster du 17/11 : `vllm_cpu_cores` de 0,16 à 0,36 coeur en charge) |
| `slo:error_ratio:rate5m/30m/1h/6h`, `slo:error_budget`, `slo:burn_rate:5m/30m/1h/6h` | SLO par classe de charge : part de requêtes mauvaises, budget d'erreur et vitesse de consommation (`class` = classe, `sli` = `availability`, `ttft` ou `e2e`) ; fichier `templates/slo.yaml` |

## 4. Les dashboards (dossier Grafana « Lab » + « Imported »)

| Dashboard | À ouvrir quand... | Lecture |
|---|---|---|
| **00 - Cockpit d'optimisation** | toujours, en premier | 6 lignes = 6 questions : utilisateurs servis ? système saturé ? GPU qui travaille ? efficace ? routage correct ? autoscaling qui suit ? |
| **01 - Anatomie d'une requête** | la latence est mauvaise | où va le temps : file, prefill, decode, LiteLLM, Gateway ; heatmaps des distributions |
| **02 - GPU en profondeur** | on soupçonne le GPU ou le CPU | utilisation vs activité du moteur, DRAM, mémoire, puissance, température, XID, PCIe, CPU de vLLM |
| **03 - Capacité et coût** | on parle d'argent | débit max, coût horaire, $ / million de tokens, cold start |
| **04 - Comparaison de runs** | avant/après un changement | les **annotations** de bench (début/fin, profil, scénario, SHA Git) délimitent chaque run |
| **05 - Logs** | une erreur apparaît | Loki : erreurs vLLM, événements Kubernetes, access logs Envoy |
| **07 - Santé du GPU** | on veut savoir si le GPU est malade | coup d'œil vert/rouge, thermique, puissance, horloges, bridage décodé, erreurs ECC/XID/PCIe ([docs/gpu/03](../gpu/03-dashboards.md)) |
| **08 - Efficacité et goulot du GPU** | on veut savoir s'il est saturé, par quoi, et à quel coût | méthode USE, MFU/MBU, énergie par token, coût d'inactivité, comparaison des GPU |
| **06 - SLO par classe de charge** | comment évolue chaque indicateur ? | burn rate, erreurs, délais et débit respectant le TTFT côté LiteLLM. Le [goodput client](../sre/SLO.md) vérifie la réussite et tous les délais applicables à chaque requête |
| llm-d (5 dashboards importés) | routage, saturation, cache KV | vue du scheduler llm-d v1.0.0 |
| NVIDIA DCGM Exporter (12239) | santé du GPU | référence NVIDIA |

Les descriptions des panneaux précisent l'unité et l'interprétation. Sur le dashboard 06, le budget de disponibilité repose sur une moyenne de ratios de 5 min sans pondération par le trafic. La rétention de 7 jours ne permet pas de vérifier directement un objectif sur 30 jours avec ce seul Prometheus.

## 5. Recettes de lecture : du symptôme à la cause

| Vous voyez... | Regardez... | Hypothèse à vérifier |
|---|---|---|
| TTFT élevé, ITL correct | dashboard 01, file et durée du prefill par modèle | vérifier si le temps se perd en file ou dans la lecture de prompts longs |
| ITL élevé, TTFT correct | dashboard 02 (DRAM, puissance, throttling) | batch trop gros, GPU bridé |
| File non vide, moteur GPU actif | dashboards 02 et 08, activité DRAM, cache KV, puissance et horloges | le GPU peut être limité par le calcul, la bande passante ou la mémoire disponible. L'activité du moteur seule ne suffit pas à trancher |
| File non vide, GPU peu actif | CPU de vLLM, LiteLLM, Envoy | goulot hors GPU (CPU, passerelle) |
| `vllm:kv_cache_usage_perc` proche de 1, préemptions | dashboard 00 ligne 2 | mémoire KV saturée |
| Hit ratio du cache de préfixes bas | `lab:prefix_cache_hit_ratio`, dashboards llm-d | charge sans préfixe commun, ou routage |
| `litellm` 5xx, connexions réinitialisées | `kubectl -n gateway describe pod`, dashboard 05 | OOMKilled de LiteLLM (observé à 3-4 req/s avant d'élever sa limite) |
| HTTP 500 de la Gateway | logs `istio-proxy` (Loki) : `ext_proc_error_gRPC_error_14` | TLS Envoy -> EPP |
| Dashboards vides | Prometheus > Targets | port ou jeton de scrape, `honorLabels` |
| Un pod vLLM « Running 0/1 » longtemps | `kubectl logs ... -c main` | chargement/compilation (≈ 2,5 min mesurées) |

**Piège d'interprétation** : `DCGM_FI_DEV_GPU_UTIL` est un **rapport cyclique** (« un noyau tournait pendant la période »), pas un taux de travail.
Il peut afficher 100 % avec une marge de débit. Croiser l'activité du moteur (`DCGM_FI_PROF_GR_ENGINE_ACTIVE`) et celle de l'interface mémoire (`DCGM_FI_PROF_DRAM_ACTIVE`) avec la file et le débit servi.
Les compteurs fins `SM_ACTIVE`, `SM_OCCUPANCY`, `PIPE_TENSOR_ACTIVE` et `PIPE_FP16_ACTIVE` **sont exposés sur le T4** avec la configuration actuelle (observé le 17/11 sur un cluster installé de zéro : `SM_ACTIVE` 0,88 à 0,97, `PIPE_TENSOR_ACTIVE` 0,04 à 0,32 selon la charge).
Une première série de mesures avait conclu le contraire ; l'explication probable (non vérifiable, ce cluster-là était détruit) est un exporteur resté sur l'ancienne liste de champs : l'opérateur ne surveille pas ce ConfigMap, il faut redémarrer le DaemonSet de l'exporteur. Exemple de lecture : [module 5 de la formation](../formation/05-lire-un-gpu.md).

## 6. Les métriques à suivre, par couche

Le [catalogue du 16/11/2026](../METRIQUES.md) décrit les métriques du premier cluster. La séance du lendemain a ajouté des compteurs GPU. Vérifier la présence de chaque série sur le déploiement étudié.

**vLLM** (préfixe `vllm:`, 70 familles) - santé du moteur
- `num_requests_running`, `num_requests_waiting` (+ `_by_reason`) : batch et file.
- `kv_cache_usage_perc` (0 à 1), `num_preemptions_total` : mémoire KV.
- `time_to_first_token_seconds`, `inter_token_latency_seconds`, `e2e_request_latency_seconds`, `request_queue_time_seconds`, `request_prefill_time_seconds`, `request_decode_time_seconds` (histogrammes `_bucket/_sum/_count`).
- `prompt_tokens_total`, `generation_tokens_total` : débits. `request_success_total{finished_reason}`.
- `prefix_cache_hits_total` / `prefix_cache_queries_total` : cache de préfixes.
- `estimated_flops_per_gpu_total`, `estimated_read_bytes_per_gpu_total` et `estimated_write_bytes_per_gpu_total` servent aux estimations MFU et MBU avec `--enable-mfu-metrics` (scénario `gpu-health`). Sur le 7B AWQ, le MBU estimé s'écarte fortement du calcul fondé sur les poids et le temps par token. Recouper avec `DRAM_ACTIVE` ([séance GPU, section 4](../gpu/07-resultats-seance.md)).
- `iteration_tokens_total` : tokens par étape moteur (taille effective des batchs).
- `admission_rejections_total` : requêtes refusées par une limite de file (si activée).
- La règle `LabCorruptedRequests` lit `vllm:corrupted_requests_total`. Vérifier que le moteur expose cette série. Sans elle, l'alerte ne peut pas se déclencher.

**EPP llm-d** (préfixes `llm_d_epp_`, `inference_extension_`, `inference_objective_`) - routage
- `llm_d_epp_ready_endpoints` : pods prêts du pool (alerte `EPPNoReadyEndpoints`).
- `llm_d_epp_per_endpoint_queue_size`, `llm_d_epp_average_kv_cache_utilization`, `llm_d_epp_std_dev_queue_size` : ce que l'EPP voit de chaque pod ; l'écart-type mesure le déséquilibre.
- `llm_d_epp_request_ttft_seconds`, `llm_d_epp_request_total`, `llm_d_epp_plugin_duration_seconds` : latence vue par l'EPP, coût des plugins.
- `inference_extension_scheduler_e2e_duration_seconds` : durée de décision (règle `lab:epp_decision_seconds:p95`).
  Les deux préfixes (`llm_d_epp_*` et `inference_*`) coexistent dans cette version.

**LiteLLM** (`litellm_`) - passerelle et coûts
- `litellm_proxy_total_requests_metric_total`, `litellm_proxy_failed_requests_metric_total` : taux d'erreur. Elles portent les labels `api_key_alias` (= la **classe de charge**, une clé par classe), `team_alias`, `status_code` / `exception_status`.
- `litellm_llm_api_time_to_first_token_metric`, `litellm_request_total_latency_metric` (histogrammes par classe ; seaux : 0,005 ... 1, 2, 5, 10, 30, 60, 120, 300, 420, 600 s) : base des SLO par classe.
- `litellm_overhead_latency_metric` (histogramme) : surcoût de LiteLLM ; `litellm_in_flight_requests`.
- `litellm_spend_metric_total`, `litellm_remaining_team_budget_metric` (labels `team`, `team_alias`) : budgets.

**Envoy / Istio** : `istio_requests_total`, `istio_request_duration_milliseconds` (code de réponse, durée).

**GPU (DCGM)** : `DCGM_FI_DEV_GPU_UTIL`, `_FB_USED`/`_FB_FREE` (MiB), `_POWER_USAGE` (W, plafond 70 W sur T4), `_GPU_TEMP`, `_TOTAL_ENERGY_CONSUMPTION` (mJ), `_CLOCK_THROTTLE_REASONS`, `_XID_ERRORS`, `_ECC_*`, `DCGM_FI_PROF_GR_ENGINE_ACTIVE`, `_SM_ACTIVE`, `_SM_OCCUPANCY`, `_PIPE_TENSOR_ACTIVE`, `_PIPE_FP16_ACTIVE`, `_DRAM_ACTIVE`, `_PCIE_TX/RX_BYTES`.
Labels utiles sur le déploiement du 17/11 avec dcgm-exporter 4.8.4 — `pod`, `namespace`, `container`, `modelName`, `gpu` et **`hostname` en minuscules**. Pour un XID, vérifier d'abord la collecte DCGM. Le dashboard 07 affiche aussi zéro si la série est absente.

**KEDA / HPA** : `keda_scaler_metrics_value`, `kube_horizontalpodautoscaler_status_desired_replicas`, `kube_deployment_status_replicas_ready`.

**Kubernetes** : `container_cpu_usage_seconds_total`, `container_cpu_cfs_throttled_periods_total`, `kube_pod_container_status_restarts_total`, `kube_pod_container_status_last_terminated_reason` (OOMKilled).

## 7. Les alertes

Le lab déclare 106 règles d'enregistrement (47 dans `rules.yaml`, dont 14 de santé et d'efficacité GPU, et 59 pour les SLO) et 33 alertes (24 `lab-alerts`, 2 `LabSLOBurn*` et 7 `lab-epp-alerts`). Les [indicateurs de santé GPU](../gpu/02-kpi.md) détaillent les calculs. Chaque alerte porte les labels `severity`, `category`, `component` et une annotation `runbook_url` qui renvoie à sa fiche d'intervention.
Les valeurs par défaut de `alertThresholds` peuvent être modifiées par scénario. [LabRequestsWaiting](../runbooks/LabRequestsWaiting.md) exige par défaut plus de quatre requêtes en file pour le même modèle à chaque évaluation pendant cinq minutes. Pour connaître le temps d'attente, regarder [LabQueueTimeHigh](../runbooks/LabQueueTimeHigh.md) et `lab:queue_seconds:p95`.

**Limite de l'inhibition.** [LabScrapeTargetMissing](../runbooks/LabScrapeTargetMissing.md) porte `component=scrape`. Les alertes SLO portent `component=vllm` ou `component=litellm`. [Alertmanager](../services/alertmanager.md) exige des valeurs identiques pour les masquer. Lors d'une perte de collecte, vérifier les cibles avant de conclure à une dégradation du service.

Des alertes sont réellement arrivées au récepteur pendant les tests Azure : `LabRequestsWaiting`, `LabGPUIdleCost`, `EPPNoReadyEndpoints` (au démarrage, avant que le modèle soit prêt : normal), et le 17/11 `LabSLOBurnSlow` (classe `rag`). Les anciennes alertes à seuil fixe `LabTTFTHigh`, `LabInterTokenLatencyHigh` et `LabErrorRateHigh` (arrivées au récepteur le 16/11) ont été **remplacées** par les alertes de burn rate par classe.

Les **alertes de burn rate** (budget d'erreur SLO par classe de charge) sont en place : `LabSLOBurnFast` (page, 14,4x sur 1 h confirmé sur 5 min) et `LabSLOBurnSlow` (ticket, 6x sur 6 h confirmé sur 30 min) ; voir [module 4 de la formation](../formation/04-burn-rate-et-alertes.md) et [SLO.md](../sre/SLO.md).

## 8. Les logs (Loki) : requêtes utiles

```logql
{namespace="inference", container="main"} |~ "(?i)error|traceback|oom|cuda"      # erreurs vLLM
{namespace="inference", container="istio-proxy"} | json | response_code >= 500    # erreurs Gateway
{job="loki.source.kubernetes_events"}                                              # événements Kubernetes
{namespace="gateway", container="litellm"} |= "ERROR"                              # erreurs LiteLLM
```
Étiquettes disponibles : `namespace`, `pod`, `container`, `app`, `model`, `job`.

## 9. Annotations de bench

`lab.sh bench` tente d'ajouter deux annotations dans Grafana. Celle du début indique le profil, le scénario, la révision Git locale et la cible. Celle de fin indique le profil. Ces repères encadrent le lancement et la collecte du Job, au-delà de la fenêtre d'envoi mesurée. Vérifier les avertissements du script si une annotation manque.
Les résultats se trouvent dans `results/<date>-<scénario>-<profil>[-cible][-tag]/`. Le [banc de charge](../services/bench.md) décrit les trois chemins et le tunnel Prometheus sur **19090** requis pour l'analyse serveur. `tests/collect_baseline.py` agrège les mesures et `tests/check_panels.py` signale les panneaux Prometheus vides.
