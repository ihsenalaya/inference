# Lab 03 · Où passe le temps quand on entraîne à deux ?

[Parcours](../../README.md) · [Mémoire CUDA](../02-cuda/README.md) · [RDMA et réseau](../04-rdma/README.md) · [Stockage](../10-storage/README.md)

**Départ sur CPU en 25 minutes.** Deux processus travaillent sur des exemples différents. L’un ralentit, l’autre semble bloqué dans le réseau. Démontrez lequel a réellement pris du retard et reprenez le travail sans répéter les pas déjà sauvegardés.

## 1. Objectifs pédagogiques

Expliquer les échanges entre processus, mesurer le gain de débit à travail constant, distinguer un retard de calcul d’une attente réseau et prouver qu’un entraînement interrompu retrouve sa trajectoire. Les commandes locales fonctionnent sans cluster.

## 2. Concepts théoriques

Un **rang** est un processus numéroté dans un groupe. `RANK` l’identifie dans le groupe, `LOCAL_RANK` sur sa machine. Deux VM avec une T4 chacune ont toutes les deux un rang local 0, tandis que leurs rangs globaux valent 0 et 1. Le **rendez-vous** permet de former le groupe. Il ne prouve pas la connectivité nécessaire à tous les échanges ultérieurs.

- Avec **Distributed Data Parallel** (DDP), chaque rang possède les mêmes poids. Il calcule un gradient sur son propre micro-lot. DDP synchronise les gradients pendant le retour arrière, chaque optimiseur effectue la même mise à jour. Pour des lots locaux de même taille, la moyenne des gradients correspond au lot global du modèle de cet exercice.
- **Fully Sharded Data Parallel** (FSDP2) répartit les poids, les gradients et les états d’optimiseur. Le calcul demande de reconstruire les paramètres utiles puis de redistribuer les gradients. On échange une partie de la pression mémoire contre davantage de communications. Ici `fully_shard` enveloppe un petit modèle entier. Une reconstruction complète peut coûter cher au pic. Les grands modèles exigent un découpage par blocs.
- **Gloo** assure les échanges CPU de l’exercice. **NCCL** coordonne les échanges CUDA. Un succès Gloo local valide le protocole de calcul et la reprise sur CPU. Pour valider le chemin des octets sur deux GPU, il faut mesurer NCCL sur les deux hôtes.
- **TorchElastic** peut relancer un groupe de travailleurs après la sortie d’un rang. Le programme reste responsable de relire un checkpoint durable. Le lab conserve deux rangs fixes, sans redimensionnement dynamique.

| Opération | Exemple sur deux rangs |
|---|---|
| Broadcast | Le rang 0 transmet sa valeur 1. Les deux rangs lisent 1. |
| AllReduce SUM | Le rang 0 apporte 1, le rang 1 apporte 2. Tous deux reçoivent 3. |
| AllGather | Chacun reçoit le vecteur ordonné des contributions, ici [1, 2]. |
| ReduceScatter SUM | Les entrées [1, 1] et [2, 2] donnent [3, 3]. Chaque rang garde un morceau, ici 3. |

Tous les participants doivent appeler les mêmes collectives dans le même ordre avec des tailles et types compatibles. Une exception locale juste avant une collective peut apparaître comme un timeout chez les autres.

## 3. Architecture

```mermaid
flowchart TB
  R[Rendez-vous torchrun sur réseau privé] --> A
  R --> B
  subgraph A[Rang 0]
    A1[Moitié A du lot] --> A2[Modèle et optimiseur]
  end
  subgraph B[Rang 1]
    B1[Moitié B du lot] --> B2[Modèle et optimiseur]
  end
  A2 <-->|Gloo sur CPU ou NCCL sur GPU| B2
  A2 --> C[Sauvegarde DCP partagée]
  B2 --> C
  C --> M[Marqueur de fin après les écritures]
```

Le stockage partagé est requis uniquement pour la sauvegarde et la reprise sur deux hôtes. Le Job Kubernetes d’essai réalise des calculs sans sauvegarde.

## 4. Prérequis

| Environnement | Ce qu’on peut vérifier |
|---|---|
| Linux ou WSL, CPU, Python 3.10+, PyTorch 2.8.0 avec Gloo | Un ou deux processus, comparatif, quatre collectives, simulation locale du retard et reprise. |
| Une T4 dédiée | Référence mono-GPU, PyTorch avec CUDA et NCCL. Exposer uniquement cette carte. |
| Deux hôtes avec une T4 dédiée chacun | Versions compatibles et identiques, même code, connectivité privée bidirectionnelle, DNS, même groupe de confiance et visibilité d’un GPU par processus local. |
| H100 confidentielle | Référence mono-GPU distincte après [validation de la plateforme](../09-confidential/README.md). Ne jamais la joindre à la paire de T4 dans ce TP. |

Contrôlez `python labs/preflight.py` sur chaque machine. Sur deux hôtes, confirmez aussi les paramètres réseau du [lab 04](../04-rdma/README.md). Réservez une machine ou un namespace isolé. Le protocole distribué suppose des pairs de confiance. Restreignez les ports des travailleurs aux seuls pairs, y compris les ports dynamiques. Un endpoint de rendez-vous local ne remplace pas un pare-feu.

## 5. Installation

1. Créez l’environnement CPU de la [section installation du lab 02](../02-cuda/README.md#5-installation), ou activez celui créé précédemment.
2. Contrôlez les bibliothèques dans l’interpréteur qui va lancer `torchrun`. Sur GPU, choisissez une installation PyTorch compatible avec le pilote et le matériel. Gardez le build CPU séparé.
3. Depuis la racine, préparez un dossier de travail privé et vérifiez l’horloge sur chaque machine pour corréler les journaux.

```bash
python -c 'import torch as t; print(t.__version__, t.version.cuda, t.distributed.is_gloo_available(), t.distributed.is_nccl_available())'
OUT=$(mktemp -d)
date -u
```

## 6. Commandes commentées

```bash
# Fonction Bash locale. Le premier argument est le nombre de processus.
lab_torch_local() {
  local nombre="$1"
  shift
  GLOO_SOCKET_IFNAME=lo OMP_NUM_THREADS=1 python -m torch.distributed.run \
    --nnodes=1 --nproc-per-node="$nombre" --rdzv-backend=c10d \
    --rdzv-endpoint=127.0.0.1:0 "$@"
}
TRAIN=labs/03-distributed/train.py

# Même lot global de 32, quatre pas d’optimisation et mêmes entrées synthétiques.
lab_torch_local 1 "$TRAIN" --strategy single --batch 32 --report "$OUT/single.json"
lab_torch_local 2 "$TRAIN" --batch 16 --report "$OUT/ddp.json"
python labs/03-distributed/compare.py "$OUT/single.json" "$OUT/ddp.json"

# Sauvegarde distribuée après le pas 2, puis deux pas supplémentaires.
lab_torch_local 2 "$TRAIN" --steps 2 --checkpoint "$OUT/step2" --report "$OUT/part.json"
lab_torch_local 2 "$TRAIN" --steps 4 --resume "$OUT/step2" --report "$OUT/end.json"
python - "$OUT" <<'PY'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
ref, end = [json.loads((root / name).read_text()) for name in ("ddp.json", "end.json")]
assert end["resumed_from"] == 2 and abs(end["loss"] - ref["loss"]) < 1e-6
print("PASSED", end["loss"])
PY
```

## 7. Scripts exécutables

**Compatibilité.** La documentation PyTorch 2.8 classe les [interfaces de gestion des états du modèle et de l’optimiseur](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html) utilisées ici comme expérimentales. Les formats DCP n’offrent aucune garantie générale de compatibilité entre versions. Avant une migration, rejouez le test de reprise dans un environnement distinct en conservant la référence.

[train.py](train.py) entraîne deux couches linéaires sur données synthétiques, avec AdamW. Chaque pas reconstruit son lot à partir du numéro global et d’une graine. Les rangs partagent les mêmes paramètres de départ. Le rapport du rang 0 contient les mesures de tous les rangs. Utilisez `--report` pour isoler le JSON des traces du lanceur.

La sauvegarde utilise **Distributed Checkpoint** (DCP) et les fonctions `get_state_dict` et `set_state_dict`. Les rangs participent à l’écriture. Seul le rang 0 publie ensuite `complete.json` par renommage après synchronisation. La reprise refuse un marqueur absent ou une configuration différente. Restaurez exclusivement des fichiers de confiance produits par ce TP. Ce marqueur atteste la fin du protocole d’écriture. Il ne garantit ni l’intégrité des octets ni leur durabilité après perte du stockage. Un vrai entraînement doit aussi conserver l’état du planificateur, du scaler, des générateurs aléatoires et du lecteur de données.

[compare.py](compare.py) compare le débit global à batch global fixé. Il refuse un changement de graine, de version, de modèle, d’appareil ou de nombre de pas, ainsi que les reprises et ralentissements simulés. [Le test automatique](test_distributed_training.py) relance trois groupes CPU locaux pour vérifier la continuité.

```bash
python -B -m unittest discover -s labs/03-distributed -v
```

## 8. Manifest Kubernetes

[Job indexé suspendu, Service et NetworkPolicy](job.yaml) et [Kustomization](kustomization.yaml). Deux Pods avec anti-affinité stricte par hôte, un GPU chacun. Le service sans IP fixe fournit le nom `ddp-t4-0.ddp-peers` au rang 0. Le mode `Indexed` fournit `JOB_COMPLETION_INDEX`. La politique réseau limite les entrées aux pairs du namespace sous réserve d’un CNI qui l’applique et d’absence d’autres politiques permissives. Le Job désactive le transport IB intégré pour cette référence. Vérifiez le transport effectif dans les logs.

```bash
# Inspection hors cluster.
kubectl kustomize labs/03-distributed
```

Après autorisation uniquement, réservez **deux nœuds déjà disponibles** dans un environnement de test. Vérifiez les labels `workload=inference`, `nvidia.com/gpu.product=Tesla-T4`, l’absence de partage, la résolution DNS et le budget. La suspension évite une demande GPU immédiate. La reprise peut déclencher l’autoscaler. Un Job indexé ne garantit pas l’admission simultanée des deux Pods.

```bash
# CTX et NS désignent un contexte vérifié et un namespace de test dédié.
kubectl --context="${CTX:?}" -n "${NS:?}" create -k labs/03-distributed
kubectl --context="${CTX:?}" -n "${NS:?}" patch job ddp-t4 --type=merge -p '{"spec":{"suspend":false}}'
kubectl --context="${CTX:?}" -n "${NS:?}" get pods -l job-name=ddp-t4 -o wide
kubectl --context="${CTX:?}" -n "${NS:?}" logs -l job-name=ddp-t4 --prefix --tail=-1
```

## 9. Expériences pratiques

### A. Retard et départ contrôlé sur CPU uniquement

Ces deux options restent désactivées par défaut et refusent les GPU et les hôtes distincts. Seuls les processus éphémères lancés pour le TP participent. Aucune commande ne tue un processus externe.

```bash
# Le rang 1 attend volontairement 250 ms avant de préparer le premier lot.
lab_torch_local 2 "$TRAIN" --slow-rank 1 --report "$OUT/slow.json"

# Après le checkpoint commun, le rang 1 quitte avec le code 75.
# TorchElastic relance le groupe une seule fois et le programme relit le checkpoint.
lab_torch_local 2 --max-restarts=1 "$TRAIN" --interrupt-once \
  --checkpoint "$OUT/elastic" --report "$OUT/restarted.json"
```

Vérifiez `restarts=1` et `resumed_from=2`. Comparez la dernière perte à la référence sans incident. Une sortie contrôlée après une sauvegarde permet de tester le redémarrage. Elle ne reproduit pas toutes les conséquences d’un worker disparu en plein AllReduce.

### B. Une T4 puis deux T4 sur deux VM

Exécutez seulement sur machines dédiées déjà autorisées. Sur A, contrôlez d’abord le calcul sur un GPU avec la fonction locale de la section 6.

```bash
# La seule carte visible doit être la T4 réservée.
lab_torch_local 1 "$TRAIN" --device cuda --strategy single --steps 64 --batch 32 --report "$OUT/one.json"
```

Ensuite, ouvrez un terminal par machine. Utilisez le même répertoire du dépôt sur chaque hôte. Sur A, gardez la valeur de `OUT` précédente. Sur B, créez un dossier local temporaire. Définissez `MASTER_PRIVATE` comme nom privé résolu de A sur les deux VM. Fixez `NODE_INDEX=0` sur A et `NODE_INDEX=1` sur B. Les deux commandes doivent démarrer dans le même intervalle.

```bash
# Une fois par machine. La limite externe borne aussi l’attente du rendez-vous.
NCCL_DEBUG=INFO NCCL_DEBUG_SUBSYS=INIT,NET NCCL_IB_DISABLE=1 \
timeout 240s python -m torch.distributed.run --nnodes=2 --nproc-per-node=1 \
  --node-rank="${NODE_INDEX:?}" --master-addr="${MASTER_PRIVATE:?}" --master-port=29500 \
  labs/03-distributed/train.py --device cuda --strategy ddp --batch 16 --steps 64 \
  --report "$OUT/two.json" >"$OUT/rank-$NODE_INDEX.log" 2>&1
```

Sur A, comparez `python labs/03-distributed/compare.py "$OUT/one.json" "$OUT/two.json"`. Pour FSDP2, remplacez `--strategy ddp` par `--strategy fsdp` sur **les deux** VM avec de nouveaux noms de sortie. Mesurez séparément le pic et les échanges. Pour tester DCP, donnez aux deux processus un même chemin neuf situé sur un volume réellement partagé, puis relancez avec `--resume` et un nombre total de pas supérieur.

### C. Distinguer communication et calcul

Pendant les essais GPU, relevez sur **chaque** serveur `nvidia-smi --query-gpu=timestamp,uuid,utilization.gpu,memory.used --format=csv -lms 500` dans un autre terminal. Arrêtez la sonde après le passage. Si le test est plus court que l’échantillonnage, déclarez la mesure insuffisante. Augmentez progressivement le nombre de pas jusqu’à 200 ou répétez plusieurs fois.

Le script vérifie les quatre collectives en mémoire. Pour mesurer des tailles variées séparément, suivez le [protocole MPI et NCCL Tests du lab 04](../04-rdma/README.md). Sur deux hôtes approuvés avec les mêmes binaires compilés avec support MPI, un rang par hôte et un GPU dédié, comparez les quatre outils.

```bash
# Open MPI sur réseau privé. A et B désignent les deux hôtes déjà réservés.
for op in all_reduce_perf broadcast_perf all_gather_perf reduce_scatter_perf
do
  timeout 90s mpirun -np 2 --host "${A:?}:1,${B:?}:1" --map-by ppr:1:node \
    -x NCCL_DEBUG=INFO -x NCCL_IB_DISABLE=1 "$op" -b 8K -e 16M -f 2 -g 1 -w 2 -n 5 || break
done
```

## 10. Résultats attendus

**PASSED sur CPU avec PyTorch 2.8.0+cpu et deux processus Gloo sous WSL.** Quatre collectives vérifiées. Sur quatre pas et un lot global de 32, la perte finale mesurée était de 1,040409 pour la référence, la reprise après deux pas et la relance TorchElastic. Un essai avec retard a pris environ 253 ms côté entrée au rang 1 et 2 ms au rang 0. Ces durées dépendent du poste. La mesure sur GPU, FSDP2, le réseau inter-VM, le Job et les binaires NCCL Tests restent **NOT TESTED**. Un build CPU seul bloque NCCL avec **BLOCKED BY ENVIRONMENT**.

## 11. Métriques et interprétation

| Champ | Comment le lire |
|---|---|
| `examples_s` | Exemples traités par tous les rangs, divisés par la durée du rang le plus lent. Le chronomètre inclut les entrées et le premier pas. Il exclut les mesures isolées de collectives, le rendez-vous et le checkpoint. |
| `speedup`, `scaling_efficiency_pct` | Si les débits sont D1 et D2, le gain vaut D2/D1 et l’efficacité vaut 100 × D2/(2 × D1). Un gain inférieur à 1 est possible pour ce petit modèle. Refaire trois mesures en alternant les configurations. |
| `input_ms`, `forward_ms`, `backward_step_ms` | Totaux par rang. DDP peut recouvrir calcul et communication. Le temps de retour inclut aussi l’optimiseur et les attentes. Ne le décomposez pas en soustrayant une collective isolée. |
| `collectives` | Médiane des cinq maxima inter-rangs, après échauffement. `logical_GB_s` divise les octets logiques par la durée et 10⁹. Le débit physique dépend de l’algorithme et de la topologie. Comparez séparément `algbw` et `busbw` de NCCL Tests, puis `iperf3` pour TCP. |
| `peak_allocated_B` | Pic PyTorch par processus CUDA. Corréler au GPU observé et aux autres utilisateurs de mémoire. Sur CPU il reste nul au sens JSON, `null`. |
| `checkpoint_ms` | Temps de sauvegarde avec synchronisation et marqueur, mesuré au rang 0. En reprise, `examples_s` ne couvre que les pas restants. |

## 12. Dépannage

| Signal | Enquête et correction à vérifier |
|---|---|
| Blocage avant le premier rang | Vérifier les deux index, le DNS du maître, les horaires, l’accès privé au port du rendez-vous et le placement de chaque Pod. |
| Timeout ou erreur AllReduce | Comparer les journaux des deux rangs par heure et numéro de collective. Chercher la première erreur locale, un OOM, une branche conditionnelle ou un lot manquant. Rejouer le test de collective seul. Augmenter le timeout peut masquer la cause. |
| `NET/Socket` dans les logs NCCL | Vérifier le chemin de données sélectionné, le NIC et les plugins. Un log de bootstrap IP ne suffit pas pour conclure. Comparer les débits TCP à charge égale, les compteurs d’erreur et les tests MPI. Aucune preuve de RDMA ici. |
| Un rang passe beaucoup de temps dans la rétropropagation | Examiner les entrées de **l’autre** rang. Dans l’essai ralenti, le rang 0 attend les gradients de son partenaire. Le premier retard vient du rang 1. |
| Déséquilibre VRAM ou OOM | Identifier le premier rang fautif, la taille et la longueur de ses exemples, les références retenues et les autres processus. Sauvegarder les traces, reprendre le dernier état valide du groupe et comparer l’accumulation ou FSDP dans un essai séparé. Ce script refuse de reprendre avec un batch modifié. |
| Échec de reprise | Contrôler le chemin partagé, les permissions, le marqueur, la configuration et les shards. Revenir au checkpoint vérifié précédent. Ne jamais fabriquer le marqueur à la main. |

## 13. Exercices avancés

- Refaire le comparatif avec 16 puis 64 exemples globaux. Présenter médiane et dispersion du gain. Expliquer pourquoi deux processus sur le même CPU peuvent réduire le débit.
- Estimer le travail perdu si une panne intervient juste avant la sauvegarde suivante. Proposer une cadence selon le coût d’écriture mesuré et la perte acceptable. Comparer un volume partagé et un stockage local avec le [lab stockage](../10-storage/README.md).
- Sur deux GPU compatibles, collecter un profil des communications DDP puis FSDP2. Relier taille des collectives, temps d’attente et pic par rang avant d’attribuer un ralentissement au réseau.

## 14. Entretien

**Mon AllReduce expire. Le réseau est-il défaillant ?** Je cherche le premier rang qui cesse de progresser et la première erreur horodatée. Je compare l’ordre des appels et le temps des entrées. Je mesure ensuite les collectives hors entraînement et le transport réel entre les mêmes hôtes.

**Comment prouvez-vous la reprise après OOM ?** Je vérifie d’abord le dernier checkpoint complet, ses états et la position des données. Je reproduis la cause sur un lot isolé. Après correction, je relance le groupe, puis je compare progression, perte et consommation mémoire à la référence sans interruption.

## 15. Nettoyage

Les processus libèrent le groupe en sortie. Vérifiez l’arrêt des deux terminaux et de la sonde. Archivez les seuls rapports nécessaires puis retirez votre dossier temporaire si vous n’avez plus besoin des checkpoints. Après un déploiement autorisé, vérifiez les noms et le contexte, puis retirez les ressources de la même révision dans le namespace dédié.

```bash
kubectl --context="${CTX:?}" -n "${NS:?}" delete -k labs/03-distributed --ignore-not-found
```

## 16. Références officielles

- PyTorch 2.8, [torchrun et TorchElastic](https://docs.pytorch.org/docs/2.8/elastic/run.html), [collectives et backends](https://docs.pytorch.org/docs/2.8/distributed.html), [DDP](https://docs.pytorch.org/docs/2.8/generated/torch.nn.parallel.DistributedDataParallel.html), [FSDP2](https://docs.pytorch.org/docs/2.8/distributed.fsdp.fully_shard.html) et [Distributed Checkpoint](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html). Garder la même version pour les sauvegardes. Vérifier de nouveau les interfaces FSDP et DCP avant une mise à niveau.
- NVIDIA, [journalisation NCCL](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html) et [NCCL Tests](https://github.com/NVIDIA/nccl-tests).
- Kubernetes, [communication entre Pods d’un Job indexé](https://kubernetes.io/docs/tasks/job/job-with-pod-to-pod-communication/) et [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/).
