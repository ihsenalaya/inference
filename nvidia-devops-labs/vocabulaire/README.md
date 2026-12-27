# Vocabulaire anglais pour parler du lab

[Parcours](../PARCOURS.md) · [Cartes CSV](cartes.csv)

Importer en UTF-8 avec le séparateur point-virgule. Masquer le verso et dire une phrase avant de vérifier. Revoir les cartes aux trois dates de la semaine.

### S01 · allocation

Ressource accordée au conteneur

À distinguer de : Utilization mesure l’activité

Observation : Une unité nvidia.com/gpu dans les limites

*I checked which device the container was allocated.*

### S01 · device plugin

Composant qui annonce des périphériques au kubelet

À distinguer de : Le pilote commande la carte

Observation : Une unité allocatable sur le nœud

*The device plugin advertises a GPU to the kubelet.*

### S01 · driver

Logiciel du système qui dialogue avec la carte

À distinguer de : Runtime désigne ici les fonctions utilisées par l’application

Observation : driver_version dans la sortie NVIDIA

*I checked the host driver before changing the image.*

### S01 · device UUID

Identifiant d’une carte physique

À distinguer de : L’index local peut être renuméroté

Observation : Même UUID sur les trois phases

*I matched the device UUID across samples.*

### S01 · process ID

Numéro local d’un processus

À distinguer de : Un UID Kubernetes désigne un objet

Observation : Deux numéros peuvent différer entre hôte et Pod

*Which PID namespace are we looking at?*

### S01 · warm-up

Travail préalable à la mesure

À distinguer de : Le démarrage à froid inclut aussi l’initialisation

Observation : Trois opérations écartées

*I excluded the warm-up from the timing.*

### S01 · synchronization

Attente de la fin des opérations déjà lancées

À distinguer de : Enqueue signifie déposer dans une file

Observation : Horloge arrêtée après synchronize

*I waited for the GPU to finish before stopping the timer.*

### S01 · throughput

Quantité de travail terminée par unité de temps

À distinguer de : Latency suit la durée d’une opération

Observation : Multiplications terminées par seconde

*We measured throughput during the active phase.*

### S02 · taint

Marque qui écarte certains Pods

À distinguer de : Un label décrit le nœud

Observation : sku=gpu:NoSchedule

*This taint keeps unrelated jobs off the GPU pool.*

### S02 · toleration

Permission de franchir un taint compatible

À distinguer de : Une affinité exige ou préfère une cible

Observation : spec.tolerations

*Which taint does this pod tolerate?*

### S02 · node affinity

Règle portant sur les labels du nœud

À distinguer de : Pod affinity rapproche des Pods

Observation : workload In inference

*We require node affinity for this workload.*

### S02 · allocatable

Quantité annoncée pour les Pods

À distinguer de : La capacité libre tient compte des demandes déjà placées

Observation : Une T4 déjà réservée figure encore dans allocatable

*Allocatable capacity includes the devices already assigned.*

### S02 · device plugin

Composant qui annonce les cartes au kubelet et aide à les attribuer

À distinguer de : Le pilote communique avec le matériel

Observation : nvidia.com/gpu dans le statut du nœud

*Is the device plugin reporting healthy GPUs?*

### S02 · scrape interval

Temps entre deux collectes Prometheus

À distinguer de : La fenêtre de calcul peut contenir plusieurs collectes

Observation : 15 s dans les valeurs GitOps

*A brief spike may fall between two scrapes.*

### S02 · goodput

Débit utile qui respecte les critères du service

À distinguer de : Le débit brut inclut aussi les réponses trop lentes

Observation : Tokens à temps divisés par les secondes du test

*Our goodput fell while raw throughput stayed flat.*

### S03 · admission

Autorisation donnée à une charge par la file

À distinguer de : Le placement choisit un nœud

Observation : Condition Admitted de Workload

*The job is still waiting for admission.*

### S03 · nominal quota

Volume de ressources accordé à une file

À distinguer de : La capacité physique dépend des nœuds disponibles

Observation : Deux unités GPU dans une ClusterQueue

*Does the queue have enough nominal quota?*

### S03 · backlog

Travail accumulé en attente

À distinguer de : Le débit compte les sorties par seconde

Observation : Trois tâches soumises et deux en cours

*How quickly can we clear the backlog?*

### S03 · scale-up

Ajout de capacité

À distinguer de : La création de Pods change le nombre de répliques

Observation : Une troisième machine devient prête

*We need to separate scale-up time from model loading.*

### S03 · cold start

Démarrage sans certains éléments déjà prêts

À distinguer de : Un appel à chaud réutilise le service initialisé

Observation : Premier démarrage d’un serveur de modèle

*A cold start can outlast the traffic spike.*

### S03 · readiness

État autorisant le service de trafic selon la sonde

À distinguer de : Liveness vérifie si le processus doit redémarrer

Observation : Condition Ready du Pod

*Does the readiness probe exercise the model?*

### S03 · time to first token

Durée avant la première unité générée

À distinguer de : Le premier fragment reçu inclut le transport et peut contenir plusieurs tokens

Observation : ttft_s est ici le délai du premier texte côté client

*We measured time to first text at the client.*

### S04 · driver

Pilote qui permet au système de dialoguer avec la carte

À distinguer de : Le runtime CUDA est utilisé par le programme

Observation : 580.95.05 dans les valeurs du dépôt

*Who owns the driver on these nodes?*

### S04 · kernel module

Code chargé dans le noyau Linux

À distinguer de : Un noyau CUDA est une fonction sur GPU

Observation : Module nvidia dans lsmod

*Does the module load on the new kernel?*

### S04 · canary

Cible limitée utilisée pour vérifier un changement

À distinguer de : Un déploiement progressif étend ensuite le périmètre

Observation : Un nœud isolé sur une version candidate

*We will start with one canary node.*

### S04 · blast radius

Étendue des conséquences possibles

À distinguer de : La probabilité décrit la fréquence du risque

Observation : Un seul domaine de panne exposé

*How can we limit the blast radius?*

### S04 · drain

Évacuation contrôlée de charges sur un nœud

À distinguer de : Cordon empêche de nouveaux placements ordinaires

Observation : Réplicas replacés ailleurs

*Can we drain this node without dropping requests?*

### S04 · rollback

Retour à une configuration éprouvée

À distinguer de : Une correction en avant apporte une autre version

Observation : Restauration de l’image témoin

*We must rehearse the rollback before the change.*

### S04 · headroom

Réserve de capacité au-dessus du besoin

À distinguer de : La capacité totale inclut aussi la charge utile

Observation : 6 req/s disponibles pour une pointe à 5

*We need more headroom during the upgrade.*

### S04 · checkpoint

État sauvegardé pour reprendre le calcul

À distinguer de : Une image de conteneur conserve le logiciel

Observation : Étape et optimiseur enregistrés

*When did you last restore a checkpoint?*

### S05 · checkpoint

État durable permettant de repartir après un arrêt

À distinguer de : Un export pour l’inférence peut ne contenir que les poids

Observation : step, weight et velocity dans saved

*Which checkpoint can we restore safely?*

### S05 · optimizer state

Mémoire de la règle de mise à jour des poids

À distinguer de : Les poids seuls décrivent ce que le modèle prédit

Observation : velocity mémorise une partie du gradient précédent

*We restored the optimizer state before the next update.*

### S05 · micro-batch

Nombre d’exemples traités simultanément sur un rang

À distinguer de : Le lot global couvre toute une mise à jour

Observation : micro vaut 4 ou 16 dans trace

*Can we fit a smaller micro-batch on this card?*

### S05 · gradient accumulation

Somme des contributions de plusieurs calculs avant la mise à jour

À distinguer de : Une nouvelle mise à jour par morceau change la trajectoire

Observation : Comparer le nombre de curseurs validés

*We accumulate gradients over four passes.*

### S05 · allocated memory

Mémoire que PyTorch impute aux tenseurs actifs

À distinguer de : La réservation comprend aussi le cache

Observation : allocated_B dans le rapport CUDA

*Allocated memory grows with each step.*

### S05 · reserved memory

Mémoire gérée par l’allocateur PyTorch

À distinguer de : La mémoire libre vue par le pilote a une autre portée

Observation : reserved_B et peak_B expriment deux notions distinctes

*How much memory is held by the allocator?*

### S05 · fragmentation

Espace libre réparti en blocs difficiles à réutiliser

À distinguer de : Une fuite retient des objets qui devraient être libérés

Observation : inactive_split_B avec l’allocateur natif donne un indice

*We need an allocation trace to confirm fragmentation.*

### S05 · recovery point objective

Perte de travail maximale que le client accepte

À distinguer de : Le RTO concerne la durée de reprise

Observation : Écart entre le dernier pas et le dernier état disponible

*How many minutes of training can we afford to lose?*

### S06 · rank

Numéro d’un processus dans son groupe

À distinguer de : Le rang local se rapporte à une seule machine

Observation : Les deux machines peuvent avoir local_rank égal à zéro

*Which rank entered the collective first?*

### S06 · world size

Nombre de processus attendus

À distinguer de : Le nombre de machines peut être différent

Observation : world vaut deux dans l’archive

*Both workers must agree on the world size.*

### S06 · collective

Opération coordonnée entre tous les membres du groupe

À distinguer de : Un échange point à point peut concerner un seul couple

Observation : Comparer ordre et taille pour chaque rang

*Every rank must call the same collective.*

### S06 · AllReduce

Réduction dont tous les participants reçoivent le résultat

À distinguer de : Reduce remet le total au seul destinataire choisi

Observation : Comparer les sorties des deux rangs

*Each GPU receives the reduced tensor.*

### S06 · bootstrap

Étape où les processus se découvrent pour établir le groupe

À distinguer de : Le chemin de données transporte ensuite les messages

Observation : Le rang zéro fournit le point de rendez-vous

*Bootstrap succeeded before the first transfer.*

### S06 · network interface

Point de connexion réseau visible par le processus

À distinguer de : Un protocole décrit la communication sur ce chemin

Observation : Comparer le nom demandé au nom visible dans le Pod

*Which network interface did this worker select?*

### S06 · straggler

Participant qui retarde les autres

À distinguer de : Un rang qui attend peut avoir terminé son propre calcul

Observation : Comparer les instants d’entrée par étape

*One slow worker can delay the whole group.*

### S06 · logical bandwidth

Volume utile divisé par la durée de l’opération

À distinguer de : La bande passante physique compte les octets réels sur le lien

Observation : block_B divisé par des nanosecondes donne des Go/s

*Logical bandwidth depends on message size.*

### S07 · read latency

Temps de lecture d’une demande selon une frontière définie

À distinguer de : Le temps du lot comprend aussi la préparation

Observation : lecture_ms couvre ouverture, lecture et fermeture

*Where does your read latency measurement start?*

### S07 · page cache

Copies de données conservées en mémoire par le système

À distinguer de : Un cache applicatif est piloté par le programme

Observation : Une relecture peut éviter la lecture physique

*The page cache can hide storage latency.*

### S07 · queue depth

Nombre de demandes simultanément en attente ou en vol selon le compteur

À distinguer de : La durée d’attente se mesure en temps

Observation : Relever la file du périphérique pendant le ralentissement

*Did the queue depth increase during the incident?*

### S07 · throughput

Volume de données ou de lots traité par unité de temps

À distinguer de : Une latence est attachée à une opération

Observation : Diviser les octets lus par la durée de la fenêtre

*What throughput do we need per worker?*

### S07 · prefetch

Préparation du prochain lot pendant le calcul courant

À distinguer de : Le cache réutilise une donnée déjà chargée

Observation : Comparer le temps d’attente du consommateur avec un lot en avance

*Prefetching can reduce idle time.*

### S07 · wall-clock time

Durée perçue entre deux événements

À distinguer de : Le temps CPU exclut le sommeil du thread

Observation : lot_ms et cpu_ms peuvent diverger

*The wall-clock time includes waiting.*

### S07 · server latency

Temps passé côté service de stockage

À distinguer de : Le délai de bout en bout inclut d’autres éléments

Observation : Confronter SuccessServerLatency et SuccessE2ELatency

*The server latency stayed low.*

### S07 · throttling

Ralentissement imposé quand une limite est atteinte

À distinguer de : Une saturation matérielle a une autre cause

Observation : Vérifier la progression de nr_throttled dans cpu.stat

*Did CPU throttling delay the next batch?*

### S08 · attempt

Une exécution, réussie ou échouée

À distinguer de : Un job peut avoir plusieurs tentatives

Observation : Deux segments avec le même job

*Count every attempt, including the failed ones.*

### S08 · retry

Nouvelle tentative après un échec

À distinguer de : Une reprise depuis un checkpoint peut éviter de tout refaire

Observation : Le même job réapparaît avec un nouveau segment

*How many retries did we allow?*

### S08 · allocated time

Durée pendant laquelle la capacité est allouée

À distinguer de : Un GPU alloué peut rester inactif

Observation : Somme des durées du parc

*We still pay for allocated capacity.*

### S08 · idle time

Temps sans calcul observé

À distinguer de : Un créneau sans job et une pause dans un job diffèrent

Observation : Durée réservée moins secondes actives

*Idle time increased after the rollout.*

### S08 · orphan process

Processus qui n'a plus de propriétaire métier identifié

À distinguer de : Un PID résiduel demande une vérification

Observation : Un PID est visible après la fin du dernier job

*Can we link this process to a live workload?*

### S08 · billing meter

Unité de consommation suivie par le fournisseur

À distinguer de : Le prix par unité est une information distincte

Observation : Heures de la référence de VM dans un export

*Check the billing meter before estimating savings.*

### S08 · unit cost

Coût par résultat utile

À distinguer de : Le coût total dépend aussi du volume

Observation : GPU-heures par job distinct livré

*Our unit cost went up while output stayed flat.*

### S09 · service level indicator

Mesure du service observé

À distinguer de : Un objectif fixe le niveau attendu

Observation : Fraction des demandes terminées à temps

*Our indicator includes failed requests.*

### S09 · service level objective

Cible quantifiée sur une population et une fenêtre

À distinguer de : Un SLA peut ajouter des conséquences contractuelles

Observation : 95 % à l'heure sur une fenêtre

*Which objective protects the user experience?*

### S09 · time to first token

Durée entre envoi et premier jeton reçu

À distinguer de : La durée totale inclut aussi la suite

Observation : Champ ttft en secondes

*We measure time to first token at the client.*

### S09 · deadline

Échéance pour remettre le résultat

À distinguer de : Un timeout arrête une attente

Observation : Fin attendue au plus tard 18 s après soumission

*The batch missed its deadline.*

### S09 · tardiness

Retard positif au-delà de l'échéance

À distinguer de : Le temps en file précède le début du travail

Observation : Une fin à 20 s pour un budget de 18 s donne 2 s

*What is the worst batch tardiness?*

### S09 · goodput

Résultats conformes par unité de temps

À distinguer de : Le débit brut inclut les résultats tardifs

Observation : Nombre à temps divisé par la fenêtre en secondes

*Higher throughput may come with lower goodput.*

### S09 · head-of-line blocking

Attente derrière une tâche longue en tête de file

À distinguer de : La saturation du GPU est un signal différent

Observation : Un chat court attend derrière un batch

*Could head-of-line blocking explain this delay?*

### S10 · origin

Service régional cible du routeur

À distinguer de : Le nom public désigne le point d'entrée

Observation : A et B répondent à deux ports distincts

*Each origin serves the same model version.*

### S10 · health probe

Requête périodique pour observer l'état d'une origine

À distinguer de : Une vraie demande traverse davantage de composants

Observation : GET /ready/model-v1

*What exactly does this probe check?*

### S10 · readiness

Aptitude à accepter le travail attendu

À distinguer de : La liveness décrit un processus encore vivant

Observation : HTTP 503 avant chargement

*Readiness must include the model.*

### S10 · failover

Transfert des nouvelles demandes vers un secours

À distinguer de : Le failback indique le retour au primaire

Observation : La demande suivante arrive sur B

*We measured failover from the client side.*

### S10 · in-flight request

Requête commencée dont le résultat est incomplet

À distinguer de : Le prochain appel peut emprunter une autre route

Observation : Trois octets sur les sept annoncés

*How do we handle in-flight requests?*

### S10 · idempotency key

Clé stable qui identifie une même intention métier lors des reprises

À distinguer de : Un identifiant de tentative change à chaque essai

Observation : Deux appels utilisent req-1

*Reuse the idempotency key when retrying.*

### S10 · recovery time objective

Délai de reprise maximal visé

À distinguer de : Le délai mesuré est une observation

Observation : Budget convenu avant le test

*Can the backup meet our recovery time objective?*

### S11 · warm capacity

Capacité prête à traiter une demande

À distinguer de : Une VM allouée peut encore charger son modèle

Observation : Une demande témoin aboutit

*How much warm capacity do we need at night?*

### S11 · cold start

Délai avant de pouvoir servir sans capacité déjà prête

À distinguer de : Le temps au premier jeton concerne une demande particulière

Observation : Chargement du modèle après création du Pod

*We included cold starts in our estimate.*

### S11 · GPU-hour

Une carte allouée pendant une heure

À distinguer de : Le pourcentage de calcul décrit une autre dimension

Observation : Deux cartes pendant trente minutes

*We pay for GPU-hours even at low traffic.*

### S11 · break-even point

Niveau auquel deux options ont le même coût total

À distinguer de : Un plafond budgétaire est une contrainte distincte

Observation : Perte évitable égale au surcoût

*What is our break-even point?*

### S11 · avoidable loss

Part d'une perte qu'une option peut empêcher

À distinguer de : La perte totale peut inclure des pannes communes

Observation : Seule une partie du manque à gagner disparaît

*Only count the loss we can actually avoid.*

### S11 · sensitivity analysis

Calcul répété en faisant varier une hypothèse

À distinguer de : Une analyse de sensibilité ne donne pas une probabilité

Observation : Trois hypothèses de prix horaire

*The sensitivity analysis covers three price points.*

### S11 · trade-off

Choix entre des avantages et des contraintes

À distinguer de : Un risque décrit un résultat incertain

Observation : Délai réduit contre coût fixe plus élevé

*The trade-off is faster recovery at a higher fixed cost.*

### S12 · assumption

Point tenu pour vrai provisoirement

À distinguer de : Evidence est une preuve

Observation : Tarif fictif de S11

*Our estimate depends on one assumption.*

### S12 · trade-off

Choix entre avantages et coûts

À distinguer de : Une contrainte fixe une limite

Observation : Délai et facture

*The trade-off is between response time and idle capacity.*

### S12 · outcome

Effet concret pour le client

À distinguer de : Output est ce que le système produit

Observation : Réponse à temps

*Which outcome matters most to your users?*

### S12 · scope

Périmètre couvert par le test

À distinguer de : Scale décrit la taille

Observation : Deux cartes dans une région

*The pilot has a limited scope.*

### S12 · fallback

Solution de secours

À distinguer de : Rollback rétablit une version antérieure

Observation : Seconde origine du test local

*We need a fallback if the model fails to load.*

### S12 · acceptance criteria

Conditions mesurables pour accepter une solution

À distinguer de : Une moyenne reste une observation

Observation : Seuil et fenêtre convenus

*Can we agree on the acceptance criteria first?*

### S12 · evidence

Éléments observables qui étayent un propos

À distinguer de : Opinion est un jugement

Observation : Ligne datée dans le rapport

*The available evidence supports a small pilot.*

### S12 · accountability

Responsabilité du résultat

À distinguer de : Execution désigne la réalisation de l’action

Observation : Responsable identifié dans la décision

*Who is accountable for the final decision?*
