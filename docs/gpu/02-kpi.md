# 02 · Choisir un indicateur pour décider

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Glossaire](../sre/GLOSSAIRE.md)

Vous étudiez **431 envois** d’un traitement par lot. Chaque réponse doit arriver en **300 secondes** au plus. Sur les réponses réussies, le 95ᵉ percentile vaut **293 secondes**. Autrement dit, environ 95 % des réponses réussies ont pris au plus 293 secondes. Peut-on annoncer que le lot a respecté le délai ?

Ouvrez le [résultat du lot 7B du 17 novembre 2026](../../results/2026-11-17-baseline-7b-batch-class/goodput.json). Le programme client retient les requêtes envoyées pendant les 300 dernières secondes d’envoi. Pour ce travail en arrière-plan, seul le délai de la réponse complète compte. Vous pouvez refaire le calcul en quatre étapes.

| Étape | Champ du fichier | Résultat |
|---|---|---:|
| Comptez les envois | `requests` | 431 |
| Retirez les échecs | `errors` | 431 − 238 = 193 succès |
| Retirez les réponses arrivées après 300 s | `bad_e2e` | 193 − 2 = 191 réponses conformes |
| Rapportez les réponses conformes à tous les envois | `good_ratio` | **191 ÷ 431 = 44,3 %** |

Le percentile laissait de côté les 238 échecs. **Moins de la moitié des envois ont donné une réponse à temps.** Ce constat porte sur l’essai. Les [objectifs de service du lab](../sre/SLO.md), appelés **SLO**, évaluent séparément la disponibilité et les délais sur 30 jours.

## 1. Quelle décision voulez-vous prendre ?

Un **KPI** (*Key Performance Indicator*) est un indicateur choisi pour prendre une décision. Ici, avant d’envisager une carte supplémentaire, cherchez si la carte a signalé un défaut et si les requêtes s’accumulent.

| Votre question | Première vérification | Section |
|---|---|---|
| Le GPU a-t-il signalé un défaut ? | Température, motif de ralentissement et erreurs | [2 · Santé](#2-santé) |
| Le service suit-il le rythme des envois ? | File d’attente, délais et réponses conformes par seconde | [3 · Utilisation et saturation](#3-utilisation-et-saturation) |
| Combien de texte la carte produit-elle par joule ? | Tokens de sortie et énergie sur la même période | [4 · Efficacité](#4-efficacité) |
| Payons-nous une carte réservée mais inactive ? | Réservations et activité de chaque carte | [5 · Capacité et allocation](#5-capacité-et-allocation) |

Pour suivre le lot 7B, lisez les sections 2 et 3, puis tentez [l’exercice](#8-exercice). Les formules et les conditions d’alerte sont regroupées dans les volets dépliables.

<details>
<summary>Voir l’arbre des indicateurs et retrouver leur définition dans le dépôt</summary>

```mermaid
flowchart TD
  A["Le service répond-il dans les délais ?"]
  A --> S["Santé de la carte"]
  A --> U["Utilisation et saturation"]
  A --> E["Efficacité"]
  A --> C["Capacité et allocation"]
  S --> S1["Marge thermique et bridage"]
  S --> S2["Erreurs de mémoire, XID et liaison PCIe"]
  S --> S3["GPU annoncés et visibles"]
  U --> U1["Calcul et activité mémoire"]
  U --> U2["File, cache KV et préemptions"]
  U --> U3["Réponses conformes par seconde"]
  E --> E1["Tokens par seconde et par GPU"]
  E --> E2["Tokens par joule et énergie par requête"]
  E --> E3["Utilisation estimée du calcul et de la bande passante"]
  E --> E4["Coût par million de tokens"]
  C --> C1["GPU présents, allouables, alloués et utilisés"]
  C --> C2["Coût des GPU alloués mais inactifs"]
```

Prometheus conserve les mesures et évalue des [règles](../../gitops/observability/config/templates/rules.yaml). Une règle d’enregistrement calcule une série de valeurs, par exemple `lab:gpu_visible`. Une règle d’alerte signale une condition, par exemple `LabGPUMissing`. Le dépôt fixe des [seuils de départ](../../gitops/observability/config/values.yaml) que les scénarios peuvent adapter.

Les 14 règles du groupe `lab.gpu_health` complètent les règles existantes sur la charge, les ressources et le coût. La [séance GPU](07-resultats-seance.md) documente les observations du 17 novembre. La présence d’une règle dans le dépôt ne signifie pas que l’incident correspondant s’est produit.

</details>

## 2. Santé

Le [relevé serveur du lot 7B](../../results/2026-11-17-baseline-7b-batch-class/server_window.json) indique **69 °C en moyenne** pendant 270 secondes. La limite de fonctionnement de ce T4 est de 85 °C. La **marge thermique** moyenne est donc de **85 − 69 = 16 °C**. Il faudrait la température la plus élevée pour connaître la plus petite marge.

Le relevé ne contient ni le motif d’un éventuel ralentissement ni les codes d’erreur du pilote, appelés **XID**. Vous ne pouvez donc pas attribuer les échecs à une surchauffe ou écarter un défaut matériel avec ce seul fichier.

**Pour vérifier une alerte**, commencez par vous assurer que les mesures de la carte arrivent bien. DCGM est l’outil NVIDIA chargé de les recueillir. Si sa série XID est absente, le [tableau de santé](03-dashboards.md) peut afficher zéro. Vérifiez aussi la présence de la température pour la même carte.

<details>
<summary>Quand les alertes de santé se déclenchent-elles ?</summary>

Les seuils ci-dessous sont ceux du lab. « Pendant 5 min » signifie que la condition doit rester vraie à chaque évaluation pendant cette durée. Une moyenne sur cinq minutes répond à une autre question. Les liens mènent aux fiches de diagnostic.

| Signal | Condition de la règle | Alerte |
|---|---|---|
| Marge thermique | `lab:gpu_thermal_headroom_celsius` = 85 °C − température. Marge **< 5 °C** pendant 5 min | [LabGPUThermalMarginLow](../runbooks/LabGPUThermalMarginLow.md) |
| Température | `DCGM_FI_DEV_GPU_TEMP` **> 85 °C** pendant 5 min | [LabGPUTemperatureHigh](../runbooks/LabGPUTemperatureHigh.md) |
| Ralentissement matériel ou thermique | `lab:gpu_throttle_hw_slowdown` = 1 pendant 5 min. La règle détecte les bits `0x8`, `0x20`, `0x40` ou `0x80` du pilote | [LabGPUThrottling](../runbooks/LabGPUThrottling.md) |
| Erreur mémoire double non corrigée | `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` > 0, sans délai de maintien | [LabGPUEccUncorrectable](../runbooks/LabGPUEccUncorrectable.md), critique |
| Page mémoire à retirer | `DCGM_FI_DEV_RETIRED_PENDING` = 1 pendant 5 min | [LabGPUPageRetirementPending](../runbooks/LabGPUPageRetirementPending.md) |
| Dernier code XID | `DCGM_FI_DEV_XID_ERRORS` > 0 pendant 1 min. Datez l’événement dans le journal du noyau et consultez la [table XID](04-diagnostic-et-optimisation.md) | [LabGPUXidError](../runbooks/LabGPUXidError.md), critique |
| Retransmissions sur le lien entre la carte et la machine | Hausse de `DCGM_FI_DEV_PCIE_REPLAY_COUNTER` sur les 10 dernières minutes, sans délai de maintien | [LabGPUPcieReplays](../runbooks/LabGPUPcieReplays.md) |
| Écart de présence | Pendant 10 min, Kubernetes et DCGM indiquent des nombres différents de GPU. La valeur de l’alerte donne la taille de l’écart. | [LabGPUMissing](../runbooks/LabGPUMissing.md) |
| Inventaires incomplets | Pendant 10 min, les deux totaux sont égaux mais inférieurs au nombre de T4 prévu. | [LabGPUInventoryIncomplete](../runbooks/LabGPUInventoryIncomplete.md) |
| File et faible activité | Pendant 10 min, la carte reste sous 20 % d’activité et des requêtes attendent sur le même pod vLLM. | [LabGPULowUtilWithQueue](../runbooks/LabGPULowUtilWithQueue.md) |
| Mémoire utilisée | La mémoire utilisée divisée par la somme utilisée + libre dépasse 95 % pendant 5 min. | [LabGPUMemoryHigh](../runbooks/LabGPUMemoryHigh.md) |
| Inactivité | La moyenne sur les 30 dernières minutes reste sous 1 % pendant 30 min. Ces durées sont ramenées à 5 min dans le scénario de santé GPU. | [LabGPUIdleCost](../runbooks/LabGPUIdleCost.md) |

**Exemple sur deux T4.** Si Kubernetes annonce deux cartes et que DCGM en voit une, l’écart vaut 1. Si les deux sources en voient une, l’écart vaut 0 mais une carte attendue manque encore. Les deux règles comparent les nombres toutes les fois où le lab Azure prévoit des GPU exclusifs. Elles sont désactivées sur kind, à zéro nœud GPU et dans `gpu-sharing`, où une carte pourrait représenter plusieurs parts. Une mesure absente vaut zéro pour cette comparaison. [Retrouver les cartes une par une](ASTREINTE.md#suivre-une-carte-sur-deux-nœuds).

La règle de faible activité relie les mesures par `namespace` et `pod`. Elle ne peut pas attribuer une file à une carte si l’une des étiquettes manque. Pour les XID, l’alerte suit la carte et son code, même quand le pod change. Les [tests du lab](../../tests/promtool/gpu/astreinte.yml) montrent ces deux situations.

**Puissance et fréquence.** `lab:gpu_power_headroom_watts` soustrait la puissance mesurée de **70 W**, même quand la carte est réglée à 60 W. La marge peut devenir négative lors d’une pointe. Vérifiez la limite appliquée et la valeur de `lab:gpu_throttle_sw_power_cap`. Cette dernière vaut 1 quand le plafond logiciel réduit la fréquence (bit `0x4`). Ce phénomène courant sous charge ne déclenche pas `LabGPUThrottling`.

`lab:gpu_clock_ratio` divise la fréquence de calcul par le maximum de 1 590 MHz. Pour identifier la cause d’une fréquence basse, reportez-vous au [décodage du pilote, chapitre 01, §3](01-signaux-du-gpu.md).

</details>

<details>
<summary>Comment ces contrôles se comparent-ils à ceux du service Kubernetes d’Azure ?</summary>

Dans ce lab Azure Kubernetes Service (**AKS**), le GPU Operator de NVIDIA gère le pilote. D’après la [source Microsoft recensée au §3](SOURCES.md), les contrôles GPU du *Node Problem Detector* (NPD) ne couvrent pas les groupes de machines créés avec `--gpu-driver none`. Les contrôles Prometheus du lab couvrent une partie des mêmes risques avec d’autres données.

| Contrôle AKS | Ce que le lab vérifie |
|---|---|
| `GPUMissing` | `LabGPUMissing` compare deux totaux. Un écart peut provenir de la collecte. Vérifiez les cartes une par une. |
| `GPUXIDErrors` | `LabGPUXidError` lit le dernier code chez DCGM. Le journal du noyau donne les événements datés. |
| `GPUClockThrottling` | `LabGPUThrottling` retient les quatre motifs matériels ou thermiques et exclut le plafond logiciel seul. |
| `GPUECCError` | Le T4 utilise le retrait de pages. Deux alertes suivent les erreurs doubles et le retrait en attente. |
| `UnhealthyNvidiaDevicePlugin` | Le tableau 07 présente les processus du GPU Operator par nœud. Le lab n’a pas d’alerte dédiée au composant qui déclare les GPU à Kubernetes. |
| `UnhealthyNvidiaDCGMServices` | [LabScrapeTargetMissing](../runbooks/LabScrapeTargetMissing.md) surveille la disparition des séries `up`, dont celles de DCGM. Une cible encore référencée avec `up = 0` échappe à ce test d’absence. |

Les contrôles NVLink, InfiniBand et licence GRID sortent du cadre de cette machine à un seul T4. Les alertes du lab signalent un problème. Un opérateur décide de l’intervention.

</details>

## 3. Utilisation et saturation

L’**utilisation** indique à quelle fréquence le GPU travaille. La **saturation** se manifeste quand le travail à traiter s’accumule. La méthode **USE** propose de vérifier l’utilisation, la saturation et les erreurs pour chaque ressource.

Reprenez le [même relevé serveur](../../results/2026-11-17-baseline-7b-batch-class/server_window.json). Le serveur vLLM réserve de la mémoire, le **cache KV**, pour conserver les calculs des requêtes en cours.

| Signal | Valeur | Ce que vous pouvez en déduire |
|---|---:|---|
| `gpu_util` | 100 % | La carte travaille pendant toutes les périodes observées. |
| `running` | 153 en moyenne | De nombreuses requêtes avancent en parallèle. |
| `waiting` | 93 en moyenne | D’autres requêtes attendent leur tour. |
| `kv_usage` | 99,9 % au maximum | Le cache s’est presque rempli au moins une fois. |

Le client a obtenu 191 réponses conformes pour les envois des 300 dernières secondes. Son **débit utile**, ou *goodput*, vaut **191 ÷ 300 ≈ 0,637 requête conforme par seconde** sur cet unique GPU. Le banc en demandait 2,5 par seconde.

Le [premier diagnostic](PREMIER-DIAGNOSTIC.md) mentionne aussi 2,5 requêtes par seconde. Il s’agit d’un autre essai, avec des questions de chat envoyées directement à vLLM. Ici, le [profil de lot passe par la passerelle LiteLLM](../../results/2026-11-17-baseline-7b-batch-class/meta.json). Le contenu des requêtes, leur trajet et la durée de mesure diffèrent.

**Décision pour ce lot.** La file, le pic de cache et les échecs justifient un nouvel essai à débit réduit. Gardez le même profil et comparez la file, les délais et le débit utile. Les fenêtres du serveur (270 s) et du client (300 s d’envoi) diffèrent. On ignore si chaque échec coïncide avec le pic du cache.

<details>
<summary>Relier le diagnostic aux règles de file, de mémoire et de calcul</summary>

| Indicateur | Condition ou interprétation |
|---|---|
| Requêtes en attente | [LabRequestsWaiting](../runbooks/LabRequestsWaiting.md) surveille `lab:requests_waiting` > 4 pendant 5 min. |
| Cache KV | [LabKVCacheSaturated](../runbooks/LabKVCacheSaturated.md) surveille `lab:kv_cache_usage:max` > 0,90 pendant 5 min. |
| Préemptions | vLLM peut interrompre des requêtes pour libérer des ressources. [LabPreemptions](../runbooks/LabPreemptions.md) surveille `lab:preemptions:rate5m` > 0,1 par seconde pendant 5 min. |
| Calcul | `DCGM_FI_PROF_SM_ACTIVE` mesure l’activité moyenne des unités de calcul. `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE` suit les unités de multiplication de matrices. Une activité élevée peut coexister avec une file vide. |
| Mémoire | `lab:gpu_dram_active_vs_practical_max` divise `DRAM_ACTIVE` par le repère pratique de 0,8. Ce rapport décrit la fréquence des transferts, sans indiquer le volume de données transféré. |
| Lecture du texte d’entrée | Le [tableau 08](../../gitops/observability/config/dashboards/Lab/lab-gpu-efficiency.json) divise le temps cumulé de lecture des entrées (*prefill*) par la somme des temps de lecture et de génération (*décodage*). Il s’agit du temps des requêtes, qui peuvent avancer en parallèle. |

Une moyenne ou un maximum sur 270 s ne prouve pas qu’un seuil a été franchi sans interruption pendant 5 min. Pour établir qu’une alerte s’est déclenchée, vérifiez l’historique de ses états.

</details>

## 4. Efficacité

Le modèle produit le texte par petits morceaux, les **tokens**. Pour mesurer son rendement énergétique, comptez les tokens de sortie et les joules consommés par le GPU **pendant la même période**. Si vous obtenez 1 000 tokens pour 250 joules, le rendement est de **4 tokens par joule**.

Dans le lab, la règle `lab:tokens_per_joule` compare la production et la consommation d’énergie sur les **mêmes cinq minutes**. Elle compte les tokens produits par le serveur, y compris ceux des réponses qui dépassent le délai.

### Pourquoi les valeurs de la figure sont-elles indicatives ?

Le [graphique des huit essais](../../tests/gen_gpu_charts.py) combine des débits côté client et une puissance côté GPU mesurés sur des durées différentes. Pour le lot 1,5B, [933,4 tokens/s](../../results/2026-11-17-small-fp16-batch-class/goodput.json) divisés par [59,83 W](../../results/2026-11-17-small-fp16-batch-class/server_window.json) donnent **15,6 tokens/J**. En chat, le même calcul donne **4,2 tokens/J**. Pour quantifier l’écart, il faudrait refaire la mesure avec des périodes alignées et répéter les essais.

![Rendements indicatifs de huit essais. À gauche, seuls les tokens de sortie sont comptés. À droite, les textes d’entrée sont inclus.](img/energie-par-token.svg)

Lisez la ligne **RAG 1,5B**. Le banc simule des questions sur de longs documents et demande des réponses courtes. Le rapport passe de 0,34 à 22,6 quand on compte aussi les tokens d’entrée. La carte et l’essai sont les mêmes. Seule la définition du travail compté change.

<details>
<summary>Vérifier les huit rapports et retrouver les trois fenêtres de mesure</summary>

| Fichier | Ce que le graphique utilise |
|---|---|
| `goodput.json` | Débit de sortie brut `raw_tok_s`, calculé sur les requêtes des 300 dernières secondes d’envoi, ou 600 s pour le RAG 7B. |
| `summary_lifecycle_metrics.json` | Débit d’entrée des requêtes réussies sur l’essai complet, échauffement inclus. |
| `server_window.json` | Puissance moyenne du GPU sur 270 s, ou 570 s pour le RAG 7B. |

Les débits en req/s sont les consignes données au banc. Chaque ligne représente un seul essai. Les [relevés serveur du chapitre 01, §4](01-signaux-du-gpu.md) et les [résultats du client](../sre/SLO.md) permettent de retrouver les dossiers.

| Modèle et usage | Demande en req/s | Sortie en tokens/J | Entrée + sortie en tokens/J |
|---|---:|---:|---:|
| 1,5B · Lot | 7 | 15,6 | 46,2 |
| 1,5B · Chat | 2 | 4,2 | 11,8 |
| 7B · Lot | 2,5 | 2,2 | 8,3 |
| 7B · Chat | 1 | 2,0 | 5,6 |
| 7B · Conversation | 0,5 | 1,0 | 15,4 |
| 1,5B · Conversation | 0,5 | 1,0 | 15,5 |
| 1,5B · RAG | 0,5 | 0,34 | 22,6 |
| 7B · RAG | 0,1 | 0,07 | 5,3 |

Dans le lot 1,5B, le banc demandait 7 req/s. Les 1 112 envois conformes des 300 dernières secondes donnent un débit utile de **3,707 req/s**. Le [résumé complet](../../results/2026-11-17-small-fp16-batch-class/summary_lifecycle_metrics.json) compte 2 520 succès en 714,57 s, échauffement et dernières réponses compris, soit **3,53 req/s**. Voir [les quatre débits du lot](../sre/SLO.md#quatre-débits-pour-un-même-lot).

</details>

<details>
<summary>Retrouver les formules de débit, d’énergie, de coût et les estimations de vLLM</summary>

Les [règles Prometheus](../../gitops/observability/config/templates/rules.yaml) utilisent les compteurs du serveur et des GPU. Le [débit utile](../../tests/goodput.py) se calcule séparément à partir des envois du client et des délais de chaque classe.

| Règle | Formule et limites |
|---|---|
| `lab:tokens_per_second_per_gpu` | Débit de sortie du serveur sur 5 min divisé par le nombre de cartes distinctes publiant `GPU_UTIL`. |
| `lab:tokens_per_joule` | Débit de sortie sur 5 min divisé par le débit d’énergie en J/s sur les mêmes 5 min. La règle convertit les millijoules en joules. |
| `lab:gpu_kwh_per_million_tokens` | (1 000 000 ÷ tokens/J) ÷ 3 600 000. Le calcul exige un rendement strictement positif. |
| `lab:gpu_energy_per_request_joules` | Puissance instantanée des GPU divisée par le débit de succès sur 5 min. Cette estimation varie avec la charge et inclut la consommation entre les requêtes. |
| `lab:cost_per_million_tokens_usd` | Nombre de cartes distinctes publiant `GPU_UTIL` × tarif horaire × 1 000 000 ÷ (tokens de sortie/s × 3 600). Sans débit positif, le coût par million est indéfini. Le coût du nœud système reste à ajouter. |
| `lab:gpu_mbu` | Octets lus et écrits par seconde estimés par vLLM, divisés par 320 Go/s par GPU visible. Ce rapport estime l’utilisation de la bande passante mémoire. |
| `lab:gpu_mfu` | Opérations par seconde estimées par vLLM, divisées par 65 mille milliards d’opérations par seconde par GPU visible. Ce rapport estime l’utilisation de la capacité de calcul. |

Avant de comparer les coûts ou le rendement sur deux T4, vérifiez la collecte de **chaque** carte. Si une seule des deux publie son activité, le coût estimé peut être divisé par deux alors que les deux machines restent allumées. Pour éviter de compter plusieurs fois la même carte, les calculs de puissance et d’énergie retiennent une valeur par nœud, numéro et UUID. En cas de doublon, c’est le maximum des puissances ou des débits d’énergie observés.

Les deux dernières règles utilisent des débits sur cinq minutes. Elles nécessitent l’option `--enable-mfu-metrics` du scénario [gpu-health](../../gitops/scenarios/gpu-health.yaml). Le [décodage S4 du 7B AWQ](../../results/2026-11-17-gpu-health-decode-only-direct-s4/server_window.json) donne un MBU de **0,104** contre **0,69** par [calcul simplifié, chapitre 01, §5](01-signaux-du-gpu.md). L’écart demeure inexpliqué. Vérifiez aussi l’activité mémoire, le temps par token et la concurrence. Le MFU de 0,0017 n’a pas fait l’objet d’une validation indépendante.

</details>

## 5. Capacité et allocation

Le lab retient **0,526 $ par heure** pour une machine équipée d’un T4. Pendant la [mesure au repos, §3](07-resultats-seance.md), le modèle restait chargé et le GPU consommait 31 W sans trafic. À durée et nombre de machines identiques, réduire les watts ne change pas le tarif horaire retenu.

Pour comprendre ce que vous payez, distinguez quatre nombres.

| Indicateur | Question | Exemple avec un T4 réservé au repos |
|---|---|---:|
| Capacité | Combien de GPU les machines déclarent-elles ? | 1 |
| Allouables | Combien Kubernetes peut-il attribuer au total, réservations en cours comprises ? | 1 |
| Alloués | Combien les applications en cours d’exécution ont-elles réservés ? | 1 |
| Utilisés | Combien dépassent 5 % d’activité au moment de la mesure ? | 0 |

**Une réservation peut être volontaire.** Avant de libérer une carte, vérifiez quel service l’utilise et le délai nécessaire pour le remettre en route.

<details>
<summary>Pourquoi le coût d’inactivité peut-il apparaître sans alerte ?</summary>

`lab:gpu_capacity` et `lab:gpu_allocatable` retiennent une valeur par nœud puis additionnent les valeurs. `lab:gpu_allocated` additionne les demandes de GPU des conteneurs dont le pod est en cours d’exécution. `lab:gpu_used` compte les cartes dont l’activité dépasse 5 %. Les décomptes DCGM regroupent les séries par nœud, numéro local et UUID. Une même carte associée à deux pods compte ainsi une seule fois.

- `lab:gpu_allocated_idle` calcule le maximum entre zéro et la différence **alloués − utilisés**. Ce total ne dit pas quelle carte reste inactive.
- `lab:gpu_idle_cost_usd_per_hour` multiplie ce nombre par le [tarif du lab](../../gitops/observability/config/values.yaml). Pour une carte inactive, l’estimation vaut 0,526 $/h.
- [LabGPUIdleCost](../runbooks/LabGPUIdleCost.md) évalue **chaque série d’activité indépendamment des réservations**. Par défaut, la moyenne de `GPU_UTIL` sur les 30 dernières minutes doit rester sous 1 % pendant 30 min. Dans [gpu-health](../../gitops/scenarios/gpu-health.yaml), la moyenne porte sur 5 min et la condition doit rester vraie pendant 5 min. Ces durées peuvent se chevaucher.
- `lab:gpu_temp_spread_celsius` soustrait la température minimale de la maximale entre les cartes à un instant donné. Cette comparaison suppose plusieurs GPU sous charge comparable. Avec une seule carte visible, l’écart vaut aussi zéro.

Par exemple, une carte réservée qui reste à 3 % d’activité compte comme inactive pour le coût. Sa moyenne de 3 % reste au-dessus du seuil d’alerte. Voir le [test d’inactivité, §7](07-resultats-seance.md).

</details>

## 6. Valeurs de référence sur ce T4

Ces chiffres décrivent la machine du lab le 17 novembre 2026. Pour vérifier une autre carte, relevez ses propres limites.

<details>
<summary>Comparer le repos, les huit essais et la séance GPU</summary>

| Grandeur | Repos avec le modèle chargé | En charge | Repère |
|---|---:|---:|---|
| Puissance | 31 W | Moyennes de 42 à 69 W, pointe de 103 W | 70 W par défaut, réglable de 60 à 70 W |
| Fréquence de calcul | 585 MHz | Moyennes de 1 006 à 1 383 MHz dans les huit essais | 1 590 MHz au maximum |
| Température | 46 à 47 °C | Moyennes de 54 à 69 °C dans les huit essais | 85 °C en fonctionnement, 93 °C pour le ralentissement matériel, 96 °C pour l’arrêt |
| Activité des unités de calcul (`SM_ACTIVE`) | 0 | 0,48 à 0,97 dans les huit essais | Fraction du temps d’activité, moyennée sur les unités de calcul |
| Activité de la mémoire (`DRAM_ACTIVE`) | Proche de 0 | 0,05 à 0,70 | Repère pratique de 0,8 selon les [sources DCGM](SOURCES.md) |
| Rapport indicatif de sortie | Aucun trafic | 1,03 à 3,06 tokens/J sur les paliers du 7B | Durées différentes pour les tokens et la puissance |

Vous pouvez retrouver ces valeurs dans le [relevé du pilote](../../results/session-gpu-2026-11-17/nvidia-smi/q-par-section.txt), les [huit essais de classe](01-signaux-du-gpu.md) et les [résultats de la séance GPU, §2 à 6](07-resultats-seance.md).

</details>

## 7. Trois questions avant de comparer deux chiffres

1. **Quelles requêtes a-t-on comptées ?** Dans le lot 7B, le délai au 95ᵉ percentile ne couvre que les 193 succès sur 431 envois.
2. **Sur quelle période ?** Dans `server_window.json`, `temp_c_max`, lorsqu’il existe, est une moyenne temporelle des températures maximales entre les cartes. Cherchez le pic sur la série brute du GPU concerné.
3. **Qu’est-ce qui a changé entre les essais ?** Gardez le modèle, le trajet des requêtes, le profil et les durées comparables. Le [module de mesure](../formation/01-mesurer-sans-se-tromper.md) détaille les contrôles.

## 8. Exercice

Dans le lot 7B, vous connaissez le pic du cache KV (99,9 % sur 270 s), les 191 réponses conformes et le délai prévu de 300 s par requête.

1. Pouvez-vous affirmer que l’alerte de saturation du cache s’est déclenchée ?
2. Un collègue propose de diviser 191 par 270 pour obtenir le débit utile du client. Quel chiffre retiendriez-vous ?

<details>
<summary>Voir le corrigé</summary>

1. Le [relevé serveur](../../results/2026-11-17-baseline-7b-batch-class/server_window.json) donne un maximum. La règle exige un cache au-dessus de 90 % pendant 5 min consécutives. Pour connaître l’état de l’alerte, il faut son historique.
2. Le [fichier client](../../results/2026-11-17-baseline-7b-batch-class/goodput.json) indique `window_s = 300`. Les 191 réponses correspondent aux requêtes envoyées pendant cette fenêtre. **191 ÷ 300 ≈ 0,637 requête conforme/s**. Le délai autorisé par requête vaut lui aussi 300 s dans ce profil. Cette égalité est une coïncidence.

</details>

**Suite** · [03 · Lire les tableaux de bord GPU](03-dashboards.md)
