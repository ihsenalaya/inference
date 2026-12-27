# Après les fondamentaux · du serveur à la grappe HPC

[Parcours](PARCOURS.md) · [Calcul distribué](labs/S06/README.md) · [Stockage](labs/S07/README.md)

Ces ateliers de conception réutilisent l’existant. Aucun réseau RDMA, commutateur, lien NVLink, gestionnaire de parc ou ordonnanceur Slurm n’a été inventorié sur une cible autorisée pour cette séance. Une VM ne permet pas de déduire le câblage physique de l’hôte. Vérifier les versions sur la cible avant les essais.

## 1. Dessiner le trajet des octets · 45 min

PCI Express, ou PCIe, relie des périphériques comme le GPU et la carte réseau (NIC) à la plateforme. NUMA décrit une machine où le coût d’accès à la mémoire dépend du processeur qui y accède. Un processus peut préparer les données loin du contrôleur qui dessert sa carte. Une interconnexion relie des composants. Elle peut servir à des déplacements locaux ou à des échanges entre machines, selon le matériel.

```text
Chemin avec copie hôte, représentation simplifiée

GPU A → PCIe → mémoire hôte A → NIC A → réseau → NIC B → mémoire hôte B → PCIe → GPU B

Chemin possible avec GPUDirect RDMA compatible et effectivement utilisé

GPU A ↔ PCIe ↔ NIC A → réseau → NIC B ↔ PCIe ↔ GPU B
```

Le second dessin illustre le chemin des données. Le CPU garde un rôle dans le contrôle. RDMA permet à une carte réseau d’accéder directement à des régions mémoire enregistrées. Une application peut utiliser RDMA sur la mémoire hôte sans accès direct à la mémoire GPU. InfiniBand et RoCE sont deux options de fabric RDMA. La prise en charge d’un protocole ne prouve pas la sélection effective d’un chemin de données.

Sur un Linux de lab autorisé, en lecture seule : `lscpu -e=CPU,NODE,SOCKET` rapproche cœur logique et domaine NUMA. `lspci -t` montre les branches PCIe exposées. `nvidia-smi topo -m` affiche les relations vues par le pilote entre périphériques et proximités CPU. `rdma link show` décrit les liens RDMA visibles. Une commande absente reste un manque d’information. Comparer les journaux de transport à la topologie. La trace historique S06 documente Socket. Ne pas inférer un débit de lien physique à partir d’une durée AllReduce.

**Exercice.** Deux rangs ont des temps de calcul voisins. Seul l’échange de gros messages diverge. Demander une preuve de transport, une de placement et une mesure de référence à taille constante. Proposer le test qui distinguerait une mauvaise localité d’une congestion. [NVIDIA, GPUDirect RDMA](https://docs.nvidia.com/cuda/gpudirect-rdma/index.html) · [Atelier réseau du dépôt](../labs/04-rdma/README.md).

## 2. Suivre une tâche Slurm · 45 min

```text
Script batch → sbatch → PENDING → allocation → RUNNING → étapes srun → COMPLETING → état final
Job Kubernetes → admission éventuelle → Pod Pending → placement → conteneur → succès ou échec
```

Dans Slurm, le job demande une allocation et les étapes utilisent les ressources de cette allocation. Dans Kubernetes, le contrôleur Job suit des Pods et leurs réussites. Kueue peut suspendre un Job avant l’admission. Un Deployment qui rétablit le nombre de réplicas d’un serveur répond à un besoin différent. MPI coordonne des processus par rang. NCCL effectue des communications collectives optimisées pour les GPU. Enroot prépare et exécute des environnements conteneurisés sur Linux, sous les contraintes du site.

Sur un système Slurm déjà autorisé, observer un job existant par `squeue -j "$JOB" -o "%.18i %.9T %.10M %.6D %R"`. Lire identifiant, état, durée, nombre de nœuds et motif ou liste de nœuds. Après fin, si la comptabilité existe, `sacct -j "$JOB" -o JobID,State,Elapsed,ExitCode,AllocTRES` permet de distinguer allocation et étapes. Ne pas sommer une ligne parent et ses enfants.

**Exercice.** Dessiner une allocation de deux nœuds mono-GPU, un processus par nœud. Positionner runtime du conteneur, initialisation des rangs, données et checkpoint. Expliquer pourquoi le nombre de rangs ne dit rien du débit. Comparer avec le [travail distribué Kubernetes du dépôt](../labs/03-distributed/README.md). [Slurm](https://slurm.schedmd.com/quickstart.html) · [États](https://slurm.schedmd.com/job_state_codes.html) · [Open MPI 5 et Slurm](https://docs.open-mpi.org/en/v5.0.x/launching-apps/slurm.html) · [Enroot](https://github.com/NVIDIA/enroot).

## 3. Revue du parc · 45 min

| Composant à étudier | Responsabilité à clarifier | Preuve à demander au client |
|---|---|---|
| [NVIDIA Base Command Manager](https://docs.nvidia.com/base-command-manager/) | Provisionnement et gestion du parc | Provenance de l’image, inventaire et déroulé du retour arrière |
| [GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/overview.html) | Cycle de vie des composants GPU selon la configuration | Valeurs du déploiement, pilote réellement chargé et test CUDA |
| [Network Operator](https://docs.nvidia.com/dgx-superpod/dgx-explained/network-operator/latest/network-operator-overview.html) | Composants réseau NVIDIA dans Kubernetes | Ressources réseau, versions compatibles et preuve du chemin utilisé |

**Exercice client.** À 100 GPU, définir un groupe témoin par combinaison image, nœud et réseau. À 1 000, organiser le déploiement par domaine de panne et poser un seuil d’erreur applicatif. Attribuer explicitement un seul propriétaire à chaque composant hôte. Sur AKS, vérifier le partage de responsabilité entre image gérée et opérateurs. Remettre une matrice propriétaire, version, test, risque et procédure de récupération. Toute installation reste hors périmètre de cette séance.
