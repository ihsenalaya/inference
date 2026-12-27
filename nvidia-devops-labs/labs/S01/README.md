# S01 · La T4 affiche 0 %. A-t-elle vraiment calculé ?

[Retour au cours](../../README.md) · [Voir les quatre étapes sur la T4](../../cas-aks.html#cuda) · [Mots anglais](vocab.csv)

Le 27 décembre sur AKS, notre programme a terminé trois multiplications. Juste après ces calculs, le relevé NVIDIA affichait **0 %**. Un peu plus tard, il affichait **100 %**. Entre ces deux relevés, la mémoire occupée n’a pas bougé.

Comment expliquer ces trois faits à quelqu’un qui paie la machine à l’heure ? Lis d’abord le premier cycle ci-dessous. Tu peux suivre toute la leçon sans GPU ni terminal. Qwen était suspendu pendant cette expérience du soir.

## 1. Qui fait quoi sur la machine ?

Un **nœud** est ici une machine virtuelle Azure. Elle possède un **CPU**, le processeur qui exécute le programme Python, et un **GPU**, une carte T4 qui peut effectuer beaucoup de calculs en parallèle. Le **Pod** est l’unité que Kubernetes place sur cette machine. Il contient ici un conteneur avec Python et la bibliothèque de calcul **PyTorch**.

Il y a deux décisions. D’abord, Kubernetes choisit où lancer le programme. Ensuite, le programme choisit où créer les données et lancer ses opérations. On peut parfaitement réserver une T4 puis passer la journée à attendre un fichier sur le CPU.

```mermaid
flowchart TB
  P["Le Pod demande 1 GPU"] --> S["Kubernetes choisit le nœud A"]
  D["Device plugin NVIDIA"] -->|annonce la carte au kubelet| N["Nœud A · 1 T4 déclarée"]
  N --> S
  S --> R["Le runtime donne accès à la T4 dans le conteneur"]
  R --> A["Python et PyTorch sur le CPU"]
  A -->|attend une donnée| W["Carte réservée, calcul en attente"]
  A -->|lance le produit sur CUDA| C["Pilote NVIDIA → T4"]
  C -->|résultat vérifié| A
```

Le **kubelet** est l’agent Kubernetes sur le nœud. Le **device plugin** lui indique quels GPU il peut attribuer. Le **runtime** lance le conteneur avec les périphériques et bibliothèques nécessaires. Le **pilote** commande la carte. **CUDA** donne au programme les moyens de stocker des nombres sur cette carte et d’y lancer des fonctions de calcul, appelées *kernels*.

Dans le chat, **vLLM** exécute le modèle Qwen. Ici, on a remplacé ce travail complexe par un calcul dont on connaît à l’avance la réponse. On peut donc vérifier une erreur de calcul sans avoir à juger la qualité d’une phrase.

## 2. Un calcul qu’on peut vérifier à la main

Une **matrice** est un tableau de nombres. Pour obtenir une case du produit, tu multiplies les nombres d’une ligne par ceux d’une colonne, puis tu additionnes les produits.

```text
     ligne de A      colonne de B         première case du produit
        1  1              1                  (1 × 1) + (1 × 1) = 2
                          1
```

Dans la [sonde utilisée sur AKS](sonde_cuda.py), chaque ligne et chaque colonne contiennent **2 048** fois le nombre 1. La réponse attendue dans chaque case est donc **2 048**. La sonde vérifie deux cases opposées à la fin de chaque phase active. Ce contrôle détecte une incohérence sur ces deux cases. Il ne vérifie pas toutes les cases de chaque produit.

```python
a = torch.ones((2048, 2048), device="cuda", dtype=torch.float32)
out = torch.empty_like(a)
torch.mm(a, a, out=out)
torch.cuda.synchronize()
```

Cet extrait simplifié se lit de haut en bas. La première ligne crée les données sur le GPU. La deuxième réserve la place du résultat. La troisième demande le produit. **Pourquoi la quatrième ?** Le CPU peut reprendre la main alors que la T4 travaille encore. C’est l’exécution *asynchrone*. La synchronisation attend la fin du travail GPU avant de lire le résultat ou d’arrêter le chronomètre. Dans l’essai, la sonde attend par groupes de huit produits pendant la mesure.

## 3. Lis les quatre lignes du premier cycle

[Source du 27 décembre à 19 h 29 UTC, Pod 1, lignes du cycle 1](../../mesures/S01/20261227T192930Z-b8b4192331c3/rapport.md). Le programme reste dans le même Pod, sur la même carte.

| Phase | Ce que fait le programme | Produits terminés | Durée de la phase | Activité lue | Mémoire utilisée |
|---|---|---:|---:|---:|---:|
| Repos | Il attend | 0 | 2,060 s | 0 % | 0 Mio |
| Chauffe | Il initialise son travail et calcule | 3 | 0,03388 s | 0 % | 183 Mio |
| Calcul | Il répète le produit | 1 368 | 4,01974 s | 100 % | 183 Mio |
| Retour | Il attend à nouveau | 0 | 2,071 s | 0 % | 183 Mio |

**Commence par comparer la chauffe et le calcul.** Le programme compte chaque produit terminé. L’outil du pilote, `nvidia-smi`, donne la part d’une fenêtre récente pendant laquelle au moins un calcul GPU était en cours. On n’a qu’une lecture par phase. La chauffe dure environ 34 millisecondes et la lecture intervient après les produits. Une lecture peut manquer un travail aussi court. Les trois produits et le contrôle à 2 048 indiquent que le calcul a bien eu lieu.

**Compare maintenant le calcul et le retour.** La mémoire de la carte, ou **VRAM**, reste à 183 Mio dans les deux cas. Un Mio vaut 1 048 576 octets. Les tableaux peuvent rester en mémoire pendant que le programme attend. Le passage à 0 % avec zéro nouveau produit est cohérent avec cette attente. Redémarrer la machine sur ce seul constat ferait perdre le programme sans avoir établi de fuite.

**Que signifie 100 % ?** Des calculs ont occupé la fenêtre du compteur. Un programme peut avoir du travail en permanence et traiter peu de demandes. Pour juger de son efficacité, il faut compter ce qu’il produit.

## 4. Passe du compteur à une conclusion défendable

Un **débit** est une quantité de travail terminée par unité de temps. Dans le premier cycle, `1 368 ÷ 4,01974 ≈ 340,32` produits de matrices par seconde. On exclut la chauffe, car elle prépare l’exécution régulière. Les deux autres cycles donnent 331,68 et 325,19. Classe ces trois nombres. Celui du milieu, **331,68**, est la médiane de ce Pod.

Pourquoi le bilan de séance affiche-t-il **326,49** ? On a relancé le Pod deux fois sur la même carte. Les trois médianes par Pod valent [331,68](../../mesures/S01/20261227T192930Z-b8b4192331c3/rapport.md), [326,49](../../mesures/S01/20261227T193129Z-5637d0b2746a/rapport.md) et [323,57](../../mesures/S01/20261227T193215Z-a47a4629bebd/rapport.md). On retient celle du milieu. Il s’agit de produits de matrices par seconde. Pour annoncer un débit du chat en tokens par seconde, il faudrait mesurer le chat.

### Comment savoir à qui appartient le calcul ?

| Question | Ce que nous avons rapproché | Ce qui reste incertain |
|---|---|---|
| Quelle carte ? | Le Pod est placé sur A. PyTorch et le pilote lisent le même **UUID**, l’identifiant de la carte. | Le numéro local `cuda:0` peut désigner une autre carte dans un autre Pod. |
| Quel programme ? | Le programme du Pod donne son **PID**, numéro de processus, et vérifie lui-même les produits sur CUDA. | Linux affiche 1 dans le conteneur et le pilote indique 41 180. Les vues Linux peuvent numéroter différemment un même processus. |
| Quelle part du travail ? | L’activité monte avec les produits puis redescend pendant l’attente, trois fois dans chaque Pod. | Sur une carte partagée, un voisin pourrait contribuer au pourcentage. Le rapprochement du PID hôte avec le groupe de processus du Pod (*cgroup*) reste à faire. |

**Décision d’astreinte.** Le programme a effectué les produits demandés sur la T4 identifiée. Je garde la machine en l’état. Si la mémoire croît à charge identique, je suis séparément les données encore utilisées, la mémoire que PyTorch garde pour la réutiliser et la consommation de toute la carte. Si c’est le chat qui inquiète le client, je passe à [la requête réelle du matin](../../../docs/formation/aks-t4/03-observer.md).

## 5. À toi de diagnostiquer une autre situation

> Your Kubernetes Pod is running and has been allocated one GPU. How would you prove that the application is actually using that GPU?

Un client voit 86 % sur sa carte. Le conteneur indique le PID 1 et le tableau du nœud le PID 4890. Le compteur de sorties n’a pas avancé depuis deux minutes. Ce cas d’entretien est fictif. Écris deux explications possibles, une commande et la sortie qui te ferait changer d’avis. Imagine maintenant qu’un deuxième client partage la carte.

Pour t’exercer avec de vraies données, ouvre [les observations du deuxième Pod](preuves.md). Calcule un débit pour un cycle et explique pourquoi il peut différer de la médiane. Rédige une note client en anglais qui sépare la réponse immédiate, la correction durable et le moyen de vérifier que le problème ne revient pas.

### Exercice Bash

Complète le [collecteur à écrire](exercice.sh). Essaie ces données **inventées** dans Bash, depuis le dossier de formation.

```bash
bash labs/S01/exercice.sh <<'CSV'
uuid,model,driver,bus,util_pct,total_MiB,used_MiB
GPU-a,T4,exemple,01,63,15000,600
GPU-b,T4,exemple,02,0,15000,22
gpu_uuid,pid,used_MiB
GPU-a,87,540
CSV
```

Traite aussi le cas où l’activité manque et celui où deux PID utilisent la même carte. Un champ vide signifie que l’information manque. Cet exercice d’écriture reste indépendant de la séance Azure.

<details>
<summary>Manipulations facultatives sur ton poste et lecture des champs</summary>

Depuis `nvidia-devops-labs/`, Python 3.10+ et Bash suffisent pour la partie locale. Les commandes de rejeu créent des données **synthétiques**. Le rapport du premier cycle au-dessus vient de la vraie T4.

| Action | Où et pourquoi | Ce que tu dois lire avant de décider |
|---|---|---|
| `python lab.py plan --lab S01` | Poste, définir la comparaison avant le test | Compte des cycles, fenêtre en s, constantes, arrêt |
| `python lab.py run --lab S01` | Poste, traiter la trace synthétique | Repérer le nouveau dossier imprimé. Ouvrir seulement `brut.json`, observations, au départ |
| `python labs/S01/campagne.py render` | Poste, inspecter le Pod sans connexion | Image, ressources, utilisateur Linux, arrêt et sélection du nœud. Signaler toute incompatibilité avant l’essai |
| `bash labs/S01/collect.sh` | Linux uniquement sur une cible de lab autorisée équipée des outils NVIDIA | Identité, horodatage UTC, occupation en %, mémoire en Mio, PID. Un champ indisponible reste inconnu |
| `python lab.py report --lab S01 --run-id ID` | Poste, après la restitution, régénérer le rapport de cette exécution | Remplacer ID par le nom complet du dossier. Vérifier les unités et les effectifs |
| `python lab.py clean --lab S01 --run-id ID` | Poste, libérer la préparation locale | Vérifier que le rapport reste lisible. Le nettoyage distant est séparé |

Le collecteur lit le pilote. Pour les données applicatives, repère `operations`, `duree_s`, `sync` et `controle` dans la trace de la sonde. À 100 puis 1 000 GPU, quelles lectures conserverais-tu en permanence ? Lesquelles réserverais-tu à une enquête sur une seule machine ?

</details>

### Rappel actif

- J+1. Que garantit réellement la réservation d’un périphérique ?
- J+7. Pourquoi le chronomètre d’un programme CUDA peut-il s’arrêter trop tôt ?
- J+21. Quel résultat te ferait retirer une conclusion d’attribution individuelle ?

[Étape matérielle après accord](materiel.md) · [Semaine suivante](../S02/README.md)

Références : [ressources GPU sous Kubernetes](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/), [cycle du Pod sous Kubernetes 1.34](https://v1-34.docs.kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/), [manuel NVIDIA](https://docs.nvidia.com/deploy/nvidia-smi/index.html), [synchronisation PyTorch 2.8](https://docs.pytorch.org/docs/2.8/generated/torch.cuda.synchronize.html).
