# Journal de validation du 27 décembre 2026

[Accueil](README.md) · [Rapports et corrigés](formateur/README.md) · [Évaluations personnelles](PROGRESSION.md)

## Inventaire initial, lecture seule

- Dépôt initial sur la branche principale, révision 5236c27. Aucun changement local détecté avant création du sous-dossier. Aucun fichier de consignes AGENTS.md trouvé dans le dépôt. Le fichier Roadmap_NVIDIA_DevOps_JR2018680.pdf n’est pas apparu dans la recherche locale des pièces jointes, des documents, des téléchargements et du dépôt.
- Windows 11, session non administratrice. AMD Ryzen 5 8540U, 12 processeurs logiques et affichage Radeon. Python 3.13.14, Git Bash 5.2.37, kubectl 1.33.4, Helm 3.18.4, Terraform 1.12.2, Azure CLI 2.75.0. Client Docker détecté, disponibilité du moteur non établie. Huit contextes locaux listés sans consulter les clusters correspondants. Aucun de ces noms ne prouve l’accès à une machine du lab.
- Ubuntu 22.04 sous WSL2, noyau 6.6.87.2, utilisateur ordinaire, Python 3.10.12, Make 4.3, Terraform 1.12.2. Dans l’environnement Python CPU existant, PyTorch 2.8.0+cpu renvoie CUDA indisponible. Ni nvidia-smi, ni nvcc, ni mpirun détectés dans les environnements de base.
- Lecture Azure initiale, East US, AKS 1.34.13 arrêté. Le détail du pool T4 affichait 0 et la liste AKS en indiquait 2. Le pool CPU affichait 1. Aucune VM autonome T4 ou H100 trouvée dans l’abonnement consulté. Accès SSH, kubeadm, topologie PCIe physique, RDMA, NVLink et stockage parallèle non établis.
- Les [archives du lab du 27 décembre](../results/2026-12-27-aks-t4/README.md) permettent d’observer deux T4 avec pilote 580.95.05, noyau 5.15.0-1130-azure et kubelet 1.34.13. Le [rejeu NCCL](labs/S06/aks-allreduce-20261227.json) contient PyTorch 2.13.0+cu130, CUDA 13.0 et NCCL 2.29.7. Ces versions concernent leurs essais respectifs.

## Campagnes et vérifications reproductibles

**63 tests réussis sous Windows et les mêmes 63 sous Ubuntu WSL, sans test ignoré.** La suite compte 7 contrôles communs et 56 tests par module au total. Les tests de la campagne distante emploient une API factice en mémoire. Ils incluent un disque plein, une réponse de création perdue, une substitution de Pod et un changement d’UUID. La syntaxe du collecteur et du corrigé a été contrôlée avec Git Bash. La jointure a aussi été exécutée sur deux cartes fictives.

Le [registre des campagnes](formateur/README.md) relie chaque résultat à ses observations et au protocole. Les heures de rejeu correspondent à l’analyse. Les événements historiques gardent leurs propres dates. Les pourcentages calculés sur peu d’essais sont descriptifs. Aucun percentile fiable n’est déduit de trois essais.

| Contrôle | Couverture |
|---|---|
| `python lab.py test` | Orchestrateur, protection des chemins, arithmétique, douze modules, grille et liens |
| `python lab.py run --lab Sxx` puis `report` | Douze campagnes locales, douze graphiques régénérés, préparations retirées sans supprimer les preuves |
| `make run LAB=S01` | Rejeu WSL indépendant. Analyse des mêmes cas synthétiques |
| `python labs/S05/profil_cpu.py` sous PyTorch CPU | Trois processus avec échauffement séparé. La trace de profilage est hors chronomètre. Seules les agrégations par opérateur sont conservées |
| `python labs/S01/campagne.py render` | Inspection locale du Pod et essais sur API factice. Cette voie ne contacte aucun serveur |
| `python labs/S02/manifestes.py --tolerance` et `python labs/S03/taches.py --queue calcul` | Rendu d’un Pod et de trois Jobs suspendus. Aucun envoi Kubernetes |
| `python labs/S04/inventaire.py` | Rapprochement de deux observations archivées. Le test Terraform exécute deux plans locaux sans fournisseur, dont un refus attendu. Aucun apply |
| `python lab.py vocab` et `python calendrier.py 2026-12-27` | Cartes CSV et dates de révision. Aucun apprenant noté |

**Incidents de construction.** Une requête de lecture Azure a échoué à cause de la citation des paramètres sous Windows. Une requête simplifiée a permis de contrôler les types de VM. Le collecteur Bash a renvoyé le code prévu 3 en l’absence de nvidia-smi. Le premier contrôle de navigation a signalé le lien vers ce journal avant sa création. Les exercices incomplets dans les cahiers sont intentionnels.

**Limites.** La maquette HTTP ne vérifie pas Azure Front Door. Aucun déploiement Kueue, changement de pilote, redimensionnement de parc, profil de VRAM, test de réseau RDMA, accès à un montage distant, test confidentiel H100 ou exercice de facturation réelle n’est validé par les tests locaux.

**Tarifs et hypothèses.** Le [catalogue public Azure](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) consulté pour Linux à la demande en East US donne 0,182 USD/h pour Standard_D4as_v7 et 0,526 USD/h pour Standard_NC4as_T4_v3. Une machine CPU et deux T4 pendant 30 minutes représentent 0,617 USD de calcul aux tarifs publics, hors coûts annexes et durée supplémentaire de désallocation. Ce montant est une hypothèse. [Arrêt et reprise AKS](https://learn.microsoft.com/en-us/azure/aks/start-stop-cluster).

## Séance Azure autorisée après l’inventaire

[Guide des résultats](formateur/SEANCE-AZURE.md) · [Chronologie](formateur/chronologie.json) · [Calculs reproductibles](seance.py)

La cible autorisée était le lab AKS existant dans East US. Une machine CPU et deux NC4as_T4_v3 ont démarré sans redimensionnement. Le client Kubernetes Python 34.1.0 était isolé dans un environnement temporaire. Aucun contexte permanent ajouté. Qwen a été suspendu via le scénario de diagnostic du lab. Le contrôle final a vérifié la restauration de la configuration et de la synchronisation GitOps. La réponse du chat n’a pas été retestée lors de cette séance.

- S01. Trois Pods successifs sur une même carte, neuf cycles de charge, trois phases d’échauffement par Pod. L’UUID de PyTorch et la lecture du pilote sont rapprochés. La correspondance avec le cgroup de l’hôte reste à contrôler.
- S03. Observation du démarrage et de la mise à disposition des deux GPU. La file Kueue reste un exercice isolé.
- S06. Quatre essais sur paires de Pods. Un diagnostic de panne incomplet conservé, puis trois essais complets après élargissement ciblé de la reconnaissance des erreurs de connexion. L’augmentation de la borne de démarrage du premier rang a aussi nécessité une mise à jour du test de durée. Chaque campagne utilise deux machines distinctes, le backend NCCL de PyTorch et le transport Socket. Aucune exécution du binaire nccl-tests.
- Fermeture. Onze retraits vérifiés. Demande d’arrêt 19 h 35 min 27 s UTC. Contrôle final 19 h 37 min 29 s UTC, Stopped et Succeeded, zéro instance dans chaque groupe. Hypothèse de calcul sur 19 min 42 s, environ 0,41 USD. Les coûts annexes et la facture ne sont pas connus.
