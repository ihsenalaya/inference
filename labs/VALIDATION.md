# Contrôles et inventaire de la préparation NVIDIA

[Parcours](README.md) · [Périmètre initial](AUDIT.md) · [Exercice oral](07-interview/entretien.html)

**Complément du 27 décembre 2026.** Après la campagne locale décrite ci-dessous, une séance autorisée sur AKS a validé le calcul CUDA du GPU Operator sur deux T4, la correspondance DCGM avec les pods, quatre flux directs et un via LiteLLM. L’arrêt et les deux groupes de machines à zéro ont été vérifiés. [Mesures et limites](../results/2026-12-27-aks-t4/README.md) · [Cours et rejeu](../docs/formation/aks-t4/README.md). Les décomptes de fichiers et de tests plus bas concernent la campagne initiale.

Le rejeu et la sonde ajoutent cinq tests Python aux 71 tests du premier parcours. Ils vérifient la chronologie, les mesures du lecteur, les cas d’échec, la lecture du premier texte et les cinq appels sur des réponses simulées. Après l’arrêt, le client réutilisable a aussi été testé sur une boucle HTTP locale avec une clé fictive. Le test réel a utilisé le client temporaire de séance.

## Résultats de la campagne locale initiale

Les essais locaux utilisent Ubuntu 22.04 sous WSL, Python 3.10.12 et un environnement temporaire PyTorch 2.8.0+cpu. Les sources Azure ont été consultées pour les caractéristiques publiées des SKU. Aucune commande de gestion Azure, interrogation de cluster, synchronisation Argo CD ou modification de pilote n’a été effectuée. Les prix de l’abonnement ne sont pas connus.

| Statut | Périmètre et preuve |
|---|---|
| PASSED | Les dix cibles Make locales, dont la lecture DCGM et les trois archives d’inférence. Aperçu Helm avec `make install-observability` puis retrait du seul fichier produit par `make cleanup`. |
| PASSED | `make validate` avec 36 tests Python du parcours et 35 tests antérieurs. Les 14 exercices vérifient chacun un état initial et une contre-épreuve. Les 16 sections des 10 guides et les liens relatifs sont contrôlés. |
| PASSED | 167 requêtes Grafana vérifiées syntaxiquement. 18 cas Prometheus de référence, 9 cas GPU et 2 cas de réservation inactive. Les contrôles Prometheus des tests Python ne sont pas des essais matériels supplémentaires. |
| PASSED | 62 objets rendus ou lus par `check_manifests.py`, 144 règles Prometheus examinées et dix variantes KServe rendues séparément. Rendu et présence des champs ne valident pas les contrôleurs. |
| PASSED | Validation de schéma Kubernetes 1.34 avec kubeconform sur les objets natifs des ateliers CUDA, DDP, réseau, stockage, scheduling, calcul public H100 et relais KV. Contrôle séparé des quatre objets Kueue contre les schémas de la version 0.20.0. |
| PASSED | Deux rangs CPU avec Gloo, Broadcast, AllReduce, AllGather et ReduceScatter. Profiler du mini-modèle et comparaison du gradient. Reprise avec checkpoint et exercice local TorchElastic à un redémarrage. Perte finale de 1,040409 pour la référence et les reprises, sur quatre pas. |
| PASSED | Écriture et relecture locales de 4 Mio sur le stockage WSL, avec retard synthétique, prélecture et récupération du premier checkpoint complet quand le suivant est incomplet. Le chemin temporaire isolé a été nettoyé. |
| PASSED | Bascule HTTP sur la boucle locale par A, B, 503 en indisponibilité complète, puis A. Test d’inférence publique sur CPU et rejet des scénarios incomplets de confiance. |
| PASSED | Navigateur Chrome local hors ligne, 14 cas et corrigés, chronomètre, navigation, score, notes et fichier exporté. Largeurs de 320 et 1 280 pixels. Aucune demande externe nécessaire. |
| BLOCKED BY ENVIRONMENT | L’environnement testé n’expose ni `nvidia-smi` ni CUDA via PyTorch. L’état de Secure Boot et de la H100 ne peut pas être contrôlé depuis ce poste. Outils de mesure spécialisés à préparer sur les cibles. |
| BLOCKED BY HARDWARE | Aucune carte HCA visible localement. Deux VM mono-GPU ne répondent pas aux prérequis d’un seul pod à deux GPU. La VM H100 déclarée ne permet pas l’exercice MIG. |
| NOT TESTED | CUDA réel, OOM contrôlé, NCCL et FSDP2 sur T4, déploiement des Jobs, DRA, MPS, Kueue, Volcano, profils d’inférence et désagrégation. Les traces historiques restent utilisables. |
| NOT TESTED | InfiniBand, RoCE, GPUDirect, véritables NFS, Blob, Lustre, MLPerf Storage, transfert interrégional Azure, attestation CPU/GPU vérifiée par un tiers, intégration RuntimeGuard et facturation réelle. La CI GitHub est fournie mais non déclenchée. |

Le test de cohérence des guides et le rapprochement des mesures ont signalé des écarts pendant la construction. Le premier contrôle passe après ajout des dix guides. L’écart de file **38,125 dans le résumé et 31,875 dans le CSV** est conservé comme [exercice de lecture critique](06-inference/README.md), avec deux assertions distinctes. Aucun résultat de performance n’a été réécrit.

## Reproduire les contrôles

```bash
make validate-core                    # Exercices CPU et vérifications des fichiers
make validate                         # Ajoute la suite historique, Helm, Kustomize et promtool
python3 -B labs/07-interview/export_cases.py --check
python3 -B labs/07-interview/failover.py
```

Le test de reprise CPU requiert PyTorch et Linux. Un test marqué `skipped` reste à exécuter. `make validate` ne lance pas l’installation d’un cluster. Le contrôle historique complet `tests/static.sh` qui contacte des registres externes n’a pas été lancé.

## Fichiers créés pour cette mission (66)

- [`.github/workflows/interview.yml`](../.github/workflows/interview.yml)
- [`Makefile`](../Makefile)
- [`gitops/observability/config/dashboards/Lab/lab-gpu-workloads.json`](../gitops/observability/config/dashboards/Lab/lab-gpu-workloads.json)
- [`labs/01-observability/README.md`](../labs/01-observability/README.md)
- [`labs/01-observability/signals.py`](../labs/01-observability/signals.py)
- [`labs/02-cuda/README.md`](../labs/02-cuda/README.md)
- [`labs/02-cuda/job.yaml`](../labs/02-cuda/job.yaml)
- [`labs/02-cuda/kustomization.yaml`](../labs/02-cuda/kustomization.yaml)
- [`labs/02-cuda/memory.py`](../labs/02-cuda/memory.py)
- [`labs/02-cuda/test_cuda_memory.py`](../labs/02-cuda/test_cuda_memory.py)
- [`labs/03-distributed/README.md`](../labs/03-distributed/README.md)
- [`labs/03-distributed/compare.py`](../labs/03-distributed/compare.py)
- [`labs/03-distributed/job.yaml`](../labs/03-distributed/job.yaml)
- [`labs/03-distributed/kustomization.yaml`](../labs/03-distributed/kustomization.yaml)
- [`labs/03-distributed/test_distributed_training.py`](../labs/03-distributed/test_distributed_training.py)
- [`labs/03-distributed/train.py`](../labs/03-distributed/train.py)
- [`labs/04-rdma/README.md`](../labs/04-rdma/README.md)
- [`labs/04-rdma/fabric.py`](../labs/04-rdma/fabric.py)
- [`labs/04-rdma/job.yaml`](../labs/04-rdma/job.yaml)
- [`labs/04-rdma/kustomization.yaml`](../labs/04-rdma/kustomization.yaml)
- [`labs/04-rdma/test_fabric.py`](../labs/04-rdma/test_fabric.py)
- [`labs/05-scheduling/README.md`](../labs/05-scheduling/README.md)
- [`labs/05-scheduling/nap-study.yaml`](../labs/05-scheduling/nap-study.yaml)
- [`labs/05-scheduling/partage.yaml`](../labs/05-scheduling/partage.yaml)
- [`labs/05-scheduling/queues.yaml`](../labs/05-scheduling/queues.yaml)
- [`labs/05-scheduling/scheduling.py`](../labs/05-scheduling/scheduling.py)
- [`labs/05-scheduling/test_gpu05.py`](../labs/05-scheduling/test_gpu05.py)
- [`labs/06-inference/PREFILL.md`](../labs/06-inference/PREFILL.md)
- [`labs/06-inference/README.md`](../labs/06-inference/README.md)
- [`labs/06-inference/pd.py`](../labs/06-inference/pd.py)
- [`labs/06-inference/render.py`](../labs/06-inference/render.py)
- [`labs/06-inference/replay.py`](../labs/06-inference/replay.py)
- [`labs/06-inference/test_pd.py`](../labs/06-inference/test_pd.py)
- [`labs/06-inference/transfer.py`](../labs/06-inference/transfer.py)
- [`labs/07-interview/CASES.md`](../labs/07-interview/CASES.md)
- [`labs/07-interview/README.md`](../labs/07-interview/README.md)
- [`labs/07-interview/drills.py`](../labs/07-interview/drills.py)
- [`labs/07-interview/entretien.html`](../labs/07-interview/entretien.html)
- [`labs/07-interview/export_cases.py`](../labs/07-interview/export_cases.py)
- [`labs/07-interview/failover.py`](../labs/07-interview/failover.py)
- [`labs/07-interview/pdb.yaml`](../labs/07-interview/pdb.yaml)
- [`labs/07-interview/scenarios.js`](../labs/07-interview/scenarios.js)
- [`labs/08-finops/README.md`](../labs/08-finops/README.md)
- [`labs/08-finops/example.json`](../labs/08-finops/example.json)
- [`labs/08-finops/finops.py`](../labs/08-finops/finops.py)
- [`labs/08-finops/showback.yaml`](../labs/08-finops/showback.yaml)
- [`labs/08-finops/showback_test.yml`](../labs/08-finops/showback_test.yml)
- [`labs/09-confidential/.dockerignore`](../labs/09-confidential/.dockerignore)
- [`labs/09-confidential/Dockerfile`](../labs/09-confidential/Dockerfile)
- [`labs/09-confidential/README.md`](../labs/09-confidential/README.md)
- [`labs/09-confidential/confidential.py`](../labs/09-confidential/confidential.py)
- [`labs/09-confidential/public-job.yaml`](../labs/09-confidential/public-job.yaml)
- [`labs/09-confidential/public_inference.py`](../labs/09-confidential/public_inference.py)
- [`labs/09-confidential/test_gpu09.py`](../labs/09-confidential/test_gpu09.py)
- [`labs/10-storage/README.md`](../labs/10-storage/README.md)
- [`labs/10-storage/job.yaml`](../labs/10-storage/job.yaml)
- [`labs/10-storage/kustomization.yaml`](../labs/10-storage/kustomization.yaml)
- [`labs/10-storage/storage.py`](../labs/10-storage/storage.py)
- [`labs/10-storage/test_hpc_storage.py`](../labs/10-storage/test_hpc_storage.py)
- [`labs/AUDIT.md`](../labs/AUDIT.md)
- [`labs/README.md`](../labs/README.md)
- [`labs/VALIDATION.md`](../labs/VALIDATION.md)
- [`labs/check_manifests.py`](../labs/check_manifests.py)
- [`labs/preflight.py`](../labs/preflight.py)
- [`labs/render_observability.py`](../labs/render_observability.py)
- [`labs/test_interview.py`](../labs/test_interview.py)

## Fichiers préexistants enrichis (8)

Les modifications locales antérieures sont conservées. La liste ci-dessous isole cette mission, y compris les ajouts faits à des fichiers déjà modifiés au départ.

- [`README.md`](../README.md)
- [`docs/formation/README.md`](../docs/formation/README.md)
- [`docs/gpu/07-resultats-seance.md`](../docs/gpu/07-resultats-seance.md)
- [`docs/gpu/README.md`](../docs/gpu/README.md)
- [`gitops/observability/config/dashboards/Lab/lab-gpu.json`](../gitops/observability/config/dashboards/Lab/lab-gpu.json)
- [`gitops/platform/gpu-operator/values.yaml`](../gitops/platform/gpu-operator/values.yaml)
- [`tests/check_links.py`](../tests/check_links.py)
- [`tests/gen_dashboards.py`](../tests/gen_dashboards.py)
