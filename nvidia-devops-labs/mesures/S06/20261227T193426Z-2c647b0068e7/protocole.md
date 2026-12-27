# S06 · Campagne complémentaire PyTorch sur deux T4

**Question.** La sélection d’une interface absente suffit-elle à empêcher une somme entre deux GPU qui fonctionnent ? Une fois la sélection retirée, la communication repart-elle ?

**Hypothèse réfutable.** Un groupe NCCL sain réussit les sommes. L’interface absente provoque une erreur de sélection explicite sur au moins un rang et empêche le groupe d’achever la somme. Le retour à la configuration du témoin rétablit toutes les sommes. Un délai dépassé isolé ne démontre pas cette cause.

**Témoin et variable.** Deux Pods réservés sur deux hôtes de lab distincts, une T4 par Pod, rangs globaux 0 et 1, rang local 0, image identique, transport Socket et données FP32. Trois processus enfants successifs par rang. Témoin, interface inexistante choisie uniquement pour le second enfant, puis retour au témoin. Ports de rendez-vous consécutifs pour isoler les processus, à valider tous les trois au préalable. Dix secondes ou davantage de décalage entre les démarrages peuvent perturber le rendez-vous.

**Mesure.** Vérifier que les deux rangs reçoivent la somme 23, puis trois tailles 8 Kio, 1 Mio, 16 Mio par GPU. Trois tours de chauffe enregistrés séparément puis quinze tours par taille, dans cet ordre. Chaque rang attend la barrière, synchronise CUDA, mesure AllReduce jusqu’à la synchronisation CUDA suivante en ns puis contrôle tous les éléments. Prendre le maximum des deux temps à chaque tour et la médiane des quinze maxima en ms. Indiquer aussi le débit logique en Go/s. Les répétitions internes d’un groupe ne représentent pas quinze déploiements indépendants.

**Risques et garde-fous.** Réserver exclusivement les deux GPU du lab. Aucun changement de nœud ou de réseau. Le premier enfant est limité à 140 s pour laisser au deuxième hôte le temps de charger l’image, puis les suivants à 75 s chacun. Le Pod entier est borné à 360 s. Conserver les lignes OBS avant nettoyage ciblé. Refuser toute conclusion si rang manquant, série incomplète, erreur ambiguë ou vérification numérique échouée. Ne pas interpréter ces tests comme une exécution de nccl-tests, une mesure RDMA ou une latence de chat.

**Commande dans chaque Pod déjà autorisé.** Fournir RANK, MASTER_ADDR (IPv4 privée du rang 0) et MASTER_PORT (29500 par défaut) à python3 exécutant le contenu de torch_pair.py. Le contrôleur du lab fournit ces valeurs en mémoire et ne conserve ni adresse ni nom de machine dans les résultats. Recueillir les lignes OBS de chaque rang.

[Collectives NCCL](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2297/user-guide/docs/usage/collectives.html) · [Sélection d’interface](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2297/user-guide/docs/env.html)
