# Sur une T4 autorisée

[Retour au cahier](README.md) · [Protocole](plan.md) · [Lanceur](campagne.py) · [Sonde embarquée](sonde_cuda.py)

La voie AKS a été exécutée le 27 décembre 2026 avec l’option `--image-aks`. Aucune connexion ne découle du rendu local. Il faut un nœud Linux isolé et déjà actif du laboratoire, une seule T4 entière, pilote compatible avec l’image choisie, NVIDIA Container Toolkit, device plugin et `nvidia-smi` dans le conteneur. Le label GPU doit correspondre à la carte, le label hostname au nom du nœud. Tolérance supplémentaire prévue pour `sku=gpu:NoSchedule`. Sur une autre configuration, arrêter et revoir le manifeste avec le propriétaire. Aucun changement de nœud.

Faire confirmer l’absence de production, le contexte et les UID attendus indépendamment auprès de l’opérateur. Un namespace préexistant de lab, aucune extension de capacité automatique, image déjà disponible, autorisations de lecture de ce nœud et de ce namespace, création, lecture, retrait du seul Pod et lecture de son journal. L’opérateur doit valider le plafond de coût avant tout essai. À tarif horaire H déjà confirmé, 240 s représentent H/15 de temps machine actif si la machine n’est allouée que ces 240 s. La facture peut inclure attente, démarrage, disques et trafic. Le Pod ne désalloue pas une VM. Ne jamais utiliser cette approximation comme devis de démarrage.

Sur le poste de contrôle en Bash, depuis `nvidia-devops-labs/`, utiliser un environnement Python de lab disposant déjà du [client Kubernetes](https://github.com/kubernetes-client/python) compatible, par exemple 34.x pour 1.34. Hors ligne, le SDK n’est pas nécessaire. Remplacer les cinq valeurs suivantes sans déposer de kubeconfig dans le lab.

```bash
CTX='contexte-lab-confirme'
NS='namespace-lab-confirme'
NODE='noeud-t4-confirme'
NS_UID='uid-namespace-confirme'
NODE_UID='uid-noeud-confirme'
kubectl --context "$CTX" get ns "$NS" -o jsonpath='{.metadata.uid}{"\n"}'
kubectl --context "$CTX" get node "$NODE" -o jsonpath='{.metadata.uid}{" "}{.status.allocatable.nvidia\.com/gpu}{"\n"}'
python labs/S01/campagne.py render --image-aks
```

Arrêter si l’un des UID ou le nombre de cartes diffère, si le GPU est partagé, si le nœud n’est pas libre ou si l’on ne sait pas qui l’utilise. Le rendu utilise des noms fictifs. L’exécution réutilise le même modèle et un nom unique. Après accord pour cette cible précise, dans la même session :

```bash
python labs/S01/campagne.py execute --image-aks --context "$CTX" --namespace "$NS" --node "$NODE" \
  --ns-uid "$NS_UID" --node-uid "$NODE_UID" --autorisation "$CTX/$NS/$NODE"
```

Le client fixe le contexte, vérifie TLS et les UID avant création. Il lit le journal du conteneur du Pod retenu et rapproche son UID et son nœud des valeurs injectées par Kubernetes. La carte est pseudonymisée après la jointure. Il enregistre les données et le statut avant le retrait avec précondition UID. La valeur de `retrait` dans `etat.json` doit confirmer l’absence. Le délai applicatif du Pod démarre sur le nœud. Une attente de placement est limitée côté client. Les appels réseau bornés et le nettoyage s’ajoutent au délai.

**Incident pendant la suppression.** Garder le nom affiché au lancement. Vérifier depuis le poste autorisé par `kubectl --context "$CTX" -n "$NS" get pod "$POD" -o custom-columns=NAME:.metadata.name,UID:.metadata.uid,PHASE:.status.phase` après avoir fixé POD au nom exact. Une absence prouvée clôt l’opération. Un refus d’accès ne prouve rien. Si le Pod persiste, bloquer tout nouvel essai. Faire comparer par l’opérateur l’empreinte SHA-256 de l’UID à `uid_digest` dans `etat.json` et le label `preuve-s01` au suffixe. Exiger une précondition UID dans la requête de retrait. Si l’identité manque ou diffère, ne rien supprimer. Le délai de vie du Pod limite l’exécution, il ne supprime pas l’objet de l’API. Ne jamais effacer le namespace.

Un sous-processus NVIDIA peut exposer des PID hôte différents des PID internes. La preuve définitive par cgroup requiert une lecture autorisée sur l’hôte. Le lanceur ne monte aucun chemin hôte, ne crée aucune ressource globale et ne collecte ni secrets ni variables d’environnement.

La sonde compare aussi l’UUID du [périphérique PyTorch 2.8](https://github.com/pytorch/pytorch/blob/v2.8.0/torch/csrc/cuda/Module.cpp#L951-L1032) avec la lecture NVIDIA durant les calculs. Une divergence ou un échantillon d’activité hors de la fenêtre de calcul invalide la campagne. Si la création a été envoyée mais que le client n’a reçu aucune confirmation, l’état reste indéterminé. L’empreinte éventuelle `uid_a_verifier` aide l’opérateur à rechercher l’objet. Elle ne vaut pas preuve de propriété. Après un conflit ou une interruption sans UID confirmé, aucun retrait automatique n’est tenté.

## Images testées et périmètre

L’option `--image-aks` réutilise [l’image vLLM du lab](../../../gitops/serving/chart/values.yaml) épinglée par digest, avec PyTorch 2.13.0+cu130 dans nos mesures. Elle remplace la commande de service par la sonde Python. Aucun modèle n’est chargé. Sans cette option, le lanceur rend [l’image PyTorch 2.8 CUDA 12.8](../../../labs/02-cuda/job.yaml). Ce deuxième choix n’a pas été exécuté sur la T4 lors de la séance.

Faire trois lancements indépendants uniquement si le créneau le permet. Exiger une preuve de retrait après chaque lancement. Distinguer les trois cycles à l’intérieur d’un Pod et les trois Pods recréés. Pour la séance Azure, l’orchestrateur avait obtenu les informations d’accès en mémoire. La commande ci-dessus s’adresse à un opérateur disposant déjà du contexte de lab. Le lanceur ne démarre et n’arrête aucune VM.
