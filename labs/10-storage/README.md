# Lab 10 · Pourquoi le GPU attend-il ses données ?

[Parcours](../../README.md) · [Entraînement distribué](../03-distributed/README.md) · [Réseau et RDMA](../04-rdma/README.md)

**Départ sur CPU en 15 minutes.** Un entraînement avance lentement. Une personne propose d’ajouter des GPU. Avant de louer des machines, mesurez la part du temps passée à attendre le prochain lot. Reproduisez ensuite une interruption pendant l’enregistrement de l’état du modèle.

## 1. Objectifs pédagogiques

- Distinguer une lecture lente, un trop grand nombre de petits fichiers et une sauvegarde qui bloque les travailleurs.
- Mesurer ce qu’une prélecture peut masquer et ce qu’elle laisse sur le chemin critique.
- Démontrer qu’une reprise utilise une génération complète et intègre. Expliquer le travail à refaire.

## 2. Concepts théoriques

Un **dataset** est le jeu de données. Le **DataLoader** prépare des groupes d’échantillons, les *batches*, pour le calcul. Un GPU peut manquer de travail alors qu’il reste beaucoup de données à traiter. Cette attente s’appelle *GPU starvation*. Un GPU peu actif peut aussi attendre une communication, une synchronisation ou le processeur. Il faut donc chronométrer la demande du prochain lot.

**Débit, IOPS et métadonnées.** Le débit mesure une quantité d’octets par seconde. Les IOPS comptent des opérations d’entrée-sortie à une couche précise. Un programme qui ouvre 128 fichiers peut multiplier les recherches de noms, les vérifications de droits et les appels au serveur de métadonnées. Le cache du noyau peut servir toutes les lectures sans solliciter le disque. Les opérations du programme et les IOPS du périphérique sont alors très différentes.

**Prélecture.** Si un lot prend 10 ms à lire et 3 ms à consommer, un traitement en série prend environ 13 ms par lot. En lisant le suivant pendant le calcul, le meilleur rythme soutenu devient environ 10 ms par lot, hors amorçage et surcoûts. Une file de prélecture plus profonde absorbe des variations. Elle ne crée pas de bande passante.

**Checkpoint.** Pendant l’entraînement, il faut préserver le modèle, l’optimiseur, la progression et les états nécessaires au redémarrage. Écrire un fichier ne suffit pas. Les travailleurs doivent publier un point cohérent seulement lorsque tous les fragments sont disponibles. La reprise vérifie ces fragments avant de poursuivre. Le lab modélise ce protocole avec des octets synthétiques. Le [lab 03](../03-distributed/README.md) traite l’état PyTorch.

| Support | Pourquoi l’utiliser | Limite à vérifier |
|---|---|---|
| SSD local | Réutiliser des données proches du calcul | Espace limité et perte possible avec l’hôte. Conserver une copie durable ailleurs. |
| NFS | Plusieurs clients partagent une arborescence via le réseau | Latence des appels distants et concurrence côté serveur. Un accès NFS n’implique pas que les données soient distribuées sur plusieurs serveurs. |
| Azure Blob Storage | Conserver des objets et préparer un jeu de données par lots | Mesurer le débit des téléchargements et le coût des requêtes. BlobFuse possède ses propres caches et des différences avec POSIX. |
| Azure Managed Lustre | Système de fichiers parallèle avec services de métadonnées et cibles de stockage distribuées | La répartition des bandes de données, la taille des fichiers et le nombre de clients changent le résultat. Prévoir l’import et l’export Blob. |

## 3. Architecture

```mermaid
flowchart LR
  B[Blob ou autre source durable] -->|Copie ou import| S[NFS ou Lustre]
  S -->|Lecture directe par le programme| L[Lecteur de lots]
  S -->|Copie mesurée| C[Cache SSD local]
  C --> L
  L -->|Prélecture de 1 lot| G[Consommateur CPU ou GPU]
  G -->|Sauvegarde| P[Fragment temporaire]
  P -->|Écriture synchronisée| F[Fragment complet]
  F -->|Publication en dernier| M[Manifeste]
  M -->|Taille et empreinte valides| R[Reprise]
```

Le test local réduit ce dessin à des répertoires temporaires privés. Le stockage de production du [lab AKS](../../docs/services/aks.md) sert déjà les composants de plateforme. Le scénario n’écrit jamais dans leurs volumes.

## 4. Prérequis matériels et logiciels

- Linux ou WSL, Python 3.10+ avec bibliothèque standard, au moins 128 Mio libres sur chaque emplacement. Le protocole de checkpoint requiert des opérations de type POSIX, dont la synchronisation du répertoire.
- Facultatif, une T4 **ou** une H100 dans son propre environnement, PyTorch compatible CUDA, carte d’essai réservée et mémoire disponible. Une seconde carte ne sert pas au premier diagnostic.
- Facultatif, montage NFS ou Lustre de test déjà autorisé, répertoire réservé et quota contrôlé. Vérifiez le matériel réellement présenté à la VM. La H100 confidentielle indiquée utilise SCSI. Le script ne suppose ni NVMe ni GPUDirect Storage.
- Les essais GPU, NFS, Blob, Lustre, MPI et Kubernetes restent **NOT TESTED**. Les résultats CPU expliquent le mécanisme de l’attente.

## 5. Installation étape par étape

1. Ouvrez un terminal à la racine du dépôt. Exécutez `python3 --version` puis la commande `inspect` ci-dessous. Aucun paquet Python supplémentaire n’est nécessaire sur CPU.
2. Pour une comparaison entre montages, repérez les répertoires autorisés avec `findmnt -T "$DATA_LAB"` et `findmnt -T "$CACHE_LAB"`. Si le montage attendu est absent, arrêtez-vous. Un chemin de secours pourrait être local.
3. Pour les outils optionnels, vérifiez `fio --version`, `ior -h` et `mdtest -h`. Utilisez fio de Jens Axboe et une version identifiée d’IOR incluant mdtest, compilée avec la bibliothèque MPI du site pour le multi-hôte. Les versions de ces outils dépendent de l’image de calcul. N’ajoutez aucun pilote à la VM confidentielle pour ce test.

## 6. Commandes commentées

```bash
# Inventaire en lecture seule. Par défaut, le répertoire temporaire de Python.
python3 -B labs/10-storage/storage.py inspect
# Référence sans délai injecté, 4 Mio de données et deux générations complètes.
python3 -B labs/10-storage/storage.py run
# Exercice de lecture lente et d'interruption, limités aux données privées du test.
python3 -B labs/10-storage/storage.py run --delay-ms 10 --simulate-interruption
# Contrôle de la reprise, de l'intégrité, des limites et du nettoyage.
python3 -B -m unittest discover -s labs/10-storage -v
```

## 7. Scripts exécutables

[storage.py](storage.py) crée à chaque essai un sous-répertoire privé neuf. La taille `--mib` varie de 1 à 16 Mio, par blocs de 256 Kio. Le délai optionnel `--delay-ms` va de 0 à 50 ms par bloc. La simulation d’interruption cesse d’écrire **son propre fichier temporaire** à mi-parcours. Aucun processus externe ne reçoit de signal. Le [test d’intégrité](test_hpc_storage.py) remplace uniquement un petit fragment synthétique dans son répertoire privé.

Trois mesures portent sur les mêmes données. Le témoin lit sans délai ajouté. Le mode séquentiel attend chaque lecture puis effectue le travail. La prélecture prépare le lot suivant sur un autre thread pendant le travail actuel. Le consommateur CPU attend volontairement 3 ms pour isoler le phénomène. Le mode `--cuda --execute`, explicite, exécute sur chaque bloc un transfert et une multiplication de matrices 512 × 512 suivie d’une synchronisation. Cette opération sert de sonde. Elle ne reproduit pas l’entraînement d’un grand modèle.

## 8. Manifest Kubernetes

[Le Job](job.yaml) est suspendu, sans jeton de compte de service et sans privilège supplémentaire. [Kustomize](kustomization.yaml) génère la ConfigMap du script.

```bash
# Rendu local. Le cluster ne reçoit aucune instruction.
kubectl kustomize labs/10-storage
```

Le volume `emptyDir` monte un espace éphémère sur `/tmp`. Son support dépend du nœud. Avant un éventuel essai approuvé, utilisez une image vérifiée, un namespace de test et un espace disponible suffisant. Pour tester un PVC existant réservé au lab, montez-le sur `/data` et ajoutez `--root /data` aux arguments. Gardez `/tmp` pour le cache local. N’utilisez pas les PVC de Prometheus, Loki ou PostgreSQL. Vérifiez les droits du compte 10001 et le montage avant de lever la suspension.

## 9. Expériences pratiques

### A. Reproduire un lecteur en retard

1. Relevez le temps de chargement p95 et la part d’attente du témoin.
2. Répétez à 10 ms de délai par bloc. Comparez le mode séquentiel et la prélecture d’un bloc. Le délai vise le lecteur, sans perturber le réseau réel.
3. Remettez le délai à zéro. Répétez au moins trois fois par variante, en alternant l’ordre des essais. Comparez les médianes et conservez les valeurs extrêmes.
4. Si un GPU dédié est disponible et que l’essai est autorisé, répétez avec `--cuda --execute` sur **un seul** hôte. Observez le délai entre la demande de lot et le lancement du calcul. Les essais courts peuvent tenir entre deux collectes DCGM. Un graphique vide ne prouve rien.

### B. Petits fichiers et cache local

Le programme lit la même quantité de données sous deux formes, 128 fichiers de 4 Kio et une archive de 512 Kio. Comparez `lecture_ms`, les ouvertures et les opérations `stat` par seconde. Le premier test comporte plus d’appels au système. Une mesure chaude sur un fichier unique est trop courte pour extrapoler à un cluster.

```bash
# Répertoires existants et dédiés uniquement, sur deux montages que vous avez identifiés.
python3 -B labs/10-storage/storage.py inspect --root "$DATA_LAB"
python3 -B labs/10-storage/storage.py run --root "$DATA_LAB" --cache "$CACHE_LAB" --mib 16
```

Vérifiez les identifiants `device` et le support réel de chaque emplacement. Deux chemins distincts peuvent partager le même disque. Le chronomètre `copie_ms` mesure la copie avant vérification du contenu. Comparez `témoin` à `cache_sans_délai` sans délai injecté. Si la copie coûte C ms et fait gagner G ms par époque, il faut plus de C/G époques pour l’amortir lorsque G est positif. Ajoutez la validation du cache et sa fréquence de renouvellement au calcul réel.

### C. Interruption et reprise du checkpoint

Demandez `--simulate-interruption`. La première génération publie le fragment, synchronise le répertoire puis publie le manifeste. La seconde laisse un fragment partiel sans manifeste. Le lecteur examine les générations publiées de la plus récente à la plus ancienne et contrôle taille, numéro et empreinte. Il reprend à 1. Sans interruption, il reprend à 2. Les marqueurs invalides figurent dans `générations_rejetées`. Un fragment non publié n’y figure pas.

En entretien, distinguez ce contrôle d’intégrité d’une garantie de durabilité après perte d’alimentation. Les garanties de synchronisation dépendent du montage et du serveur. L’exercice ne vérifie ni l’authenticité face à un adversaire ni les états d’un vrai optimiseur.

### D. Outillage HPC optionnel

Chaque commande utilise un espace privé et un délai de 60 s. Une seule tâche locale suffit pour prendre en main l’outil.

```bash
# fio, lecture aléatoire de blocs de 4 Kio sur un fichier synthétique de 8 Mio.
python3 -B labs/10-storage/storage.py external --tool fio --execute
# IOR, écriture puis lecture de 8 Mio avec synchronisation POSIX en écriture.
python3 -B labs/10-storage/storage.py external --tool ior --execute
# mdtest, 128 entrées demandées par tâche et une itération.
python3 -B labs/10-storage/storage.py external --tool mdtest --execute
```

Ajoutez `--root "$DATA_LAB"` sur un montage de test. fio prépare un fichier avant les lectures et utilise `direct=1`. En cas d’incompatibilité, signalez-la. Un résultat avec cache n’est pas équivalent. IOR et mdtest utilisent ici une seule tâche. Ne lancez pas plusieurs exemplaires du wrapper avec MPI, leurs répertoires seraient différents.

## 10. Résultats attendus

Exemple **PASSED** sur CPU WSL, répertoire temporaire ext4, 4 Mio, 16 blocs, délai de 10 ms et interruption active. Un seul passage, avec cache possible. Les mesures illustrent le raisonnement et ne constituent pas une référence de performance du stockage.

| Variante | Durée du pipeline | Attente du consommateur | Débit de bout en bout |
|---|---:|---:|---:|
| Témoin | 53,0 ms | 5,6 % | 75,5 Mio/s |
| Lecture puis calcul | 213,6 ms | 76,6 % | 18,7 Mio/s |
| Prélecture d’un lot | 171,2 ms | 69,5 % | 23,4 Mio/s |

Le chargement p95 reste voisin de 10 ms dans les deux derniers cas. Le recouvrement réduit le temps gaspillé. Le premier checkpoint a pris 42,1 ms, soit 95,0 Mio/s avec publication et contrôle de l’empreinte à l’écriture. La reprise à l’étape 1 a pris 8,5 ms. Le résultat `null` du deuxième checkpoint marque une écriture interrompue.

## 11. Métriques et interprétation

| Champ | Comment le lire |
|---|---|
| `lecture_dataset_mio_s` | Octets relus divisés par le temps de lecture, hors calcul. Les écritures viennent d’avoir lieu et le cache de pages favorise cette mesure. |
| `chargement_p95_ms` | Durée de chargement du bloc au rang supérieur de 95 %, délai simulé compris. Sur 16 blocs, il s’agit du maximum. |
| `attente_consommateur_pct` | Temps bloqué à demander les lots divisé par la durée du pipeline. Les mesures DCGM restent nécessaires pour parler d’utilisation GPU. |
| `lectures_logiques_s` | Nombre de lectures de fichiers par seconde au niveau applicatif. Pour les IOPS, précisez si vous citez fio, le pilote du volume ou le service distant. |
| `débit_checkpoint_mio_s` | Volume utile divisé par la durée de sauvegarde avec synchronisation, calcul de l’empreinte et publication. Comparez-le au débit de lecture en signalant les différences de cache et de durabilité. |

Pour rendre compte d’une reprise, mesurez aussi les minutes d’apprentissage perdues depuis la dernière génération intègre, le délai de redémarrage du job et le temps jusqu’à la première nouvelle étape réussie.

## 12. Dépannage

| Signal | Enquête en lecture seule | Décision |
|---|---|---|
| GPU peu actif et lots lents | Comparer la préparation CPU et une lecture locale du même lot. Vérifier `iostat -xz 1 5` sur un disque local si disponible. | Si le CPU décode les données à pleine charge, tester une préparation différente avant d’accuser le réseau. |
| NFS lent sur plusieurs hôtes | Observer `nfsiostat 1 5`, `nfsstat -c`, `ss -ti` et les écarts de `ip -s link`. Séparer temps de réponse RPC et temps total. | Chercher retransmissions, contention serveur et saturation de la VM sur la même fenêtre. Un compteur cumulé seul est ambigu. |
| Quelques répertoires Lustre lents | Comparer `lfs df -h "$DATA_LAB"`, `lfs getstripe "$FICHIER_TEST"` et les opérations de métadonnées. | Confronter la répartition des objets et la charge des services de métadonnées aux clients lents. |
| Reprise refusée | Examiner les marqueurs, les tailles et les erreurs d’accès. | Préserver le stockage original. Tester une génération précédente dans une copie isolée. |
| `fsync` ou renommage non pris en charge | Relever le type de montage et les garanties de son API. | Signaler **BLOCKED BY ENVIRONMENT** pour le protocole POSIX. Pour Blob, publier des objets immuables puis un manifeste selon les garanties de l’API native. |

## 13. Exercices avancés

- **Stockage distribué.** Avec deux clients autorisés, répétez un essai à un puis deux lecteurs sur un même jeu en lecture seule. Comparez le débit agrégé et le p95 par client. Un lecteur plus lent peut retarder la collective de tous les rangs. Reprenez [le raisonnement réseau](../04-rdma/README.md).
- **Blob et Lustre.** Sur des ressources de test existantes, mesurez séparément le temps d’import, la première lecture et les lectures suivantes du même échantillon. Comptez les requêtes et octets transférés. Validez l’export d’un checkpoint dans un emplacement séparé. Un cache local chaud masque le temps d’accès à la source.
- **MLPerf Storage.** Pour une étude à l’échelle de l’infrastructure, choisissez une version de la suite et son profil de charge. Comparez les accélérateurs simulés alimentés, le débit et les pauses de checkpoint selon les règles de cette version. Les résultats du microtest Python ne sont pas des scores MLPerf.

## 14. Entretien et réponse orale

**« Mon entraînement a ralenti, faut-il changer de système de fichiers ? »** Je mesure d’abord le temps d’attente du prochain lot et la durée d’étape par rang, puis je repère les pics pendant les checkpoints. Je compare les mêmes données en local et à distance, à concurrence constante. Si regrouper les petits fichiers réduit les ouvertures et le p95, j’examine les métadonnées. Si tous les rangs attendent un seul lecteur, je vérifie aussi son CPU et son réseau. Je valide la correction au nombre habituel de travailleurs et je teste une reprise avant de la généraliser.

## 15. Nettoyage

Les répertoires temporaires sont supprimés à la sortie normale ou en cas d’exception gérée. Après un arrêt brutal, identifiez le répertoire exact avant toute intervention, sans effacer le montage partagé. N’utilisez jamais de périphérique brut ni de purge globale du cache pour ces essais. Si et seulement si le Job a été installé dans un namespace de lab dédié et autorisé, vérifiez le contexte puis retirez ses objets avec `kubectl -n "$NS_LAB" delete -k labs/10-storage`.

## 16. Références officielles

- Microsoft, [partages NFS Azure Files](https://learn.microsoft.com/en-us/azure/storage/files/files-nfs-protocol), [limites de BlobFuse](https://learn.microsoft.com/en-us/azure/storage/blobs/blobfuse2-known-issues), [Azure Managed Lustre](https://learn.microsoft.com/en-us/azure/azure-managed-lustre/azure-managed-lustre-introduction) et [intégration Blob](https://learn.microsoft.com/en-us/azure/azure-managed-lustre/blob-integration).
- [Documentation fio](https://fio.readthedocs.io/en/latest/fio_doc.html), [options IOR](https://ior.readthedocs.io/en/latest/userDoc/options.html), [manuel mdtest](https://github.com/hpc/ior/blob/main/doc/mdtest.1) et [MLPerf Storage](https://mlcommons.org/benchmarks/storage/).
- [Configuration des Jobs Kubernetes](https://kubernetes.io/docs/concepts/workloads/controllers/job/) et [génération des ConfigMaps avec Kustomize](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/).
