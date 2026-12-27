# Q1 et Q5 · Qui fait patienter la troisième tâche ?

**Hypothèse réfutable.** Augmenter le quota de deux à trois raccourcit le temps avant le début de la troisième tâche sur deux GPU. Mesurer aussi la position du délai dans la chaîne.

**Modèle contrôlé.** Trois arrivées simultanées A, B, C, FIFO sans emprunt ni préemption. Toutes les tâches demandent une carte. Deux T4 déjà allumées avec les mêmes labels. Chaque tâche prend 15 s de préparation puis 45 s de calcul fictif, temps de contrôle nul. Seul le plafond logique change (1, 2, 3). Le plafond 2 sert de témoin. Relever arrivée, admission, début, fin, GPU-secondes allouées, utiles et disponibles. Modèle exact, aucun tirage ni échauffement. Tarif fictif de 1 USD par GPU-heure de disponibilité jusqu’au dernier départ. Aucune facture.

**Rejeu séparé.** Extraire la chronologie AKS du 27 décembre 2026. Vérifier deux nœuds distincts et les séquences du pilote applicatif, deux appels directs par Pod, même modèle et même taille de sortie. Opposer premier et second appels sans les mêler. Conserver les deux paires, aucun p95. Le premier appel suit déjà le démarrage du modèle. La durée du téléchargement seul ne se déduit pas de Ready.

**Critère.** Une seule tâche par carte à chaque instant, quota respecté, chaque délai explicable et comparaison reproductible. Échec si chronologie absente ou inversée. Risque, additionner deux phases simultanées ou prétendre mesurer Kueue avec des archives AKS sans Kueue.

**Extension bloquée.** Sur deux T4 autorisées et sans autoscaling, prévoir trois séries par plafond avec files existantes et capacité vérifiée. Valider hors fenêtre une petite charge et précharger l’image pour l’essai de file. Traiter un démarrage à froid dans une campagne séparée. Budget, files et vidage des Jobs suspendus par un opérateur requis avant toute soumission.
