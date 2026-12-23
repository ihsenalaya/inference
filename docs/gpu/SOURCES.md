# Sources · Comment vérifier un chiffre du lab ?

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Journal des résultats](07-resultats-seance.md)

Pour vérifier une affirmation, commencez par identifier ce qu’elle décrit. **Une caractéristique du matériel, une mesure et un calcul répondent à trois questions différentes.**

Exemple avec la puissance du T4.

| Question | Où vérifier | Ce qu’on peut dire |
|---|---|---|
| Quelle limite le pilote annonce-t-il ? | [Relevé de la carte](../../results/session-gpu-2026-11-17/nvidia-smi/q-par-section.txt), ligne `Default Power Limit` | La limite par défaut de ce T4 était de **70 W**. |
| Quelle puissance a-t-on observée ? | [Essai à 1,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json), champs `power_w` et `window_s` | La puissance moyenne mesurée était de **64,6 W sur 120 s**. |
| Quelle énergie cela représente-t-il ? | Calcul à partir de cette moyenne | 64,6 W × 120 s ≈ **7 752 joules** pour le GPU sur ces deux minutes. Le calcul exclut les autres composants de la machine. |

## Les preuves à ouvrir en premier

| Vous cherchez… | Fichier du dépôt | Comment le lire |
|---|---|---|
| Les requêtes du client | [Résumé de l’essai à 2,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/summary_lifecycle_metrics.json) | `successes` compte les succès. Sous `latency`, cherchez `time_to_first_token` puis `median` ou `p95`. |
| La file du moteur et le GPU | [Fenêtre serveur du même essai](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/server_window.json) | `waiting` est une moyenne, `kv_usage` un maximum. Vérifiez la durée `window_s` avant de comparer au client. |
| L’évolution pendant la séance | [Série chronologique](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) | Sur 1 092 instants en heure UTC, 460 ont une valeur de puissance GPU. Une case vide indique une mesure absente. Ne la remplacez pas par zéro. |
| La définition d’une alerte | [Règles Prometheus](../../gitops/observability/config/templates/rules.yaml) et [réglages](../../gitops/observability/config/values.yaml) | `expr` indique la condition. `for` indique combien de temps elle doit rester vraie. Les scénarios peuvent modifier les durées. |
| Une preuve d’exécution | [État des règles](../../results/session-gpu-2026-11-17/prometheus/rules-state.tsv) et [alertes en fin de séance](../../results/session-gpu-2026-11-17/prometheus/alerts-final.json) | Une règle évaluée sans erreur peut rester inactive. Vérifiez séparément le déclenchement et la réception du message. |
| Un test de santé | [Diagnostic de niveau 3 sur GPU libre](../../results/session-gpu-2026-11-17/dcgm/diag-r3-gpu-libre.txt) | Distinguez les contrôles réussis, en échec et ignorés. Relevez les conditions du test. |

Les [sept figures](img/) sont produites par [le générateur des graphiques généraux](../../tests/gen_gpu_charts.py) et [celui de la séance GPU](../../tests/gen_gpu_session_charts.py). Les données brutes permettent de vérifier les nombres arrondis.

## Lire les références techniques

Les références numérotées ci-dessous reprennent la bibliographie du 17 novembre 2026. **A** désigne une documentation ou un code officiel, **B** une publication technique, **C** un témoignage de forum, **D** une piste connue à l’origine par un résumé. Ce classement indique la provenance. Certaines pages ont été consultées partiellement lors de la séance. Un document officiel sur un autre matériel peut être moins pertinent qu’une mesure de cette carte.

## 1. Matériel et pilote

| Réf. | Source | Utilité pour le lab |
|---|---|---|
| 1 · A | [Fiche NVIDIA T4 de 2019](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/tesla-t4/t4-tensor-core-datasheet-951643.pdf) et [page produit NVIDIA T4](https://www.nvidia.com/en-us/data-center/tesla-t4/) | 16 Go de mémoire, puissance de 70 W et calcul en précision mixte à 65 TFLOPS en pointe. Voir l’écart de bande passante en section 6. |
| 2 · A | [Définitions du pilote NVIDIA dans `nvml.h`](https://github.com/NVIDIA/go-nvml/blob/main/gen/nvml/nvml.h) | Codes à combiner dans le masque qui indique pourquoi le GPU réduit sa fréquence. Les [règles du lab](../../gitops/observability/config/templates/rules.yaml) séparent le plafond logiciel des ralentissements matériels. |
| 3 · A | [Manuel de `nvidia-smi`](https://docs.nvidia.com/deploy/nvidia-smi/index.html) | Définitions des relevés d’activité, de puissance et d’horloge. Une activité de 100 % signifie qu’au moins un calcul était en cours pendant toute la période échantillonnée. |
| 4 · A | [Machines Azure NCasT4_v3](https://learn.microsoft.com/azure/virtual-machines/sizes/gpu-accelerated/ncast4v3-series) | Configuration de la machine `NC4as_T4_v3` à une carte T4. |
| 5 · C | Forum NVIDIA sur les [fréquences](https://forums.developer.nvidia.com/t/gpu-application-clock-and-warming-up-in-a-cuda-application/191842), les [restrictions de réglage](https://forums.developer.nvidia.com/t/gomacs-cannot-change-application-clocks-for-tesla-t4/140786) et la [limite de puissance](https://forums.developer.nvidia.com/t/change-power-limitation-on-tesla-t4/72395) | Pistes initiales. Le [relevé local](../../results/session-gpu-2026-11-17/nvidia-smi/q-par-section.txt) permet de contrôler les valeurs sur cette machine. |

## 2. Mesure · DCGM et vLLM

**DCGM** collecte des mesures de la carte. Un programme appelé *exporteur* les publie pour Prometheus. **vLLM** expose en parallèle les mesures du moteur qui génère le texte.

| Réf. | Source | Utilité pour le lab |
|---|---|---|
| 6 · A | [Guide des fonctions de DCGM](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/feature-overview.html) | Définitions de l’activité de calcul et des transferts mémoire. Pour `DRAM_ACTIVE`, environ 0,8 est un maximum pratique indicatif. Ce compteur mesure des cycles actifs. |
| 7 · A | [Diagnostics DCGM](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-diagnostics.html) | Niveaux de test et prérequis. Une durée annoncée pour une autre génération de GPU ne prédit pas la durée sur un T4. |
| 8 · A | [Simulation d’erreurs dans DCGM](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-error-injection.html) | Le [test du lab](../../results/session-gpu-2026-11-17/dcgm/s9-injection.txt) a simulé la valeur 79 sur le champ 230. Elle était encore visible dans le [contrôle suivant](../../results/session-gpu-2026-11-17/dcgm/s9-health-apres.txt). Sa durée de persistance sur un autre système reste à vérifier. |
| 9 · A | [Compteurs de dcgm-exporter 4.8.4](https://github.com/NVIDIA/dcgm-exporter/blob/4.8.4/etc/default-counters.csv) | La [liste conservée dans le dépôt](../../tests/fixtures/dcgm-exporter-4.8.4-fields.txt) permet de vérifier les noms utilisés. Un nom valide ne prouve pas qu’une valeur a été collectée. |
| 10 · A | [Compteurs de la branche de développement](https://github.com/NVIDIA/dcgm-exporter/blob/main/etc/default-counters.csv) | Les noms peuvent changer. Pour reproduire la séance, privilégiez la version 4.8.4. |
| 11 · A | [Métriques de vLLM](https://docs.vllm.ai/en/stable/usage/metrics.html) et [code de la version 0.32.0](https://github.com/vllm-project/vllm/blob/v0.32.0/vllm/engine/arg_utils.py) | Le [scénario GPU](../../gitops/scenarios/gpu-health.yaml) demande les estimations de calcul et de mémoire avec `--enable-mfu-metrics`. Elles dépendent du modèle et du logiciel. |

## 3. Santé et dépannage

Un **XID** est un code rapporté par le pilote NVIDIA. Identifiez la machine, l’heure, le code et tout test en cours avant de choisir une intervention.

| Réf. | Source | Utilité pour le lab |
|---|---|---|
| 12 · A | [Catalogue NVIDIA des XID](https://docs.nvidia.com/deploy/xid-errors/analyzing-xid-catalog.html) | Le code 79 signale normalement que le pilote ne peut plus accéder au GPU par la liaison PCIe. Dans l’essai du lab, cette valeur a été injectée. |
| 13 · A | [Lire un événement XID](https://docs.nvidia.com/deploy/xid-errors/working-with-xid-errors.html) | Retrouver la carte concernée et le code dans les messages du système. |
| 14 · A | [Guide NVIDIA de diagnostic d’un nœud](https://docs.nvidia.com/deploy/gpu-debug-guidelines/gpu-node-triage.html) | Vérifications à effectuer avant une intervention. Les possibilités de réinitialisation dépendent de la carte et de la machine virtuelle. |
| 15 · A | [Surveillance GPU dans AKS](https://learn.microsoft.com/en-us/azure/aks/gpu-health-monitoring) | Les contrôles GPU du détecteur de problèmes d’AKS ne s’appliquent pas à un pool où le pilote est géré séparément avec `--gpu-driver none`. Voir [le réglage Terraform](../../infra/terraform/main.tf). |
| 16 · A | [Projet NVIDIA NVSentinel](https://github.com/NVIDIA/NVSentinel) | Piste d’automatisation évoquée pendant l’étude. Le lab n’a pas validé son installation sur le T4. |
| 17 · D | [Mesures GPU dans AKS](https://learn.microsoft.com/azure/aks/monitor-gpu-metrics) | Piste pour comprendre les métriques publiées. Dans le lab, la série XID était absente avant la première injection. |

## 4. Performance et efficacité

Les travaux externes suggèrent des expériences. Les gains constatés sur d’autres charges et d’autres GPU ne se transposent pas directement à ce lab.

| Réf. | Source | Question utile |
|---|---|---|
| 18 · B | [Databricks, performance de l’inférence](https://www.databricks.com/blog/llm-inference-performance-engineering-best-practices) | Comment estimer les transferts mémoire nécessaires pour générer un token ? |
| 19 · B | [Arthur Chiao, analyse de performance GPU](https://arthurchiao.art/blog/understanding-gpu-performance) | Comment distinguer une carte active d’un service qui accumule les requêtes ? |
| 20 · D | [NVIDIA, principes de mesure des modèles de langage](https://developer.nvidia.com/blog/llm-benchmarking-fundamental-concepts) | Quelles étapes séparent l’envoi de la question, le premier token et la fin de la réponse ? |
| 21 · B | [GreenLLM](https://arxiv.org/abs/2508.16449) | Comment comparer l’énergie et les délais de service dans une même expérience ? |
| 22 · D | [VoltanaLLM](https://arxiv.org/pdf/2509.04827v1), [RAPID](https://arxiv.org/pdf/2601.12241) et [HALO](https://ceur-ws.org/Vol-4275/paper18.pdf) | Une fréquence plus basse économise-t-elle encore de l’énergie lorsque les réponses prennent plus de temps ? |

## 5. Référentiel de compétences

**23 · A** · [Programme officiel NVIDIA NCP-AIO](https://www.nvidia.com/en-us/learn/certification/ai-operations-professional/). Les quatre domaines servent de repères au [chapitre 06](06-competences-ncp-aio.md). Pour une préparation d’examen, consultez le programme en vigueur et ses épreuves pratiques.

## 6. Écarts et limites à connaître

### Pourquoi trouve-t-on 300 et 320 Go/s pour la même carte ?

La [fiche NVIDIA de 2019](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/tesla-t4/t4-tensor-core-datasheet-951643.pdf) indique **300 Go/s**. La [page produit NVIDIA](https://www.nvidia.com/en-us/data-center/tesla-t4/) indique **320+ Go/s**. Ce sont deux références publiées pour la bande passante mémoire. La [configuration du lab](../../gitops/observability/config/values.yaml) retient 320 Go/s pour ses calculs.

Un transfert estimé à 264 Go/s représente 264 ÷ 320 ≈ **83 %**, ou 264 ÷ 300 = **88 %**. Citez toujours le dénominateur choisi. Aucun de ces pourcentages ne mesure directement les octets transférés.

### Quels points restent incertains ?

- **Énergie par token.** Les [essais de fréquence](07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge) utilisent des fenêtres différentes pour le débit et la puissance. Compter les tokens et les joules sur la même période permettrait de confirmer le gain.
- **Bande passante estimée par vLLM.** Sur [l’essai de décodage](07-resultats-seance.md#4-decode-pur-contre-prefill-pur), l’estimation logicielle et le calcul simplifié divergent. Il faut vérifier leurs hypothèses avant de conclure.
- **Durée de dépassement de puissance.** Le [fichier de mesures](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) montre une première hausse de `power_violation` de 60 355 136. Cela représenterait environ 60 ms si l’unité est la nanoseconde. Le relevé seul ne confirme pas l’unité. Pour repérer le plafond logiciel, examinez le bit `0x4` du masque.
- **Portée des essais.** La comparaison de santé de deux T4, la charge de 40 minutes et la série complète de fréquences restent des pistes du [protocole](05-simulations.md).

<details>
<summary>Autres vérifications archivées le 17 novembre 2026</summary>

- Les seuils de 85, 93 et 96 °C et la fréquence maximale de 1 590 MHz figurent dans [le relevé du pilote](../../results/session-gpu-2026-11-17/nvidia-smi/q-par-section.txt). Les essais ont utilisé des limites de puissance de 60 et 65 W et des fréquences fixées à 750 et 900 MHz.
- Le diagnostic de niveau 3 a duré **348 s**, soit 5 min 48 s, sur la carte libérée du modèle. La [séance](07-resultats-seance.md#8-dcgm-autonome-et-santé) précise les contrôles ignorés et le contexte d’injection.
- Une panne de la passerelle au redémarrage a conduit à modifier les emplacements de téléchargement d’Istio. Le [journal de décision D-41](../DECISIONS.md) renvoie au changement du lab et à l’[annonce du projet](https://istio.io/latest/blog/2026/retirement-of-gcp/). Ce problème concernait l’installation du logiciel, en amont du GPU.

</details>

[Retour à l’accueil GPU](README.md)
