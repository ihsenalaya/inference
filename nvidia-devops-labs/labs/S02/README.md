# S02 · Deux Pods sont en attente. Lequel a déjà sa T4 ?

[Retour au cours](../../README.md) · [Comparer A et B](../../cas-aks.html#kai) · [S01 · Calcul GPU](../S01/README.md) · [Q3 et Q6](../../PARCOURS.md) · [Vocabulaire](vocab.csv)

Le 23 décembre, AKS avait deux machines équipées chacune d’une T4. Le chat Qwen devait garder une carte. Deux petits calculs, A et B, devaient se partager le temps restant. Dans les relevés, Qwen et B ont tous les deux affiché `Pending`. Faut-il acheter une troisième machine ?

## 1. Lis d’abord la colonne du nœud

Un **nœud** est ici une machine virtuelle. Un **Pod** regroupe les conteneurs que Kubernetes doit faire tourner ensemble sur une machine. L’**ordonnanceur** choisit cette machine. Quand un Pod demande une T4 entière, le placement engage la carte avant même que le programme puisse travailler.

Les deux relevés ci-dessous sont espacés de 28 secondes. Les noms des nœuds sont abrégés.

| Heure UTC | Pod | Phase | Nœud attribué | Ce que tu sais déjà |
|---|---|---|---|---|
| 16:20:05 | Qwen | `Pending` | `000002` | Une carte demandée, placement fait, application pas encore prête. |
| 16:20:33 | Calcul A | `Running` | `000003` | Le conteneur tourne. Il reste à prouver le calcul, comme en S01. |
| 16:20:33 | Calcul B | `Pending` | Aucun | L’ordonnanceur n’a pas encore trouvé de placement autorisé. |

Le lab a utilisé deux ordonnanceurs. Celui de Kubernetes a placé Qwen. **KAI Scheduler**, installé temporairement, s’est occupé de A et B. Ouvre [la configuration](../../../results/2026-12-23-tp-kai-2t4/configuration.json) aux champs `qwen[0].node` et `gpu_requested`, puis [l’état de la file](../../../results/2026-12-23-tp-kai-2t4/file.json) dans `observation`. Tu verras aussi des composants KAI placés sur ces mêmes machines avec **zéro GPU demandé**.

```mermaid
flowchart TD
    P["Pod en attente · Pending"] --> N{"Un nœud lui est attribué ?"}
    N -->|Oui| Q["Qwen · nœud 000002"]
    Q --> I["Lire les événements du conteneur et de son initialisation"]
    N -->|Non| B["Calcul B · aucun nœud"]
    B --> E["Lire le motif de refus de l’ordonnanceur"]
    E --> K["KAI · OverLimit · plafond de la file atteint"]
```

**Déduction.** Pour Qwen, on chercherait ce qui manque au démarrage, par exemple une image à télécharger. Le relevé seul ne dit pas pourquoi il attend. Pour B, chercher le journal du programme serait prématuré. À 16:20:49, [l’événement de KAI](../../../results/2026-12-23-tp-kai-2t4/evenements.json) indique `OverLimit`. La **file**, qui regroupe les calculs soumis aux mêmes règles, a déjà obtenu sa limite d’une carte pour A.

Deux contraintes se cumulent. Avec Qwen et A en place, il reste **2 − 1 − 1 = 0 carte entière**. Relever le plafond de la file seul laisserait B sans carte. Ajouter une carte seule laisserait la file plafonnée. Le partage fractionné était désactivé. En [S03](../S03/README.md), tu mesureras combien cette attente a coûté à B.

## 2. Comment le lab réserve-t-il les machines GPU ?

Imagine que tu dois placer le serveur de chat. Lis ces règles dans [le pool AKS](../../../infra/terraform/main.tf), [le modèle de Pod](../../../gitops/serving/chart/templates/llmisvc.yaml) et [ses ressources](../../../gitops/serving/chart/values.yaml).

| Question | Règle du lab | Conséquence |
|---|---|---|
| Qui peut venir ? | Le **taint** `sku=gpu:NoSchedule` écarte les nouveaux Pods ordinaires. La **tolérance** de Qwen lui permet de franchir ce filtre. | Un Pod toléré peut encore aller ailleurs. |
| Où doit aller Qwen ? | Le **label** `workload=inference` décrit les nœuds. Le **sélecteur** `nodeSelector` du Pod l’exige. | Le pool système marqué `platform` est écarté. L’exercice exprime ce critère avec une affinité obligatoire. |
| Que faut-il lui réserver ? | La limite `nvidia.com/gpu: 1` vaut aussi demande d’une carte ici. Le *device plugin* NVIDIA signale les GPU disponibles à Kubernetes. | Même sur un nœud autorisé, il faut encore une carte libre. |

**Réflexe d’exploitation.** Si un traitement CPU atterrit sur une machine GPU, vérifie ses tolérances, la quantité de CPU et de mémoire qu’il demande et sa demande GPU. Il peut gêner le démarrage du chat en occupant la mémoire de la machine tout en laissant la carte disponible. Pour éviter ce cas, limite les tolérances aux services concernés et conserve les labels dans Terraform. À chaque nouveau pool, il faudra vérifier qu’ils restent cohérents.

## 3. Que vaut un GPU à 100 % pour le client ?

Le 17 novembre, une T4 est montée à **100 % d’activité moyenne** pendant la fenêtre serveur du petit modèle. Or les **600 demandes sur 600** de la fenêtre client ont reçu du texte en 5 s au plus et une réponse complète en 30 s au plus. Les deux observations peuvent être vraies.

```mermaid
flowchart LR
    C["Client"] --> V["vLLM · serveur du modèle"]
    V --> T["T4"]
    T --> D["DCGM · activité de la carte"]
    D --> P["Prometheus"]
    V -->|Texte produit| P
    P --> G["Grafana"]
    V -->|Réponse progressive| C
```

- **DCGM** mesure notamment la part du temps où la carte exécute du travail. Son exporteur expose les mesures. [Prometheus les relève toutes les 15 s](../../../gitops/platform/gpu-operator/values.yaml) et Grafana permet de les visualiser.
- **vLLM** compte les *tokens*, les fragments de texte produits. Un token peut être une partie d’un mot.
- **Le client** mesure le début et la fin de chaque réponse. Le **débit utile** (*goodput*) compte ici les tokens des seules réponses réussies dans les deux délais, divisés par la durée de la fenêtre.

| Autre séance AKS, 17 novembre | Activité GPU sur 270 s | Appels à temps sur 300 s | Débit utile |
|---|---:|---:|---:|
| Qwen 7B | [94,44 %](../../../results/2026-11-17-baseline-7b-interactive-class/server_window.json) | [300 sur 300](../../../results/2026-11-17-baseline-7b-interactive-class/goodput.json) | 129,8 tokens/s |
| Qwen 1,5B | [100 %](../../../results/2026-11-17-small-fp16-interactive-class/server_window.json) | [600 sur 600](../../../results/2026-11-17-small-fp16-interactive-class/goodput.json) | 283,6 tokens/s |

**Décision.** Aucun retard client dans ces deux fenêtres ne justifie à lui seul un achat. La marge de capacité reste inconnue. Le modèle, la précision numérique et le rythme des demandes changent ensemble. Pour trouver la limite, garde le même modèle et les mêmes questions, augmente seulement le rythme et observe à quel moment la file d’attente grandit et le débit utile cesse de suivre. Les fenêtres serveur et client ont des durées différentes. Évite d’attribuer un pic à une requête précise.

## À toi · diagnostic sans corrigé

**Cas fictif.** Deux Pods d’un même nœud affichent chacun 87 % d’activité avec le même UUID, l’identifiant matériel de la carte. Un seul compteur de tokens progresse. Ton client veut acheter une T4. Écris deux explications, le premier contrôle qui les départage, le résultat que tu prévois et la preuve de rétablissement que tu exigerais.

### Refaire le raisonnement hors ligne

Après S01, prépare ton exercice avec Python 3.10+ et le dépôt complet. Depuis `nvidia-devops-labs/` sur ton poste, lis le [plan](plan.md) puis utilise les commandes au fil de l’exercice.

| Commande locale | À observer |
|---|---|
| `python lab.py plan --lab S02` | Repère les deux nœuds fictifs et ce qui doit rester constant. |
| `python labs/S02/manifestes.py --tolerance` | Le générateur affiche le Pod sans l’envoyer. Prédis les huit combinaisons de `--tolerance`, `--affinite` et `--gpu`. |
| `python lab.py run --lab S02` | Dans `mesures/S02/<id>/brut.json`, compare les listes `candidats` en modifiant un seul critère. Les huit placements sont simulés. Les deux dernières observations relisent les archives. |
| `python lab.py report --lab S02` | Après ton calcul, compare `tokens_utiles_s` avec la somme de `output_tokens` des [appels 7B](../../../results/2026-11-17-baseline-7b-interactive-class/requests.csv) à temps sur les 300 dernières secondes d’envoi, divisée par 300. |

**Code.** Complète une copie de [l’exercice YAML](exercice.yaml). Explique ce qui se passerait si un second pool GPU avec un autre label apparaissait. Compare ta proposition au rendu local.

**Oral.** *What evidence would justify adding another node?* Présente en 90 secondes l’impact et ta décision. En cinq minutes, ajoute une action immédiate, une correction durable et une prévention. À 100 puis 1 000 cartes, quelles séries par Pod garderais-tu malgré le coût de stockage ?

**Fin.** `python lab.py clean --lab S02 --run-id ID_COMPLET` retire la préparation locale et conserve le rapport.

<details>
<summary>Pour plus tard · lire un tableau de bord sur une cible de lab déjà autorisée</summary>

Dans Grafana Explore, choisis Prometheus et la même plage UTC de cinq minutes. Remplace `mon-lab` par le namespace autorisé. Ces requêtes ne modifient aucun tableau de bord.

```promql
max by (namespace,pod,UUID) (avg_over_time(DCGM_FI_DEV_GPU_UTIL{namespace="mon-lab"}[5m]))
sum by (namespace,pod) (rate(vllm:generation_tokens_total{namespace="mon-lab"}[5m]))
sum by (namespace,pod) (rate(vllm:request_success_total{namespace="mon-lab"}[5m]))
```

Lis dans l’ordre l’activité moyenne en %, les tokens produits par seconde puis les requêtes réussies par seconde. Le délai client vient d’une autre mesure. Si une série manque, vérifie la collecte et les labels exportés. [Tableau de bord du lab](../../../gitops/observability/config/dashboards/Lab/lab-gpu-efficiency.json).

</details>

## Rappel sans support

- J+1. Quelle différence entre autoriser le nœud et demander le GPU ?
- J+7. Comment établir qu’un trou Grafana traduit un arrêt applicatif ?
- J+21. Un GPU occupé à 100 % justifie-t-il une dépense ? Quelle expérience permettrait de décider ?

[Suite · S03, mesurer l’attente](../S03/README.md) · [Calendrier](../../PROGRESSION.md) · [Kubernetes 1.34 et GPU](https://v1-34.docs.kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/) · [Taints](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) · [Affinité](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) · [NVIDIA DCGM Exporter](https://docs.nvidia.com/datacenter/dcgm/latest/installation/install-dcgm-exporter.html) · [PromQL](https://prometheus.io/docs/prometheus/latest/querying/functions/) · [Grafana Explore](https://grafana.com/docs/grafana/latest/visualizations/explore/get-started-with-explore/)
