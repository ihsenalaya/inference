# 06 - Cycle de vie et coûts

Comment on **allume**, **met en pause** et **détruit** le lab, combien de temps ça prend, et ce que ça coûte. Règle d'or : un GPU alloué coûte pareil qu'il serve ou non, donc on le laisse allumé le moins possible.

<!-- mots: cold start, terraform, aks, pool de nœuds, pvc, vmss, gitops -->
> **Mots à connaître**
> - **Cold start** : Délai de démarrage à froid. Sur le 1,5B, 721 s se sont écoulées entre la création du nœud GPU et le passage du pod vLLM à `Ready`.
> - **Terraform** : Décrit l'infrastructure Azure (AKS, pools, secrets) dans des fichiers et la crée ou la détruit : `apply` / `destroy`.
> - **AKS** : Kubernetes managé par Azure : Azure gère le « cerveau », vous payez les machines.
> - **Nœud / pool de nœuds** : Une machine (VM) du cluster / un groupe de machines identiques. Le lab a un pool « système » et un pool « GPU ».
> - **PVC / disque persistant** : Demande de stockage qui survit au redémarrage d'un pod (disque managé Azure). Prometheus, Loki et PostgreSQL en ont un.
> - **VMSS** : Groupe de machines virtuelles identiques d'Azure qui se trouve derrière un pool de nœuds.
> - **GitOps** : L'état voulu du cluster est écrit dans Git ; Argo CD le fait appliquer. On ne modifie pas le cluster à la main.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## 1. Les commandes (`lab.sh`)

| Commande | Effet | Durée mesurée |
|---|---|---|
| `preflight` | outils, session `az`, quota T4, SKU, providers | ~3 min (appels `az` lents sous WSL) |
| `up` | `terraform apply` + attente Argo CD + attente des pods + `smoke` | **28 min 46 s** (16/11, modèle 7B) ; **≈ 19 min** (17/11, modèle 1,5B, après les deux améliorations du §2, reconstitué depuis les horodatages) |
| `ready` | vérifie les applications, les nœuds et le nombre de copies prêtes par modèle, sans envoyer de chat | à mesurer |
| `smoke` | vérifie la plateforme avec `ready`, envoie des messages au chat et contrôle Prometheus | ~30 s lors des essais historiques |
| `bench <profil>` | job `inference-perf` sur le pool système, résultats dans `results/` | selon le profil |
| `scenario <nom>` | commit + push du scénario actif, Argo CD synchronise | **3 min 34 s** pour passer du 1,5B au 7B (observé le 17/11, image vLLM déjà en cache sur le nœud) |
| `gpu-scale 0/1/2` | `terraform apply` sur le nombre de nœuds GPU | ajout d'un nœud : 1 min 49 ; driver ~3 min |
| `stop` | `az aks stop` : les VM sont désallouées | 2 min 46 |
| `start` | `az aks start` puis attente réelle des pods | 5 min 13 pour AKS, ~12 min pour les pods |
| `down --yes` | `terraform destroy` (et suppression des groupes de ressources). **Sans `--yes`, la commande attend une confirmation interactive** | ~8 min (16/11, avec réessais, voir §4) ; **11 min 38 s** (17/11) |
| `idle [--stop-after M]` | durée d'inactivité du GPU ; arrêt optionnel (non testé sur cluster) | |
| `snapshot-metrics [h]` | exporte l'historique `lab:*` dans `results/` (non testé sur cluster) | |

**Lire le compte rendu du test.** Si `ready` affiche `1/2`, une copie du modèle manque. Si `ready` réussit et que `smoke` échoue, lisez la ligne en erreur. La clé de test LiteLLM est obligatoire. Une supervision prévue mais introuvable bloque aussi le test. Le [guide de diagnostic](../RUNBOOK.md#diagnostic-rapide) indique quoi vérifier.

**Essai sur kind.** Lancez `bash lab.sh kind-up`, ou `KIND_DISABLE=loki,alloy bash lab.sh kind-up` pour économiser de la mémoire en coupant les journaux centralisés. Le script installe l’application racine puis rend la main. Vérifiez le contexte Kubernetes et lancez `LAB_TARGET=kind bash lab.sh ready`. Le simulateur renvoie le texte en une seule réponse. Il permet de tester le routage, sans valider le streaming ni le calcul GPU.

**Capacité sur AKS.** `gpu-scale` applique la taille du pool par Terraform. Vérifier les GPU disponibles et les pods prêts avant le prochain test. [KEDA](../services/keda.md) ajuste les pods dans les scénarios prévus, sans ajouter de nœuds. Pour reprendre après `gpu-scale 0`, prévoir de rétablir la capacité GPU. Les commandes `start` et `up` attendent au moins un pod d'inférence prêt, ce qui exclut le scénario de diagnostic à zéro réplica.

## 2. Le démarrage à froid, décomposé (mesuré)

Installation depuis zéro, 1 nœud T4, modèle 7B AWQ (`tests/coldstart.py`, détail dans `BASELINE.md` §3) :

| Étape | Durée |
|---|---|
| `terraform apply` (RG, AKS 5 min, pool GPU 1 min 54, Argo CD) | 575 s |
| Argo CD installe tout (jusqu'à tout Synced) | ~10 min 30 |
| Nœud GPU créé -> installation du driver **démarrée** | 590 s (attente derrière d'autres composants) |
| Installation du driver (compilation des modules noyau) | 191 s |
| Modèle téléchargé par `storage-initializer` | 41 s |
| Image vLLM (~9 Go) tirée | 215 s (après le téléchargement du modèle) |
| vLLM : chargement des poids 21,7 s ; `torch.compile` 19,8 s ; graphes CUDA ~28 s ; initialisation du moteur 72,8 s | 154 s |
| **Nœud GPU créé -> vLLM prêt** | **1 228 s (20,5 min)** |

**Mise à jour (17/11, installation de zéro, 1,5B)** : deux améliorations sont maintenant **prouvées** : le GPU Operator en vague 1 (le driver compile en parallèle de cert-manager et Prometheus : démarrage du driver à 317 s au lieu de 590 s) et un DaemonSet qui pré-tire l'image vLLM dès que le nœud existe (pull de 1 s au lieu de 215 s).
Nœud GPU créé -> vLLM prêt : **721 s au lieu de 1 228 s**. Le modèle n'étant pas le même (1,5B contre 7B), seuls -273 s et -214 s sont attribuables aux changements. Décomposition complète et réserves : [module 6 de la formation](../formation/06-demarrage-a-froid.md).

## 3. Ce qui arrive aux données selon l'action

| Action | Disques (Prometheus, Loki, PostgreSQL) | Nœuds | Facturation |
|---|---|---|---|
| `stop` | conservés | **recréés au `start`** (observé : nouveaux noms de VMSS) donc nouveau driver, nouvelle image | calcul à 0 ; disques et IP restent (quelques centimes) |
| `gpu-scale 0` | conservés | pool GPU vide | T4 à 0 |
| `down` | **supprimés** | supprimés | tout à 0 |

## 4. Particularités de la destruction

- Les objets Helm/Kubernetes sont retirés de l'état Terraform avant le `destroy` : leur désinstallation (finalisateurs Argo CD) dépassait 5 minutes.
- Azure refuse parfois de supprimer le groupe de nœuds pendant une **mise à jour de plateforme** du VMSS (`ResourceGroupDeletionBlocked`, observé) : réessayer suffit ; `lab.sh down` réessaie jusqu'à 4 fois.
- Vérification de fin : `az group exists -n inflab-rg` et `-n inflab-aks-nodes` doivent répondre `false`.

## 5. Les coûts (eastus, Linux, pay-as-you-go, Azure Retail Prices du 16/11/2026)

| Poste | Prix |
|---|---|
| `Standard_NC4as_T4_v3` | 0,526 $/h |
| `Standard_D4as_v7` | 0,182 $/h |
| AKS tier Free, disque OS T4 éphémère | ~0 |
| 1 T4 + système | **0,708 $/h (≈ 17 $/jour)** |
| 2 T4 + système | 1,234 $/h (≈ 29,6 $/jour) |
| Disques managés (3 PVC), IP publique, trafic | quelques centimes par jour |

Estimation du coût de calcul pour la plage 08 h 38 – 12 h 36 du 17/11 avec un T4 et le nœud système, d'après les tarifs du tableau. Quatre heures à 0,708 $/h représentent **environ 2,8 $**.

Sur les essais `steady`, le coût estimé du GPU seul par million de tokens de sortie vaut environ 1,0 $ à 1 req/s pour le 7B AWQ et 0,34 $ à 3 req/s pour le 1,5B ([campagne initiale, section 5](../BASELINE.md)). À tarif fixe, diviser le débit de sortie par cinq multiplie ce coût unitaire par cinq. `GPU_UTIL` seul ne donne pas ce débit.

### Garde-fous
- **Périmètre du budget.** Le budget mensuel Terraform cible `inflab-rg`, avec un montant de 40 par défaut dans la devise de l'abonnement. AKS utilise aussi `inflab-aks-nodes` pour les nœuds. Contrôler les deux groupes pour suivre le coût total, notamment les T4. Le budget prévoit des notifications aux propriétaires à 50, 80 et 100 % du montant réel et à 100 % du montant prévisionnel. Seule sa création a été observée le 17/11. Il ne déclenche aucun arrêt.
- **Arrêt optionnel.** `lab.sh idle --stop-after N` vérifie par paliers l’activité du GPU et les requêtes en cours. Les paliers sont 5, 10, 15, 30, 60, 120 et 240 min. Un appel contrôle l’état une seule fois. La commande ne vérifie pas la file d’attente, et des mesures vLLM absentes peuvent être interprétées comme zéro requête. [Contrôlez la collecte et la file](../gpu/ASTREINTE.md#suivre-une-carte-sur-deux-nœuds) avant d’utiliser un arrêt conditionnel. Cette commande reste à tester sur cluster.
- **Alerte [LabGPUIdleCost](../runbooks/LabGPUIdleCost.md).** La moyenne de `GPU_UTIL` sur 30 min doit rester sous 1 % pendant 30 min. Après une charge soutenue, le délai de déclenchement peut approcher une heure. Le scénario `gpu-health` ramène les deux durées à 5 min.
