# Architecture

**En une phrase.** LiteLLM transmet la requête à la Gateway Istio, qui consulte l'EPP pour choisir le pod vLLM chargé de produire la réponse sur le GPU.

<!-- mots: litellm, epp, vllm, gitops, terraform, pod -->
> **Mots à connaître**
> - **LiteLLM** : Passerelle OpenAI-compatible : clés virtuelles, budgets, limites, métriques par client.
> - **llm-d / EPP** : *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête.
> - **vLLM** : Le programme qui charge le modèle sur le GPU et répond aux requêtes. Le « moteur ».
> - **GitOps** : L'état voulu du cluster est écrit dans Git ; Argo CD le fait appliquer. On ne modifie pas le cluster à la main.
> - **Terraform** : Décrit l'infrastructure Azure (AKS, pools, secrets) dans des fichiers et la crée ou la détruit : `apply` / `destroy`.
> - **Pod** : La plus petite unité qui tourne : un ou plusieurs conteneurs. Un pod vLLM = un modèle sur un GPU.
> - Tous les mots : [glossaire](sre/GLOSSAIRE.md).
<!-- /mots -->

## Chemin d'une requête

[![Trajet du chat sur AKS avec deux T4, déploiement et supervision](architecture-aks.svg)](architecture-aks.svg)

`client → LiteLLM → Gateway Istio → pod vLLM → GPU`

La `HTTPRoute` associe le chemin demandé à un `InferencePool`. La Gateway consulte l'EPP, puis envoie elle-même la requête au pod retenu. Les [objets de routage archivés](reference/routing.yaml) montrent cet aiguillage pour le 7B.

- **LiteLLM** (AI gateway) : clés virtuelles, budgets, quotas, routage par modèle (`model_list` généré par scénario), fallback.
  PostgreSQL stocke clés, équipes, dépenses. Six équipes et clés créées par un hook Argo CD PostSync : `lab-bench` (sans limite), `lab-user`
  (budget 5, 60 rpm, 20 000 tpm) et une par classe de charge SLO (`lab-interactive`, `lab-rag`, `lab-multiturn`, `lab-batch`).
- **Gateway Istio** : `Gateway` Gateway API de classe `istio`, Service ClusterIP, pas de sidecar dans les namespaces d'inférence.
  Istio upstream (chart `istiod` seul) avec `ENABLE_GATEWAY_API_INFERENCE_EXTENSION=true`.
- **EPP llm-d** (Endpoint Picker) : appelé en `ext_proc` gRPC par Envoy ; choisit le pod selon le cache de préfixes, la file et la charge.
  Il sert en TLS auto-signé : une `DestinationRule` (`insecureSkipVerify`) est nécessaire sinon HTTP 500.
- **KServe `LLMInferenceService`** (v1alpha2) déclare le workload vLLM, la route, l'InferencePool et le scheduler. KServe crée aussi un `ScaledObject` pour les [scénarios qui activent KEDA](../gitops/scenarios/baseline-7b-keda.yaml).
- **vLLM** : image officielle `vllm/vllm-openai` (la livrée par KServe n'a pas de noyau sm_75, cf. D-03).

## Trois chemins de test

Le [banc de charge](services/bench.md) s'exécute sur le pool système. L'option `--target` de [lab.sh](../lab.sh) détermine quelles couches participent à la mesure.

| Cible | Chemin suivi | Ce qu'on peut observer |
|---|---|---|
| `litellm` (défaut) | LiteLLM → Gateway → pod choisi avec l'EPP | Expérience de bout en bout, avec indicateurs par classe si le client utilise la clé de sa classe. |
| `gateway` | Gateway → pod choisi avec l'EPP | Routage et inférence sans le traitement LiteLLM. |
| `direct` | Service Kubernetes du modèle → pod vLLM | Moteur et GPU sans les deux passerelles ni l'EPP. Le temps client inclut encore le réseau. |

Pour estimer le surcoût d'une couche, gardez le même modèle, le même nombre de réplicas, le même profil, le même échauffement et le même débit. Répétez les essais et vérifiez le débit réellement envoyé. Le champ `target` de `meta.json` indique le chemin de chaque essai.

Avec [baseline-7b](../gitops/scenarios/baseline-7b.yaml), le [chart de serving](../gitops/serving/chart/templates/llmisvc.yaml) plafonne les deux réplicas demandés au nombre de nœuds GPU déclaré sur Azure, soit un par défaut. Avec KEDA, le nombre de pods dépend de la file d'attente. Il faut déjà disposer d'un deuxième T4 pour que le second pod puisse démarrer.

## Deux expériences sur les mêmes machines

- Dans le [TP llm-d](formation/tp-llmd-2t4.md), les deux T4 hébergent chacune un réplica vLLM. Le test compare les chemins `gateway` et `direct` sur 480 requêtes.
- Dans le [TP KAI Scheduler](formation/tp-kai-2t4.md), un seul réplica Qwen réserve une T4. Deux calculs CUDA partagent l’autre carte à tour de rôle. Les pods du TP sélectionnent explicitement KAI avec `schedulerName`. Qwen garde l’ordonnanceur Kubernetes par défaut. KAI a été installé temporairement avec Helm, en dehors des applications Argo CD.

## Infrastructure (Terraform)

- AKS tier Free, identité managée, OIDC et workload identity, Azure CNI Overlay, aucun add-on Azure Monitor/Istio/KAITO,
  pas de mise à jour automatique (une nouvelle image de nœud change le noyau et relance le build du driver).
- Pool système `Standard_D4as_v7` (1 nœud) : toute la plateforme. Pool GPU `Standard_NC4as_T4_v3` : `gpu_driver = "None"`
  (le GPU Operator installe le driver), taint `sku=gpu:NoSchedule`, disque OS éphémère 128 Gio.
- Terraform installe Argo CD (`helm_release`), crée les secrets et l'application racine ; ensuite tout vit dans Git.

## GitOps

Le [chart racine](../gitops/root/values.yaml) déclare 20 applications enfants sur Azure et 18 sur kind avant exclusions. En comptant l'application racine, Argo CD en affiche donc 21 sur Azure. Le scénario actif alimente les charts de serving, de LiteLLM et d'observabilité.

| Vague | Contenu |
|---|---|
| 0 | CRDs Gateway API v1.5.1 et GIE v1.5.0 |
| 1 | cert-manager, kube-prometheus-stack, **GPU Operator**, **pré-tirage de l'image vLLM** (azure seulement) |
| 2-3 | istio-base ; istiod, KEDA, LeaderWorkerSet, Loki, Alloy |
| 4-6 | KServe (CRDs, contrôleur, presets), Gateway |
| 7-8 | scénario de serving, PostgreSQL, LiteLLM |
| 9 | ServiceMonitors, règles, dashboards |

Les applications convergent par réessais (backoff) : l'ordre est une aide, pas une garantie (constaté sur kind).

## Observabilité

Prometheus (rétention 7 j), règles d'enregistrement `lab:*`, alertes avec `runbook_url` (docs/runbooks), Grafana provisionné
(9 dashboards maison dont « 06 - SLO par classe de charge », « 07 - Santé du GPU » et « 08 - Efficacité et goulot du GPU », 5 dashboards llm-d, DCGM), alertes de burn rate par classe de charge, Loki (logs pods + événements), Alertmanager (inhibition, webhook ou récepteur local).
