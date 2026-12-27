# Q11 · Plan avant calcul
Deux fenêtres fictives de 24 h UTC, mêmes deux livraisons, deux GPU au maximum. Le client voit son coût doubler. **Hypothèse** à réfuter par décomposition, les relances occupent à elles seules toute la capacité supplémentaire. Témoin A, incident B, contrefactuel C qui enlève les tentatives en échec mais garde les machines allouées. Distinguer une observation de plusieurs facteurs A/B de l'expérience isolée B/C.

- Source [intervalles.csv](../../../labs/S08/intervalles.csv). Un segment exclusif sur une carte, intervalles semi-ouverts en secondes de la journée. Le temps alloué au fournisseur est la somme de tous les segments. Aucun trou interne supposé facturable. Activité et processus sont fictifs.
- Tarif constant de 10 USD/GPU-h **inventé** pour l'exercice. Aucune taxe ou remise. Chaque segment vaut une observation, aucune chauffe ni répétition statistique pour ce calcul exact.
- Réussite si le bilan des heures ferme dans les deux fenêtres, l'alerte se déclenche au seuil défini et le contrefactuel isole l'effet demandé. Rejeter chevauchement, temps impossible et identifiant en double.
- Risque principal, confondre réservation Kubernetes, travail utile et facture Azure. Lecture locale uniquement.
