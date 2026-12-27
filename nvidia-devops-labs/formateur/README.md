# Espace du formateur

[Accueil](../README.md) · [Grille](../entretiens/grille.csv) · [Suivi](../PROGRESSION.md)

**[Séance réelle sur AKS, observations et diagnostic des incidents](SEANCE-AZURE.md)** · [Chronologie et arrêt vérifié](chronologie.json)

Toutes les lignes du tableau ci-dessous concernent la préparation locale du 27 décembre 2026. Un essai technique, une réponse humaine et une validation matérielle restent trois événements distincts. Les dossiers de mesures contiennent les résultats détaillés. Les liens de cette page pointent vers les campagnes initiales même en cas de rejeu.

| Guide et corrigé | Rapport de référence | Origine de la preuve |
|---|---|---|
| [S01](S01/README.md) | [12 lignes](../mesures/S01/20261227T185405Z-3f9a0deb05e1/rapport.md) | Trace GPU simulée. API factice et analyse contrôlées |
| [S02](S02/README.md) | [10 lignes](../mesures/S02/20261227T185724Z-0c5f514632b4/rapport.md) | Huit placements calculés et deux archives T4 |
| [S03](S03/README.md) | [16 lignes](../mesures/S03/20261227T185724Z-c4071735f7a4/rapport.md) | File de trois tâches simulée et quatre appels AKS archivés |
| [S04](S04/README.md) | [10 lignes](../mesures/S04/20261227T185725Z-51f3911c17ed/rapport.md) | Étude de mise à jour et plans Terraform locaux |
| [S05](S05/README.md) | [12 lignes](../mesures/S05/20261227T185725Z-3286f4dfdf58/rapport.md) | Reprise CPU et interruption simulée |
| [S06](S06/README.md) | [102 lignes](../mesures/S06/20261227T185726Z-166032e01f86/rapport.md) | Deux rangs T4 archivés et défaut local simulé |
| [S07](S07/README.md) | [20 lignes](../mesures/S07/20261227T185726Z-df987d8543c6/rapport.md) | Lectures locales, traitement CPU et délai injecté |
| [S08](S08/README.md) | [16 lignes](../mesures/S08/20261227T185728Z-3c684258b6a5/rapport.md) | Simulation des tentatives et de la facture |
| [S09](S09/README.md) | [767 lignes](../mesures/S09/20261227T185728Z-d72ae8c7cfc3/rapport.md) | 731 demandes archivées et 36 simulées |
| [S10](S10/README.md) | [6 lignes](../mesures/S10/20261227T185728Z-ab57b05952d8/rapport.md) | Bascule HTTP sur la boucle locale |
| [S11](S11/README.md) | [6 lignes](../mesures/S11/20261227T185729Z-1b39d09c2a64/rapport.md) | Budget et seuil sur prix fictifs |
| [S12](S12/README.md) | [14 lignes](../mesures/S12/20261227T185900Z-93ec66114b86/rapport.md) | Intégrité des cas, aucun candidat évalué |

Deux contrôles complémentaires sont distincts des campagnes initiales : [rejeu S01 avec Make sous Linux](../mesures/S01/20261227T190720Z-04109332e41e/rapport.md) et [profil PyTorch CPU en trois processus](../mesures/S05/20261227T190653Z-01b24d16fdf0/rapport.md).

## Conduire chaque séance

Ouvrir le cahier à la première situation. Attendre deux hypothèses, le premier test et le résultat prédit. Faire écrire une commande ou du code au candidat. Relire la cible, les ressources et le risque avant de l’exécuter. Ne fournir que les lignes anonymisées demandées. Attendre leur interprétation. Un seul indice à la fois. Si la personne demande « Montre le corrigé », accéder au guide correspondant.

Faire proposer une correction, conserver les deux jeux de mesures, comparer à conditions identiques puis discuter la meilleure explication concurrente. La variante se fait sans guidage. Noter l’aide éventuelle. Distinguer « observé », « calculé », « simulé » et « à confirmer ». En cas de manque de matériel, noter la décision qui reste en suspens.

**Compte rendu client à produire pour chaque cas.** Le problème affecte ___ sur la fenêtre ___. La source ___ comporte ___ observations en ___. Le témoin vaut ___ et l’essai ___. Le changement est de ___ en valeur et ___ en proportion. Il pourrait aussi s’expliquer par ___. L’action immédiate est ___. La correction durable vise ___. Nous vérifierons ___ avant généralisation. La prévention, son coût, son responsable et son seuil d’arrêt sont ___.
