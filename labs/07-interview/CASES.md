# Entretien blanc, 14 situations à résoudre

Depuis la racine, lancez `make interview Q=1` puis répondez sans la correction. Les commandes dans les fiches sont des pistes à sélectionner selon votre matériel. Seul le calcul simulé est lancé par Make. Les commandes kubectl et les essais GPU restent réservés à un environnement autorisé et identifié. Les trois tours correspondent à votre consigne. Il ne s’agit pas d’une banque officielle NVIDIA.

**Prérequis communs** — Python 3.10+ et une copie du dépôt pour chaque incident simulé. Les [prérequis complémentaires](../README.md) concernent les contre-épreuves. Les deux observations changent un paramètre dans un modèle simplifié, sans écrire dans le cluster. Pour revenir au début, relancez la question. Les opérations de retour arrière décrites concernent la décision en situation réelle.

## Q01 Pourquoi le deuxième GPU n’arrive-t-il pas ?

**Tour 1.** KEDA demande un deuxième pod pendant un pic. Une T4 sert déjà le trafic. Le pool pourrait compter deux nœuds, mais le second pod reste Pending.

**Architecture et prérequis.** Prometheus alimente KEDA, le scheduler tente de placer le pod, puis Cluster Autoscaler évalue les pools éligibles. Le Terraform actuel fixe le nombre de nœuds. Pour l’exercice, on suppose un autoscaler activé et une limite de deux.

Reproduisez la situation avec `make interview Q=1`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=1</code></summary>

**Première mesure.** Nombre de pods Unschedulable et motif précis du dernier FailedScheduling, puis âge de la file.

```bash
python3 labs/05-scheduling/scheduling.py demo
# Sur un cluster autorisé uniquement
kubectl -n inference get events --field-selector reason=FailedScheduling
kubectl get nodes -L workload,nvidia.com/gpu.product
```

**Diagnostic et cause à confirmer.** Un quota cloud épuisé, un pool au maximum et un placement impossible se ressemblent. Ici `pool_can_fit=false` exclut tout nœud du modèle de pool, même neuf. Le plafond de deux ne bloque pas encore. Le bit seul n’identifie pas la contrainte.

**Correction et validation.** Comparer sélecteur, tolérance et requêtes CPU, mémoire et GPU au modèle de nœud. Corriger la contrainte de test incompatible. Vérifier qu’un emplacement est possible, puis sur plateforme que le pod passe Ready et que le débit utile remonte.

**Retour arrière.** Rétablir le profil précédent si les délais empirent. Ne réduire le pool qu’après vidange et validation de capacité.

**Prévention.** Limiter le maximum par budget et quota. Tester la montée depuis zéro avec les labels prévus et un délai de récupération.

**Réponse orale possible**

> « Je sépare la demande de réplicas du besoin en machines. Si le pod ne peut tenir sur aucun modèle de nœud, ajouter une machine identique gaspille le budget. Je mesure le temps jusqu’à la première réponse utile et les GPU-minutes inactives. »

</details>

## Q02 Reprendre après une erreur de mémoire GPU

**Tour 1.** Un des deux processus d’entraînement dépasse la mémoire disponible. L’autre attend pendant une opération collective. Deux dossiers de sauvegarde portent les mentions 110 et 120.

**Architecture et prérequis.** Un rang par GPU dans DDP, gradients synchronisés et sauvegarde partagée. Le modèle de mémoire est fictif. La reprise CPU du lab 03 exige PyTorch.

Reproduisez la situation avec `make interview Q=2`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=2</code></summary>

**Première mesure.** Pic d’octets alloués par rang et premier message horodaté avant le timeout.

```bash
python3 labs/02-cuda/memory.py --device cpu
# Reprise distribuée vérifiée en CPU
python3 -B -m unittest discover -s labs/03-distributed -v
```

**Diagnostic et cause à confirmer.** Tester une rétention de tenseurs, un batch trop grand ou une taille d’entrée atypique. Ici le pic calculé dépasse 15 Gio. Le dernier rang n’a atteint que 115, donc 120 ne peut être commun. Vérifier le manifeste complet de 110 avant de le choisir.

**Correction et validation.** Redémarrer le groupe depuis le dernier checkpoint validé. Passer de 16 à 8 exemples par rang et accumuler deux fois. Avec deux rangs le batch effectif reste 32. Contrôler perte, optimiseur, curseur des données, pas de progression et pic par rang.

**Retour arrière.** Conserver les anciennes sauvegardes. Si la reprise diverge, revenir à la dernière version validée du code et du checkpoint avec une configuration qui tenait en mémoire.

**Prévention.** Tester la restauration en continu. Publier le marqueur de succès après la fin de toutes les écritures.

**Réponse orale possible**

> « Le timeout peut être la conséquence de l’OOM sur un autre rang. Je reconstruis l’ordre des erreurs avant de redémarrer le groupe. Je vérifie le dernier pas commun et la trajectoire de la perte avant de compter l’essai comme repris. »

</details>

## Q03 Pourquoi le pod reste-t-il Pending avec une T4 libre ?

**Tour 1.** Une équipe déclare une ressource GPU et une tolérance. Kubernetes refuse pourtant le placement.

**Architecture et prérequis.** Scheduler, nœud avec taint `sku=gpu:NoSchedule`, device plugin et pod demandeur. Le lab 05 fournit un scénario à deux équipes.

Reproduisez la situation avec `make interview Q=3`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=3</code></summary>

**Première mesure.** Événement FailedScheduling du pod, puis GPU allouables et déjà demandés sur le nœud.

```bash
python3 labs/05-scheduling/scheduling.py demo
kubectl get nodes -o custom-columns='NAME:.metadata.name,TAINTS:.spec.taints'
kubectl -n inference get pods -o wide
```

**Diagnostic et cause à confirmer.** Comparer la clé, la valeur, l’effet et l’opérateur. En mode Equal, `cuda` ne correspond pas à `gpu`. Vérifier ensuite affinité et quotas. Une tolérance autorise le placement, elle ne réserve aucune carte.

**Correction et validation.** Aligner la valeur sur `gpu` et conserver la demande `nvidia.com/gpu: 1` avec sélection du pool. Vérifier la tolérance dans la seconde observation puis contrôler la carte réellement visible dans le conteneur.

**Retour arrière.** Retirer la révision du pod de test. Laisser le taint du pool intact.

**Prévention.** Tester les manifestes des équipes et contrôler les droits de réservation à l’admission.

**Réponse orale possible**

> « Un nœud libre ne suffit pas. Je prouve d’abord l’éligibilité, ensuite la réservation, enfin une opération CUDA. Je garde la protection du pool pour les autres équipes. »

</details>

## Q04 Changer de pilote sans perdre le service

**Tour 1.** Une mise à jour impose le redémarrage du pilote. Le service traite huit questions par seconde sur sa seule copie prête.

**Architecture et prérequis.** GPU Operator maître du pilote sur AKS, deux pools successifs ou deux nœuds compatibles, répartiteur et budget de perturbation. Aucun changement de pilote dans cet exercice.

Reproduisez la situation avec `make interview Q=4`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=4</code></summary>

**Première mesure.** Débit utile garanti par les copies qui resteront prêtes, mesuré au profil cible.

```bash
cat labs/07-interview/pdb.yaml
kubectl -n inference get pods,pdb -o wide
kubectl -n gpu-operator get pods -o wide
```

**Diagnostic et cause à confirmer.** Un pod peut rester Pending par manque de capacité. Une nouvelle image peut aussi être incompatible avec le noyau. Dans le modèle, retirer la seule copie laisse zéro réponse par seconde. Un PDB ne couvre ni toutes les pannes ni toutes les mises à jour.

**Correction et validation.** Vérifier sur un nœud de test la compatibilité noyau, runtime et pilote. Préparer une autre copie, la tester à charge cible et transférer progressivement le trafic avant toute maintenance. Vérifier les flux ouverts, les délais et les erreurs avant le nœud suivant.

**Retour arrière.** Stopper le déploiement. Renvoyer le trafic vers la version saine gardée en réserve. Préserver la politique du noyau et de Secure Boot, notamment sur la VM confidentielle.

**Prévention.** Un seul gestionnaire de pilote par pool. Définir les critères d’arrêt et budgéter la capacité temporaire.

**Réponse orale possible**

> « Je ne promets pas zéro coupure sur une seule carte. Avec deux copies tenant chacune le pic, je teste la version candidate et j’arrête au premier signal de régression. Sinon je négocie une fenêtre de maintenance. »

</details>

## Q05 Préparer le GPU avant une pointe

**Tour 1.** Un pic prévu dure 240 secondes. La deuxième copie démarre une fois que KEDA observe la file. Les deux machines existent déjà.

**Architecture et prérequis.** KEDA, KServe et cache d’image du nœud. Le délai de 411 secondes provient du [relevé du lab](../../docs/formation/06-demarrage-a-froid.md). L’avance de huit minutes est fictive.

Reproduisez la situation avec `make interview Q=5`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=5</code></summary>

**Première mesure.** Temps entre la décision et la première réponse dans les délais. Ready n’en donne qu’une borne intermédiaire.

```bash
python3 labs/06-inference/render.py keda --topology two-hosts
# Lecture sur un contexte isolé avec un seul nœud GPU et une seule copie
python3 tests/coldstart.py
```

**Diagnostic et cause à confirmer.** Comparer attente de placement, transfert de l’image, lecture des poids et compilation. 411 secondes après le début du pic signifie 171 secondes après sa fin. Le préchargement d’image ne prépare pas à lui seul le modèle.

**Correction et validation.** Avancer la préparation de 480 secondes dans le scénario. La copie est théoriquement prête 69 secondes avant la pointe. Faire une demande de chauffe puis confirmer la répartition sur les deux copies et les délais sous charge.

**Retour arrière.** Retirer la copie supplémentaire après la pointe si la file est vide et la capacité résiduelle suffisante.

**Prévention.** Collecter plusieurs distributions de démarrage et déclencher en tenant compte du p95 et des coûts.

**Réponse orale possible**

> « Je sépare une machine disponible, un serveur prêt et une réponse utile. La montée réactive arrive trop tard sur cet exemple. Je ne transforme pas un seul relevé en garantie de démarrage. »

</details>

## Q06 Pourquoi deux inventaires concordants cachent-ils une panne ?

**Tour 1.** Deux cartes sont attendues. Kubernetes et DCGM n’en montrent qu’une. L’exporteur visible répond correctement.

**Architecture et prérequis.** Device plugin pour l’inventaire Kubernetes, DCGM Exporter pour les mesures, Prometheus pour la collecte et Grafana pour la lecture. Le vrai cluster T4 utilise une carte par nœud.

Reproduisez la situation avec `make interview Q=6`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=6</code></summary>

**Première mesure.** Couverture des nœuds attendus, âge des échantillons et résultat de la collecte par cible.

```bash
python3 labs/01-observability/signals.py
python3 -B tests/test_astreinte_gpu.py -v
kubectl get nodes -o wide
```

**Diagnostic et cause à confirmer.** Une carte peut disparaître des deux vues si son nœud s’arrête. Le scrape réussi sur A ne prouve rien pour B. Une réduction volontaire du parc produirait aussi cet écart. Vérifier la capacité désirée et les événements Azure.

**Correction et validation.** Dans la simulation, restaurer B dans les deux inventaires. En exploitation, traiter d’abord l’indisponibilité utilisateur, puis contrôler le nœud et le chemin de collecte. Vérifier deux identités distinctes récentes et une requête réussie par copie.

**Retour arrière.** Si la référence est obsolète, revenir à l’inventaire approuvé. Ne masquer aucune alerte matérielle.

**Prévention.** Tester aussi la disparition simultanée et le double comptage après remplacement d’un pod.

**Réponse orale possible**

> « Je compare ce que le système observe à ce qui devrait exister. Une série absente ne vaut jamais zéro. Même deux totaux égaux peuvent cacher des identités différentes. »

</details>

## Q07 Prouver que le bon pod utilise le GPU

**Tour 2.** Le tableau global montre une activité élevée. La copie chat-b ne termine aucune réponse malgré cinq questions qui attendent.

**Architecture et prérequis.** Un GPU réservé par copie. Les compteurs du moteur sont joints à DCGM sur le namespace et le pod. L’exercice suppose une seule application par carte.

Reproduisez la situation avec `make interview Q=7`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=7</code></summary>

**Première mesure.** Progression des tokens du pod visé pendant une demande connue et activité du même UUID.

```bash
python3 labs/01-observability/signals.py
kubectl -n inference get pods -o wide
# Dans le conteneur autorisé, si l’utilitaire est présent
nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv
```

**Diagnostic et cause à confirmer.** Le calcul observé appartient à une autre charge. Un processus peut avoir réservé de la mémoire sans lancer de noyau. Contrôler la visibilité CUDA, le moteur, ses entrées et les labels exportés. Une corrélation seule ne permet pas de trancher.

**Correction et validation.** Comparer une requête adressée directement à la copie avec le trajet normal. Une reprise doit montrer une progression du travail et des réponses à temps. En partage, rattacher aussi le processus à son conteneur.

**Retour arrière.** Rétablir le trajet normal et supprimer uniquement la sonde de test.

**Prévention.** Conserver les identifiants de carte et de pod dans chaque chronologie. Ne pas attribuer toute l’activité d’une carte partagée à chaque locataire.

**Réponse orale possible**

> « La réservation dit qui a obtenu une ressource. J’ai besoin d’un calcul et d’une progression mesurables au même endroit et au même instant pour dire que ce pod s’en sert. »

</details>

## Q08 Le timeout AllReduce vient-il du réseau ?

**Tour 2.** Le rang 0 attend la collective numéro 21. Le rang 1 entre dans cette opération bien plus tard. Le budget d’écart entre les deux entrées est de 500 ms.

**Architecture et prérequis.** DDP, un processus par carte, même ordre d’opérations sur tous les rangs. CPU avec Gloo pour l’expérience locale, NCCL avec les T4 après vérification de la liaison.

Reproduisez la situation avec `make interview Q=8`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=8</code></summary>

**Première mesure.** Temps d’entrée dans la même collective sur chaque rang, puis durée de communication une fois tous présents.

```bash
python3 labs/04-rdma/fabric.py replay
# Option locale explicite, bibliothèque PyTorch CPU
GLOO_SOCKET_IFNAME=lo OMP_NUM_THREADS=1 python3 -m torch.distributed.run --nproc-per-node=2 --rdzv-backend=c10d --rdzv-endpoint=127.0.0.1:0 labs/03-distributed/train.py --slow-rank 1
```

**Diagnostic et cause à confirmer.** L’écart d’entrée simulé de 830 ms suffit à dépasser le délai. Un batch lent, une erreur antérieure ou des collectives dans un ordre différent peuvent immobiliser le groupe. Si tous les rangs entrent à temps, comparer topologie, tailles et transport négocié.

**Correction et validation.** Retirer le retard et rejouer le même batch. L’écart attendu passe à 20 ms dans le modèle. Vérifier la somme finale, la durée de pas et les journaux de tous les rangs. Les 250 ms ajoutées au script CPU constituent une autre expérience.

**Retour arrière.** Relancer sans `--slow-rank`, conserver les valeurs de timeout normales et revenir au dernier checkpoint cohérent.

**Prévention.** Numéroter les collectives, enregistrer les temps relatifs par phase et conserver une référence de bande passante du même réseau.

**Réponse orale possible**

> « Je cherche le premier rang divergent. Un timeout localise celui qui attend, pas forcément celui qui a causé le retard. Je sépare le temps d’arrivée des participants du coût de la collective. »

</details>

## Q09 Les données arrivent-elles trop lentement ?

**Tour 2.** Le débit des pas chute pendant que la carte attend. Un changement de dataset vient d’augmenter le nombre de petits fichiers.

**Architecture et prérequis.** Lecteur, cache local, stockage partagé et boucle d’entraînement. Le modèle additionne lecture et calcul sans recouvrement. Le test disque reste local.

Reproduisez la situation avec `make interview Q=9`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=9</code></summary>

**Première mesure.** Part du pas consacrée à obtenir le prochain batch, puis débit, opérations par seconde et p95 des ouvertures.

```bash
python3 labs/10-storage/storage.py run
python3 labs/10-storage/storage.py run --delay-ms 10 --simulate-interruption
```

**Diagnostic et cause à confirmer.** Un manque de débit séquentiel, trop d’ouvertures, un décodeur CPU saturé ou un partage réseau lent donnent une carte inactive. Ici la lecture prend quatre fois le calcul. Un test local seul ne peut incriminer NFS ou Lustre.

**Correction et validation.** Comparer exemples synthétiques en mémoire et vraie lecture, puis gros fragments et petits fichiers à volume égal. Dans le modèle, la lecture descend de 180 à 18 ms. Confirmer le gain sur les pas complets et la fidélité des exemples.

**Retour arrière.** Désactiver le cache expérimental et repointer sur le dataset immuable. Ne jamais purger les caches système d’une machine partagée.

**Prévention.** Surveiller séparément lecture, décodage et copie vers GPU, et tester les checkpoints concurrents.

**Réponse orale possible**

> « Je ne change pas de carte avant de vérifier ce qu’elle attend. Je compare le même calcul avec des données résidentes, puis j’isole métadonnées et bande passante. »

</details>

## Q10 Manque de mémoire ou fragmentation ?

**Tour 2.** Une demande de 64 Mio échoue dans un allocateur simplifié qui possède encore 96 Mio libres.

**Architecture et prérequis.** Un seul processus et un segment modélisé sans extension possible. Le lab CUDA confronte cette intuition aux statistiques du véritable allocateur.

Reproduisez la situation avec `make interview Q=10`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=10</code></summary>

**Première mesure.** Taille du plus grand bloc réutilisable et octets inactifs fractionnés sur le backend natif, avec pics allocated et reserved.

```bash
python3 labs/02-cuda/memory.py --device cpu
# Dans un processus GPU isolé et après préflight local
python3 labs/02-cuda/memory.py --device cuda --allocator-demo
```

**Diagnostic et cause à confirmer.** Trois blocs non adjacents de 32 Mio ne satisfont pas la demande. Sur CUDA, l’écart reserved moins allocated peut simplement être du cache réutilisable. Vérifier les tenseurs encore référencés, les autres processus et le snapshot.

**Correction et validation.** Stabiliser les formes de batch et comparer à travail constant. Dans la contre-épreuve, un bloc de 64 Mio suffit. Vérifier la baisse des échecs et des découpages inutiles sans détérioration du débit.

**Retour arrière.** Rétablir les formes et paramètres initiaux dans un processus neuf. Aucun réglage global du pilote.

**Prévention.** Archiver les pics par phase et tester une séquence de tailles variables. Ne pas traiter une vraie fuite par un simple empty_cache.

**Réponse orale possible**

> « Je teste séparément la capacité réelle, les références vivantes et la forme des blocs. Le modèle explique la fragmentation possible. Pour l’affirmer sur la carte, je dois voir les statistiques et une contre-épreuve. »

</details>

## Q11 Qui paie les GPU qui restent réservés ?

**Tour 2.** Une équipe n’a besoin que d’une carte. Les réservations relevées sur quatre intervalles d’une heure progressent chaque fois d’une unité.

**Architecture et prérequis.** Pods de plusieurs équipes, quotas, compteurs DCGM, durée facturée des VM. Le cas est indépendant du quota T4 du lab réel.

Reproduisez la situation avec `make interview Q=11`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=11</code></summary>

**Première mesure.** GPU-heures réservées sans propriétaire utile, puis travail terminé par namespace et heures de VM facturées.

```bash
python3 labs/08-finops/finops.py
kubectl get jobs,pods -A -o wide
kubectl get resourcequota -A
```

**Diagnostic et cause à confirmer.** Le modèle donne dix GPU-heures réservées au lieu de quatre. Chercher des workers orphelins, un minimum de réplicas excessif ou un préchauffage volontaire. L’absence de mesures GPU ne prouve aucune inactivité.

**Correction et validation.** Identifier le contrôleur propriétaire et sa politique de fin. Simuler une réservation bornée. Vérifier la disparition des six GPU-heures inexpliquées, le maintien des délais puis la baisse du temps de VM facturé.

**Retour arrière.** Restaurer la capacité minimale approuvée si la file augmente. Suspendre toute récupération si le propriétaire ou le checkpoint est inconnu.

**Prévention.** Budgets par équipe, expiration des essais et vérification de la désallocation effective. Le TTL des Jobs terminés ne tue pas un worker bloqué.

**Réponse orale possible**

> « Je distingue une fuite de tenseurs dans un processus, des pods orphelins et des machines encore allouées. Elles ont des propriétaires et des corrections différents. »

</details>

## Q12 Quels objectifs promettre au chat et aux entraînements ?

**Tour 3.** Le chat répond souvent trop tard. Sur quatre entraînements soumis, un échoue sans checkpoint et deux dépassent le délai pédagogique.

**Architecture et prérequis.** Client d’inférence et ordonnanceur d’entraînement, historique des soumissions, manifeste de checkpoint et test de restauration. `null` indique un échec connu dans cet exercice.

Reproduisez la situation avec `make interview Q=12`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=12</code></summary>

**Première mesure.** Part des réponses dans les délais sur tous les envois et part des jobs éligibles avec checkpoint restaurable en 120 minutes.

```bash
python3 labs/06-inference/replay.py --json
python3 labs/10-storage/storage.py run --simulate-interruption
```

**Diagnostic et cause à confirmer.** Compter uniquement les jobs terminés favorise artificiellement le résultat. Le cas donne 1 sur 4 soit 25 %. Les trois premiers essais de chat sont trop courts pour certifier un SLO mensuel.

**Correction et validation.** Assurer capacité et reprise puis compter 4 sur 4 dans le second jeu. Pour cette cible d’exercice de 75 %, le budget autorise un échec sur quatre. En production négocier par classe, période, taille et échéance.

**Retour arrière.** Versionner les définitions et recalculer en parallèle avant le changement. Conserver les échecs historiques.

**Prévention.** Auditer le dénominateur, séparer annulations prévues et pannes, suivre le budget consommé et tester la reprise réelle.

**Réponse orale possible**

> « L’utilisateur du chat attend une réponse utile. Le chercheur attend un progrès sauvegardé avant l’échéance. Je définis pour chacun une population, un délai et une preuve de réussite, puis un budget d’erreur. »

</details>

## Q13 Basculer entre régions avec une adresse stable

**Tour 3.** La région A cesse de servir. En B la sonde HTTP répond, mais la copie du modèle n’est pas encore prête.

**Architecture et prérequis.** Une façade HTTP globale déjà configurée devant deux origines. La simulation Python utilise uniquement trois ports temporaires sur la boucle locale.

Reproduisez la situation avec `make interview Q=13`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=13</code></summary>

**Première mesure.** Taux de réponses métier valides par région et délai jusqu’à la première nouvelle réponse utile via la même adresse.

```bash
python3 labs/07-interview/failover.py
python3 labs/07-interview/drills.py 13 --answer
```

**Diagnostic et cause à confirmer.** Un HTTP 200 superficiel peut masquer un modèle absent. La politique de décision refuse B tant que la version et la capacité ne sont pas prêtes. Examiner aussi dépendances communes, réplication, quotas et état des sessions.

**Correction et validation.** Vérifier la préparation du modèle puis diriger les nouvelles requêtes vers B. Le test local vérifie A, B, un 503 si toutes les origines échouent, puis le retour vers A. Tester séparément les flux ouverts, les reprises idempotentes et la perte d’état admissible.

**Retour arrière.** Réintégrer A par étapes après une période stable. Garder B tant que le taux d’erreur ou la file de A s’écarte de la référence.

**Prévention.** Configurer la façade avant l’incident. Fixer un RTO de reprise et un RPO de perte de données admissible. Vérifier le comportement réel si toutes les sondes échouent.

**Réponse orale possible**

> « Sans changement DNS pendant la panne suppose une entrée stable déjà déployée. Je bascule les nouvelles demandes et je traite à part les flux interrompus. Le test local ne mesure pas un basculement Azure. »

</details>

## Q14 Le préchauffage mérite-t-il son coût ?

**Tour 3.** Une équipe propose de maintenir une VM supplémentaire huit minutes avant chaque pic. Elle ne sait pas encore combien de retards elle évitera.

**Architecture et prérequis.** Profil de trafic répété avec et sans préchauffage, temps de VM supplémentaire et valeur d’une réponse à temps décidée avec le métier.

Reproduisez la situation avec `make interview Q=14`. Quelle première mesure demanderiez-vous ? Proposez deux hypothèses et une action réversible.

<details>
<summary>Corrigé et contre-épreuve avec <code>make answer Q=14</code></summary>

**Première mesure.** Surcoût incrémental par réponse tardive évitée à charge et qualité identiques.

```bash
python3 labs/08-finops/finops.py
python3 labs/07-interview/drills.py 5 --answer
```

**Diagnostic et cause à confirmer.** Un coût moyen par token peut baisser alors que le coût total monte. Sans retard évité, le seuil est indéfini. Le gain supposé de 16 réponses dans la seconde observation reste à vérifier.

**Correction et validation.** Comparer plusieurs paires de pics semblables. Au tarif horaire P, 8 minutes coûtent 8P/60 et chaque retard évité coûte P/120 pour 16 retards évités. Inclure les faux pics, le stockage et la granularité de facturation avant décision.

**Retour arrière.** Retirer la réservation anticipée si le gain disparaît et garder la capacité minimale nécessaire aux engagements existants.

**Prévention.** Réviser la prédiction de trafic et le seuil de rentabilité par plage horaire. Vérifier que les minutes supplémentaires sont réellement facturées.

**Réponse orale possible**

> « Je propose une expérience limitée. Si le bénéfice attendu par retard évité dépasse le coût marginal et que les objectifs restent tenus, le préchauffage se justifie. Sans tarif ou sans contrefactuel, je fournis une formule. »

</details>
