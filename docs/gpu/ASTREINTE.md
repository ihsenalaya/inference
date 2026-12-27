# Astreinte GPU · Du premier signal à la reprise

[Parcours GPU](README.md) · [Simulateur hors ligne](astreinte.html) · [Objectifs du service](../sre/SLO.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Le chat ralentit. Une T4 travaille à 100 % et la courbe de l’autre a disparu. Faut-il redémarrer une machine ?**

En **astreinte**, vous êtes la personne qui reçoit le signal et organise la réponse. Votre priorité est de savoir qui est touché, de limiter la gêne et de vérifier que le service tient à nouveau la charge. Une courbe absente laisse plusieurs explications possibles. Commencez par identifier la machine concernée.

Pour vous entraîner **sans Azure**, ouvrez [`astreinte.html`](astreinte.html) dans votre navigateur depuis le dépôt local. Les cas « Activité » et « XID » utilisent les archives du lab. Les deux autres incidents sont simulés. Vous pouvez aussi résoudre [l’enquête sur le code 79](#enquête-sur-le-code-79) sur cette page, sans logiciel particulier.

## Les cinq premières minutes

| Question | Où regarder | Ce qu’il faut noter |
|---|---|---|
| **Qui attend ?** | Client et tableau 06 des objectifs | Heure UTC, modèle, usage, nombre de demandes, erreurs et délais dépassés. Pour le chat du lab, regardez le premier morceau de texte en 5 s et la réponse complète en 30 s. |
| **Combien de copies répondent ?** | `bash lab.sh status` puis `bash lab.sh ready` | Un **réplica** est une copie du modèle. Notez le nombre prêt sur le nombre demandé. Deux cartes installées peuvent héberger un seul réplica au repos. |
| **Les mesures sont-elles fiables ?** | Tableau 07, puis Prometheus *Status → Targets* | Pour chaque carte, relevez le nœud, l’identifiant matériel et l’heure du dernier point. Un trou dans le graphique demande une vérification de la collecte. |
| **Où la file s’allonge-t-elle ?** | Tableaux 08 et 00, puis [requêtes par pod](#suivre-une-carte-sur-deux-nœuds) | Repérez le modèle concerné puis comparez les demandes en attente et l’activité de la carte pour le même pod. Un **pod** est ici l’unité Kubernetes qui exécute une copie du modèle. |
| **Que peut-on faire tout de suite ?** | Tableau de décision ci-dessous | Choisissez une action réversible, sa limite et un test de reprise. Notez l’heure avant de la réaliser. |

Si le service est indisponible ou si la carte signale une erreur mémoire non corrigée, **prévenez immédiatement la personne qui gère la plateforme**. Les durées de maintien des alertes servent à filtrer les signaux. Vous pouvez intervenir dès que l’impact est établi.

## Choisir une première action

| Situation | Première décision | Comment vérifier son effet |
|---|---|---|
| Activité à 100 %, aucune file, réponses à temps | Conserver la configuration. Les [600 envois du chat 1,5B](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) respectent les délais malgré [100 % d’activité moyenne](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) sur la période serveur. | Vérifier les délais quand la charge varie. Les fenêtres client et serveur diffèrent. |
| Les demandes en attente augmentent, le débit servi plafonne | Réduire d’abord la charge de test concurrente que vous contrôlez. Chercher si un lot monopolise le service. [Examiner le cache et les préemptions](../runbooks/LabKVCacheSaturated.md). | Vérifier que la file se vide et que les réponses reviennent à temps. Rejouer progressivement la charge cible pour distinguer soulagement temporaire et capacité retrouvée. |
| Une carte travaille peu malgré une file sur **son** pod | Vérifier la progression du moteur, son CPU et ses journaux. [Contrôler l’association entre pod et carte](../runbooks/LabGPULowUtilWithQueue.md). | Sous des envois effectifs, le débit reprend et la file diminue. Une file vide après l’arrêt du trafic ne suffit pas. |
| Une carte est visible côté NVIDIA ou Kubernetes seulement | [Comparer les inventaires](../runbooks/LabGPUMissing.md). Contrôler le pilote, le composant qui déclare les GPU et l’exporteur de mesures sur ce nœud. | Les mêmes nœuds attendus réapparaissent dans les deux sources, avec des points récents. |
| Les deux sources comptent une carte, le lab en attend deux | Vérifier la capacité déclarée et [chercher le nœud absent](../runbooks/LabGPUInventoryIncomplete.md). | Confronter les deux inventaires au nombre de T4 prévu. Vérifier ensuite les copies du modèle. |
| Le pilote signale un [XID](../runbooks/LabGPUXidError.md) ou une [erreur mémoire double](../runbooks/LabGPUEccUncorrectable.md) | Conserver l’heure, l’identité de la carte et les journaux. Vérifier une éventuelle simulation. Éviter de lui confier un nouvel essai avant avis de la plateforme. | Demander la validation de la carte ou de sa remplaçante, puis contrôler le modèle et des réponses réelles. Un voyant revenu au vert ne clôt pas le diagnostic. |

**Avant de déplacer du trafic**, vérifiez qu’une autre copie est prête et qu’elle peut absorber les demandes supplémentaires. Avec une seule T4, ou deux T4 dont une seule sert le chat, retirer le dernier pod disponible peut interrompre complètement le service. Si une action augmente les erreurs ou la file, revenez au réglage précédent quand il est sûr et consignez ce qui s’est produit.

<details>
<summary>J’ai le nom d’une alerte · Retrouver les 12 fiches GPU</summary>

Le niveau `critical` concerne ici un XID ou une erreur mémoire double. Le niveau `warning` invite à vérifier une anomalie. La gravité pour les utilisateurs dépend aussi du nombre de copies encore capables de répondre et du travail en attente.

| Famille | Fiches | Confusion à éviter |
|---|---|---|
| Présence | [LabGPUMissing](../runbooks/LabGPUMissing.md) · [LabGPUInventoryIncomplete](../runbooks/LabGPUInventoryIncomplete.md) | Deux inventaires peuvent être d’accord et manquer la même carte. |
| Pilote et liaison | [LabGPUXidError](../runbooks/LabGPUXidError.md) · [LabGPUPcieReplays](../runbooks/LabGPUPcieReplays.md) | Un code encore visible peut être ancien. Une retransmission seule ne suffit pas à dater une panne. |
| Mémoire | [LabGPUMemoryHigh](../runbooks/LabGPUMemoryHigh.md) · [LabGPUEccUncorrectable](../runbooks/LabGPUEccUncorrectable.md) · [LabGPUPageRetirementPending](../runbooks/LabGPUPageRetirementPending.md) | Une mémoire très occupée, une erreur non corrigée et une zone à retirer appellent trois interventions différentes. |
| Température et fréquence | [LabGPUTemperatureHigh](../runbooks/LabGPUTemperatureHigh.md) · [LabGPUThermalMarginLow](../runbooks/LabGPUThermalMarginLow.md) · [LabGPUThrottling](../runbooks/LabGPUThrottling.md) | Une carte peut réduire sa fréquence pour respecter sa limite de puissance tout en gardant une bonne marge thermique. |
| Charge et coût | [LabGPULowUtilWithQueue](../runbooks/LabGPULowUtilWithQueue.md) · [LabGPUIdleCost](../runbooks/LabGPUIdleCost.md) | Une carte sans activité peut être réservée à un service, ou bloquée alors que des demandes attendent. Vérifiez la file et le propriétaire avant tout arrêt. |

</details>

## Suivre une carte sur deux nœuds

Le numéro `gpu="0"` est local à la machine. Sur deux nœuds, les deux cartes peuvent porter ce numéro. L’**UUID** est l’identifiant de la carte. Le **hostname** désigne son nœud. Le nom du pod peut changer après un redémarrage.

Dans la [capture brute de DCGM](../../results/session-gpu-2026-11-17/prometheus/dcgm-exporter-raw.prom), cherchez `DCGM_FI_DEV_GPU_TEMP{`. Vous trouverez le nom d’un pod Qwen. Dans la [dernière alerte XID](../../results/session-gpu-2026-11-17/prometheus/alerts-final.json), vous trouverez le même UUID associé au pod de l’exporteur. Limiter la recherche au seul namespace `inference` ferait perdre le second signal.

<details>
<summary>Sur un lab déjà allumé · Contrôles en lecture seule</summary>

Vérifiez d’abord [le contexte Kubernetes](../RUNBOOK.md#préparation). Utilisez ces commandes pour relier chaque copie au nœud qui l’héberge.

```bash
kubectl config current-context
bash lab.sh status
bash lab.sh ready
kubectl -n inference get pods -l kserve.io/component=workload -o wide
kubectl -n gpu-operator get pods -o wide
```

Le tableau 07 montre la santé, le 08 montre l’efficacité. Ouvrez-les avec [les accès du lab](03-dashboards.md). Dans Prometheus, exécutez les requêtes **une par une** sur la même période. Le langage des requêtes s’appelle **PromQL**.

**1. La collecte fonctionne-t-elle ?**

```promql
up{job="nvidia-dcgm-exporter"}
```

Une valeur de 1 indique une lecture réussie. À 0, la cible existe mais sa lecture a échoué. Sans ligne, vérifiez la découverte du service et les filtres. Un exporteur peut répondre sans fournir toutes les mesures.

**2. Quelles cartes voit-on, et depuis combien de secondes ?**

```promql
time() - max by (hostname, gpu, UUID) (timestamp(DCGM_FI_DEV_GPU_TEMP))
```

Comparez l’âge de chaque point à la cadence de collecte. Si une carte n’apparaît plus, revenez sur la période précédente et vérifiez quel nœud manque dans la liste actuelle.

```promql
max by (node) (kube_node_status_allocatable{resource="nvidia_com_gpu"})
```

Les valeurs allouables incluent les cartes déjà réservées. Deux GPU allouables ne signifient donc pas deux GPU libres. Sur le scénario de partage, Kubernetes peut annoncer plusieurs parts pour une seule carte.

**3. La carte et la file concernent-elles la même copie ?**

```promql
max by (hostname, gpu, UUID, namespace, pod) (DCGM_FI_DEV_GPU_UTIL)
```

```promql
max by (namespace, pod, model_name) (vllm:num_requests_waiting{namespace="inference"})
```

Comparez les étiquettes `namespace` et `pod`. Si le pod du modèle n’apparaît pas sur la première mesure, vous ne pouvez pas attribuer cette file à la carte avec ces deux séries. Vérifiez le placement Kubernetes et les étiquettes de l’exporteur avant toute conclusion.

**4. Les deux copies servent-elles des requêtes ?**

```promql
sum by (pod, model_name) (rate(vllm:request_success_total{namespace="inference"}[5m]))
```

Le résultat est un débit de succès par seconde sur cinq minutes. Confrontez-le au nombre de demandes envoyées et aux choix de routage. Un débit nul peut refléter un trafic concentré sur l’autre copie. Une série absente peut aussi manquer de points pour calculer le débit. [Examiner le routage sur deux T4](../formation/tp-llmd-2t4.md).

Si la séance est terminée et que personne n’utilise le lab, sauvegardez les résultats avant la [pause du cluster](../RUNBOOK.md#cycle-de-vie-coût). Vérifiez ensuite que l’état Azure est `Stopped`.

</details>

## Enquête sur le code 79

Un **XID** est un code d’erreur du pilote NVIDIA. Le 17 novembre 2026, le lab a volontairement [injecté le code 79](../../results/session-gpu-2026-11-17/dcgm/s9-injection.txt) dans DCGM. La carte est restée connectée. Le test permet d’étudier la surveillance sans reproduire une panne physique.

Dans le [CSV de la séance](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv), lisez les lignes 1064 à 1070 en comptant l’en-tête. Le dernier compteur regroupe les alertes GPU en cours de déclenchement.

| Heure UTC | Activité GPU | Requêtes en cours dans vLLM | XID | Alertes GPU actives |
|---|---:|---:|---:|---:|
| 17:25:30 | 0 % | 0 | 79 | 1 |
| 17:26:00 | 0 % | mesure absente | 79 | 0 |
| 17:26:30 | 97 % | mesure absente | 79 | 0 |
| 17:27:00 | 100 % | mesure absente | 79 | 1 |

**À vous.** À 17 h 26 min 30 s, peut-on annoncer que le chat fonctionne à nouveau ? Que faudrait-il vérifier ?

<details>
<summary>Corrigé · Distinguer une carte active d’un service rétabli</summary>

La carte effectue des calculs. Le code 79 reste visible. L’absence de mesures vLLM laisse le sort des requêtes inconnu. Le compteur d’alertes GPU reste à zéro pendant quatre relevés de 15 secondes, puis revient à un. Vérifiez le scénario actif, la présence du modèle, la collecte et les réponses du client.

Une alerte Prometheus reste en attente (`pending`) tant que la condition n’a pas tenu toute la durée prévue. Elle passe ensuite à l’état actif (`firing`). Si le nom du pod fait partie de son identité, un changement de pod peut faire repartir l’attente à zéro. L’[état final](../../results/session-gpu-2026-11-17/prometheus/alerts-final.json) indique `activeAt` à 17:25:48 UTC. Ces éléments sont compatibles avec un changement d’étiquettes, sans prouver à eux seuls la cause de la coupure.

La règle révisée regroupe le XID par nœud, numéro, UUID et code d’erreur. Le [test simulé](../../tests/promtool/gpu/astreinte.yml) vérifie que le changement de pod seul ne coupe plus la minute de maintien. Une disparition de la mesure elle-même reste une interruption à examiner.

</details>

## Quand annoncer la reprise ?

Un service peut répondre de nouveau en **mode dégradé** avec une seule copie disponible. Dans ce cas, indiquez la capacité manquante. Avant de clore l’incident, vérifiez les trois points suivants.

1. **Mesures fiables.** Les cibles répondent et les séries progressent. L’identité de la carte est connue. Toute alerte matérielle a été examinée.
2. **Capacité prévue.** Les nœuds et réplicas attendus sont prêts. Sur un lab déjà allumé, `bash lab.sh smoke` envoie de vraies requêtes de vérification. Il ne valide pas à lui seul la capacité sous charge.
3. **Utilisateurs servis.** Sur une période et une charge comparables à celles d’avant l’incident, comptez les succès, les réponses à temps et les erreurs. Vérifiez que la file diminue puis reste maîtrisée. Une période sans trafic laisse la reprise à confirmer.

**Exemple de relève à partir des mesures du lab**

> Sur le [test direct du 7B à 2,5 req/s](07-resultats-seance.md#5-escalier-de-charge), les 450 envois ont abouti, dont 33 dans les deux délais du chat, échauffement inclus. La file moyenne de 38 requêtes sur la fenêtre serveur suggère une surcharge. Je réduirais la charge du test et vérifierais la file, puis les deux délais au même débit. La reprise reste à confirmer.

À votre tour, remplissez ces quatre lignes dans le [carnet](../formation/CARNET.md#astreinte-gpu).

| À transmettre | Ce que le collègue doit pouvoir retrouver |
|---|---|
| Impact | Heure UTC, usage, modèle, envois affectés sur le total, durée de mesure. |
| Preuves | Nœud, carte, pod, mesures présentes et absentes, liens vers les données. |
| Décision | Hypothèse, action entreprise ou proposée, effet attendu, condition de retour en arrière. |
| Suite | Service dégradé ou rétabli, capacité restante, prochain contrôle et personne prévenue. |

## Vérifier les alertes hors ligne

Pour aller plus loin, depuis la racine du dépôt sous Linux ou WSL avec Python 3, PyYAML, Helm et `promtool`, exécutez le [test des règles GPU](../../tests/test_astreinte_gpu.py).

```bash
python3 -B tests/test_astreinte_gpu.py -v
```

Le test fabrique les règles localement pour plusieurs configurations. Il joue [neuf scénarios](../../tests/promtool/gpu/astreinte.yml) sur deux T4 simulées, dont le retour d’une carte et la disparition simultanée des deux inventaires. Si vous lisez `skipped`, vérifiez les outils installés. Ces essais ne testent ni une panne matérielle ni la livraison d’une notification par Alertmanager.

[Rejouer les quatre incidents](astreinte.html) · [Retrouver les seuils et les fiches](02-kpi.md) · [Lire les résultats sur GPU](07-resultats-seance.md)
