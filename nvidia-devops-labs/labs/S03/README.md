# S03 · Pourquoi attendre 56 secondes pour 7 secondes d’exécution ?

[Retour au cours](../../README.md) · [Voir le démarrage](../../cas-aks.html#demarrage) · [S02 · Placement](../S02/README.md) · [Q1 et Q5](../../PARCOURS.md) · [Vocabulaire](vocab.csv)

Le calcul B de S02 a fini par réussir sur AKS. Ton client voudrait une carte plus rapide. Avant de discuter du matériel, sépare le temps **avant** le démarrage du programme et celui **pendant** son exécution. Applique ensuite la même méthode à Qwen.

## 1. Calcul B · où sont passées les 49 secondes ?

Le 23 décembre, Qwen réservait une T4. La file KAI autorisait un seul GPU pour les calculs A et B. Ouvre [les événements de placement](../../../results/2026-12-23-tp-kai-2t4/evenements.json) puis les blocs finaux de [file.json](../../../results/2026-12-23-tp-kai-2t4/file.json).

![A termine à la seconde 53. B, créé à la seconde 7, démarre à la seconde 56 et termine à la seconde 63.](../../../docs/formation/kai-chronologie.svg)

Le zéro du [chronogramme KAI](../../../docs/formation/tp-kai-2t4.md) correspond à la création de A, à 16:20:17 UTC. Pour mesurer le délai de B, pars du repère 7.

| Horloge UTC | Événement | Ce qu’on peut en déduire |
|---|---|---|
| 16:20:24 | Création de B | Le délai du client commence. A utilise déjà la place de la file. |
| 16:20:49 | KAI signale `OverLimit` | Le plafond empêche le placement à cet instant. |
| 16:21:10 | Fin de A | B attend depuis 46 s. |
| 16:21:13 | Placement puis démarrage de B | Encore 3 s se sont écoulées. Les événements ne disent pas où chaque seconde a été passée. |
| 16:21:20 | B termine avec le code 0 | Le conteneur a vécu 7 s, pauses incluses. Le calcul CUDA a renvoyé la valeur attendue. |

**Calcul.** B a attendu 46 + 3 = 49 s sur un total de 56 s, soit **87,5 %** de son délai. Même si tu divisais les 7 s d’exécution par deux, à attente égale, tu gagnerais seulement 3,5 s sur 56. C’est une hypothèse favorable, car le [programme](../../../tests/kai/essai.py) marque aussi des pauses.

**Décision.** Si le traitement peut attendre une minute, garde la règle actuelle pour cet usage. Si le client exige 30 s, le délai est déjà dépassé avant le lancement. Cherche un créneau libre ou revois ensemble capacité et plafond. Avec un seul passage, on ignore la fréquence des attentes longues.

## 2. Chat Qwen · pourquoi 13 minutes pour démarrer et 1,37 seconde pour répondre ?

Le 27 décembre au matin, on a redémarré le cluster arrêté. C’est un **démarrage à froid**. Les deux copies du modèle se préparent en parallèle. Suivons la dernière à devenir prête, sur le nœud B. Cette lettre désigne ici une machine, sans lien avec le calcul B du 23 décembre.

```mermaid
flowchart TD
    A["09:13:23 · demande de démarrage AKS"] -->|223 s| N["09:17:06 · nœud B Ready"]
    N -->|389 s| P["09:23:35 · Pod Qwen placé"]
    P -->|48 s| M["09:24:23 · serveur vLLM lancé"]
    M -->|142 s| R["09:26:45 · Pod Qwen Ready"]
    R -->|Envoi ultérieur| C["Le client pose sa question"]
    C -->|1,369 s| T["Premier texte reçu"]
    T -->|1,279 s| F["Fin du flux"]
```

Source du dessin, [archive du matin](../../../results/2026-12-27-aks-t4/mesures.json), champs `start`, `cluster.nodes`, `timing[].events` et `direct[].requests`. [Protocole et deux copies côte à côte](../../../results/2026-12-27-aks-t4/README.md).

- **Nœud prêt.** Kubernetes reconnaît une machine apte à recevoir des Pods. Il faut encore préparer le pilote et annoncer la carte. Ces activités peuvent se chevaucher avec le téléchargement de l’image. Attribuer les 389 s au pilote seul serait injustifié.
- **Pod prêt.** Le serveur a passé sa vérification de disponibilité. Du placement à cet état, 48 + 142 = **190 s**. Les 142 s sont déjà incluses. Du démarrage AKS à la dernière copie prête, 223 + 389 + 190 = **802 s**, soit **13 min 22 s**.
- **Premier texte.** Le *time to first token* ou **TTFT** est mesuré ici entre l’envoi et le premier fragment de texte reçu. Le client a posé sa question après la préparation. Il a attendu **1,369 s** pour voir du texte, puis **1,279 s** pour recevoir la suite. La requête entière a pris 2,648 s.

À la seconde question identique, le premier texte arrive en **0,467 s** sur B. C’est 0,902 s de moins, soit environ 66 % de baisse. Sur A aussi, on passe de 1,366 à 0,482 s. Un cache de préfixe pourrait réutiliser le début de la question. Le premier appel a aussi pu finir d’initialiser le serveur. Pour trancher, compare des débuts de question identiques et différents, de même longueur, après préchauffage et avec le même chemin réseau. Deux paires d’appels directs via des tunnels locaux ne suffisent pas à promettre ce gain au client.

### Une décision d’architecture tirée d’un autre essai

Le 17 novembre, les **deux machines existaient déjà**. KEDA, qui ajuste le nombre de copies selon la charge, a déclenché le passage à deux copies à 00:59:29. La seconde était prête à 01:06:20, **411 s** plus tard. Pour un pic fictif de 4 min, elle arriverait **171 s après la fin** du pic si elle démarrait au même rythme.

Pour une pointe prévisible, prépare la copie en avance et vérifie une réponse complète avant l’arrivée du trafic. Cela mobilise la carte plus longtemps. [Le détail du démarrage](../../../docs/formation/06-demarrage-a-froid.md) montre comment le lab a aussi avancé le téléchargement de l’image. Cette optimisation consomme du disque et du réseau, et son gain dépend de ce qui reste à faire en parallèle.

## 3. Qui peut réduire quelle attente ?

| Si tu observes… | Regarde d’abord… | Pourquoi ? |
|---|---|---|
| Une tâche en attente d’admission | La file et son quota | L’admission donne le droit de consommer une quantité de ressources. |
| Un Pod sans nœud | Les événements de l’ordonnanceur et les cartes libres | Il faut une machine compatible avec la demande. |
| Des Pods impossibles à placer faute de machines | L’autoscaler du cluster | Il peut ajouter des nœuds si le pool le permet. Il est [désactivé dans ce lab](../../../infra/terraform/main.tf). |
| Une copie placée qui ne sert pas encore | Les heures d’initialisation, de démarrage du serveur et de disponibilité | Ajouter une autre copie lance une nouvelle préparation. |

**Distinction importante.** Le 23 décembre, KAI Scheduler décidait du placement des calculs. L’exercice suivant simule une autre architecture où **Kueue** admet les travaux avant leur placement par Kubernetes. Le Job désigne une file locale (*LocalQueue*) qui renvoie à la file du cluster (*ClusterQueue*) où sont définis les quotas. On n’a pas exécuté Kueue sur cet AKS.

## À toi · diagnostic sans corrigé

**Cas fictif.** La première tâche a fini depuis 40 s. La tâche C est admise. Une carte est libre. Son Job, l’objet Kubernetes qui pilote le traitement, affiche `FailedCreate`. Aucun Pod C n’existe. Écris deux hypothèses, le premier événement à demander, la sortie attendue et une correction réversible. Comment prouverais-tu que C peut maintenant finir ?

### Atelier hors ligne

Après S02, prépare ton exercice avec dépôt complet et Python 3.10+. Depuis `nvidia-devops-labs/` sur ton poste, suis le [plan](plan.md).

1. **Prédis.** Dessine deux T4 et trois tâches simultanées A, B et C. Chacune réserve une carte pendant 15 s de préparation et 45 s de calcul fictif. Varie le quota de 1 à 3. Avec `python lab.py plan --lab S03`, vérifie les hypothèses. Avec `python labs/S03/taches.py --queue calcul`, lis la file et le champ `suspend` des trois Jobs générés sans envoi. Ces manifestes décrivent une charge CUDA distincte de la simulation.
2. **Reconstitue.** `python lab.py run --lab S03` écrit `mesures/S03/<id>/brut.json`. Sur les lignes `simulation` de C, calcule l’attente avant admission, puis celle avant placement. Quelle attente change de place sans raccourcir le délai total ?
3. **Chiffre.** Dans les lignes de coût simulé, compare la présence des cartes (`disponible_gpu_s`), la réservation (`reserve_gpu_s`) et le calcul (`calcul_gpu_s`). Une carte présente pendant une seconde vaut une GPU-seconde. Divise par 3 600 pour obtenir des GPU-heures. Que devient l’économie si les VM restent allumées toute la nuit ?
4. **Compare.** Après ton interprétation, `python lab.py report --lab S03` affiche le chemin du rapport. Retrouve aussi les quatre appels réels du matin dans les lignes `archive`. Passe ensuite au [démarrage du soir](../S01/preuves.md), rubrique S03. Encadre l’instant où les deux GPU deviennent disponibles. Garde les deux séances séparées.

**Code.** Complète [exercice.py](exercice.py), lance `python labs/S03/exercice.py` et traite aussi une durée nulle et une chronologie inversée.

**Oral.** *Would an extra GPU shorten the wait? What would you measure first?* Présente l’impact, la mesure décisive, une action immédiate, une correction durable et la prévention. Compare deux options et leurs coûts à 100 puis 1 000 GPU.

**Fin.** Sauvegarde la chronologie. `python lab.py clean --lab S03 --run-id ID_COMPLET` retire seulement la préparation locale.

<details>
<summary>Pour plus tard · lire une file Kueue sur un cluster d’exercice déjà autorisé</summary>

Dans Bash, utilise le contexte `CTX`, le namespace `NS`, la série `SERIE` et le Job `JOB` confirmés par l’opérateur. Les noms et les journaux restent sur place. Ne déploie rien pour cet exercice.

```bash
(
set -eu
test -n "$CTX" && test -n "$NS" && test -n "$SERIE" && test -n "$JOB" || { echo "Cible incomplète" >&2; exit 1; }
kubectl --context "$CTX" -n "$NS" get workloads.kueue.x-k8s.io -o custom-columns='JOB:.metadata.ownerReferences[0].name,STATUS:.status.conditions[*].type,VALUE:.status.conditions[*].status'
kubectl --context "$CTX" -n "$NS" get jobs,pods -l "lab-id=$SERIE" -o wide
kubectl --context "$CTX" -n "$NS" get events --field-selector "involvedObject.name=$JOB" -o custom-columns='RAISON:.reason,HEURE:.lastTimestamp'
)
```

Rapproche le type et la valeur de chaque condition, puis le nœud attribué au Pod et les raisons de création du Job. Les événements peuvent expirer. Un horodatage absent exige une autre source.

</details>

## Rappel sans support

- J+1. Une tâche peut-elle attendre sans qu’un Pod existe ?
- J+7. Quels événements séparent l’initialisation du serveur et l’attente perçue par le client ?
- J+21. Comment distinguer une économie de temps d’une économie sur la facture ?

[Suite · S04, pilote et continuité](../S04/README.md) · [Calendrier](../../PROGRESSION.md) · [Kueue 0.20, Jobs](https://kueue.sigs.k8s.io/v0.20/docs/tasks/run/jobs/) · [Quotas de file](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/) · [Autoscaling AKS](https://learn.microsoft.com/en-us/azure/aks/cluster-autoscaler-overview)
