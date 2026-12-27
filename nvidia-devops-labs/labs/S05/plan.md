# S05 · Protocole avant le premier essai

**Question.** Peut-on diviser le micro-lot par quatre à la reprise sans changer l’apprentissage ?  
**Hypothèse réfutable.** À lot global de 16 exemples et ordre constants, le poids et la vitesse finale de chaque reprise diffèrent du témoin de moins de 10⁻¹², avec 12 mises à jour et 192 exemples vus exactement une fois.  
**Témoin et variable.** A entraîne jusqu’au bout avec 16 exemples à la fois. B s’arrête après le septième pas, recharge le dernier état validé au sixième puis repart à 16. C rejoue la même panne et repart à 4 avec accumulation. Comparer A/B pour la reprise, B/C pour le micro-lot. Le pas 7 perdu est retravaillé et compté séparément.  
**Constantes.** Python standard, régression linéaire CPU sur données artificielles, ordre déterministe par graine, même règle de mise à jour et même perte. Un échauffement séparé puis trois triplets appariés par graines différentes. Les temps couvrent le calcul du pas, hors sauvegarde et chargement qui ont leurs propres compteurs.  
**Risque.** Fichier incomplet, divergence silencieuse, confusion avec la VRAM. Écriture exclusive en espace temporaire privé et contrôle avant reprise. Aucun modèle réel ni donnée client.  
**Critère.** Comparer le poids, la vitesse et le curseur, compter explicitement le travail refait. Conserver toute divergence, rejeter un état incomplet. Le nombre d’exemples simultanés décrit la charge, sans mesurer la mémoire GPU. Le profil PyTorch reste une campagne distincte.
