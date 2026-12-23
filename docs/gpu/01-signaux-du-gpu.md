# 01 · Que signifie « GPU à 100 % » ?

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Glossaire](../sre/GLOSSAIRE.md)

Vous surveillez une carte de calcul NVIDIA T4, le **GPU** du lab. Le 17 novembre 2026, le lab a testé le même modèle de langage dans deux situations. Son nom, Qwen2.5-1,5B, indique qu’il utilise environ 1,5 milliard de paramètres. Dans quel essai voyez-vous une file d’attente ?

| Usage | Temps où le GPU travaille (`GPU_UTIL`) | Requêtes en attente en moyenne |
|---|---:|---:|
| [Chat, réponses en direct](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) | 100 % | 0 |
| [Lot, traitement en arrière-plan](../../results/2026-11-17-small-fp16-batch-class/server_window.json) | 83 % | 89 |

**La file se forme pendant le traitement par lot.** Les deux colonnes donnent des moyennes sur 270 secondes. À 100 %, le GPU a toujours un calcul en cours pendant les périodes observées. Ce chiffre ne vous indique ni le nombre de requêtes traitées ni la place disponible pour en accepter d’autres.

Pour une première lecture, suivez ces deux essais jusqu’à la section 4, puis essayez [l’exercice](#8-exercice). Les détails techniques se déplient à la demande.

## 1. D’où viennent les chiffres ?

Ouvrez le [relevé du lot](../../results/2026-11-17-small-fp16-batch-class/server_window.json). Vous pouvez le lire comme une liste de mesures. Le point y sert de virgule décimale.

| Champ du fichier | Ce que vous apprenez |
|---|---|
| `window_s = 270` | Le relevé résume 4 min 30 s. C’est la **fenêtre de mesure**. |
| `gpu_util = 83.3333` | Pendant environ 83 % du temps, le GPU exécutait au moins un calcul. |
| `running = 199.5556` | Le serveur de modèle, **vLLM**, traitait en moyenne près de 200 requêtes à la fois. |
| `waiting = 89.4444` | En moyenne, 89 autres requêtes attendaient leur tour. |

Le GPU renseigne sur son activité. vLLM compte les requêtes. **Prometheus** recueille ces mesures dans le temps. Pour savoir quand le texte apparaît à l’écran, regardez aussi les délais mesurés par le **client**, le programme qui envoie les requêtes.

<details>
<summary>Comment les mesures du GPU arrivent-elles dans le fichier ?</summary>

1. Le pilote NVIDIA donne accès aux mesures par la bibliothèque NVML. La commande `nvidia-smi` permet de consulter directement l’état de la carte.
2. **DCGM**, l’outil de suivi des GPU de NVIDIA, collecte des mesures plus fines. Son moteur, `hostengine`, échantillonne les compteurs de profilage une fois par seconde par défaut. Ces compteurs nécessitent des droits d’administration et peuvent entrer en conflit avec les outils Nsight.
3. `dcgm-exporter` publie les mesures sur le port 9400. Pendant la séance GPU, Prometheus les a relevées toutes les 15 secondes. Il peut donc manquer une pointe brève. Les [noms des champs de la version 4.8.4](../../tests/fixtures/dcgm-exporter-4.8.4-fields.txt) varient selon la version. Vérifiez aussi que le champ est effectivement publié.
4. Le [script de lecture](../../tests/run_window.py) interroge Prometheus et produit `server_window.json`. La fenêtre se termine 15 secondes avant l’heure inscrite dans `meta.json` après l’essai. Pour 300 s d’envoi prévues, le script retient 270 s. Il estime donc la période de charge à partir de la fin de l’essai.

Voir les [sources de la collecte](SOURCES.md) et les [séries de la séance GPU](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv).

</details>

## 2. Les repères du T4

Le T4 dispose de **16 Go de mémoire** pour conserver le modèle et les données de travail. Avec un modèle plus grand, le 7B (environ 7 milliards de paramètres), la carte consommait déjà **31 W** au repos, sans recevoir de requête. La puissance en watts indique à quel rythme la carte consomme de l’énergie.

| Grandeur | Au repos avec le 7B | Repère pour cette carte |
|---|---:|---|
| Puissance | 31 W | Plafond de 70 W par défaut, appliqué à une moyenne |
| Fréquence des unités de calcul | 585 MHz | Maximum de 1 590 MHz |
| Température | 46 à 47 °C | Limite de fonctionnement de 85 °C |

Ces valeurs viennent des [mesures au repos](../../results/gpu-2026-11-17-repos/nvidia-driver-daemonset-nssxp-dmon.txt) et du [relevé du pilote](../../results/session-gpu-2026-11-17/nvidia-smi/q-par-section.txt). Sur une autre carte, vérifiez ses propres limites.

<details>
<summary>Caractéristiques du T4 et origine des valeurs</summary>

La machine virtuelle Azure `NC4as_T4_v3` du lab possède un seul T4. Le [recueil des sources](SOURCES.md) distingue les caractéristiques publiées des valeurs relevées sur cette machine. Les fréquences et seuils thermiques signalés d’abord sur un forum ont été confirmés le 17 novembre 2026 ([séance GPU, §2](07-resultats-seance.md)).

| Caractéristique | Valeur |
|---|---|
| Architecture | Turing, 2 560 cœurs CUDA et 320 unités spécialisées en multiplications de matrices, les *tensor cores* |
| Calcul de pointe selon le format des nombres | 8,1 TFLOPS en FP32, 65 TFLOPS en précision mixte FP16/FP32, 130 TOPS en INT8 et 260 TOPS en INT4. Ces débits se comptent en milliers de milliards d’opérations par seconde. |
| Mémoire | GDDR6 protégée par un code correcteur d’erreurs (ECC). Le lab retient 320 Go/s de bande passante théorique. La fiche de mars 2019 indique 300 Go/s. |
| Liaison avec la machine | PCIe de génération 3, 16 lignes |
| Puissance et refroidissement | Limite réglable de 60 à 70 W. Le châssis assure le refroidissement du T4. |
| Fréquences | Avec la mémoire à 5 001 MHz, 87 fréquences de calcul de 300 à 1 590 MHz par pas de 15 MHz. La mémoire accepte aussi 405 MHz au repos profond. |
| Température | Au-delà de 85 °C, le logiciel réduit la fréquence. Le ralentissement matériel est fixé à 93 °C et l’arrêt à 96 °C. Le pilote n’indiquait aucune température mémoire. |

</details>

## 3. Quels signaux regarder ensemble ?

### Le calcul

Un **SM** est une unité de calcul du GPU. `SM_ACTIVE` mesure la fraction du temps où un SM a du travail en cours, en moyenne sur les SM. **0,88 signifie 88 %**. Plusieurs unités peuvent rester inactives alors que `GPU_UTIL` vaut 100 %.

Dans le chat, `SM_ACTIVE` vaut 0,88. Dans le lot, il vaut 0,81. Les deux valeurs sont élevées. Pour distinguer les deux situations, revenez à la file et aux délais.

<details>
<summary>Retrouver les compteurs de calcul DCGM</summary>

Les plages ci-dessous correspondent aux huit essais de la section 4. Un *warp* regroupe 32 fils d’exécution sur un SM.

| Compteur | Ce qu’il mesure | Plage observée |
|---|---|---:|
| `DCGM_FI_DEV_GPU_UTIL` | Part du temps avec au moins un programme de calcul, appelé noyau, en cours sur la carte | 47 à 100 % |
| `DCGM_FI_PROF_GR_ENGINE_ACTIVE` | Fraction du temps où le moteur graphique ou de calcul travaille | 0,48 à 1,00 |
| `DCGM_FI_PROF_SM_ACTIVE` | Fraction du temps avec au moins un warp actif par SM, moyennée sur les SM | 0,48 à 0,97 |
| `DCGM_FI_PROF_SM_OCCUPANCY` | Nombre de warps présents par rapport au maximum possible | 0,13 à 0,28 |
| `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE` | Fraction des cycles où les *tensor cores* travaillent, appelée `TENSOR` dans les figures | 0,04 à 0,32 |
| `DCGM_FI_PROF_PIPE_FP16_ACTIVE` | Activité des unités de calcul FP16 distinctes des *tensor cores* | 0,00 à 0,08 |

Une opération en cours peut encore attendre des données. Une valeur élevée de `SM_ACTIVE` ou de `SM_OCCUPANCY` ne garantit donc aucun débit particulier.

</details>

### La mémoire

Pour une conversation, vLLM garde une partie des calculs précédents en mémoire afin de les réutiliser à chaque nouveau morceau de texte, appelé **token**. Cet espace s’appelle le **cache KV**.

| Question | Où regarder ? | Exemple du lot 1,5B |
|---|---|---|
| Combien de mémoire la carte a-t-elle déjà réservée ou occupée ? | Mémoire vidéo utilisée (VRAM) | vLLM réserve de la mémoire avant même de recevoir des requêtes. |
| Quelle part du cache réservé sert aux requêtes ? | `kv_usage` | Au maximum 52 % sur la fenêtre. La file peut donc se former alors qu’il reste du cache. |
| À quelle fréquence la mémoire transfère-t-elle des données ? | `dram`, appelé `DRAM_ACTIVE` dans les figures | 0,21 en moyenne, soit 21 % des cycles de la mémoire. |

<details>
<summary>Retrouver les compteurs de mémoire et interpréter le rapport à 0,8</summary>

- `DCGM_FI_DEV_FB_USED` et `DCGM_FI_DEV_FB_FREE` donnent la mémoire vidéo utilisée et libre en mébioctets (Mio). La [mesure de référence](../BASELINE.md) indique 14 447 à 14 860 Mio utilisés selon le modèle.
- `DCGM_FI_DEV_MEM_COPY_UTIL` renseigne sur l’activité des transferts mémoire. `DCGM_FI_PROF_DRAM_ACTIVE` indique la fraction des cycles pendant lesquels la mémoire envoie ou reçoit des données.
- La [documentation DCGM recensée par le lab](SOURCES.md) donne 0,8 comme maximum pratique indicatif pour `DRAM_ACTIVE`. Dans le chat, 0,70 ÷ 0,8 ≈ 0,88. Cette activité est élevée, mais le rapport ne donne aucun débit en Go/s.
- `lab:kv_cache_usage:max` vient de vLLM. Le fichier `server_window.json` conserve le maximum observé sur la fenêtre. La section 4 arrondit à l’unité les pourcentages de la figure.

</details>

### La puissance, la fréquence, la température et le bridage

Dans le chat, le T4 fonctionne en moyenne à **1 142 MHz** pour **68 W** et **65 °C**. Pourquoi reste-t-il sous son maximum de 1 590 MHz ?

Le GPU peut ralentir pour respecter sa limite de puissance. Cette réduction de fréquence s’appelle le **bridage**. Pour en connaître la cause, cherchez le signal du pilote au même moment. **Il manque dans les huit essais** de la section 4. Une autre série de mesures montre comment le lire.

<details>
<summary>Retrouver la puissance, les horloges et la température</summary>

| Compteur DCGM | Comment le lire |
|---|---|
| `DCGM_FI_DEV_POWER_USAGE` | Puissance en watts. Le [test de puissance, §6](07-resultats-seance.md) rapporte une pointe à 103 W. La limite de 70 W s’applique à une moyenne. |
| `DCGM_FI_DEV_TOTAL_ENERGY_CONSUMPTION` | Énergie cumulée en millijoules depuis le chargement du pilote. Mille millijoules font un joule (J). |
| `DCGM_FI_DEV_POWER_MGMT_LIMIT` et `DCGM_FI_DEV_ENFORCED_POWER_LIMIT` | Limite configurée et limite appliquée. Les essais incluent des réglages à 60 et 65 W. |
| `DCGM_FI_DEV_POWER_VIOLATION` et `DCGM_FI_DEV_THERMAL_VIOLATION` | Durées cumulées signalées par le pilote. Vérifiez [l’unité selon la version](SOURCES.md). Le premier compteur peut rester stable pendant un bridage logiciel. |
| `DCGM_FI_DEV_SM_CLOCK` et `DCGM_FI_DEV_MEM_CLOCK` | Fréquences de calcul et de mémoire en MHz. La mémoire reste vers 5 000 MHz en charge. La fréquence de calcul varie selon l’activité et les limites. |
| `DCGM_FI_DEV_GPU_TEMP` | Température du GPU en °C. Pour connaître la plus faible marge avant 85 °C, cherchez le maximum dans la série du GPU concerné. |

</details>

<details>
<summary>Pourquoi le pilote affiche-t-il 0, 1, 4 ou parfois plusieurs causes ?</summary>

Le nombre `DCGM_FI_DEV_CLOCK_THROTTLE_REASONS` réunit plusieurs indicateurs appelés **bits**. Chaque bit correspond à une cause. Dans la [colonne `throttle_mask` de la séance GPU](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv), 460 lignes contiennent une mesure. Les cases vides correspondent à une absence de données.

| Valeur | Observations | Interprétation |
|---|---:|---|
| 0 | 263 | Aucune cause signalée, notamment au repos avec le modèle chargé. |
| 1 | 18 | Repos à 300 MHz et environ 16 W. La mémoire utilisée vaut 0 Mio dans 17 relevés et 13 190 Mio à 17 h 26 min 15 s UTC. |
| 4 | 179 | Plafond logiciel de puissance actif sous charge. |

Les [règles Prometheus](../../gitops/observability/config/templates/rules.yaml) isolent chaque cause avant de calculer sa fréquence. L’écriture `0x` indique une valeur hexadécimale. Par exemple, la valeur fictive 132 combine 128 (`0x80`) et 4 (`0x4`). Le frein matériel demande alors une investigation, même si le plafond logiciel est aussi actif.

| Bit | Nom du pilote | Sens |
|---|---|---|
| `0x1` | GpuIdle | Repos |
| `0x2` | ApplicationsClocksSetting | Fréquence réglée manuellement |
| `0x4` | SwPowerCap | Limitation logicielle de puissance, courante sous charge |
| `0x8` | HwSlowdown | Ralentissement matériel |
| `0x10` | SyncBoost | Fréquence alignée sur celle d’autres GPU |
| `0x20` | SwThermalSlowdown | Ralentissement logiciel lié à la température |
| `0x40` | HwThermalSlowdown | Ralentissement matériel lié à la température |
| `0x80` | HwPowerBrakeSlowdown | Frein de puissance matériel externe |
| `0x100` | DisplayClockSetting | Réglage d’affichage |
| `0x200` | BoardLimit | Limite de la carte |
| `0x400` | Reliability | Politique de fiabilité |

`lab:gpu_throttle_sw_power_cap` repère `0x4`. `lab:gpu_throttle_hw_slowdown` repère `0x8`, `0x20`, `0x40` ou `0x80`. Pour obtenir la part des observations avec plafond logiciel, lisez `sw_power_cap_part` dans les résultats de la séance GPU. Évitez de décoder `throttle_mask_max`, qui contient une moyenne temporelle.

</details>

### Les erreurs et la liaison avec la machine

Un **XID** est un code d’erreur NVIDIA. Si vous voyez 79, commencez par dater le dernier événement. La [séance GPU, §9](07-resultats-seance.md) montre comment un test a produit ce code sans panne réelle. Pour un incident, suivez la [fiche XID](../runbooks/LabGPUXidError.md).

<details>
<summary>Vérifier la collecte, les erreurs de mémoire et le lien PCIe</summary>

| Compteur | Ce qu’il faut vérifier |
|---|---|
| `DCGM_FI_DEV_XID_ERRORS` | Dernier code enregistré. Avant l’injection, la série était absente et la tuile affichait zéro. Vérifiez la collecte DCGM et la température du même GPU, puis recherchez l’événement dans le journal du noyau. Voir la [table XID](04-diagnostic-et-optimisation.md). |
| `DCGM_FI_DEV_ECC_SBE_VOL_TOTAL` et `DCGM_FI_DEV_ECC_SBE_AGG_TOTAL` | Erreurs mémoire simples corrigées. Le premier total couvre la période depuis le chargement du pilote, le second cumule l’historique. Surveillez les nouvelles erreurs. |
| `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` et `DCGM_FI_DEV_ECC_DBE_AGG_TOTAL` | Erreurs doubles non corrigées. Consultez la [fiche ECC](../runbooks/LabGPUEccUncorrectable.md). |
| `DCGM_FI_DEV_RETIRED_SBE`, `DCGM_FI_DEV_RETIRED_DBE` et `DCGM_FI_DEV_RETIRED_PENDING` | Le T4 écarte les zones mémoire défaillantes par retrait de pages. Un retrait en attente prend effet au redémarrage. Voir la [fiche de retrait](../runbooks/LabGPUPageRetirementPending.md). |
| `DCGM_FI_DEV_PCIE_REPLAY_COUNTER` | Nombre de retransmissions sur la liaison PCIe entre la machine et la carte. Vérifiez si [les rejeux](../runbooks/LabGPUPcieReplays.md) se répètent. |
| `DCGM_FI_PROF_PCIE_TX_BYTES` et `DCGM_FI_PROF_PCIE_RX_BYTES` | Débits en émission et en réception sur cette liaison, en octets par seconde. Distinguez le chargement du modèle de la production des réponses. |

</details>

## 4. Les huit situations du lab

Retrouvez le **chat 1,5B** sur la première ligne et le **lot 1,5B** sur la quatrième. Suivez d’abord une seule colonne, `DRAM_ACTIVE`. La mémoire travaille plus souvent en chat (0,70) qu’en lot (0,21). Dans la colonne `TENSOR`, les unités de multiplication de matrices travaillent davantage en lot.

![Les huit essais du T4. Le chat 1,5B atteint 100 % d’activité et 1 % de cache KV. En lot, le même modèle atteint 83 % d’activité et 52 % de cache KV.](img/gpu-8-situations.svg)

Les **req/s** indiquent le nombre de requêtes par seconde **demandé au banc d’essai**. Les lignes « RAG » simulent des questions sur documents avec de longs textes d’entrée. « Multi-tour » désigne une conversation avec historique. Le bleu foncé indique une valeur élevée dans la colonne, sans jugement sur la qualité de service.

**Qu’a reçu le client ?** Sur les 300 dernières secondes d’envoi, le [chat](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) fournit 284 tokens de sortie par seconde et le [lot](../../results/2026-11-17-small-fp16-batch-class/goodput.json) en fournit 933. En chat, la moitié des réponses commencent en 0,12 s environ ou moins. Pour le lot, il faut 39,2 s pour atteindre cette même proportion. Le modèle produit donc plus de texte par seconde au total, tandis que chaque réponse met généralement plus de temps à commencer.

<details>
<summary>Lire les huit lignes chiffrées et ouvrir chaque relevé</summary>

Le 1,5B et le 7B comptent environ 1,5 et 7 milliards de paramètres. Le premier stocke ses poids en FP16 (16 bits), le second emploie la quantification AWQ (4 bits pour les poids quantifiés). Chaque ligne correspond à un essai. Les valeurs sont des moyennes sur 270 s, ou 570 s pour le RAG 7B. Le cache KV donne le **maximum** arrondi.

| Essai et débit demandé en req/s | GPU_UTIL | SM_ACTIVE | TENSOR | DRAM_ACTIVE | Watts | MHz | KV |
|---|---:|---:|---:|---:|---:|---:|---:|
| [1,5B · Chat 2](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) | 100 % | 0,88 | 0,09 | 0,70 | 68 | 1 142 | 1 % |
| [1,5B · RAG 0,5](../../results/2026-11-17-small-fp16-long-prompt-class/server_window.json) | 72 % | 0,79 | 0,07 | 0,15 | 58 | 1 383 | 14 % |
| [1,5B · Multi-tour 0,5](../../results/2026-11-17-small-fp16-multi-turn-class/server_window.json) | 61 % | 0,62 | 0,04 | 0,43 | 59 | 1 200 | 4 % |
| [1,5B · Lot 7](../../results/2026-11-17-small-fp16-batch-class/server_window.json) | 83 % | 0,81 | 0,14 | 0,21 | 60 | 1 116 | 52 % |
| [7B · Chat 1](../../results/2026-11-17-baseline-7b-interactive-class/server_window.json) | 94 % | 0,89 | 0,28 | 0,51 | 66 | 1 012 | 4 % |
| [7B · Multi-tour 0,5](../../results/2026-11-17-baseline-7b-multi-turn-class/server_window.json) | 78 % | 0,78 | 0,12 | 0,20 | 59 | 1 162 | 43 % |
| [7B · Lot 2,5](../../results/2026-11-17-baseline-7b-batch-class/server_window.json) | 100 % | 0,97 | 0,32 | 0,27 | 68 | 1 110 | 100 % |
| [7B · RAG 0,1](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/server_window.json) | 47 % | 0,48 | 0,10 | 0,08 | 50 | 1 006 | 14 % |

Le cache du lot 7B culmine à 99,9 % avant arrondi. Le lot 1,5B atteint **3,707 requêtes conformes/s** sur la fenêtre client pour 7 demandées. Le [détail des quatre débits](../sre/SLO.md#quatre-débits-pour-un-même-lot) explique les différences de durée et de comptage.

</details>

<details>
<summary>Comparer la puissance et la fréquence de calcul</summary>

![Fréquence moyenne et puissance moyenne par essai. Tous les points restent sous 1 590 MHz et 70 W.](img/puissance-horloge.svg)

Chaque gros point représente un des huit essais. Les trois petits points bleus ajoutent trois répétitions du profil `steady` du 1,5B. Les huit moyennes vont de 1 006 à 1 383 MHz. Pour confirmer un bridage, il faudrait les associer aux causes signalées au même moment. Lors d’une [autre expérience sur le 7B, §5](07-resultats-seance.md), le plafond logiciel apparaît dans 75 à 100 % des observations.

Les [figures](../../tests/gen_gpu_charts.py) reprennent les données du banc et du serveur. Le [calcul côté client](../../tests/goodput.py) retient les requêtes selon leur heure d’envoi, pendant 300 s ou 600 s pour le RAG 7B. Le relevé du serveur couvre une période plus courte.

</details>

## 5. Calcul ou mémoire ? Le modèle « roofline »

À chaque réponse, le GPU doit lire les paramètres du modèle, ses **poids**, et faire des calculs avec eux. Pendant la lecture du texte d’entrée (*prefill*), il peut réutiliser les mêmes poids pour de nombreux tokens. Pendant la rédaction de la réponse (*décodage*), il produit les tokens successivement. Avec une seule requête, la vitesse de lecture des poids peut alors limiter le rythme de sortie.

Le modèle *roofline* estime quel facteur pourrait limiter la vitesse. Il aide à formuler une hypothèse à vérifier sur la carte.

<details>
<summary>Lire la figure et refaire le calcul de bande passante du 7B</summary>

![Modèle théorique du T4. Les limites de mémoire et de calcul se croisent vers 203 opérations par octet.](img/roofline-t4.svg)

L’axe horizontal donne le nombre d’opérations par octet lu, ou **intensité arithmétique**. L’axe vertical donne la performance maximale estimée. À gauche, la limite théorique dépend de la bande passante mémoire. À droite, elle dépend de la capacité de calcul.

1. Les deux limites se croisent vers **65 000 ÷ 320 ≈ 203 opérations par octet**, avec 65 TFLOPS et 320 Go/s.
2. Le [7B AWQ](../BASELINE.md) charge 5,29 Gio de poids, soit environ 5,68 Go. Pour 7,61 milliards de paramètres et deux opérations par paramètre, une lecture complète par token donne **2 × 7,61 ÷ 5,68 ≈ 2,7 opérations par octet**.
3. Les cercles creux supposent que 32 ou 200 requêtes, ou les 2 750 tokens d’un texte d’entrée, partagent parfaitement cette lecture. À 200 requêtes, le calcul théorique dépasse 203 opérations par octet. La réutilisation réelle des poids reste à mesurer.
4. Le point bleu part du [test court de dix requêtes](../../results/2026-11-17-baseline-7b-smoke/summary_lifecycle_metrics.json). Le temps médian par token y vaut **21,5 ms**. Lire 5,68 Go toutes les 0,0215 s représenterait **264 Go/s**, soit environ **83 %** de 320 Go/s, ou **88 %** avec la référence de 300 Go/s.

La durée est mesurée. La fraction de bande passante est calculée. Cette approximation ignore les transferts du cache KV, les résultats intermédiaires et les limites propres aux programmes exécutés.

</details>

<details>
<summary>Que faire si l’estimation de vLLM donne un autre résultat ?</summary>

Le **MBU** estime la part de bande passante mémoire utilisée par le modèle. Le **MFU** estime la part de la puissance de calcul utilisée. Le scénario [gpu-health](../../gitops/scenarios/gpu-health.yaml) active ces estimations de vLLM avec `--enable-mfu-metrics`.

Dans [l’essai de décodage S4](../../results/2026-11-17-gpu-health-decode-only-direct-s4/server_window.json), la règle `lab:gpu_mbu` donne **0,104**. Pour cet essai, le temps médian par token est de [25,9 ms](../../results/2026-11-17-gpu-health-decode-only-direct-s4/summary_lifecycle_metrics.json). L’approximation précédente donne **5,68 ÷ 0,0259 ÷ 320 ≈ 0,69**. Plusieurs requêtes avancent en parallèle. Le calcul simplifié et l’estimation de vLLM reposent sur des hypothèses différentes.

L’écart reste inexpliqué. Vérifiez le nombre de requêtes en cours, le temps par token et `DRAM_ACTIVE` (0,6165). Aucun de ces chiffres ne mesure directement les octets lus. Voir les [limites de S4, §4](07-resultats-seance.md).

</details>

## 6. Que reste-t-il à vérifier ?

- **Les requêtes avec de longs textes ralentissent-elles le chat ?** Le temps médian par token du 1,5B passe de [19,7 ms en chat](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) à [203 ms en RAG](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json) dans deux essais séparés. Pour mesurer une interférence, comparez le même chat seul puis en présence de longs textes.
- **Stocker les poids sur moins de bits change-t-il l’activité de calcul ?** En lot, `TENSOR` atteint 0,32 pour le 7B AWQ contre 0,14 pour le 1,5B FP16. La taille du modèle et la charge changent aussi. Pour isoler l’effet de cette compression, appelée quantification, gardez le même modèle et le [même protocole](../formation/01-mesurer-sans-se-tromper.md).

## 7. À retenir

Pour savoir si le service peut accepter plus de requêtes, vérifiez d’abord **la file, les délais et le débit des réponses réussies dans les temps**. Utilisez ensuite les mesures du GPU pour chercher ce qui limite ce débit. Le [chapitre 02, §4](02-kpi.md) explique aussi comment comparer l’énergie consommée.

## 8. Exercice

Un troisième relevé indique `GPU_UTIL` à **94 %**, une file moyenne de **0**, un cache KV maximal de **4 %** et une fréquence moyenne de **1 012 MHz**.

1. Avez-vous assez d’éléments pour annoncer une saturation ?
2. Quelle mesure manque pour expliquer la fréquence ?

<details>
<summary>Voir le corrigé et vérifier le relevé</summary>

1. La file moyenne nulle et le cache peu rempli n’indiquent aucune accumulation dans les échantillons. Vérifiez les délais du client et le débit conforme. Pour mesurer la marge restante, augmentez la charge par paliers en gardant le même profil.
2. Il manque les causes de bridage et le réglage de fréquence au même moment. Les 66 W moyens du [chat 7B](../../results/2026-11-17-baseline-7b-interactive-class/server_window.json) suggèrent de vérifier le bit `0x4` du plafond logiciel. Le fichier ne contient pas ce bit.

</details>

**Suite** · [02 · Choisir un indicateur pour décider](02-kpi.md)
