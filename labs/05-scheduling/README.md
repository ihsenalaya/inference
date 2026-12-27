# Lab 05 · Deux équipes se disputent une T4

[Accueil](../../README.md) · [Expérience KAI sur AKS](../../docs/formation/tp-kai-2t4.md) · [GPU Operator](../../docs/services/gpu-operator.md)

**15 minutes hors ligne.** Alpha a commencé un calcul. Bêta arrive avec une priorité supérieure et attend. Une deuxième T4 vient de rejoindre le cluster. Pourquoi Bêta pourrait-elle encore attendre ?

## 1. Objectifs pédagogiques

Distinguer admission, placement, allocation et activité réelle. Justifier un choix de partage par rapport aux besoins des équipes. Vérifier si une nouvelle machine réduirait l’attente avant de l’acheter.

## 2. Concepts et mécanismes

**Découverte.** Node Feature Discovery (NFD) décrit les caractéristiques d’un nœud par des labels. GPU Feature Discovery (GFD) précise le produit NVIDIA et ses capacités. Le GPU Operator gère ces composants, le pilote selon la configuration et l’intégration du runtime. Le **device plugin** annonce les GPU au kubelet. `allocatable` décrit la capacité offerte, y compris les ressources déjà réservées.

**Admission.** Une équipe soumet un Job à sa LocalQueue. La ClusterQueue Kueue décide si le travail peut consommer son quota. Un Job suspendu peut attendre sans qu’aucun pod existe. Une fois le Job admis, le contrôleur tente de créer ses pods. Un **ResourceQuota** fixe une limite par namespace. Un dépassement au moment de créer un pod produit un refus et souvent un événement `FailedCreate` sur le Job.

**Placement.** Pour une carte entière, `nvidia.com/gpu` est une ressource étendue entière. Le conteneur demande une unité et sa limite a la même valeur. Un taint `NoSchedule` exclut les pods sans tolérance correspondante. Une tolérance autorise le passage de ce filtre. L’affinité de nœud impose les labels requis. L’affinité de pod rapproche des tâches d’un cache existant. L’anti-affinité peut interdire leur cohabitation. Ces conditions doivent rester satisfaisables sur la capacité réelle.

**Priorité.** Une PriorityClass plus élevée peut changer l’ordre d’examen des travaux en attente. `preemptionPolicy: Never` empêche le pod de déplacer un pod moins prioritaire. Kueue dispose aussi de ses propres règles d’éviction. Nous désactivons les deux mécanismes de préemption. Une priorité seule ne réserve aucune T4 et ne protège pas de toutes les évictions.

## 3. Architecture

```mermaid
flowchart LR
  A[Alpha] --> LA[LocalQueue Alpha]
  B[Bêta] --> LB[LocalQueue Bêta]
  LA --> CQ[ClusterQueue partagée]
  LB --> CQ
  CQ -->|quota disponible| J[Job admis]
  J --> Q[Quota de son namespace]
  Q --> S[Ordonnanceur Kubernetes]
  GFD[GFD et NFD] -->|labels| S
  DP[Device plugin] -->|capacité via kubelet| S
  S --> T[T4 éligible]
  T --> C[Produit CUDA vérifié]
```

Le [TP KAI](../../docs/formation/tp-kai-2t4.md) mesure un autre ordonnanceur. Ici Kueue prépare l’admission et le scheduler Kubernetes choisit le nœud. Les 49 secondes d’attente observées avec KAI ne mesurent pas Kueue.

## 4. Prérequis et compatibilité

| Environnement | Expérience possible |
|---|---|
| CPU, Linux ou WSL, Python 3.10+ et PyYAML | Simulation de budget, lecture des manifests et inventaire à partir d’un export. |
| Cluster d’essai kubeadm ou AKS déjà autorisé, une T4 | Deux Jobs successifs avec Kueue. Pilote validé, device plugin opérationnel, GFD, runtime GPU, un nœud éligible et une carte réellement libre. |
| Deux T4 sur deux nœuds du **même** cluster | Observer un plafond logique de 1 malgré deux cartes, puis préparer l’expérience de groupe. |
| H100 confidentielle | Hors de ce scénario. Voir [lab 09](../09-confidential/README.md). Ni MIG ni capacité mutualisée présumée. |

Le dépôt utilise [GPU Operator v26.7.2](../../gitops/root/versions.yaml) et [la configuration device plugin](../../gitops/platform/gpu-operator/values.yaml). Pour ce TP, les CRD Kueue de référence sont **v0.20.0**, API **v1beta2**, avec Kubernetes 1.34 ou ultérieur selon la branche 0.20. Vérifiez la matrice du correctif effectivement installé. Le contrôleur ne fait pas partie du GitOps courant. La simulation et la validation de syntaxe sont indépendantes de la présence de Kueue.

## 5. Installation

1. Depuis la racine, définissez `D=labs/05-scheduling`. Vérifiez `python3 -c 'import yaml'`. Si nécessaire, créez un environnement virtuel et installez PyYAML dedans avec `python3 -m pip install PyYAML`.
2. Jouez la simulation CPU avant d’envisager une opération sur cluster.
3. Pour une séance réelle **uniquement sur cluster d’exercice isolé et déjà autorisé**, contrôlez l’unicité du propriétaire des pilotes et du plugin. Reprenez [la procédure existante](../../docs/services/gpu-operator.md). N’installez pas un second GPU Operator par-dessus un pool managé.
4. Si Kueue manque, arrêtez-vous à l’exercice CPU. Sur une plateforme séparée, son administrateur peut préparer la branche 0.20 en suivant [l’installation officielle](https://kueue.sigs.k8s.io/v0.20/docs/getting-started/installation/), vérifier la gestion des Jobs `batch/v1`, le webhook et la sélection des namespaces. Vérifiez avant tout essai qu’aucun autoscaler ne créera de VM et qu’aucun des noms du TP n’existe.

## 6. Commandes commentées

```bash
D=labs/05-scheduling
# Rejouer le calcul du budget et les assertions sur les manifests.
python3 -B "$D/scheduling.py" demo
python3 -B -m unittest discover -s "$D" -v
# Lire le Job que recevrait Alpha, sans le soumettre.
python3 -B "$D/scheduling.py" render alpha

# Contrôles en lecture seule sur le contexte d’exercice choisi explicitement.
: "${CTX:?Définir CTX avec le nom du cluster de test autorisé}"
kubectl --context "$CTX" get nodes -o json | python3 -B "$D/scheduling.py" nodes
kubectl --context "$CTX" get pods -n gpu-operator -o wide
kubectl --context "$CTX" api-resources --api-group=kueue.x-k8s.io
kubectl --context "$CTX" get namespaces -L gpu05
kubectl --context "$CTX" get priorityclasses,clusterqueues.kueue.x-k8s.io,resourceflavors.kueue.x-k8s.io
# Sur un nœud éligible, inspecter les ressources déjà demandées.
kubectl --context "$CTX" describe node "$NODE"
```

## 7. Scripts exécutables

[`scheduling.py`](scheduling.py) ne contacte aucun cluster. `demo` lit le quota commun et les demandes GPU. Il suppose qu’Alpha a déjà démarré, que les deux Jobs ont assez de CPU et de RAM et que les quotas de namespaces sont libres. Il ne reproduit ni les délais ni la totalité de Kubernetes. `nodes` filtre un export JSON pour les labels, les taints, la disponibilité du nœud et la capacité annoncée. Il ne soustrait pas les pods existants. Un candidat ne constitue donc pas une promesse de placement.

`render` réemploie le digest d’image et le produit matriciel du [TP KAI](../../tests/kai/essai.py). Les deux Jobs tournent au plus 180 secondes **après admission**. Ils vérifient une valeur sur GPU et font des pauses. Une faible activité avec une réservation est ici intentionnelle.

## 8. Manifests Kubernetes

| Fichier ou sortie | Rôle et limites |
|---|---|
| [queues.yaml](queues.yaml) | Deux namespaces et leurs quotas, deux priorités non préemptives, une ResourceFlavor T4, deux LocalQueues et une ClusterQueue limitée à une carte. |
| `render alpha`, `render beta` | Jobs suspendus à la création. Chacun sollicite une T4 sur un nœud `workload=inference` et `nvidia.com/gpu.product=Tesla-T4`. Vérifiez la valeur exacte fournie par GFD. |
| [partage.yaml](partage.yaml) | Deux profils mutuellement exclusifs du plugin, sans activation automatique. Un administrateur doit préparer le gestionnaire de configuration et les composants requis sur des nœuds dédiés. |
| `render volcano` | Volcano Job, API `batch.volcano.sh/v1alpha1`, deux workers avec `minAvailable: 2` et anti-affinité stricte par hôte. Nécessite le scheduler Volcano avec gang actif et sa queue. |
| `render dra` | ResourceClaimTemplate et Pod, API `resource.k8s.io/v1`, DeviceClass `gpu.nvidia.com`. Le claim est lié au conteneur sans demande GPU classique concurrente. |
| [nap-study.yaml](nap-study.yaml) | Étude Karpenter pour NAP sur AKS. La référence AKSNodeClass reste volontairement non fournie. Ne pas appliquer. |

Les variantes DRA et Volcano ciblent `gpu05-options`, non créé. Gardez-les hors des deux namespaces Kueue. Les deux opérations pourraient lancer des calculs dès la création si leurs dépendances étaient installées.

## 9. Expériences pratiques

**A. Deux équipes.** Expliquez le résultat de `demo` en utilisant le quota et la politique d’éviction. Le calcul d’Alpha consomme l’unique créneau. Ajouter une carte sans changer la file ne change rien.

**B. Reproduire sur un banc réservé.** Les commandes de création suivantes modifient un cluster. Exigez une autorisation explicite, un contexte de test neuf et l’absence de conflit sur les noms. Ne les appliquez pas au lab courant. Vérifiez les droits par namespace et limitez l’usage des PriorityClasses, car les quotas seuls n’isolent pas les équipes.

```bash
# Exécuter étape par étape et interrompre au premier échec.
kubectl --context "$CTX" create -f "$D/queues.yaml"
kubectl --context "$CTX" wait --for=condition=Active clusterqueue.kueue.x-k8s.io/gpu05 --timeout=90s
python3 -B "$D/scheduling.py" render alpha | kubectl --context "$CTX" create -f -
# Attendre que le pod d'Alpha soit Running avant d'introduire Bêta.
kubectl --context "$CTX" get pods -n gpu05-alpha -w
# Quitter l'observation avec Ctrl+C dès que le pod tourne.
python3 -B "$D/scheduling.py" render beta | kubectl --context "$CTX" create -f -
kubectl --context "$CTX" get workloads.kueue.x-k8s.io -n gpu05-beta -o yaml
kubectl --context "$CTX" describe clusterqueue.kueue.x-k8s.io gpu05
kubectl --context "$CTX" describe quota -n gpu05-beta
kubectl --context "$CTX" get events -n gpu05-beta --sort-by=.metadata.creationTimestamp
# Après la fin des deux tâches, avant expiration des Jobs.
kubectl --context "$CTX" logs -n gpu05-alpha job/produit
kubectl --context "$CTX" logs -n gpu05-beta job/produit
```

**C. Choisir un mode de partage.** Comparez les profils YAML. Chaque profil partagé annonce deux accès `nvidia.com/gpu.shared`. Il faudrait adapter ensemble la demande, la limite, ResourceQuota et ClusterQueue. Le [scénario gpu-sharing](../../gitops/scenarios/gpu-sharing.yaml) existant utilise des noms de ressources classiques. Ces profils ne sont donc pas des remplacements directs.

| Mécanisme | Ce qu’on partage ou garantit | Limite |
|---|---|---|
| Carte exclusive | Allocation entière pour la durée du pod | Gaspillage si le calcul attend les données. |
| Time-slicing | Alternance des contextes | Aucun cloisonnement de mémoire ni de panne. DCGM Exporter ne permet pas l’attribution fiable au conteneur dans ce mode. |
| CUDA MPS | Un démon répartit calcul et mémoire entre clients | Expérimental selon le plugin NVIDIA v0.20.1. Incompatible avec MIG activé et exclusif du time-slicing. |
| MIG | Partition matérielle du GPU selon des profils | T4 incompatible et H100 confidentielle actuelle sans MIG. Exiger une autre cible avec profils vérifiés. |
| File et priorité | Contrôle d’admission et ordre de passage | La priorité ne fournit aucune isolation de mémoire. |

## 10. Résultats attendus

En simulation, **PASSED** valide l’arithmétique. Sur un banc réel, Bêta devrait être en attente d’admission tant qu’Alpha exécute son calcul. Après restitution du quota, le Job Bêta peut démarrer puis terminer avec la valeur 1024. Si Bêta est arrivée trop tard, le test n’établit aucune contention. **NOT TESTED** pour l’exécution Kueue, le partage, Volcano, DRA et NAP. Ne transférez pas le résultat du TP KAI à ces expériences.

## 11. Mesures et interprétation

Relevez en UTC la création du Job, la transition `Admitted=True` du Workload, `PodScheduled=True`, puis `startedAt` et `finishedAt` du conteneur. Calculez séparément l’attente de quota, l’attente de placement, le lancement et l’exécution. Comparez demandes GPU, présence du processus, progression du calcul et [activité DCGM sur la même carte](../../docs/gpu/ASTREINTE.md). Un incident de quota ne se corrige pas en optimisant CUDA.

## 12. Dépannage

| Observation | Preuve à chercher et action |
|---|---|
| Job suspendu, aucun Workload | Contrôleur, webhook, namespace sélectionné, label de LocalQueue. Ne forcez pas la reprise. |
| Workload présent sans admission | État Active, quota, ResourceFlavor et demandes CPU/mémoire/GPU. |
| Job admis, aucun pod | Événements FailedCreate et quota du namespace. |
| Pod Pending | Lisez `FailedScheduling`. Comparez labels, tolérances, GPU disponibles et contrainte d’anti-affinité. |
| Pod placé sans calcul | Vérifiez l’image, CDI ou runtime, le pilote et les logs CUDA. |

## 13. Exercices avancés

- **Gang scheduling.** Deux workers doivent progresser ensemble. Examinez `render volcano` avec un seul nœud puis deux. Kueue réserve un quota de groupe. Sa stratégie de délai d’attente des pods prêts reste une heuristique. Volcano peut coordonner leur placement. Un groupe placé ne garantit pas la réussite de NCCL.
- **Topologie.** L’anti-affinité impose deux hôtes. Le cache local reste une préférence de poids 20, ignorée si aucun pod ne porte le label. Pour une contrainte matérielle, comparez les domaines de placement aux [mesures PCIe et NUMA](../04-rdma/README.md). Deux cartes disponibles ne prouvent pas la présence de NVLink.
- **DRA.** L’API de base est stable dans Kubernetes 1.34. La procédure NVIDIA GPU Operator 26.7 demande au minimum 1.34.2, pilote 580 ou supérieur et CDI compatible. Vérifiez `kubectl --context "$CTX" get deviceclasses,resourceslices`. `GPUCluster` et `ClusterPolicy` sont exclusifs. Les options DynamicMIG et ConsumableShares sont alpha. Ne remplacez pas le plugin du lab actuel.
- **Autoscaling.** Le [Terraform](../../infra/terraform/main.tf) fixe le nombre de nœuds. Cluster Autoscaler agrandit un pool existant pour des pods non plaçables. Un Job encore suspendu n’offre aucun pod à observer. NAP est la gestion AKS de Karpenter, capable de choisir des VM selon des contraintes. Dans le fichier d’étude, le plafond de 8 vCPU correspond nominalement à deux VM de 4 vCPU, sans garantir disponibilité ni budget. Analysez pourquoi un label produit publié après démarrage par GFD peut manquer à la simulation d’un nouveau nœud. **N’activez pas NAP ici**. Microsoft documente l’impossibilité d’arrêter le cluster AKS lorsque NAP est activé.

## 14. Entretien

**« Bêta est urgente. Faut-il évincer Alpha ? »** Je commence par localiser l’attente. Ici la file est pleine et les priorités sont non préemptives. Je compare l’échéance de Bêta au temps restant d’Alpha et au coût d’une reprise. Si une seconde carte est disponible et le budget autorisé, je teste d’abord la révision du quota sur un banc isolé. Pour un besoin récurrent, je négocie une réservation explicite et un objectif de délai d’admission.

## 15. Nettoyage

La simulation ne laisse aucun objet. Si vous avez réalisé B sur un cluster dédié, comparez les UID aux objets créés pour la séance. Vérifiez que les Jobs sont terminés et les namespaces exclusivement réservés à ce TP. Le TTL des Jobs ne nettoie pas un Job resté suspendu. Retirez les Jobs de l’exercice, contrôlez la disparition des Workloads, puis les LocalQueues, ClusterQueue, ResourceFlavor, quotas et PriorityClasses. Ne supprimez les namespaces qu’une fois vides. Ne supprimez aucun contrôleur partagé. Vérifiez que les demandes GPU sont revenues au niveau de départ.

## 16. Références officielles

- Kubernetes, [GPU](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/), [placement](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/), [priorités](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/) et [DRA 1.34](https://v1-34.docs.kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/).
- NVIDIA, [time-slicing 26.7](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/26.7/gpu-sharing.html), [plugin v0.20.1](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.20.1/README.md) et [DRA 26.7](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/26.7/dra-intro-install.html).
- Kueue, [quotas](https://kueue.sigs.k8s.io/docs/tasks/manage/administer_cluster_quotas/), [Jobs](https://kueue.sigs.k8s.io/docs/tasks/run/jobs/) et [attente des pods](https://kueue.sigs.k8s.io/docs/concepts/all_or_nothing/). Volcano, [Job](https://volcano.sh/en/docs/vcjob/).
- Microsoft Learn, [Cluster Autoscaler](https://learn.microsoft.com/en-us/azure/aks/cluster-autoscaler), [restrictions NAP](https://learn.microsoft.com/en-us/azure/aks/node-auto-provisioning) et [NodePool](https://learn.microsoft.com/en-us/azure/aks/node-auto-provisioning-node-pools).
