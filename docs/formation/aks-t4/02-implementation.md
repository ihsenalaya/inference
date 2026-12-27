# 02 · Comment le dépôt transforme-t-il deux T4 en deux réplicas ?

[Parcours AKS et T4](README.md) · [Architecture](01-architecture.md) · [Observer le service](03-observer.md)

**TP de 35 minutes sur votre poste.** Vous devez expliquer à un collègue où changer le nombre de copies du modèle et pourquoi une modification de fichier pourrait laisser un pod en attente. Vous allez produire les configurations qui correspondent à une T4 puis à deux T4, sans appeler Azure.

## Suivre une valeur du fichier jusqu’au client

Le [scénario du lab](../../../gitops/scenarios/baseline-7b.yaml) demande deux copies de Qwen. La ligne `replicas: 2` exprime l’objectif de l’équipe. Pour savoir si le service le réalise, suivez cette valeur dans le sens des flèches.

```mermaid
flowchart LR
   F["Git · 2 copies voulues"] --> Y["Helm · 2 copies déclarées si gpuNodes vaut 2"]
   Y --> K["Kubernetes · un Pod par nœud GPU"]
   K --> A["A termine 2 réponses directes"]
   K --> B["B termine 2 réponses directes"]
```

Les deux premières cases décrivent le projet de déploiement. Les trois dernières correspondent à des [observations du 27 décembre au matin](../../../results/2026-12-27-aks-t4/README.md). Pour les retrouver, le fichier des mesures contient le nœud de chaque Pod puis les appels directs. Un seul appel à l’adresse commune aurait pu réussir avec une seule copie disponible. Les appels ciblés lèvent ce doute.

**Exemple de décision.** Si le fichier demande deux copies mais qu’une seule apparaît dans le rendu, commencez par le paramètre `gpuNodes`. Si le rendu en contient deux et que la seconde n’a reçu aucun nœud, examinez les événements de placement. Relancer le moteur de la première copie n’expliquerait aucun de ces deux écarts.

## 1. Partir d’une page blanche

Depuis la racine du dépôt sous Linux ou WSL, ouvrez un terminal Bash. Il faut Helm, kubectl et les utilitaires usuels du shell. Les commandes de ce chapitre lisent les fichiers locaux. Elles n’ont besoin ni d’un cluster ni d’une identité Azure.

```bash
helm version --short
kubectl version --client
cat gitops/active-azure.yaml
cat gitops/scenarios/baseline-7b.yaml
```

**Attendu.** Le profil de la séance s’appelle `baseline-7b`. Il définit un modèle, avec `replicas: 2`. Le fichier actif peut évoluer. Les exercices suivants sélectionnent explicitement le profil pour rester reproductibles.

Un **manifest** est un document YAML qui décrit l’état souhaité d’un objet Kubernetes. **Helm** transforme des modèles de fichiers et des valeurs en manifests. Un paquet de ces modèles s’appelle un *chart*. **Argo CD** compare l’état demandé dans Git et l’état du cluster, puis synchronise les objets selon la politique configurée. Cette manière de piloter les déploiements depuis Git s’appelle **GitOps**.

```mermaid
flowchart TD
  T["Terraform"] --> I["AKS · pools system et gpu"]
  T --> R["Argo CD et Application root"]
  V["Scénario actif dans Git"] --> R
  R --> H["Chart gitops/root"]
  H --> O["Application gpu-operator"]
  H --> P["Application image-prepull"]
  H --> S["Application serving"]
  H --> L["Application litellm"]
  B["baseline-7b.yaml"] --> S
  B --> L
  O --> D["Pilote et accès au GPU"]
  P --> E["Image vLLM en cache"]
  S --> K["LLMInferenceService de KServe"]
  K --> W["Pods du modèle et routage"]
  L --> C["Configuration de l’alias"]
```

Les flèches montrent des relations de configuration. L’ordre précis d’exécution peut varier, en particulier lors du redémarrage d’un cluster existant.

## 2. Relier la machine à la déclaration Kubernetes

Dans [main.tf](../../../infra/terraform/main.tf), **Terraform** décrit les machines et leur réseau. Un extrait du pool `gpu` donne les choix qui déterminent le placement.

```hcl
node_count           = var.gpu_node_count
gpu_driver           = "None"
auto_scaling_enabled = false
node_taints          = ["sku=gpu:NoSchedule"]
node_labels          = { workload = "inference" }
```

- **Nombre de machines.** La [variable du lab](../../../infra/terraform/variables.tf) est limitée à deux. L’ajout automatique de nœuds est désactivé sur le pool.
- **Pilote.** `None` désigne ici le choix de gestion côté AKS. Le [GPU Operator](../../../gitops/platform/gpu-operator/values.yaml) installe le pilote NVIDIA `580.95.05`, active le toolkit, le *device plugin* et la supervision DCGM. On peut ainsi identifier qui est responsable du pilote.
- **Sélection.** L’étiquette `workload=inference` décrit les nœuds recherchés par le modèle.
- **Restriction.** Un *taint* est une marque qui écarte certains pods. Pour franchir `sku=gpu:NoSchedule`, le pod doit présenter une tolérance correspondante. Le planificateur vérifie ensuite toutes les autres contraintes. [Taints et tolérances Kubernetes](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)

Dans [bootstrap.tf](../../../infra/terraform/bootstrap.tf), cherchez les ressources `helm_release` nommées `argocd` puis `root`. La première installe Argo CD. La seconde lui confie une application racine et transmet le nombre de nœuds demandé comme paramètre `gpuNodes`. Ce paramètre exprime **la capacité prévue**. Il ne consulte pas les cartes en temps réel.

## 3. Déplier l’application racine

```bash
helm template root gitops/bootstrap/root-app --set env=azure,gpuNodes=2 |
  grep -E 'kind:|path:|active-azure|name: gpuNodes'

helm template root gitops/root --set env=azure,gpuNodes=2,scenario=baseline-7b |
  awk '/^kind: Application$/ {n++} /^  name:/ {print $2} END {print "Enfants", n}'
```

**À observer.** Le premier rendu désigne `gitops/root`, le fichier `active-azure.yaml` et la valeur `2`. Le second énumère **20 applications enfants** dans cette configuration. Avec `root`, cela fait 21 applications. Le nombre de pods est une autre mesure. Une application peut gérer plusieurs objets, dont certains créent des pods par nœud.

Retrouvez le point de départ dans [root.yaml](../../../gitops/bootstrap/root-app/templates/root.yaml), la [liste des composants](../../../gitops/root/values.yaml) et le [modèle des applications](../../../gitops/root/templates/apps.yaml). Les numéros de vague (`wave`) ordonnent la synchronisation. Une vague terminée laisse encore à vérifier la capacité du service à répondre.

**Pourquoi cette lecture précède une intervention ?** Avec `selfHeal: true`, Argo CD peut rétablir les valeurs de Git après une modification manuelle. Pour une évolution durable, identifiez le fichier source, examinez le rendu, faites valider le changement puis vérifiez le résultat dans le service. Pendant ce TP, on s’arrête au rendu local.

## 4. Prédire le nombre de réplicas

Le [modèle Helm](../../../gitops/serving/chart/templates/llmisvc.yaml) produit un objet `LLMInferenceService`. C’est la demande adressée à KServe pour préparer le modèle et son routage. Pour ce profil Azure à nombre de copies fixe, Helm utilise le plus petit nombre entre les réplicas souhaités et `gpuNodes`.

**Essayez d’abord sur papier.** Que produiront les valeurs 1 et 2 ? La demande de GPU de chaque copie va-t-elle changer ?

```bash
for cartes in 1 2
do
  echo "Nombre de cartes déclaré $cartes"
  helm template serving gitops/serving/chart \
    -f gitops/scenarios/baseline-7b.yaml \
    --set env=azure,gpuNodes="$cartes" \
    --show-only templates/llmisvc.yaml |
    grep -E 'replicas:|nvidia.com/gpu|workload:|sku,|maxSurge:|maxUnavailable:'
done
```

<details>
<summary>Corrigé · Distinguer quantité globale et demande unitaire</summary>

| Paramètre | Copies demandées par le profil | Copies rendues | GPU par copie | GPU nécessaires |
|---|---:|---:|---:|---:|
| `gpuNodes=1` | 2 | 1 | 1 | 1 |
| `gpuNodes=2` | 2 | 2 | 1 | 2 |

Le plafond agit sur les réplicas de ce modèle. Il n’additionne pas les besoins de plusieurs modèles. Un profil avec une section `scaling` utilise une autre branche du modèle Helm, avec KEDA. Le profil de ce TP conserve un nombre fixe de copies.

</details>

Voici les ressources d’une copie après rendu, issues des [valeurs du moteur](../../../gitops/serving/chart/values.yaml).

```yaml
resources:
  limits:
    memory: 22Gi
    nvidia.com/gpu: "1"
  requests:
    cpu: 2500m
    memory: 18Gi
```

Le planificateur doit trouver de la place pour **2,5 CPU**, **18 Gio de RAM** et **une carte** sur le même nœud. Le conteneur a une limite de 22 Gio de RAM. Pour la [ressource GPU](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/), Kubernetes reprend la limite comme demande quand seule cette limite est fournie. Les 16 Gio de VRAM de la T4 forment une mémoire distincte de la RAM de la VM.

**Exercice.** Deux cartes sont annoncées. Le nœud A dispose encore de 3 CPU et 20 Gio de RAM après les réservations des autres pods. Sur B, il reste 2 CPU et 20 Gio. Toutes les autres contraintes sont satisfaites et les deux cartes sont libres. Les deux copies peuvent-elles démarrer ?

<details>
<summary>Corrigé · Identifier la ressource qui manque</summary>

A peut recevoir une copie. B manque de 500 millicœurs, soit 0,5 CPU, pour satisfaire la demande de 2 500 millicœurs. Le deuxième pod attend. Je vérifie les demandes CPU déjà réservées et l’événement de placement. Un taux d’utilisation CPU instantané faible peut coexister avec ces réservations.

</details>

### Comprendre une mise à jour sans carte de réserve

Avec deux cartes occupées, une troisième copie ne trouverait aucune place. Le profil indique `maxSurge: 0` et `maxUnavailable: 1`. Une mise à jour peut retirer une ancienne copie avant de lancer sa remplaçante. Avec deux réplicas, le trafic peut se concentrer sur le réplica restant. Avec un seul, il peut y avoir une interruption. Le test SRE à prévoir est de mesurer les délais et les erreurs pendant ce remplacement, sur un environnement autorisé.

## 5. Séparer l’image, les poids et la mémoire

```bash
kubectl kustomize gitops/platform/image-prepull |
  grep -E '^kind:|image: vllm/|workload:'
helm template serving gitops/serving/chart \
  -f gitops/scenarios/baseline-7b.yaml --set env=azure,gpuNodes=2 \
  --show-only templates/llmisvc.yaml |
  grep -E 'uri:|image: vllm/|--dtype|--max-model-len|--gpu-memory-utilization|--enable-prefix-caching' -A1
```

Vérifiez que les deux références `vllm/vllm-openai@sha256:…` ont la même empreinte. Celle-ci identifie une version précise de l’image. Une divergence obligerait potentiellement à télécharger une autre image juste avant de servir.

| Élément | Qui le prépare ? | Conséquence pratique |
|---|---|---|
| Logiciel vLLM | Le [DaemonSet de préchargement](../../../gitops/platform/image-prepull/prepull.yaml) lance un pod par nœud admissible. Son conteneur d’initialisation fait récupérer l’image puis se termine. | Une image en cache raccourcit potentiellement le lancement. Le modèle a encore besoin de ses fichiers. |
| Poids Qwen | L’URI `hf://…` du [scénario](../../../gitops/scenarios/baseline-7b.yaml) identifie les fichiers récupérés par le conteneur d’initialisation du pod KServe. | Un problème de téléchargement peut retenir le pod avant le début des calculs. |
| Mémoire de travail | vLLM charge les poids et prépare notamment le cache KV, qui conserve des calculs des tokens précédents. | La mémoire peut être occupée alors qu’aucune réponse n’est en cours. |

Dans les [arguments vLLM](https://docs.vllm.ai/en/stable/configuration/engine_args/), `float16` désigne la précision demandée pour les calculs concernés, compatible ici avec les poids quantifiés AWQ. `4096` borne la longueur du contexte en tokens, entrée et sortie comprises. `0.9` règle la fraction de mémoire GPU que le moteur prévoit d’utiliser. Ce chiffre ne prédit ni le pourcentage d’activité de calcul ni le nombre de réponses par seconde.

## 6. Relier l’alias au moteur et à ses métriques

```bash
helm template litellm gitops/gateway/litellm -f gitops/scenarios/baseline-7b.yaml |
  grep -E '^ *(- model_name:|api_base:|model: )'
kubectl kustomize gitops/gateway/inference-gateway |
  grep -E 'gatewayClassName:|service-type:|port:'
```

Retrouvez le nom court `qwen-7b-awq`, le nom complet et la base d’URL qui finit par `/inference/qwen-7b-awq/v1`. La [configuration LiteLLM](../../../gitops/gateway/litellm/templates/configmap.yaml) utilise la [passerelle interne Istio](../../../gitops/gateway/inference-gateway/gateway.yaml). Son type `ClusterIP` lui donne une adresse interne. Le champ `router` du service KServe référence cette passerelle et définit le composant de sélection des réplicas.

Pour observer le résultat, comparez le [ServiceMonitor vLLM](../../../gitops/observability/config/templates/monitors.yaml) et la [configuration DCGM](../../../gitops/platform/gpu-operator/values.yaml). Un *ServiceMonitor* indique à Prometheus quelles cibles interroger. Le lab configure une collecte toutes les 15 secondes. Côté DCGM, `honorLabels: true` conserve les étiquettes du pod utilisateur en cas de conflit. On peut alors rapprocher le travail du moteur et les mesures de la carte par `namespace` et `pod`. Un pic plus bref que l’intervalle peut échapper aux relevés.

**Contrôle final.** Dessinez sans aide le trajet depuis `gpu_node_count` jusqu’à `nvidia.com/gpu`. Puis expliquez comment vous prouveriez que le modèle répond.

<details>
<summary>Corrigé · Une réponse possible en entretien</summary>

« Terraform transmet le nombre prévu de nœuds à l’application racine. Argo CD le fournit à Helm sous le nom de `gpuNodes`. Helm limite les copies du scénario fixe. Chaque copie demande une carte. Je compare cette configuration aux GPU réellement annoncés, au placement et aux pods prêts. Je teste ensuite les deux réplicas puis le trajet client. Le rendu local permet de vérifier la configuration. Les observations et les réponses permettent de conclure sur le service. »

</details>

**Suite.** [Confronter ces prédictions aux observations des deux T4](03-observer.md).
