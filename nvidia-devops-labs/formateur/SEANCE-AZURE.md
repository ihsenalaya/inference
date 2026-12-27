# Corrigé de la séance Azure du 27 décembre 2026

[Registre](README.md) · [Chronologie expurgée et vérifications](chronologie.json) · [Calculs](synthese.json) · [Méthode](../seance.py)

**Ce que l’on peut défendre.** L’application de test a calculé sur une T4 précise. Les deux T4 ont aussi réalisé un calcul collectif. La faute volontaire sur le choix d’interface a bloqué cette opération et sa suppression a permis de retrouver le résultat attendu. Le serveur de chat était suspendu pendant les essais. Aucun gain sur son débit ou sa latence n’a été mesuré.

Depuis `nvidia-devops-labs/`, `python seance.py` contrôle les identités de campagne et recalcule les agrégats à partir des `brut.json` locaux. Pour les graphiques individuels, utiliser `python lab.py report --lab S06 --run-id ID` en prenant l’identifiant du lien correspondant. Chaque fichier original et chaque erreur ont été conservés. Une autre copie sans les fichiers bruts ignorés par Git peut lire les rapports et la synthèse.

## S01 · Suivre le travail d’un seul processus

```text
Demande d’un GPU → Pod sur le nœud A → même carte côté CUDA et côté pilote
                                              ↓
                         mesures à vide → chauffe → travail → repos
                                              ↓
                         contrôle numérique et fin du calcul attendue
```

Le test répète un produit de matrices carrées FP32 de côté 2 048. Trois Pods successifs ont utilisé la même carte, vérifiée par empreinte. Chacun a réalisé trois cycles. L’intervalle de calcul est d’environ quatre secondes. La chauffe comporte trois opérations écartées par cycle. Pour un cycle on divise les multiplications terminées par le temps en secondes. On prend ensuite la médiane des trois cycles de chaque Pod.

| Mesure | [Pod 1](../mesures/S01/20261227T192930Z-b8b4192331c3/rapport.md) | [Pod 2](../mesures/S01/20261227T193129Z-5637d0b2746a/rapport.md) | [Pod 3](../mesures/S01/20261227T193215Z-a47a4629bebd/rapport.md) |
|---|---:|---:|---:|
| Débit médian durant la charge, matrices/s | 331,68 | 326,49 | 323,57 |
| Activité médiane, repos puis calcul puis retour | 0 → 100 → 0 % | 0 → 100 → 0 % | 0 → 100 → 0 % |
| Mémoire au premier repos, puis à la fin du dernier cycle | 0 → 199 Mio | 0 → 199 Mio | 0 → 199 Mio |
| PID vu dans le conteneur | 1 | 1 | 1 |
| PID observé par le pilote pendant le calcul | 41 180 | 45 317 | 46 670 |

Le passage de zéro à **326,49 matrices/s** est la médiane des trois médianes. La hausse absolue vaut 326,49, la variation relative depuis zéro est indéfinie. Lors du retour au repos, la diminution est de 100 %. Sur les neuf fenêtres actives, les deux cellules contrôlées valent 2 048. La sonde synchronise CUDA avant la fin du chronomètre. L’activité est une lecture du pilote par phase, elle ne garantit pas une occupation maximale de chaque unité de calcul pendant quatre secondes.

**Piège 1.** Pourquoi encore 199 Mio quand le compteur est retombé à zéro ? Les tenseurs actifs comptent environ 40,13 Mio par lecture pendant le calcul. Le contexte et les allocations conservées peuvent contribuer au reste. L’écart global ne mesure pas à lui seul un cache ou une fuite. Le premier relevé du Pod suivant repart à zéro. Pour départager rétention normale et fuite, prolonger un processus à charge constante et suivre séparément mémoire allouée, réservée et utilisée sur la carte.

**Piège 2.** Pourquoi le PID 1 ne correspond-il pas au PID du pilote ? Les espaces de noms Linux peuvent différer. Le premier relevé est vide, le pilote observe un processus durant l’activité et l’UUID de PyTorch correspond à celui du pilote. Le compteur, l’intervalle CUDA et la vérification numérique sont produits dans le processus du Pod. Le rapprochement hôte par cgroup n’a pas été effectué. Avec plusieurs clients, il faudrait l’ajouter avant d’attribuer un pourcentage individuel. [Procédure et limites](S01/README.md).

## S03 · Le serveur est prêt avant la carte

Les heures suivantes sont en UTC. Les états du nœud et des conteneurs proviennent de Kubernetes. Les autres instants représentent la lecture par le poste de contrôle. Sources dans `chronologie.json`, champs `etat_gpu`, `releves`, `pilote`.

| Heure | Observation | Décision |
|---|---|---|
| 19 h 17 min 47 s | Demande de démarrage AKS | Ouvrir la chronologie |
| 19 h 22 min 26 s et 30 s | Nœuds B puis A prêts | Vérifier le pilote et les périphériques disponibles |
| 19 h 23 min 09 s | Premier relevé AKS Running et Succeeded | Vérifier Kubernetes indépendamment |
| 19 h 28 min 06 s | Deux journaux indiquent une erreur de copie de dkms.conf | Contrôler les redémarrages et la suite du chargement |
| 19 h 28 min 36 s | Pilotes prêts, aucun redémarrage du conteneur pilote | Vérifier l’intégration au runtime |
| 19 h 29 min 04 s et 05 s | Démarrage des deux device plugins | Relire allocatable |
| 19 h 29 min 27 s | Deux GPU éligibles observés, zéro au relevé de 19 h 29 min 05 s | Autoriser la sonde sur le nœud libre |
| 19 h 29 min 37 s | Début du conteneur de mesure sur A | Vérifier le calcul et son résultat |

Entre le nœud A prêt et le démarrage de la sonde, il s’est écoulé **7 min 07 s**. Les deux GPU sont devenus visibles entre deux lectures espacées de 22 secondes. Le moment exact est inconnu. Les contrôleurs et les téléchargements peuvent se chevaucher. Ne pas attribuer les 427 secondes au seul pilote. La ligne d’erreur n’a pas empêché les contrôles CUDA dans cette séance. Une réponse prudente consiste à suivre la progression, les validations et les redémarrages avant de décider d’une intervention.

## S06 · Une même panne, deux symptômes

Deux Pods distincts avec une T4 chacun. PyTorch 2.13.0+cu130, CUDA 13.0, pilote 580.95.05, NCCL 2.29.7. Transport Socket observé sur eth0. La sonde n’a trouvé `all_reduce_perf` ni sur le PATH ni à l’emplacement testé dans l’image du lab. L’expérience utilise `torch.distributed` avec le backend NCCL. Elle ne constitue pas un lancement du binaire NVIDIA nccl-tests.

```text
                           témoin              défaut local             retour
rang 0, carte A        2 × 4 = 8          interface inexistante       2 × 4 = 8
rang 1, carte B        3 × 5 = 15         connexion interrompue       3 × 5 = 15
AllReduce SUM          23 des deux côtés  aucune somme achevée        23 des deux côtés
```

**Premier essai incomplet.** Le [rang 1 a quitté avec le code 2](../mesures/S06/20261227T193037Z-1a9a3cdf345d/rapport.md). Le calcul témoin et le retour ont abouti. La sonde n’avait pas classé le message du pair lors de la panne. La donnée d’origine reste « non_classe ». Le lecteur reconnaît maintenant également une lecture de zéro octet et une fermeture probable. Les essais suivants conservent une liste fermée de signaux expurgés. Un échec inconnu demeure indéterminé.

**Trois nouveaux lancements.** Chaque paire de Pods exécute un témoin, un enfant avec `NCCL_SOCKET_IFNAME` limité à une interface fictive, puis un nouvel enfant sans cette sélection. Aucun réglage réseau de la machine n’a changé. Sur le rang 0, l’interface manque. Sur le rang 1, le rendez-vous échoue lors de la récupération de l’identifiant NCCL et la lecture renvoie zéro octet. Le processus qui attend voit la conséquence de l’erreur de l’autre rang. Le retour vérifie la somme et chaque élément des trois tailles.

| Taille par T4 | [Essai 1](../mesures/S06/20261227T193310Z-b6fb81050a81/rapport.md) | [Essai 2](../mesures/S06/20261227T193349Z-47b8f3b519f5/rapport.md) | [Essai 3](../mesures/S06/20261227T193426Z-2c647b0068e7/rapport.md) | Médianes des trois essais, avant → après |
|---|---:|---:|---:|---:|
| 8 Kio | 0,465 → 0,520 | 0,419 → 0,513 | 0,516 → 0,566 | 0,465 → 0,520 ms |
| 1 Mio | 3,802 → 2,556 | 2,561 → 2,563 | 2,687 → 4,406 | 2,687 → 2,563 ms |
| 16 Mio | 35,379 → 34,777 | 35,906 → 31,367 | 33,854 → 36,703 | 35,379 → 34,777 ms |

Chaque valeur provient de `observations[].ns` pour les deux rangs. Pour chaque taille et chaque phase, trois tours de chauffe exclus, puis quinze mesures. À chaque tour on retient le temps du plus lent, puis la médiane des quinze maxima. La dernière colonne prend la médiane de ces trois médianes indépendantes. Les écarts absolus et relatifs figurent dans chaque rapport. Pour 1 Mio l’écart agrégé est de −0,124 ms, environ −4,61 %. Le troisième essai évolue en sens inverse. La conclusion vérifiée est la reprise fonctionnelle. Le trafic ambiant, les ports et les nouveaux processus empêchent d’attribuer un gain de performance à la correction. Refaire une série de groupes sains à ordre alterné pour mesurer la variabilité. Aucune conclusion sur RDMA.

## Décision de fin de séance

Les onze Pods temporaires ont été retirés avec précondition UID et contrôle d’absence. Le scénario initial, les deux réplicas configurés et les états de synchronisation Argo CD ont été contrôlés à 19 h 35 min 23 s. Aucune nouvelle requête client n’a été envoyée pour valider la disponibilité du modèle. La demande d’arrêt date de 19 h 35 min 27 s. À 19 h 37 min 29 s, le cluster était arrêté et les deux groupes avaient chacun zéro instance et zéro capacité. Voir `essais`, `restauration` et `arret` dans la chronologie.

**Coût indicatif.** La fenêtre de 1 182 secondes inclut le démarrage et le contrôle de désallocation. En comptant trois VM sur toute la fenêtre, (0,182 + 2 × 0,526) × 1 182 / 3 600 donne **0,4052 USD**. Le calcul utilise les [tarifs publics Azure](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices), hors réseau et disques. Ni le temps de calcul utile ni la durée facturée exacte ne se déduisent de cette fenêtre.

**Restitution B2 après tentative.** “We verified GPU work in three separate test Pods. We then reproduced a communication failure on two machines and checked recovery on both ranks. We have evidence for this lab configuration. We would still need an end-to-end request test before making a service commitment.”
