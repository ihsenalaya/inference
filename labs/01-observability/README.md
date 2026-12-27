# Lab 01 · Montrer qui utilise la carte

[Parcours NVIDIA](../README.md) · [Astreinte](../../docs/gpu/ASTREINTE.md) · [Questions 6 et 7](../07-interview/CASES.md)

## 1. Objectifs pédagogiques

Sur une capture d’un véritable pod, identifier la T4, son propriétaire et les mesures disponibles. Savoir répondre à « ce pod travaille-t-il sur le GPU ? » et reconnaître quand il manque une preuve.

## 2. Concepts

**DCGM** interroge le matériel NVIDIA. **DCGM Exporter** publie des séries que Prometheus prélève toutes les 15 secondes dans ce lab. Grafana les affiche. Les règles évaluées par Prometheus transmettent les alertes actives à Alertmanager, qui les groupe et choisit un destinataire. Une alerte peut être encore en attente pendant sa durée de maintien.

Kubernetes réserve des unités logiques. La télémétrie décrit la carte physique. Un processus peut avoir chargé 13 Gio de poids sans traiter une seule requête. Le GPU local 0 existe sur chaque machine. Joignez le nom du nœud et l’UUID (identité de la carte), puis contrôlez le namespace et le pod. Le label `app_kubernetes_io_name` est ici le nom du workload KServe. Il est facultatif.

## 3. Architecture

```mermaid
flowchart LR
  GPU[T4] --> DCGM --> EX[Exporter]
  K[Kubernetes] --> M[kube-state-metrics]
  EX --> P[Prometheus]
  M --> P
  V[vLLM] --> P
  P --> G[Grafana]
  P --> A[Alertmanager] --> R[Récepteur de test]
```

## 4. Prérequis

Python 3.10+ suffit pour l’archive. Helm et promtool servent à valider le rendu. Sur cluster autorisé, confirmer le contexte, un seul gestionnaire de pilote et la présence de la pile du [guide d’observabilité](../../docs/guide/04-observabilite.md). Sur la VM confidentielle autonome, ne pas installer l’opérateur AKS.

## 5. Installation

1. Préparer l’environnement du [parcours](../README.md).
2. Lire les [valeurs GPU Operator](../../gitops/platform/gpu-operator/values.yaml) et [kube-prometheus-stack](../../gitops/observability/kube-prometheus-stack/values.yaml). Elles règlent le plugin, DCGM, le ServiceMonitor et la découverte.
3. Exécuter `make install-observability`. Cette cible **simule** la partie configuration Helm dans `.scratch`. Elle ne modifie aucun cluster. La procédure de déploiement complet reste dans le [runbook](../../docs/RUNBOOK.md), hors de cet exercice.
4. Si Grafana existe déjà, importer la vue 09 dans un dossier de test avec la source Prometheus d’UID `prometheus`. Si le provisioning GitOps la fournit déjà, ouvrir la vue existante.

## 6. Commandes commentées

```bash
make lab-observability             # Charge la capture conservée dans le dépôt
python3 labs/01-observability/signals.py --rule     # Affiche uniquement la règle de démonstration
python3 tests/check_dashboard_promql.py             # Syntaxe de toutes les requêtes du dossier Lab
# Uniquement dans une séance autorisée, vérifier d’abord le contexte et l’identité
kubectl config current-context
kubectl -n inference get pods -l kserve.io/component=workload -o wide
kubectl -n gpu-operator get pods -o wide
# Sur la machine qui porte le processus, si le pilote est disponible
nvidia-smi -L
nvidia-smi dmon -s pucm -c 5
```

## 7. Script

[signals.py](signals.py) accepte `--snapshot capture.prom`, au format texte fourni par l’exporteur du lab. Il lit un seul instant, dédoublonne les cartes et donne la liste des séries manquantes. Un code XID absent reste inconnu. Le maximum par champ dédoublonne les labels de pod, sans dater un événement. Pas d’attribution par locataire en cas de partage.

## 8. Manifestes et tableaux

- [02, matériel](../../gitops/observability/config/dashboards/Lab/lab-gpu.json), [07, santé](../../gitops/observability/config/dashboards/Lab/lab-gpu-health.json) et [08, efficacité](../../gitops/observability/config/dashboards/Lab/lab-gpu-efficiency.json) couvrent température, puissance, activité SM, ECC, XID, bridage, énergie, inactivité et coût estimé.
- [09, charges](../../gitops/observability/config/dashboards/Lab/lab-gpu-workloads.json) rapproche réservation, activité, mémoire occupée et libre, file du même pod, PCIe et NVLink. En l’absence du profilage NVLink, le panneau reste vide. La T4 ne fournit pas cette liaison. Ne pas ajouter un champ inconnu à l’exporteur déployé.
- Les [règles du lab](../../gitops/observability/config/templates/rules.yaml) utilisent la capacité déclarée et le scénario. La règle optionnelle `--rule` est un manifeste PrometheusRule JSON issu d’une **référence saine** avec température disponible. Réserver cette règle par UUID aux nœuds fixes. Ne jamais appliquer celle de l’archive. Un remplacement normal changerait l’UUID.

## 9. Expériences

1. Avant de regarder la sortie, prédire si une carte à 100 % implique une file. Lire l’archive puis refaire [le test utilisateur](../06-inference/README.md).
2. Jouer `make interview Q=6` puis `make answer Q=6`. Comparer les inventaires, identifier l’identité absente.
3. Rejouer `python3 -B tests/test_astreinte_gpu.py -v`. Expliquer pourquoi déplacer un pod ne doit pas annuler un XID persistant.
4. En séance autorisée, suivre une demande balisée sur un seul pod. Comparer l’augmentation des tokens et la file à la même carte sur la même période.

## 10. Résultats attendus

La [capture](../../results/session-gpu-2026-11-17/prometheus/dcgm-exporter-raw.prom) donne une T4, 100 % d’activité, 13 190 Mio utilisés, 1 721 Mio libres et 62 °C. Le pod appartient à `inference`. Ces valeurs ne décrivent ni une moyenne ni l’état présent. La règle supplémentaire attend cinq minutes sans température puis deux minutes de maintien, à la cadence d’évaluation près.

## 11. Mesures et interprétation

L’activité SM rapporte les cycles actifs des unités de calcul. La mémoire utilisée du GPU inclut davantage que les tenseurs PyTorch. Pour les octets alloués ou réservés par le processus, passer au [lab 02](../02-cuda/README.md). Les champs de profilage `PCIE_TX_BYTES` et `PCIE_RX_BYTES` sont déjà des octets par seconde. La configuration historique les étiquetait counter. Les nouvelles vues lisent directement ces jauges. Les compteurs cumulatifs suffixés `_TOTAL` nécessitent, eux, une dérivée.

```promql
max by (namespace,pod,app_kubernetes_io_name,hostname,UUID) (DCGM_FI_DEV_GPU_UTIL{pod!=""})
```

```promql
sum by (namespace,pod) (rate(vllm:generation_tokens_total[5m]))
```

## 12. Dépannage

Si `up=0`, regarder la cible et son erreur. Si la série manque, contrôler la découverte et les filtres. En cas de jointure vide, chercher `exported_pod` et `honorLabels`. En cas de code matériel, préserver le contexte et ouvrir la [fiche XID](../../docs/runbooks/LabGPUXidError.md). Le coût horaire du dashboard est une hypothèse historique, à remplacer avant tout arbitrage.

## 13. Exercice avancé

Sur deux T4, imaginer la panne de l’exporteur sur B pendant que A continue à envoyer des points. Comparer une alerte sur toute la famille `up` et une règle par carte. Justifier le choix entre inventaire dynamique et UUID fixe.

## 14. Entretien

**Comment prouver un GPU gaspillé ?** Je contrôle d’abord que la collecte est complète. Je vérifie ensuite la réservation, l’activité réelle et la progression applicative sur la durée. Une carte en attente d’un pic prévu exige un calcul économique avant toute décision.

## 15. Nettoyage

`make cleanup` retire seulement le rendu local intact. Fermer les accès temporaires. Aucun récepteur externe n’a été contacté. Si la session payante avait déjà été ouverte, appliquer la [procédure d’arrêt du propriétaire](../../docs/guide/06-cycle-de-vie-et-couts.md).

## 16. Références officielles

[NVIDIA, profilage et unités](https://docs.nvidia.com/datacenter/dcgm/latest/learn/modules/profiling.html) · [Types de métriques de l’exporteur](https://docs.nvidia.com/datacenter/dcgm/latest/reference/dcgm-exporter-metrics.html) · [Télémétrie Kubernetes](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/dcgm-exporter.html) · [Règles Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) · [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/) · [Import Grafana](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/import-dashboards/)
