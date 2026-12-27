# Q3 et Q6 · Un nœud GPU accepte-t-il tout Pod autorisé à le rejoindre ?

**Hypothèse réfutable.** Ajouter une tolérance suffit à obtenir un GPU. Réfuter si un candidat peut entrer sans demander de carte ou si une autre condition l’exclut.

**Témoin et variable.** Deux nœuds fictifs, un CPU libre et une T4 libre marquée `sku=gpu:NoSchedule`, CPU et RAM suffisants. Croiser trois booléens (tolérance, affinité obligatoire, limite d’une carte). Comparer deux lignes à un seul changement. Garder mêmes nœuds et taint. Observer les candidats et la demande entière, jamais un placement garanti. Les huit combinaisons sont exhaustives pour ce modèle déterministe. Aucun préchauffage.

**Contrôle complémentaire.** Recalculer le débit utile du client dans les deux archives interactives du 17 novembre 2026 à partir de chaque requête, erreurs incluses. Conserver les fenêtres propres au serveur et au client, vérifier les totaux de `goodput.json`. Les charges et les modèles diffèrent. Comparaison descriptive seulement, pas d’inférence causale ni de p95. Pas de nouveau test GPU.

**Critère.** Huit lignes distinctes et concordance des débits archivés après arrondi au dixième. Données manquantes ou unité invalide → interrompre le calcul. Risque principal, confondre une activité de carte avec la contribution d’un Pod.

**Extension bloquée.** Cluster isolé avec une T4 libre sans partage, namespace, label et accord à confirmer. Comparer les huit Pods séparément, ordre aléatoire sur trois séries. Réserver au plus une carte à la fois, délai de placement 60 s puis arrêt après 90 s au plus. Conserver événements et allocation effective. Séparer la charge CUDA de S01 du simple sommeil de S02. Pas de changement de taint, de rôle ni d’autoscaler.
