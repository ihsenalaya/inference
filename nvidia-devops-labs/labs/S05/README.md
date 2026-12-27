# S05 · Pourquoi Qwen garde-t-il 13 501 Mio quand la T4 ne calcule plus ?

[Retour au cours](../../README.md) · [Comparer mémoire et activité](../../cas-aks.html#cuda) · [Q2 et Q10](../../PARCOURS.md) · [Vocabulaire](vocab.csv) · [Suite](../S06/README.md)

## 1. Lire les trois photos de la même carte

Le 27 décembre au matin, AKS redémarre avec deux copies de Qwen, une par T4. Le serveur vLLM charge le modèle pour répondre aux utilisateurs. À la fin de la séance, un collègue ouvre le tableau de bord. « La carte est occupée à plus de 80 %, pourtant le calcul est à zéro. Faut-il tuer le processus ? »

Suis uniquement le nœud **A** (nom terminé par `000004`). Les trois lignes viennent du pilote NVIDIA dans [les mesures AKS du 27 décembre](../../../results/2026-12-27-aks-t4/mesures.json), sections `initial`, `warmup` et `smi`. Les heures sont en UTC.

| Relevé | Mémoire totale | Mémoire utilisée | Activité GPU |
|---|---:|---:|---:|
| 09 h 22 min 47 s, avant le placement de Qwen | 16 384 Mio | 0 Mio | 0 % |
| 09 h 26 min 27 s, pendant le démarrage | 16 384 Mio | 13 385 Mio | 87 % |
| 09 h 26 min 59 s, après le passage à Ready | 16 384 Mio | 13 501 Mio | 0 % |

La **VRAM** est la mémoire de la carte. Elle conserve des données entre deux calculs. L’**activité GPU** indique la part de la courte fenêtre de mesure pendant laquelle au moins un calcul était en cours. Un serveur peut donc garder son modèle en mémoire tout en attendant la prochaine demande.

```mermaid
flowchart TD
  A["Qwen chargé par vLLM"] --> B["Poids du modèle en VRAM"]
  A --> C["Espace de travail et cache KV"]
  D["Une question arrive"] --> E["CUDA lance les calculs"]
  B --> E
  C --> E
  E --> F["Réponse envoyée"]
  F --> G["En attente, le modèle reste chargé"]
  G --> D
```

Les **poids** sont les nombres appris par le modèle. Le **cache KV** garde des résultats intermédiaires associés aux morceaux de texte déjà lus pour éviter de les recalculer à chaque nouveau morceau. Le schéma indique des consommateurs possibles. Le relevé agrégé ne donne pas leur part respective.

**Fais le calcul.** `13 501 ÷ 16 384 × 100 ≈ 82,4 %` de la capacité déclarée est utilisée au dernier relevé. Entre les deux dernières lectures, l’activité tombe de 87 points tandis que la mémoire augmente de 116 Mio. Un redémarrage sur le seul critère des 82,4 % risquerait de faire attendre les prochains utilisateurs. Le [compte rendu des appels](../../../results/2026-12-27-aks-t4/README.md) confirme que les deux copies ont répondu.

**Et si c’était une fuite ?** Une fuite est une accumulation de mémoire que le programme ne parvient plus à réutiliser. Trois photos prises pendant un démarrage ne suffisent pas. Compare plusieurs séquences identiques de requêtes suivies d’un repos. Une stabilisation après la chauffe est compatible avec un cache. Une hausse persistante de la mémoire active au même point de chaque séquence justifie d’examiner les objets encore conservés.

## 2. Que veut dire « je n’ai que 12 Go » ?

Le chiffre 12 vient de l’exercice d’entretien. Sur le lab, le pilote a bien déclaré **16 384 Mio**, soit **16 Gio**. Un Gio vaut 1 024 Mio. La mémoire utilisée au dernier relevé vaut environ **13,18 Gio**. Si un écran affiche seulement « 12 », demande d’abord son libellé et son unité.

| Si l’écran indique… | Il parle de… | Première vérification |
|---|---|---|
| `memory.total` | Capacité exposée au pilote | Modèle de VM, identité de la carte et éventuel profil de virtualisation |
| `memory.free` | Mémoire que le pilote annonce libre à cet instant | Processus concurrents et mémoire déjà utilisée sur cette carte |
| `allocated` dans PyTorch | Mémoire des tenseurs actifs du processus | Taille des entrées, nombre de requêtes simultanées et objets conservés |
| `reserved` dans PyTorch | Blocs gérés par l’allocateur, y compris les blocs encore utilisés | Part réutilisable et taille de la prochaine allocation |

Deux pièges concrets du dépôt méritent un détour.

- Les [valeurs Kubernetes et vLLM](../../../gitops/serving/chart/values.yaml) indiquent `memory: 22Gi` pour la limite de mémoire **hôte**, `nvidia.com/gpu: "1"` pour le nombre de cartes et `gpuMemoryUtilization: 0.90` pour le budget mémoire visé par vLLM. Aucun de ces réglages ne signifie que le GPU calcule 90 % du temps.
- L’outil de supervision NVIDIA **DCGM** indique 13 500 Mio utilisés et 2 429 Mio libres sur A. Leur somme vaut 15 929 Mio, soit 455 Mio de moins que le total annoncé par le pilote. Ces sources ont des périmètres et des instants à vérifier. Utilise le compteur libre de la source choisie. L’écart ne prouve aucune fuite.

La **fragmentation** est une autre hypothèse. Des morceaux libres de tailles différentes peuvent être difficiles à réutiliser pour une grosse demande. Avant de conclure, recherche la taille refusée et les blocs disponibles dans l’allocateur. Compare des entrées de taille fixe puis variable. L’écart entre mémoire réservée et active peut simplement correspondre au cache.

## 3. Si un entraînement s’arrête, quel travail est perdu ?

Qwen a fait de l’**inférence** sur AKS. Il a répondu avec des poids déjà appris. Pour étudier l’**entraînement**, où les poids changent, on passe à une expérience séparée sur CPU, avec des données synthétiques et une interruption volontaire. Aucune panne mémoire de Qwen n’a été observée lors de cette séance.

Notre petit modèle apprend à doubler un nombre. Il essaie un poids, compare sa réponse à la bonne valeur, puis calcule un **gradient**, une indication pour ajuster le poids. L’**optimiseur** utilise ce gradient et les corrections précédentes. Une mise à jour complète s’appelle un **pas**. Un **checkpoint** est une sauvegarde cohérente du poids, de l’état de l’optimiseur et de la position de lecture. Ici, une graine permet de régénérer les mêmes exemples.

```mermaid
flowchart LR
  A["Pas 6 fini · 96 exemples"] --> B["Pas 7 · 112 exemples"]
  A --> C["Sauvegarde du pas 6"]
  B --> D["Interruption simulée"]
  D --> E["Reprise à 96"]
  C --> E
  E --> F["Recalcul du pas 7"]
  F --> G["Pas 12 · 192 exemples validés"]
```

Le [programme CPU](experience.py) utilise 16 exemples par pas. Sans coupure, il traite `12 × 16 = 192` exemples. Avec la coupure, il en traite **208**, soit 16 de plus ou **8,3 % de travail supplémentaire**. Le pas 7 a été calculé deux fois, mais une seule correction du pas 7 est conservée. On le vérifie en suivant la position de lecture et les poids dans la trace.

Pour traiter moins d’exemples à la fois, on découpe les 16 exemples du **lot global** en quatre **micro-lots** de 4. On accumule leurs contributions avant de modifier le poids une seule fois. La charge simultanée baisse de 75 %. Les poids du modèle restent présents, donc on ne peut pas annoncer 75 % de VRAM économisée.

Le [rapport de reprise CPU](../../mesures/S05/20261227T185725Z-3286f4dfdf58/rapport.md) retrouve une erreur quadratique médiane de 0,212741 dans les deux parcours, à l’arrondi affiché. La vérification compare aussi la position, le poids et l’état de l’optimiseur pour les trois jeux de données. Le [profil CPU distinct](profil_cpu.md) illustre le prix possible de ce découpage en temps de calcul. Il reste à mesurer le pic de mémoire sur GPU.

## 4. Atelier local et défi autonome

[Protocole](plan.md) · Python 3.10+.

Depuis `nvidia-devops-labs/`, sur le poste local, exécute une ligne à la fois.

```bash
python lab.py plan --lab S05
python lab.py run --lab S05
python lab.py report --lab S05
```

Le plan fixe les critères avant mesure. Le lancement entraîne le petit modèle sur CPU. Ouvre le `brut.json` de l’exécution dans `mesures/S05/` et compare `continu`, `reprise16` et `reprise4` pour la graine 12. À l’interruption, soustrais `restart_cursor` de `cursor` pour retrouver le nombre d’exemples à refaire. Vérifie ton calcul avec le rapport.

| Champ | Mesure et décision |
|---|---|
| `case`, `seed`, `phase` | Compare les scénarios d'une même graine hors chauffe. |
| `trace.step` et `trace.cursor` | Pas et position en exemples. Repère les trous et les reprises. |
| `micro` et `peak` | Exemples demandés et traités ensemble. Identifie la charge à vérifier ensuite en mémoire. |
| `mse`, `weight`, `velocity` | Erreur quadratique, poids, état de mise à jour. Cherche le premier écart de trajectoire. |
| `compute_ns`, `save_ns`, `load_ns` | Durées distinctes en nanosecondes. Divise par un million pour obtenir des ms. Mesure le compromis de sauvegarde. |

**Bonne pratique.** Compare les mises à jour à nombre d’exemples constant. Accumuler demande plus de passages et peut affecter les couches sensibles aux statistiques du lot. Une erreur fréquente consiste à changer le lot global en même temps que le micro-lot.

<details>
<summary>Extension facultative sur GPU autorisé · relever les compteurs et profiler le pic</summary>

Dans un conteneur Linux de lab autorisé, relève trois mesures en lecture seule. Garde l’identifiant de la carte localement sous un alias. Un PID vu depuis le conteneur peut différer du PID sur l’hôte.

```bash
nvidia-smi --query-gpu=uuid,name,memory.total,memory.used,memory.free --format=csv
nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv
python -c "import torch; print(torch.__version__, torch.cuda.mem_get_info())"
```

Vérifie l’unité du CSV. Le deuxième relevé rattache des processus aux cartes quand le pilote l’autorise. Le dernier initialise CUDA et donne les octets libres puis totaux. Il exige l’accord pour employer la T4. Compare le même instant et le même périphérique. Relève aussi l’éventuelle limite du processus et le mode de partage dans l’inventaire de l’équipe plateforme.

**Extension en attente.** Après autorisation, dans ce même conteneur dédié, depuis le sous-projet avec PyTorch compatible CUDA, exécute trois fois le bloc Linux. Il utilise le [profileur du dépôt](../../../labs/02-cuda/memory.py), un espace temporaire privé et une limite de deux minutes par lancement. Conserve les traces localement, elles peuvent contenir des chemins. Le conteneur doit disposer d’au moins 1 Gio libre et d’une seule carte.

```bash
base=$(mktemp -d) || exit 1
printf '%s\n' "$base"
timeout 120s python ../labs/02-cuda/memory.py --device cuda --batch 16 --allocator-demo --artifacts "$base/profil"
```

Dans `report.json` compare deux entrées FP32 de `runs` à `checkpoint=false`. Relève `micro`, `elapsed_ms` et `memory.peak_B`. En cas d’écart, inspecte `trace.json` localement. Le profileur trace une passe séparée. Le champ `checkpoint` désigne ici le recalcul d’activations au cours du pas. Le script de reprise S05 enregistre, lui, une progression sur disque. Un rapport bloqué laisse la mesure en attente.

Après archivage, vérifie le chemin unique affiché et confie la restitution du conteneur temporaire à son propriétaire. Aucun changement de nœud ni de pilote.

</details>

### À toi, sans corrigé

1. Complète [exercice.py](exercice.py). Lance `python labs/S05/exercice.py`. Ajoute deux cas qui devraient être refusés. Les états CPU temporaires de l’expérience disparaissent automatiquement.
2. **Diagnostic inédit, données fictives.** Poids restauré identique. Le premier lot contient les bons exemples, le poids diverge après une seule mise à jour. Ailleurs, le tableau « 12 » n’indique aucune unité. Réclame une preuve par hypothèse, choisis une action réversible et fixe son test d’acceptation.
3. **Tableau multirégion.** Région A interrompue au pas 175, état local 170, dernier état complet de B au pas 150, 12 s par pas. Le client tolère 3 min de perte. Chiffre le risque, prévois une panne au milieu de la copie et empêche deux écrivains de continuer en parallèle.
4. **Livrable client.** Rédige une procédure en cinq lignes, puis une synthèse en anglais de 90 s avec action immédiate, correction durable et prévention. À 100 puis 1 000 GPU, comment limiter le pic d’écriture et valider toutes les parties d’une sauvegarde ?

## Rappel actif

- J+1. Quelle information disparaît si tu conserves uniquement les poids ?
- J+7. Comment départager pression mémoire et fragmentation ?
- J+21. Quel travail faut-il refaire si la région secondaire est en retard ?

[Suivi des dates](../../PROGRESSION.md) · [Sauvegardes PyTorch](https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html) · [Mémoire CUDA PyTorch 2.8](https://docs.pytorch.org/docs/2.8/notes/cuda.html) · [Profileur 2.8](https://docs.pytorch.org/docs/2.8/profiler.html) · [Relevés NVIDIA](https://docs.nvidia.com/deploy/nvidia-smi/index.html). La version du profil dépend du conteneur à confirmer.
