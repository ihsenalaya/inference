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

Travaillez depuis la racine du dépôt sous Bash (Linux ou WSL). Pour AKS, `bash lab.sh preflight` vérifie la présence de `az`, `kubectl`, `helm`, `terraform`, `git`, `gh`, `curl`, Python 3 et PyYAML, ainsi que l'abonnement actif et les quotas. Sous Ubuntu, installez PyYAML avec `sudo apt install python3-yaml` si nécessaire. Pour les exemples en `./lab.sh`, utilisez `bash lab.sh` ou rendez les scripts exécutables avec `chmod u+x lab.sh tests/*.sh`.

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
| Pause | `./lab.sh stop` | VM désallouées une fois le cluster `Stopped`. Les disques et IP peuvent rester facturés. |
| Reprise | `./lab.sh start` | revérifie la convergence puis `smoke` |
| 2e GPU | `./lab.sh gpu-scale 2` | +0,526 $/h pour un nœud supplémentaire |
| Fin | `./lab.sh down` | après confirmation, suppression du lab et vérification des groupes de ressources |

Avant `down`, collectez les données nécessaires. La destruction supprime aussi les disques de Prometheus, Loki et PostgreSQL. `down --yes` saute la confirmation. Si `start` échoue avec `AllocationFailed`, la capacité T4 peut manquer malgré le quota. Réessayez plus tard.

`gpu-scale` modifie le nombre de nœuds via Terraform pour cet appel. Lors du prochain `up`, indiquez le nombre voulu dans `GPU_NODES` (1 par défaut). Pour un cluster existant, `start` lit la capacité déclarée dans Argo CD. Une valeur explicite de `GPU_NODES` lui impose un minimum sans ajouter de machine. Avec zéro GPU sur AKS ou le scénario `gpu-health-diag` à zéro réplica, utilisez `status` pour le diagnostic. Le chat ne peut pas être validé.

**Si le démarrage échoue**, le calcul peut rester facturé. Quand vous avez fini le diagnostic, exécutez `bash lab.sh stop` et vérifiez que le résultat est `Stopped`.

## Accès

`./lab.sh ui` ouvre les ports locaux de Grafana (3000), Prometheus (9090), Alertmanager (9093), Argo CD (8080) et LiteLLM (4000). Le terminal affiche aussi les identifiants.
La Gateway et LiteLLM utilisent des Services internes. Le paramètre `MY_IP_CIDR` s'applique à l'API Kubernetes d'AKS. Il ne configure aucun accès à LiteLLM.

## Changer de scénario

`./lab.sh scenario small-fp16` modifie le fichier actif de l'environnement détecté (`gitops/active-azure.yaml` ou `gitops/active-kind.yaml`). **Le script tente un commit sur la branche courante puis pousse `GIT_REVISION` sur `origin`** (`main` par défaut). Vérifiez que la branche courante correspond à cette révision et que l'index ne contient aucun changement à exclure du commit. Le choix reste dans Git après `down`.

Argo CD synchronise le modèle servi, LiteLLM et l’observabilité à partir du même scénario. Vérifiez le nom du modèle avec `bash lab.sh status`, puis sa disponibilité avec `bash lab.sh ready`. Le [chart de serving](../gitops/serving/chart/values.yaml) définit les réglages par défaut. La clé `vllm` du [scénario](../gitops/scenarios/) les surcharge globalement ou par modèle.

## Diagnostic rapide

1. **Observez** avec `bash lab.sh status`. Pour chaque pod, repérez son état et son nœud. La colonne `READY` de la liste des pods compte les conteneurs prêts **dans un seul pod**.
2. **Comptez les copies du modèle** avec `bash lab.sh ready`. Si vous lisez `qwen-7b-awq 1/2 réplicas prêts`, un seul pod du modèle est prêt sur les deux demandés. Même si KServe affiche `Ready`, la capacité manque encore. Avec KEDA, `1/1` est normal au repos tant que le déploiement demande une seule copie.
3. **Vérifiez le trajet d’une requête** avec `bash lab.sh smoke`. Cette commande refait les contrôles précédant le chat puis teste chaque nom de modèle exposé par LiteLLM. Sur AKS, elle exige aussi du texte dans le flux et le marqueur de fin `[DONE]`. Fermez les tunnels locaux sur 14000 et 19090 avant ce test.

`ready` et `smoke` signalent le premier blocage de la plateforme dès le contrôle manuel. Pendant `up` et `start`, une lecture temporairement impossible de l’API Kubernetes ou une application encore en cours de synchronisation entraîne une nouvelle vérification toutes les 20 secondes environ. `TIMEOUT_SYNC` règle cette attente en secondes (3 600 par défaut).

| Symptôme | Où regarder |
|---|---|
| Clé `lab-bench` absente | Vérifier le Job qui crée les clés avec `kubectl -n gateway get jobs`. Ne copiez aucune clé dans un compte rendu. |
| Prometheus sans cible ou règle du lab | Dans Prometheus, ouvrir *Status → Targets* puis *Rules*. Vérifier l’application `observability-config` dans Argo CD. |
| Pod vLLM Pending | Examiner les événements avec `kubectl -n inference describe pod <pod>`, puis les GPU allouables avec `kubectl get nodes -o 'custom-columns=NODE:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'` et les pods de l'opérateur avec `kubectl -n gpu-operator get pods`. |
| `FailedCreatePodSandBox ... nvidia` | mélange des modes GPU : le pool doit être `gpu_driver=None` et AKS GPU managé désactivé (piège A1) |
| Démarrage très long | normal au premier lancement : driver, image vLLM (~9 Go), modèle ; durées dans BASELINE.md |
| HTTP 500 Gateway | `istio-proxy` : `ext_proc_error_gRPC_error_14` -> DestinationRule TLS vers l'EPP |
| Dashboard vide | Prometheus > Targets ; ports des ServiceMonitors ; `honorLabels` DCGM |
| Application Argo CD OutOfSync | `kubectl -n argocd get app <nom> -o yaml` ; les CRD arrivent avant les ressources (réessais) |

Pour un incident GPU, suivez le [guide d’astreinte](gpu/ASTREINTE.md). Il relie l’impact utilisateur, la collecte, la carte physique et la file du modèle. Chaque alerte possède une fiche dans `docs/runbooks/<Alerte>.md`.

## Mesurer

Pour votre premier essai, lancez `RESULT_TAG="essai-$(date +%H%M%S)" bash lab.sh bench smoke`. Le banc réserve le dossier annoncé sous `results/` avant de lancer son **Job**, le programme temporaire qui produit la charge. S’il existe déjà, choisissez un autre `RESULT_TAG`.

**Lisez deux résultats distincts.** Dans les nouveaux essais, `meta.json` indique le nom du Job, son état (`job_state`) et le code du banc (`exit_code`). Le code 0 indique que le Job a terminé et que ses rapports ont passé les contrôles. Regardez ensuite les erreurs de requêtes dans le résumé. Un essai de surcharge peut se terminer correctement avec des utilisateurs en échec.

En cas d’erreur, commencez par `run.log`. Un rapport absent ou incohérent invalide l’essai. Le code 124 indique que l’attente a dépassé `BENCH_TIMEOUT` (3 600 s par défaut). **Le Job peut encore tourner.** Vérifiez `kubectl -n inference get jobs` avant une nouvelle mesure pour éviter de superposer les charges.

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

- Si Docker Desktop est arrêté sous WSL, le lien `/usr/local/bin/kubectl` peut répondre « Input/output error ». Vérifiez `kubectl version --client`. Un binaire autonome dans `~/.local/bin` est prioritaire pour `lab.sh`.
- Ne pas modifier `lab.sh` pendant qu'une commande tourne (bash lit le script au fur et à mesure).
- `pkill -f` peut tuer votre propre shell : arrêter les processus par numéro.

## Tests

- `tests/static.sh` : helm template + kubeconform de chaque composant, promtool, terraform, shellcheck, gitleaks (gratuit).
- `python3 -B -m unittest discover -s tests -p 'test_*.py'` simule le cluster, les réponses du chat et les rapports du banc. Ces tests s’exécutent hors ligne sous Bash avec PyYAML.
- `bash lab.sh smoke` échoue si la clé de test, la liste des modèles ou la supervision attendue manque. Seule la désactivation explicite de `kube-prometheus-stack` ou `observability-config` dans Argo CD permet de sauter le contrôle Prometheus.
- Pour kind sans GPU, `bash lab.sh kind-up` demande la pile complète. Sur un poste limité en mémoire, `KIND_DISABLE=loki,alloy bash lab.sh kind-up` désactive la collecte des journaux. Le [simulateur](../gitops/serving/chart/files/mock_vllm.py) renvoie une réponse JSON groupée. Il sert à tester le routage et les files, sans reproduire le streaming ni le calcul GPU.
- `tests/burst_keda.sh` cible par défaut `kind-mock-keda` via la Gateway sur le port local 18080. Vérifiez dans la chronologie que le second pod est bien passé à `Ready` avant le retour à un réplica.
