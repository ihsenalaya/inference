# Du démarrage d’AKS à la première réponse sur deux T4

[Accueil formation](../README.md) · [Ouvrir l’atelier interactif](atelier.html) · [Mesures et protocole](../../../results/2026-12-27-aks-t4/README.md)

**À 09 h 17, les trois machines sont prêtes. À 09 h 19, le modèle attend encore ses GPU. Que dites-vous à la personne qui veut ouvrir le chat aux utilisateurs ?**

Vous prenez l’astreinte du lab. Une **astreinte** est une période où une personne surveille le service et intervient en cas de problème. Vous allez suivre la remise en route du 27 décembre 2026 jusqu’à la fermeture du lab. L’enjeu est de distinguer la santé des machines, la capacité à lancer un calcul et la qualité de la réponse reçue.

## Une même machine peut être prête pour trois choses différentes

Prenez le nœud A. C’est une machine virtuelle Azure à laquelle est attachée une carte NVIDIA T4. Sur cette machine, Kubernetes lance un **Pod**, l’unité qui contient ici le serveur de chat. Quand un collègue vous dit « c’est prêt », demandez-lui quel composant il regarde.

```mermaid
flowchart TB
  N["09 h 17 min 02 s · nœud prêt"] -->|"386 s jusqu’au placement"| P["09 h 23 min 28 s · Pod Qwen placé"]
  P -->|"48 s dont 43 s pour préparer les fichiers"| M["09 h 24 min 16 s · démarrage de vLLM"]
  M -->|"142 s jusqu’au contrôle réussi"| R["09 h 26 min 38 s · Pod prêt"]
  R --> V["Questions directes puis passage par LiteLLM"]
```

1. **La machine peut participer au cluster.** La carte doit encore être reconnue par le pilote, puis annoncée à Kubernetes. Plusieurs opérations avancent en parallèle. Le délai de 386 s couvre tout cet intervalle.
2. **Kubernetes a trouvé une place pour Qwen.** Le Pod peut préparer les fichiers. Le logiciel vLLM doit encore charger le modèle et réussir ses contrôles. Cela ajoute 48 + 142 = **190 s**.
3. **Le Pod accepte du trafic.** Sur A, la première question directe a produit du texte après 1,366 s. Ce délai commence à l’envoi de la question. Il ne comprend aucune des minutes de préparation précédentes.

Du nœud prêt au Pod prêt, on obtient **386 + 190 = 576 s**, soit **9 min 36 s** sur A. Pour la démonstration à deux copies, il faut aussi attendre B, prêt sept secondes après A. Le chiffre de **13 min 22 s** part de la demande de démarrage d’AKS à 09 h 13 min 23 s et se termine quand la seconde copie est prête. Ces deux chiffres répondent donc à deux questions différentes.

[Suivre les états dans l’atelier du matin](atelier.html) · [Lire les événements originaux](../../../results/2026-12-27-aks-t4/README.md) · [Voir les cinq cas illustrés](../../../nvidia-devops-labs/cas-aks.html)

## Du premier dessin à la décision d’astreinte

| Chapitre | Question à savoir expliquer |
|---|---|
| [01 · Architecture](01-architecture.md) | Qui choisit la carte, qui choisit la copie et qui fait le calcul ? |
| [02 · Configuration](02-implementation.md) | Que fait une ligne de YAML demandant deux copies ? |
| [03 · Observations](03-observer.md) | Que disent les compteurs sur la personne qui attend le texte ? |
| [04 · Incidents](04-incidents.md) | Quelle est la première étape qui manque et qui peut agir ? |
| [05 · Entretien](05-entretien.md) | Que peut-on promettre au client après cinq appels ? |

**Autre séance, autre question.** Le soir du 27 décembre, les deux copies de Qwen ont été suspendues pour observer directement la T4, puis provoquer une panne de communication. Poursuivez avec [le calcul CUDA](../../../nvidia-devops-labs/labs/S01/README.md), puis [la somme manquante sur les deux cartes](../../../nvidia-devops-labs/labs/S06/README.md). Les mesures du chat et les mesures de calcul ont été recueillies séparément.

## Les premiers mots à connaître

| Mot | Sens dans cette séance |
|---|---|
| CPU | Processeur généraliste. Il fait fonctionner le système, prépare le travail et aide le modèle à démarrer. |
| GPU | Processeur capable de mener beaucoup de calculs en parallèle. Chaque nœud GPU de cet essai dispose d’une carte NVIDIA T4. |
| Modèle | Ensemble de calculs et de paramètres appris. Qwen lit une question et génère du texte. C’est l’inférence. |
| AKS | Service Azure qui gère une partie de Kubernetes. Kubernetes répartit les applications sur les machines, appelées nœuds. |
| Pod et réplica | Le pod est l’unité que Kubernetes place sur un nœud. Un réplica désigne ici une copie du serveur de modèle. Deux pods servent le même modèle, chacun sur sa T4. |
| SRE | Pratique qui consiste à mesurer la fiabilité et à rétablir un service. L’équipe doit savoir ce qu’elle peut annoncer à ses utilisateurs et avec quel niveau de confiance. |

## Carnet de l’astreinte

Copiez ce tableau et complétez-le avant de consulter les corrections. Travaillez en UTC pour pouvoir rapprocher les différentes sources.

| Point de décision | Observation mesurée | Ce qu’elle permet de dire | Prochain contrôle |
|---|---|---|---|
| Les machines sont prêtes | | | |
| Le pilote voit la carte | | | |
| Le modèle a obtenu sa carte | | | |
| Chaque copie répond | | | |
| L’utilisateur reçoit sa réponse par la passerelle | | | |
| Les machines ont été arrêtées | | | |

Pour vérifier les calculs, ouvrez un terminal à la racine du dépôt sous Linux ou WSL avec Python 3.10+.

```bash
make replay-t4
# Équivalent si Make manque
python3 -B labs/replay_t4.py
```

## Pour aller plus loin

- **Mesurer la capacité.** Comparez cet essai de cinq requêtes au [rejeu des 810 demandes](../../../labs/06-inference/README.md). Calculez combien ont respecté les objectifs.
- **Évaluer le routage.** Suivez le [TP llm-d sur deux T4](../tp-llmd-2t4.md). Il permet d’examiner l’effet de préfixes partagés sur la répartition des demandes.
- **Partager des ressources.** Passez au [TP KAI Scheduler](../tp-kai-2t4.md). Identifiez la différence entre décider quel pod peut démarrer et décider où envoyer une requête.
- **Préparer l’oral.** Reprenez [les cas 3, 6, 7 et 14](../../../labs/07-interview/CASES.md) sans le corrigé. Les questions du dépôt sont des exercices de préparation indépendants de NVIDIA.
