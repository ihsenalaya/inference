# Douze semaines pour préparer JR2018680

[Accueil](README.md) · [Calendrier et progression](PROGRESSION.md) · [Entretiens](entretiens/README.md) · [Lexique](vocabulaire/README.md) · [Extensions HPC](EXTENSIONS.md)

Un client veut ouvrir un service d’inférence. On commence par une application sur une seule carte. À chaque séance, on étend le périmètre de la décision. Le dernier jour, il faut défendre la recommandation sans le guide.

La [fiche NVIDIA du poste JR2018680](https://nvidia.wd5.myworkdayjobs.com/en-US/NVIDIAExternalCareerSite/job/Solutions-Architect--DevOps_JR2018680) mentionne Courbevoie, le diagnostic de la machine au conteneur, l’accompagnement des clients, les plateformes de calcul et l’automatisation. La [variante du lien avec Spain-Remote](https://nvidia.wd5.myworkdayjobs.com/en-US/NVIDIAExternalCareerSite/job/Spain-Remote/Solutions-Architect--DevOps_JR2018680) n’a pas fourni de texte lisible. L’index consulté ne garantit pas que le recrutement soit encore ouvert. Voir aussi [How We Hire](https://www.nvidia.com/en-us/about-nvidia/careers/how-we-hire/). La numérotation et les trois entretiens sont des exercices issus de ta mission. Le PDF Roadmap_NVIDIA_DevOps_JR2018680.pdf n’a pas été retrouvé localement.

## Contrat de travail

Chaque semaine dure 8 h, soit 96 h. Consacre 1 h à dessiner le mécanisme et prédire un résultat, 4 h au lab (témoin, variation, diagnostic et contre-épreuve), 1 h 30 au code et 1 h 30 à l’oral. En S12, les deux premiers entretiens occupent les 90 min d’oral et le troisième les 30 dernières minutes du lab de décision. Enregistre une mesure avec son unité, une limite, un test concurrent et une décision réversible. L’oral reprend tes chiffres. Si le matériel manque, annonce la nature des données dès la première phrase.

| Cas | Module | Besoin et compétence | Preuve à rendre |
|---|---|---|---|
| Q1 | [S03](labs/S03/README.md) | Éviter les cartes réservées sans travail utile | Chronologie de trois jobs pour deux T4, décisions de quota, placement et capacité |
| Q2 | [S05](labs/S05/README.md) | Reprendre un entraînement interrompu | Dernier pas valide, état restauré et comparaison à une référence, proposition interrégionale |
| Q3 | [S02](labs/S02/README.md) | Isoler les nœuds accélérés | Huit variantes de placement et événements attendus |
| Q4 | [S04](labs/S04/README.md) | Changer le pilote en limitant le risque | Responsable identifié, témoin, seuils et plan de retour distincts batch et service |
| Q5 | [S03](labs/S03/README.md) | Réduire le démarrage à froid AKS | Décomposition de l’attente jusqu’au premier texte et hypothèse de coût |
| Q6 | [S02](labs/S02/README.md) | Éviter les angles morts de supervision | Jointure DCGM, Prometheus et application, contrôle des absences |
| Q7 | [S01](labs/S01/README.md) | Diagnostiquer Linux, conteneur et CUDA | Collecteur Bash, trois phases corrélées et borne de certitude |
| Q8 | [S06](labs/S06/README.md) | Localiser un blocage distribué | Journaux par rang, taille et interface, prédiction TCP ou RDMA à vérifier |
| Q9 | [S07](labs/S07/README.md) | Isoler une lecture lente | Comparaison contrôlée, cache, préparation CPU, stockage et réseau |
| Q10 | [S05](labs/S05/README.md) | Expliquer une anomalie de capacité | Inventaire mémoire, unités, test de fragmentation et profil |
| Q11 | [S08](labs/S08/README.md) | Attribuer une hausse de coût | Programme Python testé, alerte et compte rendu client chiffré |
| Q12 | [S09](labs/S09/README.md) | Fixer les objectifs du batch et du chat | Population, échéances, erreurs, seuil et résultat à trafic identique |
| Q13 | [S10](labs/S10/README.md) | Continuer à servir malgré la perte d’une région | Essai sur maquette, flux interrompus, reprise et preuve à obtenir sur Azure |
| Q14 | [S11](labs/S11/README.md) | Arbitrer coût et délai | Deux budgets fictifs, point mort et recommandation à une direction |

[S12](labs/S12/README.md) réévalue les quatorze cas en anglais avec d’autres symptômes. Critère pédagogique par cas et par passage indépendant : 3 critères techniques sur 4 ou plus, puis une variante sans aide. La clarté, la précision et le vocabulaire en anglais se notent à part. Les certifications et l’exécution automatique du lab ne rapportent aucun point.

## Passage de deux à mille GPU

Pour chaque conseil, distinguer trois étages. À deux cartes on isole une variable. À cent, proposer des cohortes par version, type de carte et domaine de panne. À mille, quantifier la capacité de secours par domaine, le coût des observations et les critères de suspension avant d’élargir un changement. Identifier au moins une dépendance commune qui rendrait faux un calcul linéaire. Faire valider le coût d’une expérience avant de l’étendre.
