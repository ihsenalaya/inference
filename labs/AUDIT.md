# Audit de départ et matrice matérielle

[Retour au parcours](README.md) · [Contrôles exécutés](VALIDATION.md)

## 1. Périmètre avant les ajouts

Point de départ local sur `main` à `5b46654`, modifications antérieures incluses. L’inventaire a parcouru les 846 fichiers suivis ou non ignorés présents au démarrage. Il comptait 578 fichiers de résultats, 120 fichiers de documentation, 95 GitOps, 38 de tests, 7 d’infrastructure, 2 scripts et 6 fichiers à la racine. Le contrôle a porté sur la structure, les technologies, les chemins d’exécution, les versions déclarées et les archives qui servent de preuves. Les secrets, états Terraform et binaires ignorés ne font pas partie de cette revue.

L’installation décrite ci-dessous est **historique**. Ni l’abonnement Azure ni un cluster n’ont été interrogés. On ne peut déduire d’un fichier Helm que l’opérateur tourne aujourd’hui.

## 2. Architecture et décisions de réutilisation

| Couche | Présent avant la mission | Manque identifié et choix |
|---|---|---|
| Infrastructure | [Terraform](../infra/terraform/main.tf), AKS, nœuds système et pool GPU de taille explicite, label workload, taint sku, pilote AKS désactivé | Pas de gestion kubeadm ni de preuve de capacité courante. Ajouter inventaire explicite, étude d’autoscaling et garde-fous sans changer les pools |
| GitOps | Argo CD, [composants](../gitops/root/values.yaml), versions épinglées, 12 scénarios dont `baseline-7b` sur Azure et `kind-mock` en local | Réutiliser les charts. Rendre les variantes hors de la synchronisation automatique |
| Exécution GPU | GPU Operator, toolkit, device plugin, NFD, DCGM autonome et exporteur, driver 580.95.05 pour T4 | Pas de mesure CUDA par processus ni de banc de collectives. Ajouter 02 et 03 |
| Inférence | KServe, vLLM, Gateway API, Istio, extension d’inférence, llm-d, KEDA, LiteLLM et PostgreSQL | Compléter avec contrôle des profils, lecture d’ITL et p99, budget de transfert KV et expérience désagrégée isolée |
| Exploitation | kube-prometheus-stack, Alertmanager, Grafana, Loki, Alloy, neuf vues Lab de 00 à 08, 12 fiches GPU et simulateur d’astreinte | Distinguer identités et allocations, corriger la lecture des débits PCIe, ajouter le tableau 09, la référence par carte et le showback |
| Placement | Scénario de partage et [TP KAI Scheduler](../docs/formation/tp-kai-2t4.md) temporaire sur deux T4 | Ajouter les contraintes multi-équipes Kueue, les choix de placement et une étude DRA. Ne pas confondre KAI et l’installation complète de Run:ai |
| Formation | [Parcours SRE](../docs/sre/README.md), [formation](../docs/formation/README.md), [lecteur des résultats](../docs/formation/resultats.html), scripts de charge, SLO et démarrage à froid | Créer des questions vérifiables en trois tours avec correction orale et lier les mesures existantes |
| HPC et confidentialité | Relevés PCIe et diagnostics T4. Pas de banc de stockage HPC, de parcours RDMA ni de code RuntimeGuard dans les sources examinées | Ajouter 04, 09 et 10 en isolant les preuves matérielles absentes |

## 3. Où exécuter chaque TP ?

| Environnement | Exercices utilisables | Condition avant un essai réel |
|---|---|---|
| Poste CPU ou une des quatre VM CPU déclarées | Rejeu et tests locaux de tous les labs, Gloo à deux processus, fichiers temporaires, HTTP local | Vérifier Python, bibliothèques, espace et ports de boucle locale. Ces vérifications ne prouvent rien sur CUDA |
| Une T4 | 01, 02, référence 03, un modèle 06, mesures 08 et lecteur CUDA 10 | Vérifier GPU libre, pilote, VRAM, image avec SM 7.5. FP16 ou FP32. Pas de BF16 natif, de MIG ni de NVLink sur T4 |
| Deux VM T4 | 03 DDP sur deux hôtes, 04 TCP, 05 contention, 06 réplication et routage | Vérifier chaque machine, DNS privé, connectivité entre rangs et stockage partagé pour reprise. Ne pas les compter comme deux GPU locaux |
| AKS GPU ou kubeadm | 01 et 05, Jobs suspendus des autres labs selon leurs CRD | Pour AKS, réutiliser l’existant. Pour kubeadm, confirmer runtime, plugin, labels, CNI et gestionnaire de pilote. Ne pas copier la politique AKS sur un nœud déjà géré |
| H100 NVL confidentielle seule | 09, puis test public mono-GPU si politique validée | `Standard_NCC40ads_H100_v5`, 94 Go annoncés. Vérifier depuis l’invité SEV-SNP, CC, UKI, Azure-FDE, Secure Boot, SCSI et version réelle du pilote. 595.91.07 est historique. MIG indisponible sur cette configuration |
| Futur nœud à plusieurs cartes | TP et PP sur un même nœud, [préremplissage séparé](06-inference/PREFILL.md) | Deux GPU compatibles colocalisés. Le test vLLM 0.20.0 est séparé du chart actuel |
| Deux hôtes avec fabric adaptée | 04 verbs, NCCL avec transport confirmé et GPUDirect si compatible, 10 stockage parallèle | Vérifier HCA, ports, routage, topologie, bibliothèque et chemin des buffers. Une connexion TCP, une fiche SKU ou un bootstrap NCCL ne prouvent pas le RDMA |

Une T4 et la VM confidentielle ne sont jamais supposées appartenir au même cluster. Voir les [trois références Azure ND et leurs sources Microsoft](04-rdma/README.md). Les tailles publiées ne garantissent pas la disponibilité régionale, l’éligibilité de l’abonnement ou le quota.

## 4. Compatibilités et maturité

- [Versions du dépôt](../gitops/root/versions.yaml) et [état historique](../docs/sre/ETAT-DES-LIEUX.md) distinguent version installée à une date et configuration désirée. L’image vLLM de la T4 est épinglée par digest pour conserver la compatibilité avec cette génération de GPU.
- [Kubernetes DRA](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/) dispose d’une API principale stable depuis 1.34. Le pilote NVIDIA, les options avancées et le service AKS ont leurs propres prérequis. [Lab 05](05-scheduling/README.md) distingue DRA, Kueue v1beta2, MPS expérimental et Volcano. Ne pas activer NAP sur ce lab sans résoudre la contrainte d’arrêt AKS.
- [KServe 0.21](https://kserve.github.io/website/blog/kserve-0.21-release) documente KEDA direct. L’API LLMInferenceService du dépôt est v1alpha2. Vérifier le schéma effectivement servi. Le [prefill désagrégé](https://docs.vllm.ai/en/stable/features/disagg_prefill/) reste expérimental.
- [H100 confidentielle Azure](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nccadsh100v5-series). Aucune désactivation des protections et aucun modèle Qwen 7B imposé. L’intégration RuntimeGuard se limite à une revue de données expurgées en attendant le contrat réel.

**Règle d’interprétation.** Un état PASSED s’applique au contrôle nommé. FAILED indique un test exécuté en échec. NOT TESTED signifie que l’essai n’a pas eu lieu. BLOCKED BY HARDWARE désigne un prérequis matériel absent de la topologie considérée. BLOCKED BY ENVIRONMENT indique une dépendance, un accès ou une visibilité manquants.
