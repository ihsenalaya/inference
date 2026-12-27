# Lab 02 · Pourquoi PyTorch garde-t-il de la mémoire GPU ?

[Parcours](../../README.md) · [Signaux de la carte](../../docs/gpu/01-signaux-du-gpu.md) · [Entraînement distribué](../03-distributed/README.md)

**Départ sur CPU en 15 minutes.** Un collègue observe une VRAM presque pleine après un calcul. Avant de parler de fuite, montrez quelles données restent en vie. Les mesures CUDA demandent une carte dédiée. La comparaison mathématique fonctionne sur CPU.

## 1. Objectifs pédagogiques

Expliquer une hausse de mémoire, rendre un pas d’entraînement moins gourmand et vérifier que le gradient reste comparable. Un **gradient** indique comment ajuster les paramètres du modèle pour réduire son erreur, appelée **perte**.

## 2. Concepts théoriques

La **VRAM** contient les paramètres, les activations intermédiaires, les gradients et les données de l’optimiseur. Le pilote voit aussi le contexte CUDA et des allocations d’autres bibliothèques. PyTorch réutilise des blocs déjà acquis pour éviter de les redemander au pilote à chaque opération. C’est le *caching allocator*.

| Observation | Interprétation et test |
|---|---|
| `memory_allocated()` croît à chaque pas identique | Des tenseurs restent vivants. Inspectez les listes de pertes, les sorties et les graphes conservés. Une liste de `loss.item()` garde des nombres Python. `loss.detach()` peut toujours partager un stockage GPU. |
| `memory_reserved()` reste haut après libération des tenseurs | L’allocateur garde des blocs pour la suite. Relancez le même lot et surveillez la stabilisation du pic. |
| Des morceaux libres restent entre des allocations actives | Un bloc libre peut être trop petit pour la prochaine demande. L’allocateur natif expose `inactive_split_bytes.all.current`. Regardez la taille des blocs et les tentatives, surtout en cas de tailles de séquences très variables. |
| Une demande échoue, *Out Of Memory* ou OOM | Distinguez plafond du processus, manque réel d’espace libre, fragmentation et autre consommateur sur la carte. Vérifiez le message exact puis le premier rang en erreur. |

Une allocation réservée moins une allocation active donne une **différence comptable**. Affirmer que toute la différence est fragmentée serait injustifié. La mémoire de certaines communications NCCL peut échapper aux clichés de l’allocateur PyTorch.

## 3. Architecture

```mermaid
flowchart LR
  D[Lot synthétique fixe] --> M[Six couches linéaires]
  M --> L[Perte et gradient]
  L --> S[Une mise à jour SGD]
  M --> P[PyTorch Profiler sur CPU ou CUDA]
  M --> A[Allocateur CUDA si disponible]
  A --> T[Blocs des tenseurs actifs]
  A --> C[Blocs libres du cache]
  A --> V[VRAM de la carte dédiée]
```

## 4. Prérequis

Python 3.10+ sous Linux ou WSL, PyTorch 2.8.0. CPU pour les trois variantes FP32. Sur **une T4** ou sur **une H100 confidentielle séparée**, vérifier d’abord le pilote, une version compatible de PyTorch et une carte libre. Le script exige une seule carte visible et au moins 1 GiB libre pour ses petits tenseurs. Ce minimum ne garantit pas la réussite. Sur la H100, appliquer aussi les prérequis du [lab confidentiel](../09-confidential/README.md) avant toute exécution. Ne changez ni le pilote ni les protections de l’hôte.

## 5. Installation

Depuis la racine du dépôt, sur le poste CPU uniquement, utilisez un environnement virtuel neuf.

```bash
python3 -m venv .scratch/torch-cpu
source .scratch/torch-cpu/bin/activate
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python labs/preflight.py
```

Pour une carte CUDA, partez d’un environnement GPU distinct et déjà approuvé. Vérifiez avant d’installer une roue la [matrice officielle PyTorch](https://pytorch.org/get-started/previous-versions/). La version CUDA imprimée par `nvidia-smi` indique une capacité du pilote. Vérifiez séparément le runtime de PyTorch et la capacité de calcul de la carte.

## 6. Commandes commentées

```bash
# Même lot global de 32, trois façons de calculer la mise à jour.
python labs/02-cuda/memory.py --device cpu

# Le profil est un quatrième passage, séparé du chronométrage.
OUT=$(mktemp -d)
python labs/02-cuda/memory.py --device cpu --batch 64 --artifacts "$OUT/cpu"

# Sur le serveur GPU autorisé, vérifier que le processus voit la bonne carte.
nvidia-smi --query-gpu=index,name,memory.free,driver_version --format=csv
python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.device_count())'

# Dans un contexte déjà limité à une carte libre et dédiée, après validation.
python labs/02-cuda/memory.py --device cuda --artifacts "$OUT/gpu"
```

Si vous changez d’hôte, recréez `OUT` sur le nouvel hôte. Un dossier de destination existant provoque un refus. Le profil peut contenir des chemins locaux. Gardez-le privé.

## 7. Scripts exécutables

[Le programme](memory.py) crée ses propres entrées, sans données client. Il initialise les mêmes poids, chauffe chaque variante et relance un seul pas mesuré. Les tableaux `runs` donnent précision, micro-lot, perte, norme du dernier gradient et durée. `--artifacts` ajoute `report.json` et `trace.json`, puis sur CUDA un résumé texte et un plan des blocs issus de `memory_summary()` et `memory_snapshot()`. La trace contient les opérations et allocations du profileur. Analysez-la dans un visualiseur Chrome Trace approuvé, sans l’envoyer à un service externe.

[Les tests](test_cuda_memory.py) vérifient les limites et la cohérence numérique sur CPU.

```bash
python -B -m unittest discover -s labs/02-cuda -v
```

## 8. Manifest Kubernetes

[Job suspendu](job.yaml) et [ConfigMap générée par Kustomize](kustomization.yaml). La T4 porte les labels `workload=inference` et `nvidia.com/gpu.product=Tesla-T4` dans cet exemple. Contrôlez les labels réels et excluez le partage temporel. L’image PyTorch 2.8.0 CUDA 12.8 cible Linux amd64. Son digest est fixé. Le Job demande un GPU et n’active aucune simulation.

```bash
# Rendu local uniquement, aucun appel au cluster.
kubectl kustomize labs/02-cuda
```

Sur un cluster de test uniquement après autorisation, définir `CTX` et `NS` pour le contexte et le namespace dédié déjà existant. Vérifiez les quotas, la capacité disponible et tout risque de déclenchement de l’autoscaler. Un Job suspendu ne crée pas de Pod avant sa reprise.

```bash
kubectl --context="${CTX:?}" -n "${NS:?}" create -k labs/02-cuda
# Lancement explicite après vérification de la capacité réservée.
kubectl --context="${CTX:?}" -n "${NS:?}" patch job cuda-memory --type=merge -p '{"spec":{"suspend":false}}'
kubectl --context="${CTX:?}" -n "${NS:?}" logs -f job/cuda-memory
```

## 9. Expériences pratiques

1. **Batch.** Comparez `--batch 16` puis `--batch 64`. Les poids restent fixes. Plus d’exemples augmentent la taille des activations. Comparez surtout les pics en octets.
2. **Accumulation.** Avec 32 exemples, quatre micro-lots de 8 partagent la mise à jour. Diviser chaque perte moyenne par quatre conserve la moyenne globale ici, car les quatre lots ont la même taille. Le script cumule les gradients avant un unique pas SGD. Comparer les normes et la perte constitue un premier contrôle.
3. **Activation checkpointing.** La troisième ligne redécoupe le modèle en trois segments. PyTorch recalcule des activations au retour pour en garder moins en mémoire. Ce choix ajoute du travail de calcul. La sauvegarde durable d’un entraînement se traite au [lab 03](../03-distributed/README.md).
4. **Précision.** FP32 utilise 4 octets par nombre, FP16 et BF16 en utilisent 2. Le script passe en précision mixte pour les opérations compatibles, conserve les poids FP32 et applique un *gradient scaler* en FP16. BF16 exige ici un support natif déclaré par PyTorch. Attendez-vous à sauter cette variante sur T4. Le pic total peut augmenter sur ce petit modèle.
5. **Rétention et fragmentation.** Uniquement sur GPU dédié, activer explicitement les deux expériences distinctes ci-dessous. La première garde 16 tenseurs de 768 KiB, libère un bloc sur deux puis toutes les références. La seconde fixe un plafond local volontairement trop bas. Elle demande une seule fois 64 MiB dans un processus neuf limité à 32 MiB par l’allocateur. Aucune boucle de saturation. Le contexte et les allocations externes restent hors plafond.

```bash
# Cas 1, 12 MiB de tenseurs de démonstration au maximum.
python labs/02-cuda/memory.py --device cuda --allocator-demo --artifacts "$OUT/retention"
# Cas 2, uniquement sur une carte isolée après accord pour ce test OOM.
python labs/02-cuda/memory.py --device cuda --isolated-oom
```

## 10. Résultats attendus

**PASSED sur CPU**, PyTorch 2.8.0+cpu, batch 32. Les trois pertes observées valaient environ 0,979068 et les normes du dernier gradient environ 0,002330. Le test accepte une différence absolue de 0,000001 sur cette expérience. `memory` vaut `null`. Les variantes GPU, le profil CUDA et les démonstrations d’allocateur restent **NOT TESTED**. Une version CPU de PyTorch bloque CUDA avec **BLOCKED BY ENVIRONMENT**. Ne reportez aucune économie de VRAM avant mesure.

## 11. Métriques et interprétation

Relevez `peak_delta_vs_fp32_B / 1048576`. Une valeur négative signifie que le pic de tenseurs actifs a diminué en MiB. Comparez les durées sur plusieurs exécutions. À la phase `holes`, inspectez les blocs `inactive` du plan puis les octets `inactive_split_B`. Au stade `still_live`, `empty_cache()` ne libère pas les tenseurs encore référencés. Au stade `released`, les octets alloués doivent diminuer. Le détail dépend des tailles et de la stratégie de l’allocateur.

## 12. Dépannage

| Symptôme | Vérification puis décision |
|---|---|
| CUDA invisible | Comparer les sorties du pilote et de PyTorch. Résoudre le problème de visibilité avant de modifier le batch. |
| Aucun bloc fragmenté | Vérifier le backend natif puis observer les placements réels. Cette séquence ne garantit pas une fragmentation pathologique. |
| OOM après plusieurs pas | Capturer le même point à chaque itération. Si les octets actifs augmentent, rechercher quel objet garde le graphe. Si seul le cache monte puis plafonne, vérifier sa réutilisation. |
| Le pic varie peu | Le poids des paramètres peut dominer celui des activations. Essayez le batch supérieur dans les bornes, comparez les gradients et la durée. |

## 13. Exercices avancés

L’option d’allocateur `expandable_segments` est expérimentale dans [PyTorch 2.8](https://docs.pytorch.org/docs/2.8/notes/cuda.html#memory-management). Elle vise notamment les tailles d’allocation qui changent au fil des lots. Le lab conserve la configuration de l’hôte. Vérifiez d’abord si les séquences du modèle ont réellement des tailles très variables.

Dans une copie locale du script, comparez une liste de pertes avec et sans `.item()` sur quatre petits pas. Mesurez au même endroit et libérez les références. Proposez ensuite des lots de tailles proches pour limiter les variations d’allocation. Avant de toucher à une option d’allocateur, précisez quelle anomalie du cliché motiverait ce changement et comment vous l’annuleriez.

## 14. Entretien

**Pourquoi le GPU reste-t-il occupé en mémoire après le calcul ?** Je compare d’abord la carte entière, mon processus et les tenseurs actifs. J’observe ensuite si les mêmes allocations se réutilisent. Je cherche un propriétaire pour chaque croissance durable.

**Comment réduire le pic sans modifier le batch global ?** Je fractionne les exemples, pondère correctement les pertes et garde une mise à jour par lot. Je vérifie le gradient, le débit et la convergence. Des couches dépendantes du lot comme BatchNorm demandent une vérification supplémentaire.

## 15. Nettoyage

La fin du processus libère ses tenseurs et sa limite locale. Conservez les résultats utiles puis retirez uniquement les dossiers de profil que vous avez créés. Sur le cluster de test, après avoir contrôlé les noms et conservé les journaux, retirez les ressources créées par cette séance à partir de la même révision, dans son namespace dédié.

```bash
kubectl --context="${CTX:?}" -n "${NS:?}" delete -k labs/02-cuda --ignore-not-found
```

## 16. Références officielles

- [PyTorch 2.8, gestion mémoire CUDA](https://docs.pytorch.org/docs/2.8/notes/cuda.html#memory-management) et [analyse des clichés](https://docs.pytorch.org/docs/2.8/torch_cuda_memory.html).
- [Limite locale de l’allocateur](https://docs.pytorch.org/docs/2.8/generated/torch.cuda.memory.set_per_process_memory_fraction.html) et [structure des segments](https://docs.pytorch.org/docs/2.8/generated/torch.cuda.memory.memory_snapshot.html).
- [PyTorch 2.8, activation checkpointing](https://docs.pytorch.org/docs/2.8/checkpoint.html), [AMP](https://docs.pytorch.org/docs/2.8/amp.html) et [Profiler](https://docs.pytorch.org/docs/2.8/profiler.html).
- [Image publiée par PyTorch](https://hub.docker.com/v2/repositories/pytorch/pytorch/tags/2.8.0-cuda12.8-cudnn9-runtime) et [réservation GPU dans Kubernetes](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/).
