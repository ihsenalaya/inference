# Lab 04 · Quel chemin prennent les données entre deux GPU ?

[Parcours](../../README.md) · [Entraînement distribué](../03-distributed/README.md) · [Stockage](../10-storage/README.md)

**Départ sans Azure.** En 10 minutes, entraînez-vous à réfuter la phrase « Je vois une interface InfiniBand dans les logs, donc mon AllReduce utilise GPUDirect ». Les essais avec deux machines restent **NOT TESTED**. Le labo ne crée aucun réseau et ne démarre aucune VM.

## 1. Objectifs pédagogiques

Savoir dessiner le chemin d’un octet, reconnaître une preuve de transport dans un log NCCL et proposer un test qui sépare réseau, placement et temps de calcul. Gardez une trace par machine et par rang, avec le même intervalle UTC.

## 2. Concepts théoriques

Quand deux GPU entraînent un modèle, ils doivent souvent combiner leurs gradients. L’opération **AllReduce** donne le résultat de la réduction à chaque participant. **NCCL** choisit des chemins de communication selon la topologie et les bibliothèques visibles. Un participant en retard peut immobiliser les autres même avec un excellent réseau.

| Couche | Fonctionnement et piège à éviter |
|---|---|
| PCIe et NUMA | PCIe relie les périphériques au serveur. Dans une architecture NUMA, un processeur rejoint plus vite certaines banques de RAM que d’autres. Comparez les affinités CPU, GPU et carte réseau. Traverser un autre socket peut augmenter le coût des transferts. |
| NVLink et NVSwitch | NVLink relie des accélérateurs à haut débit. NVSwitch commute ces liens entre plusieurs GPU. Un chemin `NV#` dans `topo -m` décrit une liaison locale. Il ne prouve rien sur le prochain serveur. |
| TCP | L’application utilise des sockets IP. Le réseau TCP peut servir à la coordination, et parfois aux données. `iperf3` mesure ici TCP, y compris si IP emprunte une interface IPoIB. |
| RDMA et verbs | Une application enregistre des buffers et soumet des opérations à un adaptateur réseau, appelé HCA. Ce dernier accède à la mémoire autorisée de l’autre machine. Les *verbs* constituent l’interface de programmation. Les CPU restent impliqués dans la préparation des transferts. |
| InfiniBand et RoCEv2 | InfiniBand est une interconnexion dédiée. RoCEv2 transporte RDMA sur Ethernet avec UDP/IP. Il faut vérifier le GID, l’identifiant réseau associé au port, et la configuration de congestion du réseau. Voir « Ethernet » ne suffit pas pour conclure à RoCE. |
| GPUDirect RDMA | Le HCA peut accéder directement à la mémoire GPU sous réserve de compatibilité de la plateforme, du pilote et du chemin PCIe. Une mesure entre buffers en RAM ne valide pas cet accès. |
| GPUDirect Storage (GDS) | La bibliothèque cuFile peut transférer les données entre stockage et GPU sans copie intermédiaire en RAM. Un chemin de compatibilité peut subsister. Vérifiez le mode utilisé pendant une vraie lecture. |

## 3. Architecture

```mermaid
flowchart LR
  subgraph A[Machine A]
    GA[GPU] <-->|PCIe et accès direct éventuel| HA[HCA]
    GA <--> RA[RAM]
    RA <--> HA
    GA <-->|NVLink si présent| SA[NVSwitch]
  end
  subgraph B[Machine B]
    HB[HCA] <--> GB[GPU]
    HB <--> RB[RAM]
    RB <--> GB
  end
  HA <-->|InfiniBand ou RoCEv2| HB
  RA <-->|TCP de référence| RB
  D[Stockage compatible] <-->|GDS à vérifier| GA
```

Ce schéma présente des possibilités. Les deux T4 du lab peuvent se trouver sur **deux hôtes avec une seule carte chacun**. La H100 confidentielle est un environnement indépendant. Aucun lien direct entre ces trois machines n’est présumé.

## 4. Prérequis matériels et logiciels

- **CPU seul, Linux ou WSL**. Python 3.10+ et bibliothèque standard suffisent pour `inspect` et `replay`. Le résultat décrit le système visible depuis le processus, qui peut être un conteneur.
- **Une T4 ou une H100 confidentielle**. Regardez la topologie si le pilote est accessible. Conservez les protections de la VM, même si certaines fonctions sont absentes.
- **Deux T4**. Deux hôtes avec IP privées joignables dans un réseau de test autorisé permettent un essai TCP ou NCCL sur sockets. Le test local à deux GPU exige deux cartes dans la même machine.
- **RDMA**. Deux hôtes sur une infrastructure commune, un port actif de chaque côté, pilotes et accès utilisateur aux périphériques `uverbs`, versions compatibles de perftest et autorisation d’émettre du trafic. Sans ces conditions, gardez le statut **NOT TESTED**.

## 5. Installation étape par étape

1. Depuis la racine, vérifiez `python3 --version` puis lancez l’inventaire de la section 6 avant d’installer quoi que ce soit.
2. Sur un hôte Ubuntu de formation prévu à cet effet, les paquets utiles sont `rdma-core`, `ibverbs-utils`, `infiniband-diags`, `iproute2`, `pciutils`, `numactl`, `perftest` et `iperf3`. Vérifiez leurs versions par `apt-cache policy perftest rdma-core iperf3`. Utilisez l’image et les pilotes approuvés par le fournisseur. Évitez les substitutions sur la VM confidentielle.
3. Pour NCCL Tests, partez d’une version identifiée du [dépôt NVIDIA](https://github.com/NVIDIA/nccl-tests). Dans sa copie locale, vérifiez le commit avec `git rev-parse HEAD`, puis compilez avec CUDA, NCCL et MPI compatibles. La variante MPI exige les trois répertoires déjà installés.

```bash
# Uniquement dans la copie locale de nccl-tests.
make MPI=1 MPI_HOME="$MPI_HOME" CUDA_HOME="$CUDA_HOME" NCCL_HOME="$NCCL_HOME"
export PATH="$PWD/build:$PATH"
# Vérifier les options des binaires réellement installés.
ib_write_bw --help
iperf3 --version
```

## 6. Commandes commentées

```bash
# Depuis la racine, aucun paquet envoyé à un pair.
python3 -B labs/04-rdma/fabric.py inspect
# Analyser quatre extraits fictifs avant de lire les corrections plus bas.
python3 -B labs/04-rdma/fabric.py replay
# Pour une trace à vous, avec les détails des canaux NCCL.
python3 -B labs/04-rdma/fabric.py replay "$TRACE_NCCL"
```

L’inventaire lance `ibstat`, `ibv_devinfo`, `rdma link show`, `rdma statistic show`, `nvidia-smi topo -m`, `lspci -nn`, `numactl --hardware` et `gdscheck -p` si disponibles. Cherchez d’abord le nom du HCA et du port actif sur chaque hôte. Recoupez l’état physique, le type du lien et la matrice GPU/NIC. Les sorties de chaque commande sont limitées à 8 192 caractères. Masquez les adresses et identifiants avant partage.

## 7. Scripts exécutables

[La sonde](fabric.py) sépare l’observation des tests actifs. Sans `--execute`, `bench` refuse de démarrer. Les essais ont un délai de 45 s. Le serveur iperf3 accepte un client, pendant 3 s côté client avec une cible de 100 Mbit/s. Ce plafond volontaire permet de vérifier le chemin, il ne mesure pas sa capacité maximale. Les commandes verbs demandent 256 échanges de 64 Kio, hors mise en place et échauffement. Elles peuvent occuper brièvement le lien.

[Les tests](test_fabric.py) contrôlent localement le classement des extraits et plusieurs refus de lancement.

```bash
python3 -B -m unittest discover -s labs/04-rdma -v
```

## 8. Manifest Kubernetes

Le [Job suspendu](job.yaml) demande deux pods, une carte et une ressource RDMA par pod, avec anti-affinité par hôte. [Kustomize](kustomization.yaml) place la sonde dans une ConfigMap. Exécutez seulement le rendu local pour la préparation.

```bash
kubectl kustomize labs/04-rdma
```

Avant une éventuelle exécution autorisée sur un **cluster isolé**, vérifiez le nom du plugin et remplacez `rdma/rdma_shared_device_a` par la ressource réellement annoncée. Validez le réseau secondaire avec l’équipe plateforme. L’image Python de base n’embarque pas les commandes RDMA, utilisez une image interne vérifiée pour un relevé complet. Vérifiez les noms des deux nœuds dans les journaux de placement, car l’anti-affinité s’applique aux pods simultanés. Ce Job lit la topologie. Il ne teste pas le trafic entre pods et ne déploie aucun opérateur.

## 9. Expériences pratiques

### A. TCP ou RDMA ?

Sur des **hôtes de test autorisés uniquement**, vérifiez que les ports de contrôle restent limités aux deux pairs (5201 TCP pour iperf3, 18515 TCP par défaut pour perftest). Les serveurs perftest peuvent écouter sur toutes les interfaces. Ne les lancez pas sur un réseau ouvert. Renseignez `IP_A` avec l’IP privée de A, `HCA` et `PORT` avec les valeurs locales de chaque machine. Ouvrez deux terminaux. Pour chaque paire de commandes, lancez A puis B.

```bash
# Terminal A, témoin TCP
python3 labs/04-rdma/fabric.py bench tcp --server --bind "$IP_A" --execute
# Terminal B, client TCP
python3 labs/04-rdma/fabric.py bench tcp --peer "$IP_A" --execute

# Terminal A, écriture RDMA en mémoire hôte
python3 labs/04-rdma/fabric.py bench write --server --hca "$HCA" --port "$PORT" --execute
# Terminal B
python3 labs/04-rdma/fabric.py bench write --peer "$IP_A" --hca "$HCA" --port "$PORT" --execute
```

Répétez la dernière paire en remplaçant `write` par `read`. Sur Ethernet ajoutez de chaque côté `--gid "$INDEX"`, après sélection locale d’un GID RoCE v2 correspondant à l’interface et au réseau de test. L’adresse IP du pair sert à la coordination. Les opérations de données utilisent ici des buffers hôtes.

Pour une infrastructure validée pour **GPUDirect RDMA**, répétez la paire verbs en ajoutant `--cuda-index 0` sur chaque hôte si la carte CUDA numéro 0 y est bien réservée. Cette option exige une compilation de perftest prenant en charge `--use_cuda` ainsi qu’un environnement PyTorch CUDA dans le même terminal. Comparez au témoin en RAM, à HCA, port et taille fixes. Si la plateforme impose un autre mécanisme d’enregistrement des buffers ou refuse cet accès, arrêtez le test. Ne modifiez pas les protections de la VM pour le faire passer.

### B. Isoler la communication collective

Sur une VM **avec deux GPU locaux réservés** uniquement, `python3 labs/04-rdma/fabric.py bench nccl --execute` appelle `all_reduce_perf` avec deux GPU. Vérifiez d’abord leur visibilité par CUDA. Sur deux hôtes, utilisez plutôt une distribution Open MPI autorisée et le même binaire MPI sur chaque nœud. `A` et `B` désignent les deux hôtes du lab.

```bash
# Deux rangs, un par hôte. Environnement dédié et exécution explicitement autorisée.
export NCCL_DEBUG=INFO NCCL_DEBUG_SUBSYS=INIT,NET,GRAPH
timeout 90s mpirun -np 2 --host "$A:1,$B:1" --map-by ppr:1:node \
  -x NCCL_DEBUG -x NCCL_DEBUG_SUBSYS all_reduce_perf -b 8K -e 16M -f 2 -g 1 -w 2 -n 5
```

Pour une comparaison ciblée, répétez en ajoutant `-x NCCL_IB_DISABLE=1` à `mpirun` avant le binaire, sans modifier la configuration système. Vérifiez dans le log le transport réellement choisi. Le plugin réseau peut influer sur le repli. Utilisez uniquement des participants compatibles avec la même pile et le placement approuvé.

## 10. Résultats attendus

| Observation | Conclusion défendable |
|---|---|
| `Bootstrap` ou inventaire `NET/IB : Using` seul | **INDÉTERMINÉ** pour les données. |
| `via NET/Socket/0` | **SOCKET** sur ce canal. |
| `via NET/IB/0` | Indice **VERBS**. Vérifiez le type de lien et les compteurs du HCA. |
| `via NET/IB/0/GDRDMA` | Indice supplémentaire de GPUDirect RDMA sur ce trajet. |
| Plusieurs transports | **MIXTE**. Isolez les rangs, canaux et horodatages avant de conclure. |

Le format des traces dépend de la version de NCCL et des plugins. Une ligne inconnue donne une preuve insuffisante. Le décodeur n’attribue jamais de débit à un log. Une commande `rdma` avec statut **PASSED** et sortie vide signifie que l’outil a répondu, sans port démontré. Sur le poste WSL de validation, aucun port n’était visible, d’où **BLOCKED BY HARDWARE** dans ce contexte. Un pilote masqué par la virtualisation reste possible.

## 11. Métriques et interprétation

Relevez par essai le nombre de rangs, la taille et la durée, le chemin, les erreurs, le débit et les écarts entre répétitions. Pour NCCL Tests, `algbw` rapporte la taille logique au temps. Pour AllReduce à N rangs, `busbw` normalise ce débit par `2 × (N − 1) / N`. Cette grandeur théorique ne remplace pas un compteur réseau. Comparez des unités identiques, 1 Go/s vaut 8 Gbit/s. Vérifiez les erreurs de validation avant de commenter la vitesse. Gardez à part latence des petits messages et débit des grands.

## 12. Dépannage

| Symptôme | Premier contrôle | Hypothèse à tester |
|---|---|---|
| HCA visible sur la VM, absent dans le pod | Observer `/dev/infiniband` et la ressource demandée | Mauvaise allocation, droits ou réseau secondaire. |
| TCP passe, verbs échoue | Vérifier le port actif, le GID et le placement des deux hôtes | Réseau de données incompatible ou contrôle perftest bloqué. |
| Une seule paire de GPU ralentit | Comparer les lignes `PIX`, `PHB` et `SYS` de la matrice et les affinités NUMA | Distance PCIe ou chemin partagé. Rejouer à message constant. |
| AllReduce lent malgré un bon test verbs | Comparer le moment d’arrivée de chaque rang à la collective | Un lecteur de dataset en retard peut reproduire cette attente. Voir [lab 10](../10-storage/README.md). |

## 13. Exercices avancés sur Azure

Les trois références sont documentées et ont fait l’objet d’annonces de disponibilité générale [pour les deux séries A100](https://azure.microsoft.com/en-us/blog/microsoft-expands-its-aisupercomputer-lineup-with-general-availability-of-the-latest-80gb-nvidia-a100-gpus-in-azure-claims/) et [pour H100](https://azure.microsoft.com/en-us/blog/scale-generative-ai-with-new-azure-ai-infrastructure-advancements-and-availability/). La région, le quota et la capacité physique du compte restent à contrôler. Les chiffres ci-dessous décrivent les GPU par VM.

| Référence et fiche Microsoft | Matériel annoncé | Exercice futur, **NOT TESTED** |
|---|---|---|
| [Standard_ND96asr_v4](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/ndasra100v4-series) | 8 A100 de 40 Go, InfiniBand HDR | Comparer deux GPU locaux à un GPU sur chacun de deux hôtes. |
| [Standard_ND96amsr_A100_v4](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/ndma100v4-series) | 8 A100 de 80 Go, InfiniBand HDR | Garder les tailles identiques et vérifier la localité HCA/GPU. |
| [Standard_ND96isr_H100_v5](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/ndh100v5-series) | 8 H100 de 80 Go, Quantum-2 InfiniBand, 400 Gbit/s annoncés par GPU | Comparer verbs en RAM puis mémoire GPU avec une version CUDA de perftest validée. |

Les fiches v4 présentent des unités ambiguës pour le débit HDR. Mesurez le débit sur le port sélectionné avant d’en faire une hypothèse de capacité. La série ND H100 v5 est distincte de la **NCC40ads H100 v5 confidentielle**. Pour un futur VMSS InfiniBand Azure, vérifiez [les contraintes de placement](https://learn.microsoft.com/en-us/azure/virtual-machines/setup-infiniband), dont un groupe de placement unique dans le même VMSS, et l’absence de conflit avec l’adressage RDMA.

```bash
# Lecture optionnelle du catalogue pour une région et une session Azure déjà autorisées.
az vm list-skus --location "$REGION" --resource-type virtualMachines --all \
  --query "[?name=='Standard_ND96asr_v4' || name=='Standard_ND96amsr_A100_v4' || name=='Standard_ND96isr_H100_v5'].{nom:name,restrictions:restrictions}" -o json
az vm list-usage --location "$REGION" -o table
```

## 14. Entretien et réponse orale

**« Mon AllReduce ne tient pas le débit constructeur, j’active GPUDirect ? »** Je vérifie d’abord les erreurs de calcul, les rangs et le transport. Je compare une paire locale à une paire inter-hôte de même taille. Si verbs fonctionne mais que NCCL utilise des sockets, j’inspecte le plugin, les interfaces visibles et les logs des deux rangs. Je valide ensuite l’accès à la mémoire GPU, puis le gain sur le temps réel d’une étape de formation. Une bande passante théorique n’est pas un objectif applicatif.

## 15. Nettoyage

Les sondes locales ne créent aucun fichier. Les tests à deux pairs s’arrêtent après une session ou au délai fixé. Interrompez seulement les processus de votre essai, puis vérifiez les deux hôtes. Fermez le shell d’essai pour abandonner les variables NCCL. Si le Job a été déployé avec autorisation, supprimez uniquement cette installation avec `kubectl -n "$NS_LAB" delete -k labs/04-rdma` après vérification du contexte et du namespace dédié. La durée de vie du Job ne couvre pas la ConfigMap.

## 16. Références officielles

- NVIDIA, [topologie dans NVIDIA-SMI](https://docs.nvidia.com/deploy/nvidia-smi/), [GPUDirect RDMA](https://docs.nvidia.com/cuda/gpudirect-rdma/index.html), [RoCE](https://docs.nvidia.com/doca/sdk/rdma-over-converged-ethernet.pdf) et [GDS](https://docs.nvidia.com/gpudirect-storage/overview-guide/index.html).
- NVIDIA, [variables NCCL](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html), [NCCL Tests](https://github.com/NVIDIA/nccl-tests) et [Network Operator](https://docs.nvidia.com/networking/network-operator/latest/k8s-launch-kit/profiles/ipoib-rdma-shared).
- [perftest de linux-rdma](https://github.com/linux-rdma/perftest), [manuel iperf3](https://software.es.net/iperf/invoking.html) et [Jobs Kubernetes](https://kubernetes.io/docs/concepts/workloads/controllers/job/).
