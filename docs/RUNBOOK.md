# Runbook d'exploitation

**En une phrase.** Le mode d'emploi du quotidien : allumer, mettre en pause, détruire, changer de modèle, diagnostiquer, mesurer.

<!-- mots: scénario, cold start, gitops, taint -->
> **Mots à connaître**
> - **Scénario** : Un fichier `gitops/scenarios/*.yaml` qui choisit le modèle et les réglages ; un seul est actif.
> - **Cold start** : Délai de démarrage à froid. Sur le 1,5B, 721 s se sont écoulées entre la création du nœud GPU et le passage du pod vLLM à `Ready`.
> - **GitOps** : L'état voulu du cluster est écrit dans Git ; Argo CD le fait appliquer. On ne modifie pas le cluster à la main.
> - **Taint / toleration** : « Chasse-pods » posé sur le nœud GPU (`sku=gpu`) / autorisation pour les pods qui doivent y aller.
> - Tous les mots : [glossaire](sre/GLOSSAIRE.md).
<!-- /mots -->

## Préparation

Travaillez depuis la racine du dépôt sous Bash (Linux ou WSL). Pour AKS, `./lab.sh preflight` vérifie la présence de `az`, `kubectl`, `helm`, `terraform`, `git` et `gh`, l'abonnement actif et les quotas. Les essais utilisent aussi `curl`, Python 3 et PyYAML. Si les scripts ne sont pas exécutables après clonage, utilisez `chmod u+x lab.sh tests/*.sh`. Les scripts de mesure appellent directement `./lab.sh`.

Après `./lab.sh up` ou `./lab.sh start`, le script a écrit un kubeconfig temporaire. Les commandes `kubectl` et Python lancées ensuite dans votre terminal n'héritent pas de son environnement. Dans chaque terminal de mesure, sélectionnez le même cluster et vérifiez le contexte. Pour le préfixe par défaut `inflab`, utilisez les commandes suivantes.

```bash
export KUBECONFIG="${TMPDIR:-/tmp}/kubeconfig-aks-inflab"
kubectl config current-context
kubectl get nodes
```

Adaptez `inflab` à votre `PREFIX`. Pour kind, le fichier par défaut est `${TMPDIR:-/tmp}/kubeconfig-kind-lab`. Un `KUBECONFIG` déjà défini et fonctionnel a priorité sur la détection automatique dans `lab.sh`.

## Cycle de vie (coût)

Les montants ci-dessous reprennent les [estimations de novembre 2026](../README.md) pour le calcul en `eastus`.

| Action | Commande | Effet sur la facture |
|---|---|---|
| Créer | `./lab.sh up` | ~0,71 $/h avec 1 T4 |
| Pause | `./lab.sh stop` | VM désallouées : plus de calcul facturé (disques et IP restent, quelques centimes) |
| Reprise | `./lab.sh start` | revérifie la convergence puis `smoke` |
| 2e GPU | `./lab.sh gpu-scale 2` | +0,526 $/h pour un nœud supplémentaire |
| Fin | `./lab.sh down` | après confirmation, suppression du lab et vérification des groupes de ressources |

Avant `down`, collectez les données nécessaires. La destruction supprime aussi les disques de Prometheus, Loki et PostgreSQL. `down --yes` saute la confirmation. Si `start` échoue avec `AllocationFailed`, la capacité T4 peut manquer malgré le quota. Réessayez plus tard.

La commande `gpu-scale` modifie le nombre de nœuds via Terraform pour cet appel. Pour les appels suivants, gardez `GPU_NODES` cohérent avec le nombre voulu (1 par défaut). Le scénario KEDA ajuste les pods sur les GPU disponibles. Avec zéro GPU ou le scénario `gpu-health-diag` à zéro réplica, l'attente de `up` et `start` ne peut pas valider un pod vLLM prêt.

## Accès

`./lab.sh ui` ouvre les ports locaux de Grafana (3000), Prometheus (9090), Alertmanager (9093), Argo CD (8080) et LiteLLM (4000). Le terminal affiche aussi les identifiants.
La Gateway et LiteLLM utilisent des Services internes. Le paramètre `MY_IP_CIDR` s'applique à l'API Kubernetes d'AKS. Il ne configure aucun accès à LiteLLM.

## Changer de scénario

`./lab.sh scenario small-fp16` modifie le fichier actif de l'environnement détecté (`gitops/active-azure.yaml` ou `gitops/active-kind.yaml`). **Le script tente un commit sur la branche courante puis pousse `GIT_REVISION` sur `origin`** (`main` par défaut). Vérifiez que la branche courante correspond à cette révision et que l'index ne contient aucun changement à exclure du commit. Le choix reste dans Git après `down`.

Argo CD synchronise le modèle servi, LiteLLM et l'observabilité à partir du même scénario. Attendez la convergence et la disponibilité du modèle avec `./lab.sh status` avant la mesure. Le [chart de serving](../gitops/serving/chart/values.yaml) définit les réglages par défaut. La clé `vllm` du [scénario](../gitops/scenarios/) les surcharge globalement ou par modèle.

## Diagnostic rapide

| Symptôme | Où regarder |
|---|---|
| Pod vLLM Pending | Examiner les événements avec `kubectl -n inference describe pod <pod>`, puis les GPU allouables avec `kubectl get nodes -o 'custom-columns=NODE:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'` et les pods de l'opérateur avec `kubectl -n gpu-operator get pods`. |
| `FailedCreatePodSandBox ... nvidia` | mélange des modes GPU : le pool doit être `gpu_driver=None` et AKS GPU managé désactivé (piège A1) |
| Démarrage très long | normal au premier lancement : driver, image vLLM (~9 Go), modèle ; durées dans BASELINE.md |
| HTTP 500 Gateway | `istio-proxy` : `ext_proc_error_gRPC_error_14` -> DestinationRule TLS vers l'EPP |
| Dashboard vide | Prometheus > Targets ; ports des ServiceMonitors ; `honorLabels` DCGM |
| Application Argo CD OutOfSync | `kubectl -n argocd get app <nom> -o yaml` ; les CRD arrivent avant les ressources (réessais) |

Chaque alerte a son runbook : `docs/runbooks/<Alerte>.md`.

## Mesurer

Pour `tests/classes.sh`, `tests/run_window.py` et `tests/slo_alert_test.sh`, gardez le tunnel suivant ouvert dans un terminal séparé, après la [préparation](#préparation). Ces scripts interrogent Prometheus sur **19090**. `./lab.sh ui` l'expose sur **9090** et `./lab.sh smoke` utilise 19090 temporairement pendant ses contrôles.

```bash
kubectl -n monitoring port-forward svc/kps-prometheus 19090:9090
```

Choisissez le [chemin de mesure](ARCHITECTURE.md#trois-chemins-de-test) en fonction de la question. Pour comparer des classes, passez par LiteLLM avec les clés de classe. Pour isoler le service vLLM, utilisez `--target direct`.

| Besoin | Commande |
|---|---|
| Un run simple | `RATE=2 DURATION=300 WARMUP=60 ./lab.sh bench steady` |
| Les 4 classes sur AKS, exemple 7B | `INT_RATE=1 RAG_RATE=0.1 MT_RATE=0.5 BATCH_RATE=2.5 tests/classes.sh` (300 s de mesure par défaut, surcharge volontaire du lot) |
| Reproduire le profil RAG nominal du 7B | `ALIAS=lab-rag RAG_RATE=0.1 DURATION=600 WARMUP=60 TAG=nominal tests/classes.sh rag` |
| Signaux serveur et GPU, exemple RAG | `ALIAS=lab-rag python3 tests/run_window.py results/<run>` (remplacer `<run>` par le dossier de l'essai) |
| Essai d'alerte de burn rate | `tests/slo_alert_test.sh 0.5 600` (surcharge volontaire de la classe RAG) |
| Démarrage à froid | `python3 tests/coldstart.py` |

Pour mesurer le bruit du 7B en `steady`, restez sur `baseline-7b` et donnez un identifiant unique à chaque série. Un motif trop large mélangerait des modèles ou des séances.

```bash
tag="bruit-$(date +%Y%m%d-%H%M%S)"
PER_REQUEST=true tests/repeat_steady.sh 1 3 "$tag"
python3 tests/noise.py "results/*-baseline-7b-steady-$tag-r*"
```

Vérifiez que les trois répétitions sont complètes. Comparez les débits demandé, envoyé et réussi du palier de mesure (`stage_1_lifecycle_metrics.json` avec échauffement). Le résumé global inclut l'échauffement. Le [module 1](formation/01-mesurer-sans-se-tromper.md) détaille les limites d'une comparaison sur trois répétitions.

Pour les classes, contrôlez la présence de `goodput.json` et `server_window.json`. Le premier classe les requêtes selon leur **instant d'envoi**. Pour le second, `run_window.py` interroge Prometheus sur une fenêtre estimée qui se termine 15 s avant l'horodatage de `meta.json`. Si la file tarde à se vider, les deux fenêtres peuvent couvrir des périodes très différentes.

`tests/classes.sh` choisit la clé de charge pour chaque classe. Pour ajouter les mesures LiteLLM à `server_window.json`, `run_window.py` a aussi besoin de la variable `ALIAS`. Lancez alors une classe à la fois avec son alias, par exemple `ALIAS=lab-rag` pour `rag`. Garder cet alias pendant les quatre essais filtrerait toutes les mesures LiteLLM sur le RAG.

## Pièges d'environnement connus

- Si Docker Desktop est arrêté sous WSL, le lien `/usr/local/bin/kubectl` (qui pointe vers Docker Desktop) répond « Input/output error » et `lab.sh` s'arrête sans message pendant l'attente : installer un `kubectl` dans `~/.local/bin` (que `lab.sh` utilise en premier).
- Ne pas modifier `lab.sh` pendant qu'une commande tourne (bash lit le script au fur et à mesure).
- `pkill -f` peut tuer votre propre shell : arrêter les processus par numéro.

## Tests

- `tests/static.sh` : helm template + kubeconform de chaque composant, promtool, terraform, shellcheck, gitleaks (gratuit).
- `./lab.sh smoke` contrôle les composants et envoie des requêtes de chat quand la clé de test existe. Vérifiez les avertissements, car les tests de chat sont ignorés si la clé manque.
- Pour kind sans GPU, `KIND_DISABLE='' ./lab.sh kind-up` demande la pile complète. La variable doit être définie, même vide. Sur un poste limité en mémoire, `KIND_DISABLE=loki,alloy ./lab.sh kind-up` désactive la collecte des journaux. Le [simulateur](../gitops/serving/chart/files/mock_vllm.py) renvoie une réponse JSON groupée. Il sert à tester le routage et les files, sans reproduire le streaming ni le calcul GPU.
- `tests/burst_keda.sh` cible par défaut `kind-mock-keda` via la Gateway sur le port local 18080. Vérifiez dans la chronologie que le second pod est bien passé à `Ready` avant le retour à un réplica.
