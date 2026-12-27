# Conduire la simulation sans donner les réponses

[Scénarios et relances](../../entretiens/cas.csv) · [Grille](../../entretiens/grille.csv) · [Contrat Q11](../../entretiens/exercice.py) · [Solution Python](solution.py)

**Avant.** Choisir une ligne à la fois. Ne fournir que la question A en anglais. La variante B reste cachée jusqu’au deuxième passage. Ne présumer aucune compétence sur la foi du CV. Chronométrer 45, 45 puis 30 minutes. Ne fournir aucune réponse type avant une tentative personnelle.

**Pendant.** Reprendre la dernière affirmation précise du candidat. S’il demande une mesure, demander ce qu’il s’attend à voir puis donner le premier fait compatible du CSV. S’il propose une modification, demander le risque, un critère d’arrêt et la preuve de rétablissement. S’il conclut trop vite, demander quel résultat invaliderait sa conclusion. Attendre la réponse entre chaque étape. N’inventer aucune donnée manquante. La relance locale du script reste une approximation par mots-clés. En entretien accompagné, privilégier la logique exprimée.

## Points de contrôle et formulations B2 après tentative

Ces formulations ouvrent une réponse. Demander ensuite à la personne d’ajouter une preuve issue de son propre essai, une limite et la décision client.

| Cas | Point à vérifier dans le raisonnement | Formulation possible |
|---|---|---|
| Q1 | Séparer admission, placement et utilisation. Une installation d’image peut retenir une réservation. | “I would compare admission, scheduling and first work timestamps before buying capacity.” |
| Q2 | État, optimiseur, pas, graine et ordre des données. Reprendre le dernier ensemble cohérent, comparer le pas suivant. | “I would restore the last complete checkpoint and verify the next update against a reference.” |
| Q3 | Tester tolérance, affinité et ressource étendue ensemble. Un accès permis ne force pas un placement. | “I would test each scheduling rule on an isolated workload and inspect the event that explains the decision.” |
| Q4 | Un gestionnaire du pilote, petit groupe témoin, capacité de repli, checkpoint du batch, contrôle client. | “I would stop the rollout if the canary missed our service target, even if the device check passed.” |
| Q5 | Mesurer capacité, chargement, premier texte et coût du préchauffage séparément. | “I would first measure which step consumes most of the startup time.” |
| Q6 | Chercher la disparition de séries et tester chaque copie directement puis par la passerelle. | “I would check the telemetry path and the user path independently.” |
| Q7 | Voir [S01](../S01/README.md). Exiger le contrôle du bon processus et un résultat terminé. | “I would match the device to the process and check completed work during a controlled request.” |
| Q8 | Comparer le dernier pas de chaque rang avant de suspecter le réseau, puis isoler le transport. | “I would confirm that both ranks actually entered the same collective.” |
| Q9 | Comparer lecture seule, préparation et total, à état de cache et taille constants. | “I would time reading and decoding separately and repeat the test with a local copy.” |
| Q10 | Inventaire total, libre, réservé, alloué. Une différence seule ne prouve pas une fragmentation. | “I would compare the same memory counters before and after the process starts.” |
| Q11 | Toutes les tentatives au numérateur, succès distincts au dénominateur, facture à rapprocher séparément. | “Retries consume time even when they produce no new delivery.” |
| Q12 | Deux populations et deux échéances. Inclure les échecs. | “For chat, I would measure first text and completion. For batch, I would track delivery by the deadline.” |
| Q13 | Sonde du modèle, origine de secours prête, gestion des flux partiels, déduplication et contrôle métier. | “I would test a new request and an interrupted stream before accepting the failover design.” |
| Q14 | Heures par carte, hypothèse de prix, perte réellement évitée et révision du plan. | “I would pay for extra warm capacity only if the expected loss avoided justified the premium.” |

## Revue du cas llm-d de S12 après la réponse personnelle

Laisse le candidat préciser ce que le client veut améliorer. S’il ne demande que les moyennes, propose cette relance : “What should I tell users who had to wait the longest?” S’il attribue le changement au routeur, demande “What else changed between the two runs?” S’il veut annuler toute expérience, demande “How could we learn more without moving all customer traffic?”

Reviens au [dossier du 23 décembre](../../../docs/formation/tp-llmd-2t4.md). Une série de 240 demandes part vers la passerelle, puis une autre de 240 part en direct. Avec le direct comme référence, la médiane diminue de 107 ms, soit environ 46 %. Le p95 augmente de 1 113 ms, de 816 à 1 929 ms. Environ 5 % des observations dépassent le p95, ce qui en fait une indication des longues attentes. Pour vérifier le seuil de 5 s, le comptage des demandes donne une seule violation par la passerelle et aucune en direct.

**Exemple pour la direction.** “Typical users saw the first words sooner, but some users waited longer. I recommend a limited rollout with a clear stop condition before we expand it.”

**Exemple pour l’équipe.** “We ran the gateway first. Cache state or start-up effects may have influenced the comparison. I would alternate the two routes under the same load, record first-token and completion times, and agree on a rollback rule before the next run.”

**Décision à discuter.** Conserver la route de référence pour le trafic sensible. Pour isoler l’effet du choix du réplica, garder ensuite la même passerelle, le même modèle et les mêmes entrées et faire varier seulement la politique de routage. Séparer la chauffe, répéter dans un ordre alterné et compter aussi les échecs. En cas de retour en arrière, refaire passer une demande par la route rétablie. L’expérience du 23 compare deux chemins complets. Elle n’isole pas le coût de llm-d.

## Épreuve de code

Dans [solution.py](solution.py), un identifiant répété peut consommer plusieurs créneaux. Sur l’exemple du candidat, 900 + 1 800 + 900 + 1 800 donnent 5 400 secondes GPU et une seule livraison, soit 1,5 GPU-h par job réussi. Les statuts d’échec et d’annulation restent facturables dans l’hypothèse de l’exercice. La fonction refuse les nombres non finis, les booléens et les états inattendus. Sans succès, le ratio est indéfini et vaut None. Elle prend un temps proportionnel au nombre de lignes et garde un ensemble d’identifiants livrés. En production, vérifier aussi les doublons d’ingestion avec un identifiant de tentative et contrôler la période de facturation.

**Variante.** Deux succès distincts, un échec long, un identifiant dont les espaces changent, puis une seconde journée sans succès. Faire écrire les assertions avant l’implémentation.

## Diagnostic et restitution

Pour les doublons après bascule, vérifier les identifiants de demande et les effets métier. Déterminer si deux réponses correspondent à deux débits, à une relance ou à un seul événement compté deux fois. Immédiatement borner les relances risquées. Durable : enregistrer la clé d’idempotence et le résultat métier avec l’opération dans un magasin cohérent. Prévention : couper le flux après validation métier puis réessayer et compter les effets. Mesurer aussi la latence ajoutée et la disponibilité du magasin. À 100 GPU, valider par domaine. À 1 000, injecter les défaillances en environnement isolé en limitant le rayon de panne. Ne rien promettre sur la seule maquette.

**Rappels.** J+1, comparer les populations et les fenêtres. J+7, reformuler l’objection, demander un fait discriminant et dire quel seuil changerait la décision. J+21, annoncer d’abord la limite qui peut invalider le bénéfice économique ou l’engagement contractuel.

**Fin de round.** Corriger en français en citant l’extrait observé. Pour chacun des quatre critères, attribuer 1 sur preuve ou 0 si l’essai réalisé n’apporte pas la preuve. Noter à part l’anglais, à raison de deux points par dimension. Demander une reformulation en anglais B2, une seule fois sans le texte sous les yeux. Dans le suivi, consigner le motif perdu et la variante à reprendre. Un résultat sous 3/4 ou une aide nécessite un nouveau cas autonome. Si le candidat n’a rien tenté, laisser « non évaluée ».
