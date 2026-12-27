# TP · Deux T4, 480 requêtes et un routeur llm-d

[Formation](README.md) · [Exercice interactif](atelier.html#tp-llmd) · [Carnet](CARNET.md#tp-llm-d) · [Fiche llm-d](../services/llm-d-epp.md) · [Données du TP](../../results/2026-12-23-tp-llmd-2t4/)

**20 minutes, hors ligne.** Un collègue vous dit « Avec le routeur, le chat commence presque deux fois plus vite. Activons-le pour tout le monde. » Quelle mesure a-t-il lue ? Que lui répondez-vous pour les personnes qui attendent le plus longtemps ?

## 1. Dessiner le trajet

Le 23 décembre 2026, sur Azure Kubernetes Service (AKS), deux machines ont fait tourner chacune une copie de Qwen 2.5 7B AWQ sur une carte NVIDIA T4. Une copie s’appelle un **réplica**. Ici, chacune tourne dans un **pod**, l’unité que Kubernetes place sur une machine. **vLLM** est le programme qui exécute le modèle.

| Essai | Trajet de la question |
|---|---|
| 1 · `gateway` | Le client envoie la question à la passerelle Istio. Celle-ci demande à llm-d de choisir un pod, puis transmet la question au pod A ou B. |
| 2 · `direct` | Le client contacte le service Kubernetes des deux pods vLLM. La connexion aboutit à A ou B sans passer par Istio ni llm-d. |

Le composant de llm-d qui choisit le pod s’appelle **EPP** (*Endpoint Picker*). Les trois tests de chat préalables sont passés par LiteLLM. Les deux essais du tableau contournent LiteLLM.

Le [profil de charge](../../gitops/bench/profiles/shared-prefix.yaml) utilise quatre consignes communes de 1 024 tokens, avec 16 utilisateurs simulés par consigne. Un **token** est un morceau de texte. Chaque question ajoute 128 tokens et demande 128 tokens de réponse en streaming. Le banc vise deux requêtes par seconde pendant 120 secondes par trajet.

## 2. Les deux cartes ont-elles servi ?

Un **compteur** cumule les événements depuis le démarrage du programme. Prenez la différence entre les relevés de fin et de début. Les deux pods sont restés les mêmes, sans redémarrage.

| Compteur | Avant la passerelle | Après la passerelle | Après l’accès direct |
|---|---:|---:|---:|
| Réponses réussies du pod A · `45nzc` | 3 | 121 | 244 |
| Réponses réussies du pod B · `l62ks` | 0 | 122 | 239 |
| Tentatives de sélection par llm-d | 3 | 243 | 243 |

**À vous.** Combien de réponses chaque pod a-t-il fournies dans chaque essai ? Quelle ligne prouve que le routeur a été sollicité ? Vérifiez vos calculs dans les relevés [passerelle](../../results/2026-12-23-tp-llmd-2t4/gateway.json) et [direct](../../results/2026-12-23-tp-llmd-2t4/direct.json).

<details>
<summary>Corrigé · Les trois premières réponses changent le calcul</summary>

- Passerelle — A a servi 121 − 3 = **118** réponses et B en a servi **122**. Le compteur de llm-d a augmenté de **240**.
- Direct — A a servi 244 − 121 = **123** réponses et B en a servi 239 − 122 = **117**. Le compteur de llm-d a augmenté de **0**.

Les deux GPU ont travaillé dans les deux essais. La répartition des réponses seule ne permet donc pas de savoir si le routeur était utilisé. Le compteur `llm_d_epp_scheduler_attempts_total` apporte l’information manquante.

</details>

## 3. Qui a attendu ?

Le **TTFT** mesure le temps avant le premier morceau de réponse. La **durée totale** va jusqu’à la fin de la réponse. La **médiane** (p50) partage les observations en deux moitiés. Au **p95**, environ 95 % des observations sont au-dessous de la valeur indiquée et 5 % au-dessus.

| Mesure côté client | Passerelle et llm-d | Accès direct |
|---|---:|---:|
| Réponses réussies | 240 sur 240 | 240 sur 240 |
| TTFT médian | 126 ms | 233 ms |
| TTFT p95 | 1,929 s | 0,816 s |
| Durée totale médiane | 4,257 s | 4,654 s |
| Durée totale p95 | 11,483 s | 7,559 s |

Les valeurs viennent des rapports du palier [passerelle](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/stage_0_lifecycle_metrics.json) et [direct](../../results/2026-12-23-baseline-7b-shared-prefix-direct-tp-llmd-154746/stage_0_lifecycle_metrics.json).

**À vous.** Ouvrez la ligne 9 du [CSV passerelle](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/requests.csv), en comptant l’en-tête. Lisez `error` et `ttft`, puis calculez `end − start`. Appliquez les [seuils interactifs du lab](../../gitops/observability/config/values.yaml) à cette réponse. Il faut une réussite, un premier token en 5 s au plus et une réponse complète en 30 s au plus.

<details>
<summary>Corrigé · Une réussite peut arriver trop tard</summary>

À la ligne 9, `error = 0`. La réponse a commencé après **5,499 s** et s’est terminée après **14,988 s**. Elle dépasse le premier seuil. Au total, **239 sur 240** respectent les deux délais via la passerelle, et **240 sur 240** en [accès direct](../../results/2026-12-23-baseline-7b-shared-prefix-direct-tp-llmd-154746/requests.csv). Ces chiffres s’appliquent aux deux minutes testées.

Le collègue a lu la médiane. Même avec un p95 de 1,929 s, le premier token a mis plus de 5 s à arriver pour une requête. Pour vérifier un délai promis, comptez directement les dépassements.

</details>

**Quand a-t-on envoyé les requêtes les plus lentes ?** Dans chaque CSV, calculez le temps écoulé depuis le premier envoi avec `start − min(start)`. Les lignes ne sont pas triées par heure d’envoi. Comptez les durées totales de plus de 10 s pour les envois des 20 premières secondes, puis pour les suivants.

<details>
<summary>Corrigé · Le classement change en cours d’essai</summary>

Via la passerelle, **19 des 38** premières requêtes ont pris plus de 10 s, soit une sur deux. Aucune des 202 suivantes n’a dépassé 10 s. En direct, aucune des 240 n’a dépassé 10 s.

| Moment de l’envoi | Trajet | Requêtes | TTFT p95 | Durée totale p95 |
|---|---|---:|---:|---:|
| Avant 20 s | Passerelle | 38 | 3,014 s | 14,686 s |
| Avant 20 s | Direct | 34 | 2,011 s | 9,190 s |
| À partir de 20 s | Passerelle | 202 | 0,250 s | 6,209 s |
| À partir de 20 s | Direct | 206 | 0,414 s | 7,156 s |

Au début, les deux p95 sont plus élevés via la passerelle. Ensuite, ils sont plus bas. Pour les envois **entre 100 et 120 s**, le p95 de durée totale est très proche sur les deux trajets (4,46 s et 4,50 s). Le découpage à 20 s aide à lire ces données. Il ne prouve ni la cause du ralentissement ni la durée d’un préchauffage.

**Ma réponse en relève** — « Le premier token médian arrive 107 ms plus tôt via la passerelle. Je garde les premiers envois dans le bilan, car ils concentrent tous les dépassements de 10 s. Avant de généraliser, je répéterais les essais en alternant leur ordre et en comparant séparément le début et la suite. »

</details>

## 4. Le cache explique-t-il le résultat ?

Quand plusieurs questions commencent par le même texte, vLLM peut réutiliser des calculs conservés en mémoire sur le GPU. C’est le **cache de préfixes**. Chaque copie possède son propre cache.

**À vous.** Calculez la part des tokens retrouvés en cache. Additionnez d’abord les deux pods. Pour la passerelle, le calcul est `(128416 + 132960) / (135936 + 140544)`. Pour l’accès direct, utilisez `(129024 + 122208) / (141696 + 134784)`.

<details>
<summary>Corrigé · Quelle conclusion résiste aux mesures ?</summary>

Le cache a fourni **94,54 %** des tokens consultés via la passerelle et **90,87 %** en direct. Les quatre consignes peuvent tenir en mémoire sur chaque carte. Même en accès direct, vLLM peut donc réutiliser une grande partie du texte.

La passerelle a été testée en premier, à 15 h 44 UTC, puis l’accès direct à 15 h 48, sans vider les caches entre les deux. Le second essai a donc pu profiter des calculs du premier. Chaque trajet n’a été testé qu’une fois et le nombre d’envois diffère dès les 20 premières secondes. L’écart de **3,67 points** entre les taux de réutilisation ne prouve pas que le cache explique les délais.

Le trajet direct contourne à la fois Istio et llm-d. Pour isoler l’effet du routage par préfixe, gardez la même passerelle, rejouez les mêmes questions au même rythme avec un état initial du cache comparable et faites varier uniquement ce critère de routage.

Les [relevés GPU de la passerelle](../../results/2026-12-23-tp-llmd-2t4/gateway-gpu.csv) et [de l’accès direct](../../results/2026-12-23-tp-llmd-2t4/direct-gpu.csv) montrent souvent 100 % d’activité. La file `vllm:num_requests_waiting` vaut zéro à chaque relevé. Une attente brève entre deux relevés reste possible. L’activité seule ne justifie pas une troisième carte.

</details>

## 5. Où placer Run:ai ?

**Exercice fictif.** Une carte sert le chat, l’autre traite un lot de documents. Le trafic augmente pour quatre minutes. Si KEDA demande une copie supplémentaire du chat, qui choisit la carte, et qui choisit où envoyer la prochaine question ?

<details>
<summary>Corrigé · Trois décisions différentes</summary>

1. **KEDA** peut demander plus de réplicas en fonction de la charge. L’essai réel utilisait deux réplicas fixes.
2. **Kubernetes**, avec un ordonnanceur comme **Run:ai** dans cette hypothèse, décide quels travaux peuvent obtenir les GPU d’après les ressources et les priorités. Avant d’interrompre le lot, vérifiez s’il est possible de le reprendre.
3. **llm-d** choisit entre les copies prêtes pour chaque requête. Il ne libère aucune carte.

Dans le [relevé de démarrage](../../results/2026-12-23-tp-llmd-2t4/configuration.json), les deux pods créés à 15 h 37 min 01 s UTC étaient prêts après **5 min 44 s** et **5 min 57 s**. Si une nouvelle copie prend autant de temps, elle arrivera après le pic. Mesurez aussi le délai sur un nœud déjà préparé avant de décider. [Revoir le démarrage à froid](06-demarrage-a-froid.md).

La plateforme complète Run:ai est restée un exercice sur papier. Le lab utilise AKS 1.34.13 et [GPU Operator 26.7.2](../../gitops/root/versions.yaml). La [matrice NVIDIA Run:ai 3.0](https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/installation-and-configuration/support-matrix) indique Kubernetes 1.35 à 1.37 et GPU Operator 25.10 à 26.7.1. Le [TP KAI Scheduler](tp-kai-2t4.md) montre ce qui a été testé séparément sur les deux T4 avec le moteur d’ordonnancement autonome.

</details>

## Vérifier sans redémarrer Azure

Depuis la racine du dépôt, exécutez `python3 results/2026-12-23-tp-llmd-2t4/verifier.py` avec Python 3.10 ou plus récent. Le script relit les CSV et les compteurs locaux. Le [relevé d’arrêt](../../results/2026-12-23-tp-llmd-2t4/arret-azure.json) conserve l’état d’AKS et les nombres d’instances observés en fin de séance.

**Piège de mesure.** Les CSV totalisent 34 941 et 30 669 tokens de sortie côté client. Les deux rapports du palier indiquent chacun 30 720 côté serveur dans `successes.output_tokens.total`. Le validateur signale des écarts sur [12 requêtes via la passerelle](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/validation.json) et [6 en direct](../../results/2026-12-23-baseline-7b-shared-prefix-direct-tp-llmd-154746/validation.json). Les horodatages permettent de reproduire les délais. Pour une comparaison de débit en tokens, il faudra d’abord réconcilier ces compteurs.
