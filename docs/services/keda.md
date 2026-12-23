# KEDA (autoscaling piloté par métriques)

**En une phrase.** Dans les scénarios qui l'activent, KEDA utilise la file d'attente vLLM pour aider Kubernetes à ajuster le nombre de réplicas. Chaque nouveau pod vLLM sur Azure a besoin d'un T4 libre.

<!-- mots: keda, file d'attente, pod, cold start, prometheus -->
> **Mots à connaître**
> - **KEDA** : Ajoute ou retire des pods selon la file d'attente de vLLM.
> - **File d'attente** : Requêtes acceptées mais pas encore calculées (`waiting`). `running` = en cours de calcul. Une file qui grossit = capacité dépassée.
> - **Pod** : La plus petite unité qui tourne : un ou plusieurs conteneurs. Un pod vLLM = un modèle sur un GPU.
> - **Cold start** : Délai de démarrage à froid. Sur le 1,5B, 721 s se sont écoulées entre la création du nœud GPU et le passage du pod vLLM à `Ready`.
> - **Prometheus / Alertmanager** : Stocke les métriques / envoie les alertes.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Rôle
Ajuste le **nombre de réplicas** d'un déploiement à partir d'un signal externe (ici une requête Prometheus). Version **2.21.1**. Sous le capot, KEDA fabrique et alimente un **HPA** (l'autoscaler horizontal de Kubernetes).

## Place dans l'architecture
Namespace `keda`, 3 workloads : `keda-operator` (réconcilie les `ScaledObject`), `keda-operator-metrics-apiserver` (fournit les métriques externes au HPA), `keda-admission-webhooks`.
KServe crée le `ScaledObject` quand un scénario déclare `spec.scaling.keda`. Sur Azure, `baseline-7b` utilise des réplicas fixes et `baseline-7b-keda` active cette mise à l'échelle. Sur kind, le scénario correspondant est `kind-mock-keda`, avec le simulateur sans GPU.

## Relations
`LLMInferenceService.spec.scaling` -> KServe crée `ScaledObject <nom>-kserve-keda` -> KEDA crée le HPA `keda-hpa-<nom>-kserve-keda` -> HPA modifie `replicas` du Deployment vLLM. KEDA **interroge Prometheus** (`http://kps-prometheus.monitoring.svc:9090`).

## Configuration retenue (scénario `baseline-7b-keda`)
- min 1, max 2 réplicas (quota : 2 GPU) ; **pas de scale-to-zero** (un nouveau réplica met plusieurs minutes).
- Trigger `prometheus` : `sum(vllm:num_requests_waiting{...}) / count(vllm:num_requests_waiting{...})`, seuil **2** (requêtes en attente par réplica), `pollingInterval: 15`, `cooldownPeriod: 300`.
- Métriques de KEDA exposées à Prometheus (ServiceMonitors du chart).

## Authentification
Aucune vers Prometheus (URL interne). ServiceAccounts propres (`keda-operator`, `keda-metrics-server`), ClusterRoles du chart.

## Données traitées
Une valeur numérique (la file d'attente moyenne). Pas de contenu de requête.

## Contribution à l'inférence
**Mesure sur deux nœuds T4 déjà présents.** Pendant le pic à 4 req/s sur le 7B, le HPA a demandé deux réplicas environ 1 à 2 min après le début du pic. Le deuxième pod a été prêt **6 min 51 s après la décision**, dont 3 min 31 s pour télécharger l'image. Dix secondes plus tard, le [script de suivi](../../tests/keda_timeline.sh) a détecté au moins deux séries de succès. Ce compteur ne date pas le premier token du deuxième pod.

Le retour à un réplica a été observé à 01 h 09 min 15 s UTC ([chronologie, section 7](../BASELINE.md)). Le paramètre `cooldownPeriod: 300` ne permet pas à lui seul d'expliquer le retour de deux à un réplica. Vérifier les événements du HPA.

Le pré-tirage pourrait réduire l'attente de l'image. Son effet sur ce scénario à deux nœuds reste à mesurer. Le second nœud reste alloué quand le HPA revient à un seul pod.

## Métriques à suivre
Comparer `keda_scaler_metrics_value`, `keda_scaled_object_errors_total`, `kube_horizontalpodautoscaler_status_desired_replicas` et `kube_deployment_status_replicas_ready`. [LabKedaAtMaxWithQueue](../runbooks/LabKedaAtMaxWithQueue.md) se déclenche quand le HPA demande son maximum et que la file du namespace reste non vide pendant 5 min. Vérifier séparément le nombre de pods prêts.

## Pannes et diagnostic
- Si Prometheus est indisponible, le HPA ne reçoit plus de métrique : le comportement exact (champ `fallback` de KEDA) est à tester (game day).
- Une requête trigger qui ne retourne aucune série (aucun pod prêt) laisse le HPA sans valeur (`<unknown>/2`, observé au démarrage).
- Avec 1 seul nœud GPU, le 2e réplica restera `Pending` : `gpuNodes` plafonne les réplicas fixes, pas le `maxReplicas` KEDA.
