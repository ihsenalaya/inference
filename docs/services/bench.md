# inference-perf (banc de charge)

**En une phrase.** inference-perf est le testeur de charge : il envoie des requêtes à un rythme choisi et mesure ce que le cluster en fait (délais, débit, erreurs).

<!-- mots: bench, boucle ouverte, échauffement, percentile, goodput, clé virtuelle -->
> **Mots à connaître**
> - **Bench (inference-perf)** : Génère de la charge pour mesurer.
> - **Boucle ouverte / fermée** : Ouverte : on impose un débit d'arrivée (comme de vrais utilisateurs) ; elle révèle les files. Fermée : N clients attendent chacun leur réponse ; elle masque la surcharge.
> - **Échauffement** : Phase initiale qui laisse le moteur se stabiliser. Les essais par classe prévoient 60 s, l'escalier GPU 30 s. Vérifiez le palier utilisé pour la mesure.
> - **Percentile (p50, p95, p99)** : p95 = 95 % des requêtes vont plus vite que cette valeur. Le p50 est la médiane. Le p95 montre les cas lents.
> - **Goodput** : Débit utile. Le banc compte les requêtes réussies qui respectent tous les délais de leur classe, ou les tokens de sortie de ces requêtes, par seconde.
> - **Clé virtuelle** : Clé d'API LiteLLM par client ; l'alias de la clé sert ici à identifier la **classe de charge**.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Rôle
Génère une **charge d'inférence contrôlée** et mesure TTFT, TPOT, latences, débits, erreurs. Outil de `kubernetes-sigs`, version **v0.7.0** (image `quay.io/inference-perf/inference-perf@sha256:d247e6ad…`).

## Place dans l'architecture
Hors du chemin de production : lancé **à la demande** par `lab.sh bench <profil>` comme **Job Kubernetes** dans `inference`, sur le pool **système** (`nodeSelector workload=platform`), jamais sur le GPU.

## Relations
Le paramètre `--target` détermine quelles couches participent à la mesure.

| Cible | Trajet du banc | Usage |
|---|---|---|
| `litellm` (défaut) | LiteLLM → Gateway Istio → vLLM, avec sélection du pod par l'EPP | Mesurer le service complet et les SLO par clé de classe |
| `gateway` | Gateway Istio → vLLM, avec sélection du pod par l'EPP | Estimer l'effet de LiteLLM à profil identique |
| `direct` | Service Kubernetes de vLLM sur le port 8000 | Étudier le moteur et le GPU sans LiteLLM, Gateway ni EPP |

La cible `direct` conserve le client, le réseau Kubernetes et le serveur vLLM. Avec plusieurs réplicas, le Service peut répartir les connexions différemment de l'EPP. Pour comparer deux chemins, garder le même modèle, le même nombre de réplicas, la même charge et le même échauffement. Répéter les essais et comparer leur dispersion.

## Configuration retenue (config : `gitops/bench`)
Les onze profils de `gitops/bench/profiles/` couvrent les vérifications (`smoke`), la charge (`steady`, `sweep`, `burst`), les préfixes partagés (`shared-prefix`), quatre classes de service (`interactive`, `long-prompt` pour le RAG, `multi-turn`, `batch`) et deux charges ciblées (`prefill-only`, `decode-only`). Ces dernières mettent l'accent sur une phase sans éliminer totalement l'autre.

**Particularités observées avec inference-perf v0.7.0**

- Le générateur synthétique utilise l'API `completion`. Le générateur `shared_prefix` accepte aussi `chat`.
- Le balayage automatique a échoué avec `index 1 is out of bounds`. Le profil `sweep` définit les paliers explicitement.
- La configuration ne prend pas en charge le bloc `observability`.
- Le banc fonctionne en boucle ouverte (`type: constant`). Contrôler le débit d'envoi réellement atteint, qui peut rester sous la consigne.

Les profils `steady`, `interactive`, `batch`, `long-prompt`, `multi-turn`, `prefill-only` et `decode-only` acceptent `WARMUP`. La valeur par défaut du chart est 0. Le script `tests/classes.sh` prévoit 60 s d'échauffement puis 300 s de mesure par défaut. Utiliser le dernier palier pour exclure l'échauffement.

Régler le débit avec `RATE` (`RAG_RATE` pour `long-prompt`), la durée avec `DURATION`, la collecte par requête avec `PER_REQUEST=true` et la clé de classe avec `BENCH_KEY=lab-<classe>`. Le banc refuse de réutiliser un dossier existant. Donnez à chaque répétition un `RESULT_TAG` différent, par exemple `essai-2`. `BENCH_TIMEOUT` fixe le délai d’attente en secondes. Au-delà, le script sort avec le code 124 et le Job peut rester actif.

Le Job réserve 500 m de CPU et 1 Gio de mémoire avec une limite de 3 Gio. Il télécharge le tokenizer depuis Hugging Face à chaque essai.

## Authentification
Avec `--target litellm`, le banc utilise la clé virtuelle `lab-bench` par défaut ou celle choisie via `BENCH_KEY`. Les autres cibles ne passent pas par LiteLLM et n'alimentent donc pas ses indicateurs par classe.

Le Job LiteLLM monte sa configuration depuis un **Secret** Kubernetes dans `inference`. Le script supprime cette copie après la fin confirmée du Job. Si le délai est dépassé ou si vous interrompez la commande, la copie `<nom-du-job>-config` peut subsister. Vérifiez l’état du Job avant tout nettoyage. La clé d’origine reste dans `gateway`. Les trajets sans clé utilisent une ConfigMap.

## Données traitées
Les prompts sont synthétiques. Le dossier `results/<date>-<scénario>-<profil>[-cible][-tag]/` contient les résultats par palier et, avec `PER_REQUEST=true`, un fichier `requests.csv`. La cible figure dans le nom pour `gateway` et `direct`. Vérifier la cible, le modèle et la révision Git locale dans `meta.json`.

**Comment juger un essai ?** Pour les nouveaux essais, commencez par `exit_code` dans `meta.json`. Le code 0 exige un Job terminé et des décomptes cohérents entre résumé, paliers et CSV demandé. Vérifiez ensuite combien de requêtes ont réussi et dans quel délai. Un essai complet peut révéler un service en surcharge. En cas de collecte incomplète, consultez `run.log` et le [guide de mesure](../RUNBOOK.md#mesurer).

**Prérequis de collecte.** Pour `tests/classes.sh`, `tests/run_window.py` et `tests/slo_alert_test.sh`, garder ouvert dans un autre terminal le tunnel `kubectl -n monitoring port-forward svc/kps-prometheus 19090:9090` sur le cluster mesuré. `./lab.sh ui` utilise le port local 9090. Pour les métriques LiteLLM par classe, définir aussi `ALIAS` lors de l'analyse, par exemple `ALIAS=lab-rag python3 tests/run_window.py results/<dossier>`.

**Fenêtres de mesure.** `tests/goodput.py` retient les dernières secondes d'envoi correspondant à la durée du dernier palier. `tests/run_window.py` estime la fenêtre serveur à partir de la date de fin dans `meta.json` et retire environ 15 s à chaque extrémité pour les essais longs. En cas de file persistante ou d'extraction lente, les deux fenêtres peuvent diverger.

## Contribution à l'inférence
Le banc mesure la charge et les performances vues par le client dans la [campagne initiale](../BASELINE.md). Les temps de démarrage proviennent aussi des événements Kubernetes et des journaux des composants. Les compteurs serveur et GPU viennent de Prometheus. Pour mesurer la dispersion, voir les trois répétitions du profil `steady` dans le [module 1](../formation/01-mesurer-sans-se-tromper.md).

## Pannes et diagnostic (observé)
| Symptôme | Cause |
|---|---|
| `Unsupported API type Chat` | profil synthétique en API `chat` |
| `Extra inputs are not permitted ... observability` | clé inexistante en v0.7.0 |
| job qui ne finit pas / résultats vides | `lab.sh bench` attend la fin **ou l'échec** du job (jusqu'à `BENCH_TIMEOUT`) ; les résultats sont affichés en fin de log entre `===LAB-RESULTS-BEGIN===` et `END` |
| `Extra inputs are not permitted ... max_model_len` (profil multi-tour) | clé inexistante dans `shared_prefix` en v0.7.0 (retirée le 17/11) |
| multi-tour, erreurs 400 `ContextWindowExceededError` | les conversations peuvent dépasser la limite de 4 096 tokens. À 0,5 req/s, chaque modèle présente encore 6 dépassements sur 150 envois. Contrôler la longueur des conversations et le nombre de tours ([mesures](../sre/SLO.md)) |
| extraction des résultats interminable (WSL) | ancien comportement (une écriture par ligne) ; corrigé : une écriture par fichier |
| premier palier d'un sweep en échec | vérifier si le changement de scénario a modifié la configuration de LiteLLM et entraîné un redémarrage |
| pod de bench `Pending` sur kind | nœud sans label `workload=platform` |
