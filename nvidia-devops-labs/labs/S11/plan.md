# Q14 · Avant le calcul budgétaire
Le client veut une garantie de disponibilité avant de payer une garde de nuit. Hypothèse réfutable, quatre heures allouées par jour à deux GPU permettent de financer les interruptions restantes pour moins cher qu'une garde permanente. Comparer les coûts au seuil de pertes évitables.

- Témoin 4 h/j, alternative 24 h/j. Deux GPU, 30 jours, tarif **fictif** de 30, 35 puis 40 USD par GPU-heure. Un scénario par prix, aucune statistique à en tirer. Hors réseau, disques, licences, taxes et engagements.
- Le calcul de base inclut la chauffe dans les 4 h. Sensibilité séparée, si le client veut 4 h utiles et ajoute 15 minutes facturées par GPU et par jour à la fenêtre planifiée. Ne pas importer la durée de redémarrage d'un cluster comme une constante de modèle.
- Pour chaque prix, seuil d'équilibre en USD/mois, puis en nombre entier d'incidents évitables à 2 000 USD de perte évitable par événement, autre hypothèse fictive. Le seuil entier couvre au moins le surcoût. Prévoir le cas d'une perte évitable nulle.
- Critère, les dimensions monétaires concordent, les bornes se vérifient par multiplication inverse, l'incertitude est explicite. Risque, assimiler une carte allouée à une application prête. Aucun appel de facturation.
