# 05 · Préparer une expérience sur le GPU

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Résultats de la séance](07-resultats-seance.md)

Le modèle ne reçoit aucune question. Consomme-t-il encore de l’énergie ? Vous pouvez le vérifier **hors ligne et gratuitement**, avec un fichier du dépôt et une calculatrice. Vous n’avez besoin ni d’un GPU, ni d’un compte Azure.

Commencez par le [§1](#1-ce-que-la-séance-doit-prouver). Le §2 vous aide à choisir une autre expérience dans les archives. Le [§7](#7-exercice-à-faire-vous-même) propose un exercice de synthèse. **Le §3 est facultatif et payant.** Il décrit comment refaire les essais sur un vrai cluster, un ensemble de machines gérées par Kubernetes.

## 1. Ce que la séance doit prouver

Une expérience utile commence par une question précise. Avant de lire le résultat, choisissez **le chiffre à relever** et **ce qui vous ferait changer d’avis**.

### Un modèle au repos consomme-t-il encore ?

1. Ouvrez le [relevé au repos](../../results/gpu-2026-11-17-repos/nvidia-driver-daemonset-nssxp-dmon.txt). Le modèle est chargé sur la carte NVIDIA T4. Personne ne lui envoie de requêtes.
2. Sur les premières lignes, regardez `sm` (activité du calcul en %), `pwr` (puissance en watts) et `fb` (mémoire utilisée). Comparez avec les dernières lignes.
3. Si cette puissance reste constante pendant **10 minutes exactement**, quelle énergie cela représente-t-il ? Un watt vaut un joule par seconde. Pour obtenir des wattheures, multipliez les watts par le temps en heures.

<details>
<summary>Corrigé · Distinguer activité, mémoire et énergie</summary>

Sur les 600 relevés, `sm` vaut 0 %, `pwr` vaut **31 W** et `fb` vaut **12 585 Mio**. La carte ne calcule rien au moment des relevés mais garde le modèle et des données en mémoire. Elle consomme toujours de l’électricité.

À puissance constante sur dix minutes, cela donnerait **31 × 600 = 18 600 joules**, soit **31 × 10 ÷ 60 ≈ 5,17 Wh**. C’est une estimation pour une durée fixée. Les 600 lignes vont de 14 h 02 min 37 s à 14 h 13 min 15 s. Le relevé visait un point par seconde et a pris un peu plus de dix minutes.

La location de la machine continue aussi tant qu’elle reste allumée. Le prix de location et l’énergie consommée sont deux mesures différentes. [Voir les autres états de repos](07-resultats-seance.md#3-le-gpu-au-repos).

</details>

### Un test en échec suffit-il à déclarer une panne ?

Ouvrez ces deux rapports du même type de diagnostic NVIDIA. Dans chacun, cherchez `memory` puis `targeted_power`. Le premier test vérifie la mémoire, le second sollicite la carte pour tester sa puissance.

- [Rapport A, modèle chargé](../../results/session-gpu-2026-11-17/dcgm/diag-r3.txt)
- [Rapport B, modèle arrêté](../../results/session-gpu-2026-11-17/dcgm/diag-r3-gpu-libre.txt)

Que signifient `Pass` (réussi), `Fail` (échoué) et `Skip` (ignoré) dans ce cas ? Quel indice explique la différence entre les deux rapports ?

<details>
<summary>Corrigé · Lire le message qui accompagne l’échec</summary>

Dans A, `memory` est ignoré et `targeted_power` échoue. Le message `out of memory` signale un manque de mémoire au moment de réserver 268 435 456 octets, soit **256 Mio**. Dans B, les deux tests réussissent. Un autre test, `nvbandwidth`, reste ignoré.

Le premier geste consiste à vérifier ce qui occupait la mémoire. L’échec initial ne suffit pas à conclure que la carte est défectueuse. Un test ignoré ne donne aucune information sur la fonction qu’il devait contrôler. Le [chapitre 07, §8](07-resultats-seance.md#8-dcgm-autonome-et-santé) explique aussi pourquoi le rapport de santé peut garder la trace d’une erreur simulée.

</details>

## 2. Les expériences

Les codes S0 à S10 permettent de retrouver les essais du **17 novembre 2026**. Ils suivent l’ordre prévu pour la séance. S4, par exemple, a été placé avant S2 pour observer séparément deux types de travail.

| Code | Question | Où vérifier la réponse |
|---|---|---|
| S0 | Jusqu’où la carte peut-elle monter en température, en puissance et en fréquence ? | [Limites du T4](07-resultats-seance.md#2-les-vraies-limites-du-t4-confirmées) |
| S1 | À quoi reconnaît-on une carte au repos ? | [Consommation et horloge](07-resultats-seance.md#3-le-gpu-au-repos) |
| S4 | Lire la question et écrire la réponse sollicitent-ils la mémoire de la même façon ? | [Comparaison des deux profils](07-resultats-seance.md#4-decode-pur-contre-prefill-pur) |
| S2 | Quand la file d’attente apparaît-elle ? | [Trois niveaux de trafic](07-resultats-seance.md#5-escalier-de-charge) |
| S3 | Après 40 minutes, la température se stabilise-t-elle ? | **Essai à faire.** [Préparez le critère de réussite](#7-exercice-à-faire-vous-même). |
| S5 | Ralentir la carte permet-il de produire autant de texte avec moins d’énergie ? | [Deux limites de puissance et deux fréquences](07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge). Étude partielle. |
| S7 | Reçoit-on une alerte si un GPU reste inutilisé ? | [Alerte d’inactivité](07-resultats-seance.md#7-gpu-alloué-mais-inactif) |
| S6 | Deux T4 se comportent-ils de la même façon sous la même charge ? | **Essai à faire.** Une seule carte pendant la séance. |
| S8 | Le modèle peut-il gêner les diagnostics de la carte ? | [Tests avec et sans modèle](07-resultats-seance.md#8-dcgm-autonome-et-santé) |
| S9 | Une erreur simulée déclenche-t-elle une vraie alerte ? | [Parcours du signal d’erreur](07-resultats-seance.md#9-injection-dun-xid) |
| S10 | Quelles conclusions peut-on défendre ? | [Fichiers à relire hors ligne](07-resultats-seance.md#12-où-sont-les-données) |

**Pour continuer sans frais**, passez directement au [bilan des vérifications](#5-préparation-gratuite-et-vérifications-avant-la-séance) ou aux [exercices corrigés du chapitre 07](07-resultats-seance.md#13-exercices-à-faire-vous-même).

## 3. Le détail de chaque expérience

**Partie avancée sur Azure.** Ces opérations engagent des frais, peuvent publier des changements dans Git, interrompre le service et déclencher de vraies notifications. Réservez-les à un lab dédié, isolé et jetable, avec un récepteur d’alertes de test. Lisez d’abord [S10, collecte et remise en état](#s10---analyse-sans-cluster).

<details>
<summary>Budget et durée du plan initial</summary>

Le plan court (S0, S1, S4, S2, S7, S8, S9) prévoyait environ **3 h** avec un T4, soit **2,12 $** à 0,708 $/h pour le nœud GPU et le nœud système. Le plan complet ajoutait S3, S5 et S6, soit **5 h 30** dont une heure avec un second T4. Le calcul donnait **5,5 × 0,708 + 0,526 ≈ 4,42 $**.

Ces estimations historiques excluent notamment disques, adresses IP et réseau. Elles ne couvrent pas les répétitions supplémentaires. Prévoyez le temps de collecter les résultats et de fermer le lab. Pour une nouvelle séance, vérifiez les tarifs et les quotas de votre abonnement. Fixez à l’avance une heure limite et les essais à abandonner en cas de retard.

```mermaid
gantt
  title Séance GPU, parcours complet (heures et minutes depuis le démarrage)
  dateFormat HH:mm
  axisFormat %H:%M
  section Mise en route
  Démarrage et S0 relevé statique   :s0, 00:00, 30m
  section Mesures sur 1 T4
  S1 repos                          :s1, after s0, 10m
  S4 lecture et génération      :s4, after s1, 30m
  S2 escalier de charge             :s2, after s4, 40m
  S3 charge soutenue                :s3, after s2, 40m
  S5 balayage d'horloge             :s5, after s3, 60m
  S7 GPU inactif et alerte          :s7, after s5, 12m
  section Avec 2 T4
  S6 comparer deux GPU              :s6, after s7, 45m
  section Santé
  S8 diagnostics DCGM               :s8, after s6, 30m
  S9 injection XID                  :s9, after s8, 10m
```

</details>

<details>
<summary>Contrôles avant tout démarrage ou changement de scénario</summary>

1. Suivez la [préparation sous Bash](../RUNBOOK.md#préparation). À la racine du dépôt, vérifiez l’abonnement, la région, les quotas et l’estimation avec `./lab.sh preflight` et `./lab.sh cost`. Ces contrôles ne réservent aucune machine.
2. Vérifiez la branche, le dépôt distant et les changements en attente. Lisez [le scénario Azure actif](../../gitops/active-azure.yaml). Notez son nom, la révision Git, le nombre de machines GPU et l’état initial du lab. Vérifiez qu’aucun autre utilisateur ou service n’en dépend.
3. **Effet Git.** `./lab.sh scenario` modifie le fichier actif, tente un commit sur la branche courante puis pousse `GIT_REVISION` vers `origin` (par défaut `main`). Vérifiez que cette branche est bien celle que vous contrôlez et que l’index est vide. Argo CD, le composant qui applique au cluster la configuration de Git, propagera le changement. [Détails du changement de scénario](../RUNBOOK.md#changer-de-scénario).
4. **Effet Azure.** `up` et `gpu-scale` appliquent les changements d’infrastructure via Terraform sans nouvelle confirmation. La destruction par `down` concerne tout le lab. Ne démarrez qu’après avoir vérifié votre cible, votre budget et la procédure de fermeture.

</details>

### S0 - Démarrage et relevé statique

<details>
<summary>Démarrer un T4, contrôler le service et relever les limites de la carte</summary>

1. Pour un lab à créer avec un T4, vérifiez que le scénario initial peut servir le modèle, puis lancez `GPU_NODES=1 ./lab.sh up`. La commande `scenario` nécessite un cluster en marche. Si vous avez choisi de démarrer directement sur `gpu-health`, le changement de scénario doit déjà être publié dans Git avant `up`.
2. Dans **chaque terminal**, configurez `KUBECONFIG` suivant le [runbook](../RUNBOOK.md#préparation). Vérifiez `kubectl config current-context`, `kubectl get nodes` et `./lab.sh status`. Interrompez la procédure si le contexte ne correspond pas au lab AKS prévu.
3. Si nécessaire, publiez `./lab.sh scenario gpu-health`. Attendez la synchronisation d’Argo CD et un exemplaire du modèle prêt sur le T4. Vérifiez la révision effective, le scénario et la réponse du service avec `./lab.sh status` puis `./lab.sh smoke`.
4. Après `smoke`, ouvrez le [tunnel Prometheus](../RUNBOOK.md#mesurer) sur **19090** dans un autre terminal. Prometheus conserve les mesures au fil du temps. `./lab.sh ui` ouvre **9090** et `smoke` utilise temporairement **19090**.
5. Pour chaque série, choisissez une étiquette différente. Ces commandes Bash écrivent dans `results/`. Utilisez le même terminal pour les commandes qui reprennent `$tag`.

```bash
tag="gpu-$(date +%Y%m%d-%H%M%S)"
bash tests/gpu_snapshot.sh "$tag-statique"
```

Le [script de relevé](../../tests/gpu_snapshot.sh) interroge le pilote avec `nvidia-smi`, l’outil NVIDIA qui affiche l’état de la carte. Conservez le fichier `*-nvidia-smi-q.txt`. Notez les limites de puissance et de température, les fréquences maximales, les erreurs mémoire (ECC), les pages de mémoire retirées et l’état du lien PCIe. Comparez au [relevé de référence](07-resultats-seance.md#2-les-vraies-limites-du-t4-confirmées).

Vérifiez que Prometheus reçoit les mesures de DCGM, l’outil NVIDIA de surveillance des GPU. Examinez les neuf champs de santé de l’exporteur sur `:9400/metrics`, les compteurs d’erreur et les estimations `vllm:estimated_*` activées par [gpu-health](../../gitops/scenarios/gpu-health.yaml). Notez toute série absente. La série d’erreur XID était absente avant l’injection. L’unité de `DCGM_FI_DEV_POWER_VIOLATION` reste à confirmer par une comparaison avec le temps écoulé.

</details>

### S1 - Repos

<details>
<summary>Mesurer la carte avec le modèle chargé, sans requêtes</summary>

Arrêtez les envois, attendez que la file et le nombre de requêtes en cours reviennent à zéro. Exécutez `bash tests/gpu_snapshot.sh "$tag-repos" 600`. Vérifiez les heures de début et de fin des 600 relevés. Relevez les watts, la fréquence et la température.

Le **masque de bridage** est un nombre qui indique pourquoi la carte réduit sa fréquence de calcul. Zéro signifie qu’aucune raison n’est signalée. La séance donnait **31 W, 585 MHz, 46 à 47 °C**. Un masque nul est compatible avec le repos. Vérifiez séparément que la règle `lab:gpu_throttle_hw_slowdown` reste à zéro et que les mesures arrivent bien.

</details>

### S4 - Prefill pur contre decode pur

<details>
<summary>Comparer la lecture d’une question et la génération d’une réponse</summary>

Le **prefill** correspond au traitement du texte d’entrée. Le **décodage** produit la réponse, fragment par fragment. Chaque fragment est un *token*. Les [deux profils](../../gitops/bench/profiles/) accentuent une phase sans supprimer l’autre.

Voici les paramètres de la séance historique. Commencez par le texte long envoyé à la passerelle LiteLLM.

```bash
RESULT_TAG="$tag-s4" RATE=0.1 WARMUP=60 DURATION=300 ./lab.sh bench prefill-only --target litellm
```

Après **chaque** essai, remplacez `<dossier>` dans `python3 tests/run_window.py <dossier>` par le répertoire de résultats correspondant. Le [script](../../tests/run_window.py) interroge Prometheus et écrit `server_window.json`. Vérifiez que `meta.json` indique la cible prévue, que le résumé contient les réussites et erreurs et que les mesures sont présentes. Le tableau Grafana 08 complète la lecture, notamment pour la part du prefill.

Une fois la première mesure enregistrée, passez à la réponse longue demandée directement à vLLM. Refaites la même collecte.

```bash
RESULT_TAG="$tag-s4" RATE=0.3 WARMUP=60 DURATION=300 ./lab.sh bench decode-only --target direct
```

Pour mieux isoler les deux phases, refaites les essais en gardant la même cible, par exemple `direct` vers le moteur vLLM. Ajustez le trafic pour que le GPU soit occupé dans des proportions comparables sans file. Conservez les longueurs de texte et l’activité réellement observées. Comparez les indicateurs `dram`, `sm_active`, `tensor`, `power_w`, `sm_clock_mhz` et `mbu`. Le seuil de 0,5 pour `dram ÷ 0,8` dans le [diagnostic](04-diagnostic-et-optimisation.md) est une hypothèse à vérifier. Les [essais de novembre](07-resultats-seance.md#4-decode-pur-contre-prefill-pur) donnaient 0,77 et 0,06 avec des activités et des chemins différents.

</details>

### S2 - Escalier de charge

<details>
<summary>Envoyer de plus en plus de requêtes, un essai à la fois</summary>

Le [script d’escalier](../../tests/gpu_escalier.sh) lance un essai indépendant par débit. Il remplace l’idée initiale d’une montée continue en six paliers. Gardez le tunnel 19090 ouvert et le même scénario pendant tous les paliers.

```bash
TARGET=direct PROFILE=steady RATES="0.5 1.5 2.5" WARMUP=30 DURATION=150 \
  bash tests/gpu_escalier.sh "$tag-escalier"
```

À chaque palier, les 30 premières secondes servent à l’échauffement, puis le banc envoie les requêtes pendant 150 secondes. Un échec du banc interrompt la série. Des requêtes en erreur pendant une surcharge restent des observations utiles. Vérifiez **les trois dossiers** sous `results/`, les paramètres, le résumé des requêtes et la présence de mesures GPU. Si le service ne récupère pas entre deux essais, interrompez la série et relancez les paliers séparément avec des étiquettes neuves.

Relevez le délai avant le premier token, le temps par token, le débit obtenu, la file, la mémoire du cache et l’activité de la carte. Comparez l’instant où le plafond de puissance est signalé à celui où les requêtes s’accumulent. Pour le rendu historique, la [fenêtre GPU dure 120 s](07-resultats-seance.md#5-escalier-de-charge), le résumé client couvre l’essai complet. Ne déduisez pas un rendement énergétique exact de ces deux fenêtres.

</details>

### S3 - Charge soutenue

<details>
<summary>Projet d’essai de 40 minutes, encore à réaliser</summary>

Choisissez d’abord un débit que le service peut tenir sans accumulation et avec des réponses dans les délais que vous avez fixés. Visez environ 80 % de ce débit pendant 40 minutes, avec le profil `steady` et la même cible qu’en S2. Faites tourner en parallèle `bash tests/gpu_snapshot.sh "$tag-soutenu" 2400`. Alignez les heures réelles des relevés.

Suivez la température, la fréquence, la puissance et les raisons de bridage tout au long de l’essai. Arrêtez la charge en cas d’alerte de santé, de dépassement de la limite de fonctionnement ou de ralentissement matériel ou thermique. Définissez à l’avance quand considérer la température stable ([exercice du §7](#7-exercice-à-faire-vous-même)).

Le maximum relevé dans la [série Prometheus](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) était de 68 °C pendant un diagnostic. Ce relevé ponctuel laisse ouverte la question des 40 minutes de fonctionnement.

</details>

### S5 - Balayage d'horloge (si l'environnement l'autorise)

<details>
<summary>Changer un réglage matériel à la fois et le rétablir après chaque essai</summary>

La **limite de puissance** est la consigne en watts. L’**horloge** est la fréquence de travail du GPU en MHz. Modifier l’une ou l’autre affecte toute la carte. Faites-le uniquement sur une carte dédiée dont vous maîtrisez les réglages et que vous pouvez remettre dans son état initial.

1. Relevez les limites autorisées, les fréquences supportées (`SUPPORTED_CLOCKS`), la consigne et le mode de départ. Si l’état initial est inconnu ou si le pilote refuse un réglage, renoncez à l’essai.
2. En novembre, dans le conteneur privilégié du pilote, `nvidia-smi -pl 60` et `-pl 65` ont fixé une limite en watts. Pour des essais séparés, `nvidia-smi -lgc 900,900` et `-lgc 750,750` ont fixé la fréquence. Contrôlez la consigne **et** la fréquence réelle après chaque changement.
3. Reprenez le palier S2 à **1,5 req/s** avec une étiquette par réglage. Comparez au réglage par défaut. Comptez les tokens et les joules sur la même période stable. Relevez aussi les erreurs, le débit et les délais de réponse. Répétez les essais en variant leur ordre.
4. **Après chaque essai, y compris en cas d’erreur**, rétablissez la configuration relevée au départ et vérifiez-la. Sur le T4 de la séance, le retour à 70 W se faisait avec `nvidia-smi -pl 70` et le retour à la fréquence automatique avec `nvidia-smi -rgc`. Ces valeurs dépendent de la carte et de son état initial.

À 900 MHz, [l’estimation du rendement augmente de 21 %](07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge) mais le premier token arrive environ trois fois plus tard. Il reste à comparer cinq fréquences sur chacun des deux profils de S4 pendant au moins cinq minutes par réglage, puis à rechercher le meilleur compromis.

</details>

### S7 - GPU alloué mais inactif

<details>
<summary>Suivre une alerte d’inactivité de son apparition à sa résolution</summary>

Laissez le modèle chargé sans requêtes. Le scénario `gpu-health` ramène de 30 à 5 minutes les deux durées de [LabGPUIdleCost](../../gitops/observability/config/templates/rules.yaml). L’activité moyenne des cinq dernières minutes doit rester sous 1 % pendant cinq minutes. Prévoyez au moins 12 minutes et une marge. Les horaires varient selon le trafic précédent et les évaluations de la règle.

- Dans Prometheus, suivez **la même alerte pour le même GPU**. Notez le premier `pending` (condition détectée) puis `firing` (alerte déclenchée).
- Vérifiez séparément que le récepteur a reçu le message. Relancez du trafic, puis cherchez la résolution `resolved`. Conservez les heures de réception.
- Comparez avec les indicateurs `lab:gpu_allocated_idle` et `lab:gpu_idle_cost_usd_per_hour`. Sur un T4 alloué sans trafic, les valeurs attendues sont 1 et 0,526 au tarif du lab. L’alerte utilise directement l’activité GPU.

Les [13 minutes observées](07-resultats-seance.md#7-gpu-alloué-mais-inactif) séparent deux états dans Prometheus. Le temps de livraison du message reste inconnu.

</details>

### S6 - Comparer deux T4

<details>
<summary>Projet d’essai avec une seconde machine facturée</summary>

Conservez le scénario `gpu-health`. Il demande deux copies du modèle, appelées **réplicas**. Le [modèle de déploiement](../../gitops/serving/chart/templates/llmisvc.yaml) limite leur nombre au nombre de nœuds GPU configurés.

Après `./lab.sh gpu-scale 2`, vérifiez deux nœuds, deux cartes visibles et deux réplicas prêts sur des machines distinctes. Si la capacité manque, vérifiez l’état réellement créé et revenez au nombre de départ. Le quota ne garantit pas la disponibilité.

Pendant 20 minutes, comparez le nombre et la longueur des requêtes reçues par chaque réplica. Le répartiteur peut distribuer le travail de façon inégale. Pour des charges comparables, relevez par carte la température, la puissance, la fréquence et les joules par token. Les agrégats de `run_window.py` mélangent les GPU. Conservez les séries par nœud et par GPU.

Un écart durable de plus de 5 °C ou de plus de 10 % d’énergie par token serait une piste à étudier. Ces seuils restent provisoires. Avec un seul GPU, `lab:gpu_temp_spread_celsius` vaut zéro par construction. Après la collecte, revenez à un nœud avec `./lab.sh gpu-scale 1` si c’était la taille de départ. Vérifiez le nombre réel de machines et de réplicas.

</details>

### S8 - Santé DCGM

<details>
<summary>Interrompre le service du lab pour diagnostiquer une carte libre</summary>

La commande `dcgmi` pilote DCGM depuis le pod `nvidia-dcgm`, le groupe de conteneurs qui exécute ce service. Vérifiez le nœud et l’identifiant du GPU avec `dcgmi discovery -l`. Relevez la configuration de surveillance initiale. Sur le lab jetable, `dcgmi health -s a` active la surveillance et `dcgmi health -c` lit son bilan. Le diagnostic court se lance avec `dcgmi diag -r 1`.

**Avant les niveaux 2 et 3**, enregistrez les résultats précédents et arrêtez le trafic. La commande `./lab.sh scenario gpu-health-diag` publie dans Git un [scénario à zéro réplica](../../gitops/scenarios/gpu-health-diag.yaml). Le service d’inférence devient indisponible. Attendez la synchronisation, contrôlez l’absence de processus vLLM et la mémoire libérée avec `nvidia-smi`.

Exécutez successivement `dcgmi diag -r 2` et `dcgmi diag -r 3`. Relevez les tests réussis, ignorés et échoués, la durée, la température et la puissance. En novembre, le niveau 3 a pris **348 s** sur la carte libre. [Comparez les deux rapports](07-resultats-seance.md#8-dcgm-autonome-et-santé). Enregistrez le bilan de santé avant toute simulation d’erreur. Si vous terminez ici, passez à S10 pour rétablir le service.

</details>

### S9 - Injection d'un XID (test du chemin d'alerte)

<details>
<summary>Dernier essai facultatif, réservé à un lab jetable avec récepteur de test</summary>

Un **XID** est un code d’erreur NVIDIA. L’injection simulée modifie les valeurs que DCGM rapporte. Elle peut laisser une erreur persistante et déclenche une vraie alerte critique. Si la machine doit être réutilisée ou si des notifications sortent du lab, utilisez uniquement les [archives du test](07-resultats-seance.md#9-injection-dun-xid).

Vérifiez que le moteur DCGM utilisé par `dcgmi` est aussi celui de l’exporteur et que la carte de test porte bien l’identifiant 0. Le 17 novembre, `dcgmi test --inject --gpuid 0 -f 230 -v 79` a écrit **79** dans le champ **230**, celui des XID. Vérifiez la valeur dans `dcgmi dmon -e 230` et Prometheus (`DCGM_FI_DEV_XID_ERRORS`), puis le passage de `LabGPUXidError` à `firing` et son arrivée au récepteur. Contrôlez le nom du nœud dans le message ([D-43](../DECISIONS.md)).

Un diagnostic réussi ne supprime pas l’erreur simulée. Conservez les horaires et le contexte, puis fermez le lab jetable.

</details>

### S10 - Analyse (sans cluster)

**Avant de fermer le lab**, même si une expérience a échoué, terminez les contrôles suivants.

1. **Sauvegardez les preuves avant chaque remplacement et avant la destruction.** Conservez les réglages, heures, fichiers client et serveur, séries GPU brutes, rapports DCGM et événements d’alerte. Vérifiez leur contenu et retirez les données sensibles avant tout partage. Les fichiers `.log` restent locaux. L’export `snapshot-metrics` ne couvre qu’une sélection de mesures.
2. **Rétablissez les réglages.** Vérifiez la puissance et la fréquence, la surveillance et le nombre de machines. Gardez `GPU_NODES` cohérent avec la taille souhaitée pour les appels suivants. Fermez les tunnels avec `Ctrl+C`.
3. **Restaurez le choix initial dans Git** si vous l’avez changé, avec `./lab.sh scenario <nom-initial>` en remplaçant le nom. Cela produit un nouveau commit et un envoi vers le dépôt distant. Vérifiez le fichier, la révision publiée et l’état d’Argo CD. Si le service doit rester disponible et qu’aucune erreur n’a été injectée, contrôlez `./lab.sh status` puis `./lab.sh smoke`.
4. **Pour le lab jetable**, confirmez le groupe de ressources visé avant `./lab.sh down`. Cette commande détruit l’ensemble du lab, y compris les disques de mesures. Vérifiez la disparition des ressources Azure prévues. Le choix du scénario dans Git persiste après destruction. [Cycle de vie et coûts](../RUNBOOK.md#cycle-de-vie-coût).

Vous pouvez ensuite analyser les fichiers hors ligne. Pour chaque conclusion, donnez la mesure, la durée, le fichier source et une limite de l’essai.

## 4. Ce qu'on ne fait pas, et pourquoi

La séance n’endommage aucun composant. Elle vérifie la détection d’erreurs simulées. Les mises à jour du pilote ou des machines, le remplacement d’un nœud sous trafic, le partage du GPU entre applications et la cohabitation du chat avec un modèle d’embeddings sortent du cadre de cette étude. Le T4 ne propose pas le découpage matériel MIG.

<details>
<summary>Pourquoi le lab n’a pas déployé NVSentinel</summary>

NVSentinel surveille les pannes de GPU. D’après les [sources consultées en novembre 2026](SOURCES.md), les trois points suivants ont motivé la décision.

- NVIDIA listait Volta, Ampere, Hopper, Ada et Blackwell parmi les architectures validées. Le T4 appartient à la famille Turing.
- Le projet demandait cert-manager 1.21 ou plus. Le lab utilisait 1.17.4 avec KServe 0.21.0. Il restait à vérifier la compatibilité d’une mise à jour.
- Le lab disposait de Kubernetes 1.34 et de DCGM autonome. Il aurait aussi fallu héberger MongoDB avec un stockage persistant.

Le mode d’observation seul convenait à l’objectif. Pour cette séance, les [indicateurs Prometheus](02-kpi.md) reprennent une partie des contrôles de santé GPU d’AKS, sans correction automatique.

</details>

## 5. Préparation (gratuite) et vérifications avant la séance

Vous pouvez inspecter ces fichiers sans rien exécuter. Ils servent aussi à vérifier ce qu’une nouvelle séance modifierait.

| Fichier | Point à vérifier |
|---|---|
| [gpu-health](../../gitops/scenarios/gpu-health.yaml) et [gpu-health-diag](../../gitops/scenarios/gpu-health-diag.yaml) | Le premier sert le modèle et raccourcit le délai d’alerte. Le second demande zéro réplica. |
| [Profils](../../gitops/bench/profiles/) et [escalier](../../tests/gpu_escalier.sh) | Longueurs des textes, cible réelle, durée et débit de chaque essai. |
| [Relevé de la carte](../../tests/gpu_snapshot.sh) et [fenêtre serveur](../../tests/run_window.py) | Le premier enregistre notamment les colonnes `pviol` et `tviol`. Le second calcule des moyennes et le maximum du cache. |
| [État des règles](../../results/session-gpu-2026-11-17/prometheus/rules-state.tsv) | 14 règles dans le groupe `lab.gpu_health` parmi 359 règles évaluées. La séance rapporte au moins une série pour chacun des 36 panneaux des tableaux 07 et 08. Leur rendu visuel reste à vérifier. |
| [Configuration du GPU Operator](../../gitops/platform/gpu-operator/values.yaml) | `dcgm.enabled` active le moteur autonome utilisé par l’exporteur ([D-42](../DECISIONS.md)). |
| [Bilan des essais](07-resultats-seance.md) | Le pilote a accepté `-pl`, `-lgc` et `-rgc`. L’option `-ac` et le coût de `--enable-mfu-metrics` sur le débit par rapport à `baseline-7b` restent à étudier. |

## 6. À retenir

- Un modèle peut occuper de la mémoire et consommer de l’électricité même sans calcul en cours.
- Un test matériel a besoin de ressources disponibles. Lisez le message d’échec et vérifiez les conditions du test.
- Pour chaque essai, séparez ce que vous avez mesuré, ce que vous en déduisez et ce qu’il reste à tester.

## 7. Exercice (à faire vous-même)

Le [relevé du pilote](../../results/gpu-2026-11-17-statique/nvidia-driver-daemonset-nssxp-nvidia-smi-q.txt) indique une température maximale de fonctionnement de **85 °C**. Le [CSV de la séance](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) atteint **68 °C** dans la colonne `temp_c`.

Quelle marge reste-t-il à cet instant ? Pouvez-vous valider S3 avec ce seul chiffre ? Écrivez un critère de stabilité et une condition d’arrêt avant d’ouvrir le corrigé.

<details>
<summary>Corrigé · Distinguer une marge de température et une stabilité dans le temps</summary>

La marge est de **85 − 68 = 17 °C**. Ce point a été relevé pendant un diagnostic. S3 demande 40 minutes de charge suivie. Un maximum isolé ne dit pas si la température monte encore.

Exemple de critère pour ce lab, à fixer avant l’essai. Sur les dix dernières minutes à charge stable, vérifiez que les relevés sont complets et que la différence entre le maximum et le minimum est inférieure à 1 °C. Sur les 40 minutes, contrôlez la marge thermique et l’absence d’alertes de santé.

Suspendez la charge si la température atteint la limite de fonctionnement ou si `lab:gpu_throttle_hw_slowdown` signale un ralentissement matériel ou thermique. La [règle](../../gitops/observability/config/templates/rules.yaml) examine les bits `0x8`, `0x20`, `0x40` et `0x80`. Le seul bit `0x4` correspond au plafond logiciel de puissance. À lui seul, il ne signale pas une surchauffe.

</details>

[Lire les résultats et leurs limites](07-resultats-seance.md) · [Retour à l’accueil GPU](README.md)
