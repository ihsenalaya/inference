# Expérience V1 · Peut-on réduire l’attente quand le texte à lire est long ?

[Accueil SRE](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Mesures par classe](SLO.md) · [Glossaire](GLOSSAIRE.md)

**État au 23/12/2026 — expérience préparée, non exécutée.** Le rendu de la configuration a été vérifié avec `helm template`. Le démarrage et les performances de la version B sur le T4 restent à vérifier.

Quand vous posez une question accompagnée de plusieurs pages de texte, combien de temps attendez-vous avant de voir la réponse commencer ? Ce TP cherche à réduire ce délai en changeant la version du logiciel qui fait tourner le modèle.

**Pour débuter**, lisez les sections 1 et 2, puis essayez le [calcul de la section 4](#4-règle-de-décision-écrite-avant-de-mesurer). Tout se fait hors ligne avec les fichiers du dépôt. La section 3 est facultative. Elle utilise des ressources Azure payantes et publie des changements dans Git.

## 1. Pourquoi le premier token peut tarder

### Lire une mesure existante sans lancer le lab

En **RAG**, le modèle reçoit une question accompagnée de documents. Le lab imite ce cas en générant un texte long, appelé *prompt*, puis en demandant une réponse courte. Il ne teste pas la recherche des documents.

Avant de répondre, le modèle lit le prompt. Cette étape s'appelle le **prefill**. Le délai jusqu'au premier morceau de réponse, ou *token*, s'appelle le **TTFT**. Le client le mesure depuis l'envoi de la requête. Il inclut aussi le trajet réseau et l'attente dans la file.

Ouvrez le [résultat du 17 novembre](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json). Le banc a envoyé environ une requête toutes les dix secondes, soit 0,1 requête par seconde (req/s).

| Champ du fichier | Valeur | Ce que vous pouvez en déduire |
|---|---:|---|
| `requests` et `errors` | 60 et 0 | Toutes les requêtes ont reçu une réponse. |
| `ttft_p50` | 4,59 s | La moitié des réponses commencent en environ 4,6 s ou moins. C'est la médiane. |
| `ttft_p95` | 13,21 s | Environ 95 % des réponses commencent dans ce délai. Le p95 décrit les attentes longues. |
| `bad_ttft` | 5 | Cinq réponses ont mis plus de 10 s à commencer. |
| `good` | 53 | 53 réponses ont commencé en 10 s ou moins **et** fini en 30 s ou moins. |

**À vous.** Si l'objectif est de recevoir le premier token en 10 s pour 95 % des requêtes, combien en fallait-il sur 60 ?

<details>
<summary>Vérifier le calcul</summary>

Il en fallait 57. On en compte 60 − 5 = 55, soit 91,7 %. Le chiffre 53 répond à une autre question, celle du respect des **deux** délais. Ces 53 réponses en 600 s donnent un débit utile (*goodput*) de 0,088 req/s. Cet essai court décrit la séance du jour. Les [objectifs de service](SLO.md) se jugent séparément sur 30 jours.

</details>

### Pourquoi essayer une version plus ancienne ?

**vLLM** est le logiciel qui exécute le modèle. Pour relier les mots du texte entre eux, il effectue un calcul appelé **attention**. Plusieurs programmes, appelés *backends*, savent faire ce calcul. Les [journaux de référence](../BASELINE.md) indiquent que vLLM v0.32.0 a choisi `TRITON_ATTN` sur le GPU NVIDIA T4.

**Hypothèse.** Une version antérieure de vLLM pourrait sélectionner un autre backend, par exemple FlashInfer, et réduire le TTFT sur les prompts longs. Pour le vérifier, il faut lire le nom du backend choisi puis mesurer le délai côté client.

La [décision D-46](../DECISIONS.md) s'appuie sur le [signalement nº 47549](https://github.com/vllm-project/vllm/issues/47549) concernant la perte de FlashInfer sur les GPU Turing à partir de v0.24.0. Au relevé du 23/12/2026, la [correction proposée nº 55380](https://github.com/vllm-project/vllm/pull/55380) restait ouverte. Ses mesures portaient sur une RTX 2080 Ti. L'effet sur le T4 du lab reste inconnu.

## 2. Ce qu'on compare

Un **scénario** est un fichier qui fixe les réglages du lab. L'**image** contient le logiciel et ses bibliothèques. Son identifiant `sha256` permet de vérifier quelle image a été demandée. Le tableau n'en montre que le début.

| Réglage | A — référence | B — essai |
|---|---|---|
| Scénario | [`baseline-7b`](../../gitops/scenarios/baseline-7b.yaml) | [`attn-v0-23`](../../gitops/scenarios/attn-v0-23.yaml) |
| vLLM | v0.32.0 | v0.23.0 |
| Début de l'identifiant | `sha256:befccf0e` | `sha256:6d8429e3` |
| Copies du modèle en service | 1 sur un seul T4 | 1 sur le même T4 |

A demande deux copies, appelées **réplicas**. Sur Azure, le [modèle de déploiement](../../gitops/serving/chart/templates/llmisvc.yaml) limite leur nombre à celui des machines équipées d'un GPU, appelées **nœuds GPU**. Avec un seul nœud GPU, on obtient une copie pour A comme pour B. Le service s'interrompt pendant son remplacement.

Gardez le même modèle Qwen2.5-7B-Instruct-AWQ, ses [réglages explicites](../../gitops/serving/chart/values.yaml) et le trajet par LiteLLM, la passerelle qui reçoit les requêtes. Le [profil long-prompt](../../gitops/bench/profiles/long-prompt.yaml) demande 2 000 à 3 500 tokens en entrée et 16 à 64 en sortie. Les textes sont synthétiques.

**Ce que vous cherchez.** Sur trois répétitions par version, la cible fixée à l'avance est une baisse du TTFT d'au moins **20 % pour le p50 et 50 % pour le p95**, à qualité et erreurs comparables. L'essai de novembre sert à apprendre à lire les chiffres. Il faut remesurer A dans la même séance que B.

## 3. Protocole sur Azure

> **Facultatif, niveau avancé, payant.** Les six essais occupent au minimum 66 min, échauffement compris. Ajoutez le démarrage du cluster, les changements d'image et les contrôles. Avec le [tarif historique du lab](../guide/06-cycle-de-vie-et-couts.md), deux heures à 0,708 $/h représentent environ 1,42 $ pour les nœuds. Fixez une heure limite et lisez la [clôture](#clôture-y-compris-si-lessai-est-interrompu) avant de commencer.

Pour vous entraîner au calcul sans toucher au cluster, [passez directement à l’exemple fictif](#4-règle-de-décision-écrite-avant-de-mesurer).

<details>
<summary>Afficher le protocole avancé, de la préparation au retour à la version A</summary>

### Avant le premier essai

1. Suivez la [préparation Bash et AKS](../RUNBOOK.md#préparation) depuis la racine du dépôt. Réservez ce TP à un lab Azure dédié, avec un seul T4 (`GPU_NODES=1`) et sans autre trafic. Le simulateur local ne reproduit pas le calcul du T4.
2. Argo CD applique au cluster la configuration publiée dans Git. Vérifiez le [scénario actif](../../gitops/active-azure.yaml) local et celui de la branche suivie par Argo CD. Les deux doivent indiquer `baseline-7b`. Avec `git status --short --branch`, vérifiez que la branche correspond à `GIT_REVISION` et qu'aucun changement local ne sera publié par erreur. Vérifiez l'index Git (les fichiers préparés pour le prochain commit) avec `git diff --cached --name-only`. Il doit rester vide. Les passages à B et à A publient chacun un commit sur `origin`. Si vous ne pouvez pas publier ces deux changements, arrêtez-vous ici.
3. Préparez dix questions fixes avec les réponses attendues. Exemple pour vérifier la lecture d'un document fictif — « Le colis bleu porte le code P17 et le vert le code P71. Quel est le code du colis vert ? Réponds uniquement par le code. » Réponse attendue **P71**. Incluez des textes longs et gardez le même ordre pour A et B.
4. Si vous créez le lab pour cette séance, lancez `./lab.sh preflight` pour contrôler les prérequis, puis `./lab.sh up` pour créer les ressources facturées et vérifier le service. Un échec après le début de la création peut laisser des ressources actives. Passez alors à la clôture.

### Série A, puis série B

**Étape 1 — Vérifier ce qui tourne.** Dans chaque terminal, sélectionnez le contexte AKS indiqué dans le [runbook](../RUNBOOK.md#préparation). Dans le premier terminal, lancez ces contrôles pour chaque version.

```bash
./lab.sh status
kubectl -n inference get pods -l kserve.io/component=workload -o wide
kubectl -n inference get pods -l kserve.io/component=workload \
  -o custom-columns='POD:.metadata.name,IMAGE:.spec.containers[*].image'
kubectl -n inference logs -l kserve.io/component=workload -c main --tail=-1 \
  | grep -Ei 'attention|flashinfer|triton|version'
```

Attendez que les applications soient synchronisées et saines (`Synced`, `Healthy`) et qu'un seul pod vLLM soit prêt (`1/1`). Un **pod** est ici l'instance du serveur de modèle. Notez le nœud, l'image, le nombre de redémarrages et la ligne qui indique le backend **choisi**. Une simple liste de candidats ne suffit pas. Si le choix reste ambigu, vérifiez le journal complet avant de mesurer.

**Étape 2 — Ouvrir la collecte.** Dans le deuxième terminal, après le test de démarrage, laissez tourner ce tunnel vers Prometheus, le service qui conserve les mesures du cluster.

```bash
kubectl -n monitoring port-forward svc/kps-prometheus 19090:9090
```

Dans le premier terminal, `curl -fsS http://127.0.0.1:19090/-/ready` doit confirmer que Prometheus est prêt. Le port 9090 ouvert par `./lab.sh ui` ne suffit pas aux scripts.

**Étape 3 — Mesurer une fois, puis vérifier.** Dans le premier terminal, choisissez une seule fois l'identifiant de séance et la version de départ.

```bash
seance="v1-$(date +%Y%m%d-%H%M%S)"
version=v32
```

Lancez le bloc ci-dessous avec `essai=1`. Une fois le résultat vérifié, relancez-le avec `essai=2`, puis `essai=3`. Gardez un identifiant différent pour chaque essai afin de préserver les fichiers.

```bash
essai=1
ALIAS=lab-rag RAG_RATE=0.1 DURATION=600 WARMUP=60 \
  TAG="${seance}-${version}-r${essai}" bash tests/classes.sh rag
```

[Le script](../../tests/classes.sh) lance une tâche sur le cluster (un **Job**). Elle envoie les requêtes via LiteLLM avec la clé de la classe RAG. Elle prévoit 60 s d'échauffement pour stabiliser le moteur puis 600 s de mesure, soit 60 envois visés. `ALIAS=lab-rag` sélectionne les métriques LiteLLM de cette classe. Attendez la fin du Job et vérifiez le dossier `results/<date>-<scénario>-long-prompt-class-<séance>-<version>-r<numéro>/` avant de poursuivre.

| Fichier à conserver | Contrôle |
|---|---|
| `meta.json` et `config.yaml` | scénario attendu, cible `litellm`, modèle `qwen-7b-awq`, date, révision Git locale et durées des deux paliers |
| `stage_1_lifecycle_metrics.json` | dans `load_summary`, comparer `requested_rate` et `achieved_rate`. Vérifier les envois, les échecs et les longueurs des prompts et sorties. Le palier 0 sert à l'échauffement |
| `requests.csv` et `goodput.json` | mesures individuelles et bilan client, dont `window_s=600`, `requests`, `errors`, `good`, `ttft_p50` et `ttft_p95` |
| `server_window.json` | fenêtre estimée de 570 s. Vérifier `waiting` (file), `tensor` et `sm_active` (activité du GPU), puis les champs `litellm_*`. Une valeur absente ne vaut pas zéro |

Si un fichier manque ou si le débit dérive, conservez l'essai, notez l'écart et cherchez la cause. Le script des classes s’arrête si le banc échoue. Il calcule le bilan client avant la collecte serveur. Pour refaire celle-ci, rétablissez le tunnel et suivez le [runbook de mesure](../RUNBOOK.md#mesurer) tant que Prometheus est disponible.

**Étape 4 — Contrôler les réponses et garder les preuves.** Après les trois mesures, soumettez les dix questions à la version encore active. Utilisez le même client, le même modèle, la température 0 et la même limite de sortie. Comparez au résultat attendu, en distinguant erreur de fond et différence de formulation. Le test `smoke` seul ne fait pas cette comparaison.

<details>
<summary>Exemple pour envoyer une question avec curl</summary>

Pour ce contrôle de qualité uniquement, ouvrez un accès local direct au modèle dans un troisième terminal relié au même cluster. Cette requête ne passe pas par LiteLLM. Laissez-la hors des mesures de vitesse.

```bash
kubectl -n inference port-forward svc/qwen-7b-awq-kserve-workload-svc 18000:8000
```

Dans le premier terminal, testez la première question.

```bash
curl -fsS -m 120 http://127.0.0.1:18000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  --data '{
    "model": "Qwen/Qwen2.5-7B-Instruct-AWQ",
    "temperature": 0, "max_tokens": 64,
    "messages": [{"role":"user","content":"Le colis bleu porte le code P17 et le vert le code P71. Quel est le code du colis vert ? Réponds uniquement par le code."}]
  }'
```

Cherchez `P71` dans le champ `choices[0].message.content`. Reprenez le test avec les neuf autres questions. Fermez cet accès avec `Ctrl+C` dans le troisième terminal.

</details>

Sauvegardez les réponses, les dossiers de résultats complets, le nom du nœud, les réglages et le journal de démarrage de vLLM avant de remplacer le pod. Écartez les données sensibles des extraits partagés.

**Étape 5 — Passer de A à B.** Après la sauvegarde de A, revérifiez la branche et l'index Git comme au départ. La commande suivante [publie le changement](../RUNBOOK.md#changer-de-scénario) et demande à Argo CD de synchroniser le cluster.

```bash
./lab.sh scenario attn-v0-23
```

Refaites l'étape 1. Vérifiez le même nœud et l'image B. Si B ne démarre pas, conservez le message d'erreur et passez à la clôture. Si le backend reste identique ou inconnu, vous pourrez comparer les deux versions de vLLM. L'effet d'un changement de backend restera indéterminé.

Pour mesurer B, gardez le tunnel ouvert, réglez `version=v23` sans modifier `seance`, puis refaites les étapes 3 et 4.

### Clôture, y compris si l'essai est interrompu

1. Arrêtez les nouveaux essais. Si le cluster est accessible, vérifiez les Jobs encore actifs avec `kubectl -n inference get jobs`. Interrompre le terminal peut laisser le Job tourner. Attendez sa fin avant de changer de version. Sauvegardez les résultats disponibles et le motif d'un éventuel arrêt. L'export facultatif `./lab.sh snapshot-metrics` couvre une partie des métriques et reste à valider sur cluster.
2. Si le scénario a changé, contrôlez à nouveau la branche et l'index puis lancez `./lab.sh scenario baseline-7b`. Vérifiez le retour de A dans Git et sur le cluster avec l'étape 1. Si la publication échoue, signalez le scénario resté actif. Détruire le cluster ne modifie pas Git.
3. Fermez le tunnel avec `Ctrl+C` dans le deuxième terminal. Si le service est disponible, lancez `./lab.sh smoke` pour vérifier la reprise. Ce test a lui-même besoin du port 19090.
4. Si le lab a été créé uniquement pour cette séance, vérifiez le périmètre puis terminez par `./lab.sh down`. Cette commande demande confirmation et détruit les ressources du lab, y compris les disques de mesures. Vérifiez la [fin de la destruction](../guide/06-cycle-de-vie-et-couts.md). Pour un cluster préexistant, respectez le mode d'arrêt convenu avec son propriétaire.

</details>

## 4. Règle de décision (écrite avant de mesurer)

Relevez les trois p50 puis les trois p95 de chaque version dans `goodput.json`. Calculez la moyenne de chaque série et notez son minimum et son maximum pour voir la variation entre essais. Calculez séparément la baisse du p50 et celle du p95.

**Baisse en % = 100 × (moyenne A − moyenne B) / moyenne A.** Une valeur négative indique un ralentissement.

**Exercice avec des chiffres fictifs.** Aucune mesure de B n'est disponible. Calculez la baisse pour chaque ligne. Les deux objectifs de 20 % et 50 % sont-ils atteints ?

| TTFT | Trois essais A (s) | Trois essais B (s) |
|---|---|---|
| p50 | 4, 5, 6 | 3, 4, 5 |
| p95 | 11, 12, 13 | 6, 7, 8 |

<details>
<summary>Voir le calcul et la conclusion</summary>

| TTFT | Moyenne A → B | Calcul de la baisse | Cible atteinte ? |
|---|---|---|---|
| p50 | 5 s → 4 s | 100 × (5 − 4) / 5 = 20 % | oui |
| p95 | 12 s → 7 s | 100 × (12 − 7) / 12 ≈ 41,7 % | non |

Dans cet exemple, la réponse typique commence plus vite. Le p95 aurait dû tomber à **6 s ou moins** pour atteindre la seconde cible. Le gain recherché sur les deux indicateurs reste donc à démontrer.

</details>

### Interpréter une future mesure

| Situation réelle | Conclusion à écrire |
|---|---|
| Deux cibles atteintes, qualité et erreurs comparables, essais stables | Résultat encourageant pour ce modèle et cette charge. Confirmer par des répétitions. |
| Une cible manquée, forte variation, qualité dégradée ou échecs supplémentaires | Décrire les écarts et les compromis. Vérifier si les requêtes les plus lentes ont échoué et disparu des percentiles. |
| Backend identique, inconnu ou image incompatible | La comparaison prévue entre backends reste sans réponse. Joindre le journal utile. |

## 5. Risques connus

- **Peu de données.** Avec 60 envois, quelques réponses suffisent à déplacer le p95. Le [bruit mesuré sur un autre profil](../formation/01-mesurer-sans-se-tromper.md) ne se transpose pas au RAG.
- **Plusieurs changements possibles.** L'image B peut changer les bibliothèques, les calculs sur les poids compressés (AWQ) et les réglages internes. Même si B choisit FlashInfer et répond plus vite, il faudrait tester les deux backends dans une même image pour isoler l'effet de l'attention.
- **Compatibilité.** Les noms de métriques ou certains arguments peuvent varier. L'option `--enable-mfu-metrics` est absente des deux scénarios. Le [pré-tirage](../services/image-prepull.md) télécharge seulement l'image A à l'avance. Mesurez les réponses après démarrage.
- **Portée.** Un seul modèle, un T4, des prompts synthétiques et un ordre A puis B. Pour mesurer l'effet des longs prompts sur les autres utilisateurs, il faudrait une [charge mixte](../formation/05-lire-un-gpu.md).

[Retour à l'accueil SRE](README.md)
