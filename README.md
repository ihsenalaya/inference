# SRE de l’inférence sur AKS avec une ou deux NVIDIA T4

**[Préparer mon entretien NVIDIA](labs/README.md)** · [Entretien blanc, 14 cas en 90 s chacun](labs/07-interview/entretien.html#q7) · [Audit et compatibilité](labs/AUDIT.md)

**[Suivre la remise en service sur deux T4](docs/formation/aks-t4/README.md)** · [Atelier interactif hors ligne](docs/formation/aks-t4/atelier.html) · [Les cinq réponses mesurées](results/2026-12-27-aks-t4/README.md)

Pour une première séance sans GPU, lancez `make preflight`, `make interview Q=7` puis `make answer Q=7`. Les dix laboratoires relient les mesures T4 à l’entraînement distribué, au stockage HPC et aux choix de capacité. La H100 confidentielle suit un parcours indépendant.

**Le chat répond, mais certains utilisateurs attendent trop longtemps. Faut-il ajouter un GPU, changer le routage ou regarder la file d’attente ?** Ce lab vous apprend à prendre cette décision à partir de requêtes réelles, de métriques GPU et d’événements Kubernetes.

L’**inférence** consiste à faire répondre un modèle déjà entraîné. Le rôle du **SRE** (*Site Reliability Engineering*) est ici de vérifier que le service répond à temps, d’expliquer les ralentissements et de mesurer l’effet d’un changement.

**[Commencer par le module 0 (45 minutes)](docs/formation/00-premiers-pas.md)** · [Formation complète](docs/formation/README.md) · [Parcours guidé](docs/PARCOURS.md) · [Glossaire](docs/sre/GLOSSAIRE.md)

**Pour pratiquer hors ligne**, ouvrez [`docs/formation/atelier.html`](docs/formation/atelier.html) dans votre navigateur depuis votre copie du dépôt. Après les huit exercices, deux TP facultatifs permettent de comparer les délais avec [llm-d](docs/formation/tp-llmd-2t4.md) et de suivre seconde par seconde l’attribution d’un GPU avec [KAI Scheduler](docs/formation/tp-kai-2t4.md). Azure sert à rejouer les expériences sur de vraies machines.

## Architecture

Le scénario [`baseline-7b`](gitops/scenarios/baseline-7b.yaml) exécute Qwen 2.5 7B AWQ avec vLLM sur Azure Kubernetes Service (AKS). Chaque copie du modèle, ou **réplica**, tourne dans un **pod** Kubernetes et utilise une T4 entière. Le lab démarre avec une T4 par défaut. Le schéma montre la configuration à deux cartes.

[![Architecture AKS. LiteLLM transmet la requête à Istio, qui consulte llm-d et envoie la question au pod A. Le pod B reste disponible. Terraform, Argo CD et KServe déploient le service. Prometheus et Loki alimentent Grafana.](docs/architecture-aks.svg)](docs/architecture-aks.svg)

**Suivez la flèche verte.** LiteLLM contrôle l’accès. La passerelle Istio demande à l’*Endpoint Picker* (EPP) de llm-d de choisir un pod en tenant compte de la charge et du texte déjà en cache. Istio envoie ensuite la question au pod A. La réponse revient par les mêmes passerelles, morceau par morceau en mode streaming.

| Décision | Qui la prend ? | Quand ? |
|---|---|---|
| Quel pod va répondre à cette question ? | [llm-d / EPP](docs/services/llm-d-epp.md) | À chaque requête passant par Istio. |
| Combien de copies du modèle faut-il ? | Le scénario fixe ce nombre ou confie son ajustement à [KEDA](gitops/scenarios/baseline-7b-keda.yaml). | Au déploiement, puis selon la file vLLM si KEDA est activé. Chaque copie supplémentaire a besoin d’une T4 disponible. |
| Sur quelle machine un travail peut-il réserver un GPU ? | L’ordonnanceur Kubernetes par défaut, ou [KAI Scheduler](docs/formation/tp-kai-2t4.md) pour les deux calculs du TP. | Avant le démarrage du pod. KAI a été installé temporairement pour cet exercice. |

Le **nœud système** héberge notamment le banc de charge. Sur les **nœuds GPU**, le [GPU Operator](gitops/platform/gpu-operator/values.yaml) installe le pilote NVIDIA. DCGM Exporter fournit à Prometheus les mesures des cartes, visibles dans Grafana.

[Architecture détaillée](docs/ARCHITECTURE.md) · [Trajet d’une requête, ports et protocoles](docs/guide/02-architecture.md) · [Fiches des services](docs/services/00-index.md)

<details>
<summary>Quatre termes pour lire le schéma</summary>

<!-- mots: llm, token, gpu, vllm -->
> **Mots à connaître**
> - **LLM** : *Large Language Model* : un modèle qui produit du texte, un morceau (token) à la fois.
> - **Token** : Le morceau de texte que le modèle lit et écrit (un mot courant fait environ 1 à 2 tokens). C'est l'unité de tous les calculs.
> - **GPU / VRAM** : Le processeur de calcul (ici un NVIDIA T4) et sa mémoire (16 Go). Le modèle et le cache KV doivent y tenir.
> - **vLLM** : Le programme qui charge le modèle sur le GPU et répond aux requêtes. Le « moteur ».
> - Tous les mots : [glossaire](docs/sre/GLOSSAIRE.md).
<!-- /mots -->

</details>

## Interpréter les résultats existants

**180 réponses sur 180, et pourtant un chat trop lent.** À 2 requêtes par seconde demandées sur le 7B, le p95 atteint 4,21 s avant le premier morceau de texte et 94,54 s avant la fin. Le premier chiffre seul masque l’attente pour lire la réponse complète.

Ouvrez le [lecteur interactif](docs/formation/resultats.html) dans votre copie du dépôt pour explorer **42 essais et 80 paliers**. Sur le premier graphique, passez de 3 à 4 req/s. Le délai des succès semble s’améliorer. Regardez combien de demandes ont échoué avant de conclure.

[Lire les résultats sur GitHub](results/README.md) · [Comparer les paliers des deux modèles](docs/BASELINE.md#sweep-paliers-de-charge) · [Retrouver les délais par type de requête](docs/sre/SLO.md)

## S’entraîner à l’astreinte GPU

**Une T4 affiche 100 % d’activité. La courbe de l’autre disparaît.** Que vérifiez-vous avant de toucher au cluster ?

Le [simulateur d’astreinte GPU](docs/gpu/astreinte.html) propose quatre incidents hors ligne, avec des choix commentés et un message de relève à la fin de chaque cas. Ouvrez le fichier local dans votre navigateur. Les exercices distinguent les mesures du lab et les incidents simulés.

[Guide des cinq premières minutes](docs/gpu/ASTREINTE.md) · [Lire les alertes et leurs seuils](docs/gpu/02-kpi.md) · [Parcours GPU pour débuter](docs/gpu/README.md)

## Deux TP sur les mesures du 23 décembre 2026

### 1. Le chat commence-t-il plus vite avec llm-d ? · 20 min

Le [banc de charge](gitops/bench/profiles/shared-prefix.yaml) a envoyé 240 requêtes en 120 secondes par trajet, avec quatre consignes communes. Le **TTFT** mesure le délai avant le premier morceau de réponse. Le **p95** indique le délai sous lequel se situent environ 95 % des observations.

| Mesure | Istio et llm-d · `gateway` | Service vLLM · `direct` |
|---|---:|---:|
| Réponses réussies | 240 / 240 | 240 / 240 |
| TTFT médian | 126 ms | 233 ms |
| TTFT p95 | 1 929 ms | 816 ms |
| Réponses servies par les pods A et B | 118 et 122 | 123 et 117 |
| Part des tokens retrouvés en cache | 94,54 % | 90,87 % |

**Avec la passerelle, le premier token arrive 107 ms plus tôt à la médiane et 1 113 ms plus tard au p95.** Les 19 réponses de plus de 10 secondes correspondent toutes à des requêtes envoyées dans les 20 premières secondes de cet essai. Pour les envois à partir de 20 s, le classement du p95 s’inverse, avec 250 ms via la passerelle et 414 ms en direct.

Chaque trajet a été testé une fois, la passerelle en premier. Les deux essais contournent LiteLLM. Le passage en accès direct retire à la fois Istio et llm-d. On ne peut donc pas attribuer l’écart à llm-d seul.

[Faire le TP llm-d](docs/formation/tp-llmd-2t4.md) · [Vérifier les compteurs](results/2026-12-23-tp-llmd-2t4/) · [Comparer les trois chemins de test](docs/ARCHITECTURE.md#trois-chemins-de-test)

### 2. Pourquoi un calcul attend-il alors que le cluster a deux T4 ? · 10 min

Pendant cet exercice, Qwen réservait la première T4. Sur la seconde, deux calculs CUDA demandaient chacun un GPU entier. La file `inflab-batch` de **KAI Scheduler 0.19.3** autorisait un seul GPU. KAI a signalé `OverLimit` pour le calcul B.

[![Chronologie du TP KAI. Le calcul A se termine à 53 secondes. Le calcul B, créé à 7 secondes, attend 49 secondes puis s’exécute de 56 à 63 secondes.](docs/formation/kai-chronologie.svg)](docs/formation/kai-chronologie.svg)

B a passé **49 secondes à attendre une machine** et **7 secondes à exécuter son conteneur**. Il a démarré automatiquement trois secondes après la fin de A. Les deux calculs ont réussi sur la même T4.

Le test portait sur KAI Scheduler autonome. La plateforme complète NVIDIA Run:ai n’a pas été installée. Après le TP, KAI a été retiré et les deux copies de Qwen rétablies. Les [21 applications Argo CD et les 9 contrôles du lab](results/2026-12-23-tp-kai-2t4/restauration.json) ont été vérifiés avant [l’arrêt du cluster](results/2026-12-23-tp-kai-2t4/arret-azure.json).

[Faire le TP KAI](docs/formation/tp-kai-2t4.md) · [Lire les événements Kubernetes](results/2026-12-23-tp-kai-2t4/evenements.json) · [Voir la configuration et le test CUDA](tests/kai/)

## Utiliser le lab

### Refaire les calculs sans Azure

Depuis la racine du dépôt, avec Python 3.10 ou plus récent, cette commande recalcule les délais, la répartition des requêtes et la réutilisation du cache. Elle signale aussi les écarts entre les décomptes de tokens du client et du serveur.

```bash
python3 results/2026-12-23-tp-llmd-2t4/verifier.py
```

### Démarrer une séance sur Azure

Utilisez Bash sous Linux ou WSL. Suivez la [préparation](docs/RUNBOOK.md#préparation) et vérifiez l’abonnement actif. **La création et la reprise lancent des machines facturées.**

Pour une première création, copiez [`.env.example`](.env.example) dans `.env` s’il est absent. Renseignez `AZ_SUBSCRIPTION_ID` et vérifiez le dépôt Git distant et la branche. La commande `up` applique la configuration Terraform sans demander de confirmation.

| Situation | Commande |
|---|---|
| Le cluster existe et il est arrêté | `bash lab.sh start` attend le nombre de nœuds GPU déclaré dans Argo CD. |
| Première création avec une T4 | Lancez `bash lab.sh preflight` puis `bash lab.sh up`. |
| Première création avec deux T4 | Utilisez `GPU_NODES=2 bash lab.sh preflight` puis `GPU_NODES=2 bash lab.sh up`. Le quota requis est de 8 vCPU de la famille T4. |

### Comment savoir si le lab fonctionne ?

`up` et `start` exécutent déjà les contrôles de `smoke`. Pour vérifier à nouveau une partie du lab, choisissez la commande qui répond à votre question.

| Question | Commande | Ce que vous apprenez |
|---|---|---|
| Qu’est-ce qui tourne ? | `bash lab.sh status` | L’état des nœuds, des applications et des pods de chaque modèle. |
| Toutes les copies attendues sont-elles prêtes ? | `bash lab.sh ready` | Le nombre de réplicas prêts par modèle, sans envoyer de message au chat. |
| Un utilisateur peut-il obtenir une réponse ? | `bash lab.sh smoke` | Le résultat de `ready`, du chat via LiteLLM et des contrôles de supervision. |
| Que se passe-t-il sous une courte charge ? | `bash lab.sh bench smoke` | Les succès, erreurs et délais pour une cible de 10 requêtes. |

Si `ready` indique **1/2 réplicas prêts**, une copie manque encore. Vérifiez son état dans `status` avant de comparer vos chiffres au TP sur deux T4. Le [guide de diagnostic](docs/RUNBOOK.md#diagnostic-rapide) explique quoi chercher.

Pour refaire une mesure le même jour, donnez-lui un nom distinct. Le banc refuse d’écraser un dossier existant.

```bash
RESULT_TAG="essai-$(date +%H%M%S)" bash lab.sh bench smoke
```

**En fin de séance**, y compris après un échec du test, arrêtez le cluster. La commande affiche `Stopped` une fois l’arrêt terminé.

```bash
bash lab.sh stop
```

- `bash lab.sh ui` ouvre les tunnels locaux pour Grafana, Prometheus, Alertmanager, Argo CD et LiteLLM. [Accès aux interfaces](docs/RUNBOOK.md#accès)
- `bash lab.sh gpu-scale 2` modifie la capacité via Terraform. `gpu-scale 0` laisse le nœud système en marche.
- `bash lab.sh scenario <nom>` modifie le scénario actif, puis tente un commit et un push. [Changer de scénario](docs/RUNBOOK.md#changer-de-scénario)
- `bash lab.sh down` **détruit le lab** après confirmation. Réservez cette commande à la suppression définitive des ressources.

[Tests locaux avec kind](docs/RUNBOOK.md#tests) · [Mesures par classe de charge](docs/RUNBOOK.md#mesurer) · [Diagnostic rapide](docs/RUNBOOK.md#diagnostic-rapide)

### Coûts de calcul

Estimations reprises des valeurs par défaut de [`lab.sh`](lab.sh) pour Linux en `eastus`, hors disques, IP et réseau. Utilisez `bash lab.sh cost` ou `GPU_NODES=2 bash lab.sh cost` pour vérifier le calcul avant la séance.

| Configuration | Calcul par heure |
|---|---:|
| Nœud système `Standard_D4as_v7` | 0,182 USD |
| Une T4 `Standard_NC4as_T4_v3` | 0,526 USD |
| Système et une T4 | **0,708 USD** |
| Système et deux T4 | **1,234 USD** |

L’[arrêt AKS](https://learn.microsoft.com/fr-fr/azure/aks/start-stop-cluster) libère le calcul. Les [disques persistants](https://azure.microsoft.com/fr-fr/pricing/details/managed-disks/) et l’[IP publique statique](https://azure.microsoft.com/fr-fr/pricing/details/ip-addresses/) peuvent rester facturés. L’alerte [LabGPUIdleCost](docs/runbooks/LabGPUIdleCost.md) signale l’inactivité. Elle ne déclenche aucun arrêt automatique.

## Se repérer dans le dépôt

| Pour… | Ouvrir |
|---|---|
| Apprendre à diagnostiquer un incident | [Formation](docs/formation/README.md) · [Guide SRE](docs/sre/README.md) · [Procédures d’alerte](docs/runbooks/) |
| Comprendre le modèle et les GPU | [Guide d’inférence](docs/guide/README.md) · [Santé et efficacité des GPU](docs/gpu/README.md) |
| Déployer AKS et initialiser Argo CD | [Terraform](infra/terraform/) · [Script de pilotage](lab.sh) · [Guide d’exploitation](docs/RUNBOOK.md) |
| Voir ce qu’Argo CD applique | [Applications et versions](gitops/root/) · [Scénarios](gitops/scenarios/) · [Scénario Azure actif](gitops/active-azure.yaml) |
| Reproduire et interpréter une mesure | [Profils de charge](gitops/bench/profiles/) · [Scripts](tests/) · [Résultats](results/) · [Mode d’emploi des archives](docs/reference/README.md) |
| Comprendre les choix techniques | [Décisions](docs/DECISIONS.md) · [Mesures de référence](docs/BASELINE.md) · [Catalogue des métriques](docs/METRIQUES.md) |

Terraform conserve son état local hors de Git. Les secrets générés pour le lab y figurent. Par défaut, le budget Terraform surveille `inflab-rg`, tandis que les machines résident dans `inflab-aks-nodes`. Gardez cette différence de périmètre en tête pour le suivi des coûts.
