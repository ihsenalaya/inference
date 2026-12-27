# 04 · Astreinte SRE pendant un démarrage à froid

[Parcours AKS et T4](README.md) · [Lire les mesures](03-observer.md) · [Résultats de la séance](../../../results/2026-12-27-aks-t4/README.md)

**Atelier de 40 minutes.** Vous êtes d’astreinte. Une équipe veut ouvrir une démonstration de chat sur deux T4. Le cluster redémarre, plusieurs voyants deviennent rouges. Devez-vous attendre, intervenir ou demander de l’aide ?

Un **démarrage à froid** consiste ici à rendre le service disponible après un arrêt complet. Les machines redémarrent, récupèrent les images des conteneurs et préparent le matériel, puis le modèle. Certaines opérations avancent en parallèle. Le rôle du SRE est de préciser l’impact sur les personnes, de localiser l’attente et de vérifier le retour du service.

## Quel indice regarder en premier ?

```mermaid
flowchart TB
  P["Le chat reste muet"] --> N{"Le Pod a-t-il un nœud ?"}
  N -->|Non| O["Regarder les GPU annoncés, les réservations et les événements de placement"]
  N -->|Oui| M{"Le Pod est-il prêt ?"}
  M -->|Non| I["Identifier le conteneur encore en préparation"]
  M -->|Oui| V{"Chaque copie répond-elle en direct ?"}
  V -->|Non| C["Examiner la copie qui échoue, son moteur et sa carte"]
  V -->|Oui| G["Essayer la route client et comparer les délais"]
```

**Pourquoi commencer par le nœud ?** Dans la [capture KAI](../../../nvidia-devops-labs/labs/S02/README.md), le modèle et une tâche affichent tous deux `Pending`, c’est-à-dire en attente. Qwen a déjà un nœud. La tâche B n’en a aucun. Sur B, le processus utilisateur ne peut même pas avoir commencé. La même couleur du tableau de bord conduit à deux enquêtes différentes.

**Pourquoi continuer après une ligne d’erreur ?** Au redémarrage du soir, la copie du fichier `dkms.conf` signale une erreur sur les deux nœuds. Trente secondes plus tard, les deux pilotes sont prêts et leurs conteneurs n’ont pas redémarré. [L’incident de novembre](../../../nvidia-devops-labs/labs/S04/README.md) offre le cas inverse, une erreur de compilation qui bloque réellement la suite. C’est la progression après le message qui oriente la décision.

## Première minute · Donner un état utile

1. **Confirmez l’objectif.** La démonstration exige-t-elle deux copies disponibles ? À quelle heure ? Un démarrage planifié et une interruption d’un service ouvert n’ont pas la même urgence.
2. **Datez les faits.** Gardez le fuseau, le nœud, le pod et le dernier changement d’état. L’âge affiché par `kubectl get pods` peut remonter à une séance précédente. Préférez les transitions `Ready` et les heures de démarrage des conteneurs.
3. **Cherchez la première étape manquante.** Un seul pilote en préparation peut laisser plusieurs composants dépendants en attente sur le même nœud.
4. **Annoncez une prochaine vérification.** Si l’échéance est menacée, prévenez le responsable de la démonstration dès maintenant. Vous pouvez faire rejouer les résultats hors ligne pendant l’investigation.

Exemple de message à 09 h 20 UTC, fondé sur la séance du 27 décembre 2026.

> Les trois nœuds sont prêts. Aucune copie du chat ne peut encore être placée. Les deux pilotes sont en cours de compilation. Je vérifie dans deux minutes si les journaux progressent et si Kubernetes reçoit les ressources GPU. La démonstration en direct reste en attente.

Le délai de deux minutes illustre une cadence de communication. Définissez votre délai d’escalade avec l’équipe selon l’impact et l’heure de reprise attendue.

## Préparer les observations

Hors ligne, utilisez les heures et messages des fiches ci-dessous. Sur un lab déjà démarré et autorisé, exécutez ces lectures dans une même session Bash. Vérifiez le nom du contexte local avant de poursuivre. Les commandes suivantes ne démarrent aucune machine et ne modifient aucun objet Kubernetes.

```bash
kubectl config get-contexts -o name
CTX=inflab-aks
lecture_t4() { kubectl --context="${CTX:?}" --request-timeout=15s "$@"; }
date -u
lecture_t4 get --raw=/readyz
lecture_t4 get nodes -o wide
lecture_t4 -n inference get pods -o wide
lecture_t4 -n gpu-operator get pods -o wide
```

Si le nom du serveur ne se résout pas, `kubectl` ne peut pas vérifier l’état interne. Confirmez d’abord que le contexte vise le bon lab, puis la disponibilité de l’API et de la résolution DNS avec l’équipe plateforme. Pendant cette séance, le nom de l’API a temporairement été introuvable. Un échec DNS seul ne renseigne ni sur la carte ni sur l’état du modèle.

```mermaid
flowchart TD
    A{API et nœuds accessibles ?} -->|Non| B[Accès au cluster et DNS]
    A -->|Oui| C{Quel est le premier blocage ?}
    C -->|Image en échec| D[1. Téléchargements]
    C -->|Aucun nœud attribué| E[2. Placement GPU]
    C -->|Mesures manquantes| F[3. Collecte DCGM]
    C -->|Pod placé mais indisponible| G[4. Chargement du modèle]
    C -->|Pods prêts| H[5. Vérification du chemin client]
```

## 1. Plusieurs images ne démarrent pas

**Indice réel.** LiteLLM et la passerelle Istio ont affiché `ErrImagePull`, puis `ImagePullBackOff`. L’événement contenait `pull QPS exceeded`. Une **image** regroupe les fichiers du logiciel que le nœud doit récupérer. **QPS** désigne ici le nombre de demandes de téléchargement par seconde.

```bash
for NS in gateway inference; do
  lecture_t4 -n "$NS" get events --field-selector reason=Failed \
    --sort-by=.metadata.creationTimestamp
  lecture_t4 -n "$NS" get pods
done
```

**Interprétation.** Le kubelet peut limiter la fréquence des téléchargements. Dans ce cas, plusieurs images de registres différents étaient concernées au redémarrage. Kubernetes espace ses nouvelles tentatives. Regardez si de nouveaux conteneurs démarrent entre deux relevés. Un refus d’accès, une image introuvable ou une réponse HTTP 429 du registre orienteraient vers d’autres vérifications.

**Décision.** Tant que les images arrivent et que l’échéance le permet, suivez les tentatives automatiques. Si le même échec persiste, transmettez à l’équipe plateforme l’heure, le nœud, l’image et le motif exact. Pour une erreur d’autorisation, faites vérifier les droits de lecture du registre sans copier de jeton dans le ticket.

**Rétablissement et prévention.** LiteLLM était prêt à 09 h 18 min 25 s. Les images de vLLM ont été préparées sur les deux nœuds vers 09 h 22 min 44 s. Pour préparer la prochaine séance, comparez les temps de téléchargement et les bénéfices du [préchargement existant](../../../gitops/platform/image-prepull). Vérifiez aussi l’espace disque. Chaque minute de préchauffage consomme du temps machine.

Voir [les états de récupération d’image](https://kubernetes.io/docs/concepts/containers/images/#imagepullbackoff) et le [réglage registryPullQPS du kubelet](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/).

## 2. Deux nœuds prêts, deux pods en attente

**Indice réel.** Le planificateur a signalé `Insufficient nvidia.com/gpu`. À ce stade, le chat ne pouvait démarrer sur aucun des deux nœuds. Ce message décrit ce que le planificateur peut attribuer au moment de sa décision.

**Piège de lecture.** Dans le [relevé de 09 h 19 min 07 s](../../../results/2026-12-27-aks-t4/mesures.json), recherchez `early_prom`. Le champ `assigned` contient deux limites GPU déclarées. Les étiquettes de ces lignes ne donnent encore aucun nom de nœud et `allocatable` est vide. Ces deux demandes ne prouvent donc aucun placement. Comparez-les à `prom.requested_limits` en fin de séance.

```bash
lecture_t4 -n inference get events --field-selector reason=FailedScheduling
lecture_t4 get nodes -o 'custom-columns=NOEUD:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'
lecture_t4 -n gpu-operator get daemonsets
read -r -p "Nom du pod nvidia-driver-daemonset à examiner ? " PILOTE
lecture_t4 -n gpu-operator logs "${PILOTE:?}" -c nvidia-driver-ctr --timestamps --tail=25
```

Un **DaemonSet** vise à faire tourner un pod sur chaque nœud concerné. Sur les lignes du pilote et du plugin, comparez le nombre attendu (`DESIRED`) et le nombre prêt (`READY`). Vérifiez ensuite chaque nœud séparément.

| Ce que vous observez | Ce que vous cherchez ensuite |
|---|---|
| Aucune unité annoncée et pilote en préparation | Progression du téléchargement, des en-têtes Linux, de la compilation et du chargement des modules |
| Pilote opérationnel, GPU absent de Kubernetes | État du toolkit, du validateur CUDA et du device plugin. Inspectez les journaux du premier composant en échec |
| Une unité annoncée mais pod toujours en attente | Demandes existantes, sélecteur de nœud, taints et tolérances, CPU et mémoire restants. Un taint est une restriction de placement que le pod doit tolérer |
| Nom du nœud déjà renseigné sur le pod | Le placement a eu lieu. Regardez les conteneurs d’initialisation et le démarrage du moteur |

```bash
read -r -p "Nom complet du nœud GPU ? " NOEUD
lecture_t4 describe node "${NOEUD:?}" | sed -n '/^Allocated resources:/,/^Events:/p'
lecture_t4 -n gpu-operator get pods --field-selector "spec.nodeName=$NOEUD" -o wide
```

**Décision observée.** Les journaux ont progressé jusqu’à la compilation du pilote 580.95.05 pour le noyau `5.15.0-1130-azure`. Un avertissement sur la version du compilateur est apparu. Les deux validations CUDA ont ensuite réussi. Les pods Qwen ont reçu leurs nœuds à 09 h 23 min 28 s et 09 h 23 min 35 s.

**Escalade et prévention.** Si la compilation échoue en boucle ou si un seul nœud diverge, comparez ses versions et ses événements avec ceux du nœud sain. Transmettez-les à l’équipe GPU avant de proposer un changement de pilote. Gardez une référence des temps de préparation par version de noyau. Voir le [guide de dépannage de GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/troubleshooting.html).

## 3. Le tableau GPU est vide

**Indice réel.** Les deux exporteurs DCGM ont redémarré une fois chacun. Leurs journaux précédents signalent `Failed to connect to remote hostengine`. Le *hostengine* est le service DCGM qui fournit les mesures aux exporteurs. L’équipe a temporairement perdu la visibilité sur les cartes.

```bash
lecture_t4 -n gpu-operator get pods -o wide
lecture_t4 -n gpu-operator get service nvidia-dcgm
lecture_t4 -n gpu-operator get endpointslices -l kubernetes.io/service-name=nvidia-dcgm
read -r -p "Nom du pod nvidia-dcgm-exporter ayant redémarré ? " EXPORT
lecture_t4 -n gpu-operator logs "${EXPORT:?}" -c nvidia-dcgm-exporter --previous --tail=15
lecture_t4 -n gpu-operator logs "$EXPORT" -c nvidia-dcgm-exporter --tail=15
```

`--previous` lit les journaux de l’instance précédente du conteneur, quand ils sont encore disponibles. Les *EndpointSlices* indiquent les destinations connues derrière le service. Contrôlez leur état de préparation si l’erreur persiste. Côté Prometheus, exécutez les deux expressions séparément.

```promql
up{job="nvidia-dcgm-exporter"}
```

```promql
DCGM_FI_DEV_XID_ERRORS
```

- `up = 0` indique l’échec du dernier prélèvement pour la cible. Une requête vide invite aussi à vérifier le nom du job, la découverte des cibles et la période.
- `up = 1` indique que Prometheus a pu lire la cible. Vérifiez encore les deux identités de carte avec la [requête de mémoire](03-observer.md).
- Un **Xid** est un code de diagnostic émis par le pilote. La série Xid était absente pendant cet essai. Inscrivez « information indisponible ». Si un incident matériel est suspecté, faites vérifier par l’équipe habilitée les [messages du pilote NVIDIA](https://docs.nvidia.com/deploy/xid-errors/latest/working-with-xid-errors.html) pour le nœud et l’heure concernés.

**Rétablissement et prévention.** Les services DCGM sont devenus prêts à 09 h 24 min 09 s et 09 h 24 min 19 s. Les exporteurs étaient tous deux prêts à 09 h 25 min 11 s. Prometheus a ensuite fourni deux mesures distinctes associées aux pods attendus. Cette séquence suggère une dépendance encore en démarrage lors des premières connexions. Si les échecs continuent alors que les destinations sont prêtes, escaladez vers l’équipe observabilité avec les deux chronologies. Séparez l’alerte de perte de collecte de l’alerte sur les erreurs du chat.

## 4. Le modèle est placé mais personne ne reçoit de texte

**Indice réel.** Qwen est passé de `Init:0/1` à `Running` avec `0/1` prêt. Le conteneur `storage-initializer` récupère les poids. Le conteneur `main` démarre ensuite vLLM, charge les poids en mémoire, compile et préchauffe les calculs.

```bash
lecture_t4 -n inference get pods -o wide
read -r -p "Nom complet du pod Qwen à vérifier ? " QWEN
lecture_t4 -n inference logs "${QWEN:?}" -c storage-initializer --timestamps --tail=10
lecture_t4 -n inference logs "$QWEN" -c main --timestamps --tail=15
lecture_t4 -n inference get pod "$QWEN" -o 'custom-columns=PRET:.status.containerStatuses[*].ready,REDEMARRAGES:.status.containerStatuses[*].restartCount,DERNIERE_FIN:.status.containerStatuses[*].lastState.terminated.reason'
```

Consultez `main` une fois l’initialisation terminée. Avant de partager des journaux, retirez les données utilisateur, les URL signées et tout identifiant sensible.

**Décision.** Sur A, la récupération par le conteneur d’initialisation a duré 43 s. Entre le démarrage de `main` et le passage à l’état prêt, il s’est écoulé 142 s. L’équipe peut suivre ces deux phases indépendamment. Si le téléchargement reste bloqué, vérifiez l’accès au modèle et le stockage. Si le moteur termine avec une erreur, conservez son premier message d’échec et faites vérifier le modèle, la version de vLLM et les limites de mémoire. Un conteneur terminé avec `OOMKilled` demande aussi d’examiner la mémoire système. Une erreur `CUDA out of memory` oriente vers la mémoire vidéo.

**Rétablissement et prévention.** Les deux réplicas étaient prêts à 09 h 26 min 45 s, sans redémarrage de leur conteneur principal. Mesurez plusieurs démarrages avant de proposer une durée de sonde de démarrage. Une sonde trop courte peut interrompre une initialisation qui progresse.

## 5. Vérifier la reprise avant de clôturer

| Contrôle | Si le contrôle échoue | Preuve obtenue pendant la séance |
|---|---|---|
| Calcul sur chaque T4 | Isoler l’étape pilote, runtime ou CUDA | Deux validateurs terminés avec succès |
| Réponse directe par copie | Comparer les journaux et la file de la copie en difficulté | Deux flux complets par pod |
| Même modèle via LiteLLM | Examiner le nom du modèle, la passerelle, les destinations et le routage | Un flux complet en 2,391 s |
| Collecte par nœud | Examiner DCGM et les cibles Prometheus | Deux cartes associées à deux pods, série Xid absente |

**Exercice final.** À 09 h 26 min 27 s, le relevé `warmup` montre 13 385 Mio occupés sur A et 13 537 Mio sur B. Un opérateur propose d’ouvrir immédiatement la démonstration. Que répondez-vous ? Si les deux appels directs aboutissent mais que la passerelle échoue, changez-vous de diagnostic ?

<details>
<summary>Corrigé et exemple de transmission</summary>

À 09 h 26 min 27 s, les moteurs se préparaient encore. J’attends les deux sondes de préparation puis une réponse complète de chaque copie et une requête par le chemin attendu. Si les copies répondent directement et que la passerelle échoue, je cherche ce qui diffère entre ces chemins. Je relève le code HTTP et l’heure, vérifie les destinations du service et l’état du routeur, puis j’alerte l’équipe responsable de la passerelle si l’incident persiste.

> À 09 h 27 UTC, les deux T4 ont réussi le test CUDA. Quatre appels directs et un appel via LiteLLM ont fourni une réponse complète. La collecte GPU a repris après un redémarrage de chaque exporteur. Le signal Xid reste indisponible. Le test confirme le fonctionnement de la démonstration sur ces appels. La tenue sous charge reste à mesurer.

</details>

Pour cette séance facturée, l’arrêt a été confirmé à 09 h 29 min 18 s UTC, avec zéro instance dans chaque groupe de machines. Passez au [chapitre 05](05-entretien.md) pour rejouer la séance hors ligne et raconter le diagnostic en 90 secondes.
