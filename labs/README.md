# Préparer un entretien NVIDIA, infrastructure IA et SRE HPC

[Accueil du dépôt](../README.md) · [Audit initial et compatibilité](AUDIT.md) · [14 questions corrigées](07-interview/CASES.md) · [Validation et fichiers](VALIDATION.md)

**[Rejouer les deux T4 du 27 décembre 2026](../docs/formation/aks-t4/README.md)**. Avec `make replay-t4`, contrôlez les cinq réponses de la séance archivée. Le [lecteur interactif](../docs/formation/aks-t4/atelier.html) et le [corrigé d’entretien](../docs/formation/aks-t4/05-entretien.md) fonctionnent sans Azure.

**Premier exercice, 15 minutes.** Un collègue vous montre une T4 active à 100 % et propose une deuxième machine. Quelles données demander avant d’accepter ? Le but est de prendre une décision défendable et d’expliquer ce qui reste incertain. Ce parcours reprend vos questions de préparation. Ce n’est pas un programme officiel NVIDIA.

## Commencer maintenant, sans Azure

**[Ouvrir l’entretien blanc dans le navigateur](07-interview/entretien.html#q7)** depuis la copie locale. Choisissez un incident. Répondez à voix haute pendant 90 secondes, affichez le corrigé et notez votre raisonnement sur 10. Les notes restent en mémoire dans cet onglet. Exportez-les avant de fermer ou recharger la page. Pour garder le simulateur hors ligne, conservez `entretien.html` et `scenarios.js` ensemble.

Depuis la racine du dépôt sous Linux ou WSL, avec Python 3.10+ et GNU Make, exécuter une ligne à la fois.

```bash
make preflight        # Inventaire local, ni Azure ni cluster
make interview Q=7    # Données de l’incident et question à traiter
make answer Q=7       # Après votre réponse à voix haute
make benchmark        # Recalcul sur 810 demandes réellement envoyées
```

Le `make preflight` local est distinct de `bash lab.sh preflight` qui vérifie Azure. Un inventaire local incomplet ne signifie pas que vos VM ont disparu. Si Make manque, lancer `python3 labs/preflight.py` et `python3 labs/07-interview/drills.py 7`. Pour exercer la même question en anglais, traduire sa propre réponse après avoir vérifié ses chiffres.

## Environnement de travail

Un environnement virtuel sépare les paquets du système. Les quatre premières commandes ci-dessus ne nécessitent aucune installation Python supplémentaire. Pour les TP CPU avec PyTorch, utiliser une version de Python compatible, par exemple 3.10 ou 3.11. Les commandes suivantes téléchargent exclusivement les bibliothèques nécessaires au poste. Sous Ubuntu il faut le paquet système python3-venv pour créer l’environnement.

```bash
python3 -m venv "$HOME/.venvs/entretien-gpu"
source "$HOME/.venvs/entretien-gpu/bin/activate"
python -m pip install PyYAML==6.0.2
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
make preflight
make validate-core
```

La version CPU ne peut pas lancer CUDA. Pour une séance GPU, conserver un environnement distinct, vérifier le pilote et suivre le guide du lab concerné. Helm, kubectl avec Kustomize et promtool sont nécessaires pour `make validate`. Les tests de la pile existante requièrent aussi Bash et les utilitaires du [runbook](../docs/RUNBOOK.md). Un test ignoré faute de dépendance reste **NOT TESTED**. Pour tester un contexte kubeadm ou AKS déjà autorisé, `python3 labs/preflight.py --context NOM_EXACT` lit uniquement les nœuds. Le programme ne change pas le contexte courant.

## Matrice des dix laboratoires

Chaque ligne conduit à une fiche en 16 sections. Les cibles Make ci-dessous s’exécutent localement. Les chemins matériels sont séparés dans les fiches et le [tableau de compatibilité](AUDIT.md).

| Lab et compétence | Exercice local | Preuve à expliquer à l’oral |
|---|---|---|
| [01. Observabilité](01-observability/README.md) | `make lab-observability` | Identifier carte, pod, workload et signaux manquants |
| [02. Mémoire CUDA](02-cuda/README.md) | `make lab-cuda` | Comparer batch, accumulation, checkpointing et pics. Le CPU vérifie le calcul |
| [03. Entraînement distribué](03-distributed/README.md) | `make lab-ddp` | Distinguer une collective lente d’un participant en retard. Restaurer un checkpoint |
| [04. RDMA, InfiniBand et GPUDirect](04-rdma/README.md) | `make lab-rdma` | Nommer le transport démontré et le prochain test nécessaire |
| [05. Scheduling GPU](05-scheduling/README.md) | `make lab-scheduling` | Identifier la contrainte d’admission ou de placement de la seconde équipe |
| [06. Inférence LLM](06-inference/README.md) | `make lab-inference` | Choisir le bon indicateur de débit, relier la file au cache et au routage |
| [07. SRE et chaos](07-interview/README.md) | `make interview` puis `make answer Q=NUMÉRO` | Exposer l’impact, un test contradictoire et la preuve de rétablissement |
| [08. FinOps](08-finops/README.md) | `make lab-finops` | Expliquer un coût unitaire et la part de capacité non attribuée |
| [09. H100 confidentielle](09-confidential/README.md) | `make lab-confidential` | Distinguer inventaire local, preuves CPU/GPU et décision externe de confiance |
| [10. Stockage HPC](10-storage/README.md) | `make lab-storage` | Mesurer le temps d’attente des données et récupérer une sauvegarde saine |

`make lab-nccl` lance la répétition locale sur **Gloo CPU** et annonce que NCCL reste à tester. `make install-observability` rend une configuration Helm dans `.scratch`, sans installation en cluster. `make cleanup` vérifie son intégrité et ne retire que ce rendu. Ces commandes ne modifient aucun scénario GitOps.

## Ordre conseillé pour une préparation progressive

| Séance | Travail | Question finale sans notes |
|---|---|---|
| 1. Lire une T4 | 01 puis 06, exercices 6 et 7 | Comment prouver que le bon modèle utilise la carte ? |
| 2. Attribuer les ressources | 05 puis 08, exercices 1, 3, 5, 11 et 14 | Pourquoi un GPU de plus pourrait-il rester inutilisé ? |
| 3. Reprendre un entraînement | 02 puis 03, exercices 2 et 10 | Quels fichiers et quel état faut-il restaurer pour reprendre au bon pas ? |
| 4. Localiser une attente | 10 puis 04, exercices 8 et 9 | Quand faut-il suspecter les lecteurs de données avant NCCL ? |
| 5. Concevoir une plateforme fiable | 09 puis 07, exercices 4, 12 et 13 | Quelles preuves de santé et de confiance doivent précéder le retour du trafic ? |
| 6. Entretien blanc | Trois questions tirées au hasard avec `make interview` | Quelle décision changerait si votre hypothèse principale était fausse ? |

**Si l’entretien a lieu demain**, consacrer quinze minutes à l’exercice 7, vingt minutes au rejeu du lab 06, vingt minutes à la reprise du lab 03 puis cinq minutes à raconter ce qu’on a réellement fait. En cas de dépendance manquante, utiliser l’observation des questions 2 et 8 en indiquant explicitement que c’est une simulation.

## Fiche de réponse à conserver après chaque séance

Copier ces lignes dans votre carnet personnel, sans noms de machines, secrets ni données de clients.

```text
Question et contexte matériel
Ce que j’ai observé moi-même / ce que j’ai seulement simulé
Impact utilisateur, durée et dénominateur
Deux causes plausibles et le test qui les départage
Décision, critère d’arrêt et retour arrière
Mesure après correction, limite de confiance et prochaine vérification
```

Un bon récit de départ est le [test des 450 demandes](06-inference/README.md). Dites combien sont arrivées à temps, ce que vous avez réellement mesuré et comment vous vérifieriez qu’un deuxième GPU améliore le service. Conservez les conclusions sur deux T4 pour [l’expérience qui a vraiment utilisé deux nœuds](../docs/formation/tp-llmd-2t4.md).

## Dépannage rapide

| Symptôme | Premier contrôle |
|---|---|
| `ModuleNotFoundError` | Utiliser le Python du venv et comparer `python -m pip show torch` avec `make preflight` |
| Aucune T4 dans WSL | Refaire l’inventaire **sur** la VM déjà autorisée ou dans le contexte nommé. Un conteneur local sans GPU ne découvre pas les VM Azure |
| Aucun trafic et GPU visible | Faire [Q7](07-interview/CASES.md) et vérifier le trajet, le pod et la progression des tokens |
| Unité manquante dans Grafana | Vérifier le type de série, les étiquettes et le champ effectivement exposé. Ne jamais combler aveuglément par zéro |
| Transport inconnu ou attestation absente | Garder le résultat bloqué, conserver les protections et comprendre quelle preuve manque |

Aucune cible Make n’exécute `lab.sh up`, `scenario`, `start`, `down`, `kubectl apply` ou un changement du pilote. Les exercices sur machine réelle sont des séances distinctes, soumises à autorisation, avec sauvegarde des observations puis vérification de la désallocation des machines inutilisées.
