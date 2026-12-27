# Q4 · Une version de pilote peut-elle passer à la vague suivante ?

**Hypothèse réfutable.** Un calcul CUDA réussi suffit à autoriser la généralisation. Contrôle fictif sur deux cartes avec une version stable de référence, une seule candidate et une plateforme à propriétaire unique. Faire varier un signal à la fois dans trois fenêtres de 100 demandes après une chauffe exclue de 20 demandes par fenêtre. Cas construits, aucune statistique issue de GPU réels. Tester séparément l’absence de repli et les données manquantes.

**Seuils de l’exercice.** Avant essai, la capacité restante doit soutenir 120 % de la demande de pointe et un retour éprouvé doit exister. Stop si propriétaire ambigu, pilote ou greffon indisponible, test CUDA faux, nouvelle erreur Xid, échec applicatif, moins de 95 réponses sur 100 dans les limites de 5 s et 30 s, ou baisse au-delà de 2 points par rapport à la référence. Exiger trois fenêtres de même taille. Écarter toute valeur incomplète. Aucun p95 calculé.

**Critère.** Les tests doivent laisser passer le témoin sain et retenir chaque variante défectueuse. Un plan Terraform local sans fournisseur et sans changement d’hôte expose seulement une intention de capacité. Risque, confondre sa validation avec celle d’Azure.

**Extension bloquée.** Une campagne réelle requerrait accord explicite, gestionnaire identifié, pilote cible supporté, nœud isolé, capacité de repli financée, horloge de maintenance et chemin de restauration répété. Aucun redémarrage, éviction ou modification du cluster dans cet exercice.
