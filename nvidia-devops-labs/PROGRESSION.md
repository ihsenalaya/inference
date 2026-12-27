# Progression personnelle et état du laboratoire

[Accueil](README.md) · [Questions et preuves](PARCOURS.md) · [Grille exportable](entretiens/grille.csv)

**Prochaine action.** S01, Q7. Suis [les quatre phases du premier Pod](cas-aks.html#cuda), lis [le calcul expliqué](labs/S01/README.md) puis interprète [les mesures du deuxième Pod sur papier](labs/S01/preuves.md). Note ton raisonnement avant de lire l’avis du formateur. Pour une simulation sans aide, ouvre directement les [entretiens](entretiens/README.md). Les mesures déjà effectuées ne donnent aucun point au candidat.

La [campagne sur T4](labs/S01/materiel.md) a déjà eu lieu. Pour le travail local, `python lab.py plan --lab S01` décrit le protocole et `python lab.py run --lab S01` produit une simulation distincte, sous un nouvel identifiant.

## Calendrier prévisionnel

Départ retenu le 27 décembre 2026, date locale de création. Chaque ligne représente huit heures. Les dates de révision se comptent depuis le début de la séance. Si la première tentative change de date, afficher les échéances recalées avec `python calendrier.py 2027-01-04` en remplaçant la date. Reporter les dates utiles sans effacer les essais antérieurs. Répondre aux trois rappels de fin de cahier à J+1, J+7 et J+21.

| Lab | Début | J+1 | J+7 | J+21 | Travail du formateur | Reste à prouver |
|---|---|---|---|---|---|---|
| [S01](labs/S01/README.md) | 2026-12-27 | 2026-12-28 | 2027-01-03 | 2027-01-17 | Trace synthétique et trois lancements sur une T4 | Interprétation et rapprochement avec les PID hôte |
| [S02](labs/S02/README.md) | 2027-01-03 | 2027-01-04 | 2027-01-10 | 2027-01-24 | Huit placements calculés et deux archives T4 | Comparer les événements réels et DCGM |
| [S03](labs/S03/README.md) | 2027-01-10 | 2027-01-11 | 2027-01-17 | 2027-01-31 | File simulée, quatre appels archivés et démarrage AKS observé | Rejouer les Jobs sur un lab Kueue |
| [S04](labs/S04/README.md) | 2027-01-17 | 2027-01-18 | 2027-01-24 | 2027-02-07 | Étude de mise à jour et plans Terraform locaux | Valider un pilote témoin sur parc autorisé |
| [S05](labs/S05/README.md) | 2027-01-24 | 2027-01-25 | 2027-01-31 | 2027-02-14 | Reprise et profil PyTorch CPU | Profiler CUDA et vérifier le cas 16/12 |
| [S06](labs/S06/README.md) | 2027-01-31 | 2027-02-01 | 2027-02-07 | 2027-02-21 | Archive, maquette et trois validations NCCL sur T4 | Exécuter nccl-tests sur deux T4 autorisées |
| [S07](labs/S07/README.md) | 2027-02-07 | 2027-02-08 | 2027-02-14 | 2027-02-28 | Lectures locales, traitement CPU et délai injecté | Mesurer le chemin distant identifié |
| [S08](labs/S08/README.md) | 2027-02-14 | 2027-02-15 | 2027-02-21 | 2027-03-07 | Simulation des tentatives et de la facture | Rapprocher une facture expurgée |
| [S09](labs/S09/README.md) | 2027-02-21 | 2027-02-22 | 2027-02-28 | 2027-03-14 | 731 demandes archivées et 36 simulées | Comparer deux politiques réelles |
| [S10](labs/S10/README.md) | 2027-02-28 | 2027-03-01 | 2027-03-07 | 2027-03-21 | Bascule HTTP sur la boucle locale | Contrôler deux origines Front Door |
| [S11](labs/S11/README.md) | 2027-03-07 | 2027-03-08 | 2027-03-14 | 2027-03-28 | Budget et seuil sur prix fictifs | Faire valider les hypothèses par le client |
| [S12](labs/S12/README.md) | 2027-03-14 | 2027-03-15 | 2027-03-21 | 2027-04-04 | Intégrité des cas, aucun candidat évalué | Faire passer les trois entretiens |

## Parcours humain

Un succès automatisé n’est jamais reporté comme un acquis. Viser 3/4 ou plus à chaque passage, puis une variante indépendante sans aide. Conserver les trois notes d’anglais dans la grille.

| Cas | Semaine | Passage A /4 | Variante B /4 | Anglais | État |
|---|---|---|---|---|---|
| Q1 | S03 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q2 | S05 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q3 | S02 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q4 | S04 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q5 | S03 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q6 | S02 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q7 | S01 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q8 | S06 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q9 | S07 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q10 | S05 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q11 | S08 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q12 | S09 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q13 | S10 | non évaluée | non évaluée | non évaluée | aucune tentative |
| Q14 | S11 | non évaluée | non évaluée | non évaluée | aucune tentative |

**Erreurs récurrentes.** Aucune erreur personnelle observée à ce stade. À chaque tentative, consigner le fait précis qui a fait changer le diagnostic, le critère non démontré et le prochain essai.

| Date | Cas | Formulation ou geste observé | Conséquence | Correction à vérifier | Prochain essai |
|---|---|---|---|---|---|
| — | — | — | — | — | — |
