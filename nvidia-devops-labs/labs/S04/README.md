# S04 · Le pilote NVIDIA affiche ERROR. Faut-il arrêter le déploiement ?

[Retour au cours](../../README.md) · [Voir les étapes](../../cas-aks.html#demarrage) · [S03 · Démarrage](../S03/README.md) · [Q4](../../PARCOURS.md) · [Vocabulaire](vocab.csv)

Le 27 décembre à 19:28:06 UTC, les journaux des **deux nœuds T4** signalent le même fichier manquant. Les GPU ne sont pas encore disponibles pour notre exercice. Si tu es d’astreinte, faut-il redémarrer les machines ?

```text
ERROR: Unable to open 'kernel/dkms.conf' for copying (No such file or directory)
```

Le lab a rencontré deux erreurs différentes pendant la préparation des pilotes. L’une a imposé un changement de configuration. L’autre a été suivie de calculs réussis. Pour les distinguer, cherchons **la dernière étape qui a réellement réussi**.

## 1. Qui installe quoi sur notre AKS ?

Le **noyau** est la partie de Linux qui contrôle le matériel. Le **pilote NVIDIA** comprend un module qui s’intègre à ce noyau pour commander la carte. Si ce module doit être compilé, son code doit pouvoir s’adapter à la version du noyau présente sur la machine.

```mermaid
flowchart TD
    O["GPU Operator · gère le pilote"] --> D["Pilote NVIDIA chargé dans Linux"]
    D --> G["Device plugin · annonce les GPU à Kubernetes"]
    G --> P["Le Pod Qwen peut obtenir une T4"]
    D --> T["Container Toolkit · rend la carte accessible au conteneur"]
    P --> V["vLLM exécute le modèle Qwen"]
    T --> V
    V -->|Bibliothèques CUDA de l’image| D
    D --> H["T4 · calcul"]
```

Lis les deux branches. Le *device plugin* permet à **Kubernetes** de compter et d’attribuer les cartes. Le *Container Toolkit* rend les périphériques et les bibliothèques nécessaires accessibles au **programme** dans son conteneur. Un GPU annoncé par Kubernetes ne prouve pas qu’une image donnée saura utiliser cette carte.

| Où regarder dans ce dépôt ? | Ce qu’on apprend |
|---|---|
| [Déclaration du pool AKS](../../../infra/terraform/main.tf) | `gpu_driver = "None"` désactive l’installation du pilote par AKS pour ce pool. |
| [Configuration du GPU Operator](../../../gitops/platform/gpu-operator/values.yaml) | `driver.enabled: true`, `kernelModuleType: proprietary`, version `580.95.05`. L’opérateur NVIDIA est chargé d’installer le pilote. |
| [Mesures du 27 décembre au matin](../../../results/2026-12-27-aks-t4/mesures.json) | `cluster.nodes` donne le noyau `5.15.0-1130-azure`. `smi.gpus` confirme le pilote `580.95.05` sur les deux cartes. `cuda` conserve le résultat numérique du contrôle. |

**Pourquoi regarder trois fichiers ?** Terraform et la configuration de l’opérateur disent qui doit agir et quelle version installer. La lecture du pilote dit ce que la machine utilisait ce jour-là. Si les deux gestionnaires tentent d’installer un pilote, il devient difficile de prévoir quelle version reviendra après remplacement du nœud. Identifie un seul responsable avant tout changement.

## 2. Deux erreurs réelles, deux décisions

### Novembre · la compilation s’arrête

Sur le noyau `5.15.0-1126-azure`, la compilation des modules ouverts a échoué avec `too few arguments to function 'pci_resize_resource'`. En clair, le code appelait une fonction du noyau avec trop peu d’arguments. Relancer le même programme avec le même noyau et les mêmes sources n’aurait pas résolu cette incompatibilité.

La [décision D-18](../../../docs/DECISIONS.md) documente le choix des modules propriétaires et du pilote 580.95.05. Le noyau relevé en décembre se termine par **1130**, celui de l’incident par **1126**. Les essais de décembre confirment que la combinaison utilisée alors a fonctionné. Ils ne démontrent pas ce que donneraient les modules ouverts sur le nouveau noyau.

**Autre cause possible si seul Qwen échoue.** Une carte T4 appartient à la génération de calcul `7.5`, aussi écrite `sm_75`. Lors du choix de l’image, l’équipe a constaté que l’image proposée par défaut ne listait pas cette cible de compilation, alors que l’image vLLM retenue la listait. Un petit calcul CUDA exécuté dans une autre image pourrait donc réussir sans valider le serveur. Voir [D-03 et D-18](../../../docs/DECISIONS.md).

### Décembre · la préparation continue après le message

Cette fois, suivons la [chronologie du soir](../../formateur/chronologie.json). Les alias A et B désignent les deux nœuds de cette séance.

| UTC | Observation | Décision à cet instant |
|---|---|---|
| 19:28:06 | Le journal mentionne `dkms.conf` sur les deux nœuds. | Conserver la ligne et regarder la suite du démarrage. |
| 19:28:36 | Les deux Pods de pilote sont prêts, zéro redémarrage du conteneur pilote. | Trente secondes plus tard, la préparation a progressé. Vérifier l’annonce des cartes. |
| 19:29:04 et 19:29:05 | Les deux *device plugins* démarrent. La lecture de 19:29:05 montre zéro carte libre. | Le démarrage d’un composant et la publication de la ressource sont deux événements distincts. |
| 19:29:27 | La sonde observe deux cartes libres. | L’apparition est comprise entre les deux lectures, espacées de 22 s. |
| 19:29:37 puis essais suivants | Le conteneur de mesure démarre sur A. Trois lancements S01 se terminent avec le code 0. | Le calcul sur cette T4 a fonctionné. Les essais distribués de [S06](../S06/README.md) complètent l’observation sur les deux machines. |

**Conclusion d’astreinte.** Le message de copie n’a pas bloqué les calculs de cette séance. On conserve sa trace et on évite un redémarrage qui recommencerait la préparation. Si les validations cessaient de progresser ou si les conteneurs redémarraient en boucle, on suspendrait le changement pour examiner le premier échec persistant. La cause exacte du fichier manquant reste inconnue.

À la fin de la séance, Argo CD indiquait `Synced` pour la configuration rétablie avec deux copies. Cela confirme l’alignement avec la configuration attendue. Aucune nouvelle question n’a été envoyée à Qwen le soir. Les [réponses du matin](../../../results/2026-12-27-aks-t4/README.md) concernent une autre exécution.

## 3. Comment préparer une mise à jour sans perdre le chat ?

**Étude de conception.** Le lab n’a pas déployé de nouveau pilote pendant ces mesures. Il a cependant déjà rencontré un blocage lors du remplacement d’une copie du modèle. La [décision D-22](../../../docs/DECISIONS.md) explique pourquoi.

```mermaid
flowchart TD
    P["Deux copies Qwen · deux T4 réservées"] --> S{"Comment remplacer une copie ?"}
    S -->|Créer avant de retirer| A["Trois cartes demandées pour deux présentes"]
    A --> B["Nouvelle copie en attente"]
    S -->|Retirer avant de créer| C["Une seule copie sert le trafic"]
    C --> F{"Peut-elle absorber la pointe ?"}
    F -->|Oui, mesure à l’appui| V["Essayer sur une seule cible isolée"]
    F -->|Non ou inconnu| R["Reporter ou négocier un créneau"]
```

Le [déploiement du modèle](../../../gitops/serving/chart/templates/llmisvc.yaml) fixe `maxSurge: 0` et `maxUnavailable: 1`. Il ne crée aucune copie supplémentaire et accepte une copie indisponible. Le [pool Terraform](../../../infra/terraform/main.tf) a sa propre règle `max_unavailable = "1"` pour les mises à niveau de nœuds. **Aucune de ces deux règles ne limite automatiquement la portée du GPU Operator.** Vérifie qu’il peut isoler une seule cible avant de modifier sa configuration.

**Exemple fictif.** Le client envoie au maximum 5 requêtes/s. On veut 20 % de marge. La copie restante doit donc soutenir 5 × 1,20 = **6 requêtes/s dans les délais**. Ce seuil est une hypothèse de l’exercice. Les cinq réponses du matin ne permettent pas de mesurer cette capacité.

### Procédure à défendre face au client

1. **Avant.** Garde une copie stable comme référence. Prépare une cible isolée qui recevra la nouvelle version, le *canary*. Vérifie la capacité restante et répète le retour à l’ancienne version. Si le changement s’applique à tous les nœuds, reporte l’essai sur une cible isolée.
2. **Pendant.** Pour le chat, envoie les nouvelles demandes à la copie stable et laisse finir les flux ouverts. Pour un entraînement, attends une sauvegarde restaurable, le *checkpoint*. Un budget de perturbation Kubernetes limite certaines évictions volontaires. Il ne sauvegarde ni un flux ni un calcul.
3. **Après.** Vérifie le pilote réellement chargé, la carte annoncée, le calcul CUDA puis le modèle lui-même. Mesure le premier texte **et** la fin du flux. Pour le batch, restaure le checkpoint et avance d’une étape.
4. **Si un critère échoue.** Arrête les vagues suivantes, garde le trafic sur la version stable et conserve les journaux. Rétablis l’ancienne version via son gestionnaire après autorisation. Reprends les mêmes contrôles avant de réintégrer la cible.

## À toi · diagnostic sans corrigé

**Cas fictif.** La première carte revient. Le nœud est prêt, CUDA fonctionne et 99 réponses sur 100 commencent en moins de 5 s. Le client voit pourtant 8 flux tronqués et un traitement de neuf heures repart à zéro. Propose deux enquêtes indépendantes, une prédiction pour chacune et une condition pour reprendre le déploiement.

### Atelier hors ligne

Après S03, prépare ton exercice avec Python 3.10+ et le dépôt complet. Terraform 1.9 à 1.x sert à la partie code. Depuis `nvidia-devops-labs/` sur ton poste, reste dans les fichiers de l’exercice.

| Commande locale | Travail demandé |
|---|---|
| `python labs/S04/inventaire.py` | Rapproche le noyau, la carte, le pilote et `preuve_cuda` par machine. `lecture_smi_utc` date la mesure archivée. Indique les éléments encore inconnus pour une nouvelle version. |
| `python lab.py plan --lab S04` | Lis le [protocole fictif](plan.md). Explique pourquoi il combine un minimum de réponses à temps et un écart maximal par rapport à la référence. |
| `python lab.py run --lab S04` | Dans `mesures/S04/<id>/brut.json`, masque `decision`. Pour chaque cas, examine le débit restant en requêtes/s, les nouvelles erreurs du pilote (`xid_nouveaux`) et les trois groupes de 100 demandes. |
| `python lab.py report --lab S04` | Après avoir choisi de poursuivre ou de suspendre, compare ton calcul en points de pourcentage et en variation relative. Que décider si une mesure manque ? |

**Code.** Le [modèle Terraform](terraform/main.tf) est local, sans fournisseur ni ressource. Compare le besoin et la capacité supposée après retrait d’une carte.

```bash
terraform -chdir=labs/S04/terraform plan -input=false -refresh=false
terraform -chdir=labs/S04/terraform plan -input=false -refresh=false -var=restant_rps=5
```

Lis `cartes_restantes` en nombre de cartes et `besoin_rps` et `hypothese_rps` en requêtes/s. Copie le modèle et [le fragment à compléter](exercice.tf.txt) dans un nouveau dossier vide avec extension `.tf`. Fais refuser le plan si le gestionnaire est inconnu ou si deux gestionnaires interviennent. Aucun `apply`.

**Oral.** *Can you guarantee uninterrupted service while you upgrade the fleet?* Présente ta recommandation en cinq minutes puis résume-la en 90 secondes. Distingue l’action immédiate, la correction durable et la prévention. À 100 puis 1 000 GPU, comment grouperais-tu les machines par noyau, modèle et zone pour limiter le risque ?

**Fin.** `python lab.py clean --lab S04 --run-id ID_COMPLET` conserve le rapport. Aucun nœud n’a été modifié.

<details>
<summary>Pour plus tard · examiner un nœud de lab explicitement autorisé</summary>

Dans Bash, utilise le contexte `CTX`, le namespace de l’opérateur `GPU_NS` et le nœud `NOEUD` approuvés.

```bash
(
set -eu
test -n "$CTX" && test -n "$GPU_NS" && test -n "$NOEUD" || { echo "Cible incomplète" >&2; exit 1; }
kubectl --context "$CTX" -n "$GPU_NS" get daemonsets -o custom-columns='NOM:.metadata.name,ATTENDUS:.status.desiredNumberScheduled,PRETS:.status.numberReady'
kubectl --context "$CTX" get node "$NOEUD" -o custom-columns='NOYAU:.status.nodeInfo.kernelVersion,GPU:.status.allocatable.nvidia\.com/gpu'
)
```

La première commande compare le nombre de Pods attendus et prêts pour chaque composant déployé par nœud. La deuxième lit le noyau et la capacité annoncée à Kubernetes. Une carte annoncée peut déjà être réservée. Si les relevés semblent contradictoires, vérifie les horodatages. Sur la machine autorisée uniquement, `uname -r` donne le noyau et `nvidia-smi --query-gpu=name,driver_version --format=csv` identifie le matériel et le pilote chargé.

</details>

## Rappel sans support

- J+1. Quelle preuve distingue la version voulue de celle en mémoire ?
- J+7. Comment défendre ou reporter le retrait d’une carte sur deux ?
- J+21. Pourquoi prévoir deux tests de restauration différents pour le chat et le batch ?

[Suite · S05, mémoire et reprise](../S05/README.md) · [Calendrier](../../PROGRESSION.md) · [Mise à jour des pilotes NVIDIA](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-driver-upgrades.html) · [Compatibilité CUDA](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html) · [Gestion des GPU sur AKS](https://learn.microsoft.com/en-us/azure/aks/use-nvidia-gpu) · [Plan Terraform](https://developer.hashicorp.com/terraform/cli/commands/plan) · [Versions du dépôt](../../../gitops/root/versions.yaml)
