# Comprendre et dépanner l’inférence sur les deux T4 du lab AKS

**[Ouvrir les cinq cas illustrés](cas-aks.html)** · [Premier cours sur CUDA](labs/S01/README.md) · [Les 14 questions d’entretien](PARCOURS.md) · [Glossaire français-anglais](vocabulaire/README.md)

Le 27 décembre 2026 à **09 h 17**, les trois machines du lab étaient prêtes. À **09 h 19**, aucun des deux serveurs de chat n’avait encore reçu de carte. Il a fallu attendre **09 h 26 min 45 s** pour que les deux copies du modèle soient prêtes. Qu’est-ce qui a pris tout ce temps ?

Commence ici, sans terminal. Dans [le support illustré](cas-aks.html#demarrage), sélectionne « Nœud prêt », « Carte annoncée », puis « Modèle prêt ». Les heures sont celles de notre AKS. Pour chaque changement, observe **qui vient de finir son travail et qui peut enfin commencer le sien**. Tu peux aussi lire les mêmes exemples dans les chapitres ci-dessous.

## La première chose à comprendre

On appelle **inférence** le fait d’utiliser un modèle déjà entraîné pour produire une réponse. Dans notre chat, le modèle s’appelle **Qwen**. **vLLM** est le programme qui le fait fonctionner. La **T4** est le processeur graphique NVIDIA qui effectue une grande partie des calculs. **AKS** est le service Kubernetes d’Azure qui nous permet de répartir les programmes sur les machines.

Une **copie**, ou *réplica*, peut répondre seule. Le matin du 27, nous avions deux copies complètes, chacune dans son **Pod**, l’unité que Kubernetes déploie sur une machine. Un Pod peut contenir plusieurs conteneurs. Une seule question envoyée au chat emprunte une des deux branches.

```mermaid
flowchart TD
   U["Tu envoies une question"] --> L["LiteLLM reconnaît le nom du modèle"]
   L --> G["Istio transmet la demande"]
   G -. "demande une destination" .-> E["llm-d choisit une copie prête"]
   E -. "indique A ou B" .-> G
   G -->|si A| A["Pod A · vLLM et Qwen sur la T4 A"]
   G -->|si B| B["Pod B · vLLM et Qwen sur la T4 B"]
   A --> R["Le texte revient au client par la passerelle"]
   B --> R
```

Ce schéma décrit le [trajet configuré](../docs/formation/aks-t4/01-architecture.md). Pour savoir où une requête précise est passée, il faut la suivre ou examiner les compteurs. Le plan du service, à lui seul, ne donne pas cette information.

## Une question peut attendre à trois endroits

| Ce que tu constates | Qui travaille à cet instant ? | Ce qu’on peut déduire du lab |
|---|---|---|
| Le Pod n’a encore aucune machine | Kubernetes cherche où le placer | Dans la [file KAI](cas-aks.html#kai), B attend 49 s avant même de démarrer. Accélérer son calcul ne raccourcit pas cette attente. |
| Le Pod est placé mais le moteur se prépare | Un conteneur récupère les fichiers puis vLLM démarre | Sur [le nœud A](labs/S07/README.md), 43 des 190 s correspondent au conteneur de récupération. Chercher à gagner 190 s sur le téléchargement seul serait irréaliste. |
| Le moteur répond mais le premier texte tarde | Le service reçoit la demande, le modèle traite la question puis génère du texte | [Une demande réussie](labs/S09/README.md) commence après 5,499 s. Elle manque l’objectif de 5 s du chat. |

Ces observations viennent **d’essais différents**. Les additionner donnerait un délai que personne n’a mesuré. En exploitation, on appelle **SRE** le travail qui consiste notamment à relier le problème vécu par le client à ces observations pour décider où agir.

## Les cinq cas réels à revoir en premier

Ouvre `cas-aks.html` dans un navigateur depuis ta copie du dépôt. Le changement d’étape affiche des observations archivées. Il ne lance aucune VM. Si ton lecteur affiche le code HTML, suis les liens de la dernière colonne.

| Situation à explorer | Question à te poser | Cours et preuves |
|---|---|---|
| [Démarrage · 27 décembre matin](cas-aks.html#demarrage) | Quand puis-je dire que le modèle répond ? | [Les cinq appels au chat](../results/2026-12-27-aks-t4/README.md) |
| [CUDA · 27 décembre soir](cas-aks.html#cuda) | Pourquoi la T4 indique-t-elle 0 % après trois calculs ? | [Le premier cycle expliqué](labs/S01/README.md) |
| [KAI · 23 décembre](cas-aks.html#kai) | Une carte supplémentaire aurait-elle débloqué la file ? | [Quota et capacité physique](labs/S03/README.md) |
| [llm-d · 23 décembre](cas-aks.html#routage) | Comment le délai habituel peut-il baisser et les longues attentes augmenter ? | [480 demandes, deux trajets](../docs/formation/tp-llmd-2t4.md) |
| [NCCL · 27 décembre soir](cas-aks.html#nccl) | Chaque carte calcule juste. Pourquoi la somme manque-t-elle ? | [Les deux journaux côte à côte](labs/S06/README.md) |

Le soir du 27, Qwen a été suspendu pour les calculs CUDA et NCCL. On a rétabli la configuration du chat avant l’arrêt. Les réponses clients de la séance du matin ne prouvent pas que le chat répondait après cette restauration.

## Les douze chapitres

Lis l’exemple guidé, redessine le mécanisme de mémoire, puis traite la variante sans ouvrir le corrigé. Si tu veux travailler en entretien, demande « Enseigne-moi S01 » pour avancer une question à la fois.

| Chapitre | Ce que tu sauras expliquer | Point de départ |
|---|---|---|
| [S01 · Du Pod au calcul CUDA](labs/S01/README.md) | Relier la carte à un travail terminé | 1 368 produits en 4,02 s |
| [S02 · Placement et supervision](labs/S02/README.md) | Distinguer une carte déclarée, attribuée et active | Deux Pods en attente dans des situations différentes |
| [S03 · Files et démarrage à froid](labs/S03/README.md) | Localiser l’attente avant le premier résultat | KAI et démarrage AKS observés, Kueue simulé |
| [S04 · Pilote NVIDIA](labs/S04/README.md) | Reconnaître une erreur bloquante | Deux journaux du lab, puis mise à jour sur plan |
| [S05 · Mémoire et reprise](labs/S05/README.md) | Expliquer la mémoire occupée et le travail à reprendre | Qwen sur T4, reprise d’entraînement sur CPU |
| [S06 · CUDA, NCCL et réseau](labs/S06/README.md) | Distinguer calcul local et résultat commun | Panne provoquée sur deux T4 puis récupération |
| [S07 · Fichiers et stockage](labs/S07/README.md) | Décomposer une attente avant d’accuser le disque | Démarrage AKS, lecture locale et délai simulé |
| [S08 · Coût des tentatives](labs/S08/README.md) | Distinguer activité, réservation et facture | Arrêt AKS observé, doublement de coût fictif |
| [S09 · Objectifs de service](labs/S09/README.md) | Compter les réponses qui arrivent à temps | Requêtes de chat archivées et simulation de partage |
| [S10 · Continuité de service](labs/S10/README.md) | Expliquer ce qui arrive à un flux interrompu | Deux copies AKS, bascule régionale sur maquette |
| [S11 · Capacité préchauffée](labs/S11/README.md) | Défendre une heure de démarrage et un budget | Délai réel, prix de l’exercice fictifs |
| [S12 · Entretien client](labs/S12/README.md) | Présenter les mêmes preuves à un ingénieur et à une direction | Revue des essais AKS et variantes en anglais |

[Progression et calendrier](PROGRESSION.md) · [Entretiens en anglais](entretiens/README.md) · [Exercices avancés, PCIe, Slurm et RDMA](EXTENSIONS.md) · [Espace formateur et corrigés](formateur/README.md)

## Rejouer les exercices à ton rythme

L’étude des archives suffit pour les explications. Le parcours de douze semaines est détaillé dans [le calendrier](PROGRESSION.md). Les outils ci-dessous servent si tu veux pratiquer sur ta machine.

<details>
<summary>Commandes locales, prérequis et emplacement des rapports</summary>

Depuis la racine du dépôt, sur le poste, exécuter une ligne à la fois. Windows PowerShell accepte les commandes Python ci-dessous. Sous Linux ou WSL, remplacer `python` par `python3` si besoin. Conserver ce sous-dossier à sa place pour retrouver les archives dans `../results/`. Python 3.10+ suffit pour le parcours hors ligne. Une installation de Terraform locale permet le test optionnel du plan S04. Bash sert aux exercices Linux.

```powershell
cd nvidia-devops-labs
python lab.py doctor
python lab.py plan --lab S01
python lab.py test --lab S01
python lab.py run --lab S01
python lab.py report --lab S01
```

Le dernier chemin imprimé pointe vers `mesures/S01/IDENTIFIANT/rapport.md`. Remplacer IDENTIFIANT par le dossier exact. `run` fabrique une nouvelle exécution. `report` recalcule les indicateurs et le SVG depuis les données locales de la dernière campagne du module, ou de celle indiquée. Il conserve le fichier brut. Les dossiers de travail sont distincts et les chemins indirects sont refusés.

```powershell
python lab.py report --lab S01 --run-id IDENTIFIANT
python lab.py clean --lab S01 --run-id IDENTIFIANT
python lab.py test
python lab.py vocab
python calendrier.py 2026-12-27
```

`clean` retire seulement la préparation locale associée à un rapport déjà produit. Il conserve les preuves et refuse un identifiant vide, abrégé, ambigu, étranger ou un contenu inconnu. Il ne communique jamais avec un cluster. `vocab` régénère le glossaire et les cartes CSV à partir des 12 fichiers `vocab.csv`. Modifier ces fichiers sources pour conserver les changements. Les fichiers d’exercice à compléter échouent volontairement tant que l’apprenant ne les a pas écrits. Les tests de référence ne les remplissent pas.

### Variante GNU Make sur Linux ou WSL

Depuis le même dossier, `make doctor`, `make plan LAB=S01`, `make run LAB=S01` et `make report LAB=S01` appellent les mêmes scripts. `make clean LAB=S01 RUN_ID=IDENTIFIANT` exige le nom complet. `make test` vérifie tout le parcours. `make vocab` actualise les cartes. Ces commandes sont propres à ce sous-dossier. Le Makefile parent sert à d’autres manipulations.

</details>

## Conditions, coût et limites

Le parcours ordinaire fonctionne sans compte cloud. Sur la séance Azure distincte autorisée, la durée de la demande de démarrage au contrôle final est de 19 min 42 s. En supposant les trois VM actives pendant toute cette période, l’estimation de calcul public est de 0,41 USD hors réseau et disques. La facture réelle reste à vérifier.

Pour le formateur, `python seance.py` contrôle les relevés locaux et recalcule les agrégats de la [séance Azure](formateur/SEANCE-AZURE.md). Le rejeu par `python lab.py run --lab S01` reste toujours synthétique. Le test CUDA matériel a utilisé l’image déjà employée par le service AKS et le test NCCL a utilisé PyTorch. Le binaire nccl-tests n’a pas été trouvé dans les emplacements vérifiés. Les ports et réglages des nœuds n’ont pas été modifiés.

Toute nouvelle campagne exige une cible de lab identifiée, des limites explicites et une autorisation adaptée. [Rejeu du Pod CUDA](labs/S01/materiel.md) · [Rejeu des deux rangs](labs/S06/README.md). Ni le lab kubeadm ni une H100 autonome ne sont confirmés. Ne jamais utiliser un contexte de production.

Chaque dossier de campagne conserve l’identité locale, le protocole, les métadonnées, les observations expurgées (`brut.json` hors suivi Git), les indicateurs, le graphique et le rapport. Si le brut manque dans une autre copie, créer un nouvel essai. Les rapports de référence restent consultables. Un changement de version ou de charge doit faire l’objet d’un nouveau témoin. Aucun support n’a été publié.
