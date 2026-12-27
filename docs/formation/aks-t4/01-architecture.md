# 01 · Qui répond quand je pose une question au modèle ?

[Parcours AKS et T4](README.md) · [Passer à l’implémentation](02-implementation.md) · [Glossaire](../../sre/GLOSSAIRE.md)

**20 minutes, hors ligne.** À 09 h 17 UTC le 27 décembre 2026, Kubernetes indiquait que les trois machines du lab étaient prêtes. À 09 h 19, les deux copies du modèle attendaient encore. Pourquoi ?

À la fin, vous saurez dessiner le système, attribuer une responsabilité à chaque composant et choisir la preuve à demander avant d’annoncer que le chat fonctionne.

## 1. Dessiner les trois machines

L’**inférence** consiste à utiliser un modèle déjà entraîné pour produire une réponse. Le modèle est un ensemble de paramètres numériques, appelés **poids**. Le logiciel **vLLM** les charge et utilise le GPU pour calculer la suite de la réponse, morceau de texte par morceau de texte. On appelle ces morceaux des **tokens**.

Un **cluster** réunit plusieurs machines sous le contrôle de Kubernetes. Dans Azure Kubernetes Service (**AKS**), Azure gère le **plan de contrôle**. Il comprend l’API qui reçoit les demandes, les contrôleurs qui rapprochent le système de la configuration demandée et le planificateur qui choisit une machine pour chaque pod.

Un **nœud** est ici une machine virtuelle. Un **pool** regroupe les nœuds de même configuration. Kubernetes lance sur ces machines des **pods**, des unités de travail qui contiennent un ou plusieurs conteneurs. Une copie du modèle en service s’appelle un **réplica**.

```mermaid
flowchart TB
  K["Plan de contrôle AKS<br/>API, contrôleurs et planificateur"]
  subgraph SYS["Pool system · 1 nœud CPU"]
    P["Passerelles, routage et supervision"]
  end
  subgraph GPU["Pool gpu · 2 nœuds avec CPU et GPU"]
    subgraph A["Nœud A"]
      PA["Pod vLLM A · modèle complet"] --> TA["T4 A · 16 Gio"]
    end
    subgraph B["Nœud B"]
      PB["Pod vLLM B · modèle complet"] --> TB2["T4 B · 16 Gio"]
    end
  end
  K -. "pilote les pods" .-> P
  K -. "placement" .-> PA
  K -. "placement" .-> PB
```

Le dessin simplifie le placement des services principaux. Chaque nœud héberge aussi des agents techniques. La pile NVIDIA fonctionne sur les nœuds GPU. Le nœud `system` exécute des services du lab, tandis que le plan de contrôle est géré séparément par AKS. [Architecture Kubernetes](https://kubernetes.io/docs/concepts/architecture/) · [Fiche AKS du lab](../../services/aks.md)

**Question.** Un seul pod demande deux GPU. La somme des cartes disponibles dans le cluster suffit-elle ?

<details>
<summary>Corrigé · Distinguer une machine du cluster entier</summary>

Le planificateur doit trouver un seul nœud qui offre deux GPU. Ici, chaque machine GPU en possède un. Deux pods demandant chacun une carte peuvent être placés séparément. Chaque réplica possède sa propre mémoire vidéo, ou **VRAM**. Le modèle doit tenir sur une carte avec ses données de travail. Répartir un modèle entre hôtes demanderait une autre configuration et un mécanisme de communication.

</details>

## 2. Suivre une question jusqu’à la carte

Le client du lab envoie une demande de chat pour l’alias `qwen-7b-awq`. Un **alias** est le nom court présenté à l’utilisateur. Le vrai modèle s’appelle `Qwen/Qwen2.5-7B-Instruct-AWQ`. Le nombre 7B indique environ sept milliards de paramètres. AWQ désigne la technique de quantification qui réduit la place occupée par les poids.

```mermaid
sequenceDiagram
  participant C as Client
  participant L as LiteLLM
  participant G as Passerelle Istio
  participant E as EPP de llm-d
  participant V as vLLM choisi
  participant T as T4 locale
  C->>L: Message et alias
  L->>G: Requête pour le modèle résolu
  G->>E: Quelle destination choisir ?
  E-->>G: Adresse du réplica
  G->>V: Transmission de la requête
  V->>T: Calcul du modèle
  T-->>V: Résultats
  V-->>G: Fragments de la réponse
  G-->>L: Flux
  L-->>C: Texte visible
```

| Composant | Travail réalisé | Question SRE |
|---|---|---|
| [LiteLLM](../../services/litellm.md) et [PostgreSQL](../../services/postgres.md) | LiteLLM contrôle l’accès, résout l’alias et applique les règles de consommation. PostgreSQL conserve notamment les données des clés virtuelles. | La demande est-elle acceptée avec la bonne identité et le bon alias ? |
| [Istio](../../services/istio.md) | La passerelle reçoit la demande sur une route interne et la transmet au réplica sélectionné. | La route pour ce modèle est-elle opérationnelle ? |
| [llm-d](../../services/llm-d-epp.md) | Son *Endpoint Picker* (EPP) choisit une destination pour la demande. | Le compteur de décisions augmente-t-il pendant le test ? |
| [vLLM](../../services/vllm.md) | Le moteur organise le travail en lots, prépare la question puis génère les tokens. | Le bon pod termine-t-il des demandes et dans quels délais ? |
| T4 | La carte effectue les calculs avec ses poids et son espace de travail en VRAM. | La carte associée au pod est-elle active pendant cet essai ? |

Le planificateur Kubernetes place **un pod sur un nœud** au démarrage. L’EPP sélectionne **un réplica pour une requête** pendant le service. Un changement de destination entre deux questions peut donc survenir sans déplacement de pod.

### Choisir le trajet de test

- **Pod précis**, port `8000`. On interroge A puis B pour vérifier chaque moteur séparément.
- **Service Kubernetes direct**, port `8000`. Le service donne une adresse commune aux réplicas. Une réponse réussie laisse ouverte la question de l’identité du pod qui a répondu.
- **Passerelle Istio**, port `80`. Ce trajet ajoute la route et le choix d’un réplica par l’EPP.
- **LiteLLM**, port `4000`. Ce trajet teste aussi la clé et l’alias qu’utilise le client du lab.

Le [TP llm-d à deux T4](../tp-llmd-2t4.md) compare le **service direct** et **Istio** sur 480 requêtes historiques. Son trajet direct diffère d’un appel ciblé vers le pod A ou B.

### Trois façons d’utiliser exactement les mêmes cartes

Le mot « répartir » est ambigu. Le 23 décembre, nous avons réparti des demandes de chat, puis fait attendre un calcul. Le 27 au soir, nous avons demandé aux deux cartes de produire ensemble une somme. Pour choisir le bon outil, nommez d’abord **ce que l’on répartit**.

```mermaid
flowchart TB
  subgraph k["Placer des tâches · KAI"]
    direction LR
    K1["A et B demandent une carte chacun"] --> K2["1 place autorisée"] --> K3["A tourne, B attend"]
  end
  subgraph l["Servir des questions · llm-d"]
    direction LR
    L1["Une question"] --> L2["Choix du réplica"] --> L3["A ou B répond seul"]
  end
  subgraph n["Faire un calcul commun · NCCL"]
    direction LR
    N1["T4 A produit 8"] --> N3["Somme"]
    N2["T4 B produit 15"] --> N3
    N3 --> N4["A et B reçoivent 23"]
  end
```

- **KAI** décide si un Pod peut occuper une place. La [tâche B a attendu 49 s](../tp-kai-2t4.md) avant de démarrer. Aucune optimisation du calcul de B n’aurait libéré la carte plus tôt.
- **llm-d** décide quel serveur déjà prêt doit répondre. Dans la [série avec passerelle](../tp-llmd-2t4.md), A a servi 118 réponses et B en a servi 122. Ce sont deux copies du même modèle.
- **NCCL** sert aux communications entre programmes sur GPU. Dans [la panne provoquée sur AKS](../../../nvidia-devops-labs/labs/S06/README.md), chaque programme savait encore calculer sa part. Aucun n’a pu obtenir la somme tant que l’échange échouait.

Une question de chat qui tarde et un calcul collectif qui ne termine pas peuvent tous deux impliquer deux cartes. Seul le deuxième exemple impose ici que les deux participants se parlent pour finir la même opération.

## 3. Comprendre pourquoi une machine prête peut rester inutilisable

Un **SRE** (*Site Reliability Engineer*) vérifie la fiabilité du service du point de vue de son utilisateur. Il distingue les étapes suivantes pour savoir quoi vérifier.

| Étape | Qui intervient ? | Preuve et limite |
|---|---|---|
| 1. Machine prête | Le **kubelet**, agent Kubernetes du nœud, remonte son état. | `Ready=True` pour le nœud. La carte peut encore manquer dans l’inventaire. |
| 2. Pilote utilisable | Le [GPU Operator](../../services/gpu-operator.md) gère le pilote NVIDIA et le *Container Toolkit* qui permet l’accès depuis les conteneurs. | `nvidia-smi` identifie une T4. Un test CUDA vérifie séparément un calcul. CUDA permet d’exécuter des programmes sur la carte. |
| 3. Carte annoncée | Le *device plugin* signale les GPU au kubelet. | `allocatable.nvidia.com/gpu = 1` indique la capacité déclarée. Il faut encore déduire les réservations des pods déjà placés. |
| 4. Pod placé | Le planificateur choisit un nœud admissible avec assez de ressources. | Le pod possède un `spec.nodeName`. Les fichiers du modèle peuvent encore être en téléchargement. |
| 5. Modèle prêt | [KServe](../../services/kserve.md) orchestre le déploiement. Le [conteneur d’initialisation](../../services/storage-initializer.md) récupère les poids. vLLM charge et prépare le modèle. | Le pod passe à `Ready`. La passerelle et l’accès du client restent à vérifier. |
| 6. Réponse utile | Le client mesure le premier texte reçu et la fin du flux. | Une réponse complète prouve le fonctionnement sur cet essai. La tenue sous charge demande d’autres mesures. |

Deux préparations avancent en parallèle. Le [préchargement de l’image](../../services/image-prepull.md) télécharge le logiciel vLLM pendant que le GPU Operator prépare la carte. Les poids Qwen arrivent plus tard, dans le pod du modèle. Additionner les durées des tâches parallèles compterait une partie de l’attente deux fois.

**Retour au cas de départ.** Les trois nœuds pouvaient être prêts à 09 h 17 alors que les cartes attendaient encore la fin de l’installation du pilote et leur déclaration au kubelet. Dans les [mesures de la séance](../../../results/2026-12-27-aks-t4/mesures.json), à 09 h 22 min 47 s UTC, `nvidia-smi` identifiait les deux T4. La lecture Kubernetes qui a suivi ne montrait encore aucun GPU allouable. Les pods ont été affectés à leurs nœuds à 09 h 23 min 28 s et 09 h 23 min 35 s.

## 4. Savoir à qui transmettre une observation

Ces rôles sont une répartition possible pour l’exercice. Une même personne peut en assurer plusieurs.

| Équipe | Responsabilité | Informations à transmettre |
|---|---|---|
| Infrastructure cloud | Machines, quotas et disponibilité de capacité | Région, taille des VM, état et nombre d’instances |
| Plateforme Kubernetes et GPU | Placement, pilotes, accès au matériel | Nœud, version du pilote, ressource annoncée, événement de placement |
| Service d’inférence | Modèle, mémoire, débit, démarrage vLLM | Version du modèle, durée de chargement, erreur ou file d’attente |
| Passerelles | Accès, routes, sélection des réplicas | Alias, trajet, codes HTTP et comparaison avec l’accès direct |
| SRE d’astreinte | Évaluer l’impact, coordonner les tests et confirmer le rétablissement | Période, utilisateurs touchés, symptôme reproductible et preuve après intervention |

La supervision relie ces équipes. **DCGM** mesure les cartes NVIDIA. L’exporteur publie ces mesures. **Prometheus** les collecte avec les métriques de Kubernetes et de vLLM. **Grafana** les affiche. Les règles Prometheus détectent certaines conditions et **Alertmanager** dirige les notifications. **Alloy** collecte les journaux transmis à **Loki**. [Fiches des services](../../services/00-index.md) · [Composants NVIDIA](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/overview.html)

**À vous.** Les appels directs aux deux pods répondent. La même question arrive via Istio. LiteLLM renvoie le code HTTP `401` (authentification refusée). Qui contactez-vous et quelles données partagez-vous ?

<details>
<summary>Corrigé · Isoler l’étape ajoutée par le dernier trajet</summary>

Si le test Istio a lui aussi produit une réponse complète, les deux moteurs et la route ont fonctionné pendant l’essai. Je commence par l’équipe chargée de l’accès LiteLLM. Je fournis l’heure, l’alias, le statut HTTP et l’identifiant de requête disponible. Je vérifie la validité de l’accès avec le responsable de la clé, sans diffuser sa valeur. Je reteste ensuite le trajet complet avec une identité autorisée. Si seule l’arrivée sur Istio est confirmée, je vérifie d’abord la réponse de cette étape.

</details>

**Suite.** [Retrouver ces choix dans Terraform, Helm et les manifests Kubernetes](02-implementation.md).
