# Du démarrage d’AKS à la première réponse sur deux T4

[Accueil formation](../README.md) · [Ouvrir l’atelier interactif](atelier.html) · [Mesures et protocole](../../../results/2026-12-27-aks-t4/README.md)

**À 09 h 17, les trois machines sont prêtes. À 09 h 19, le modèle attend encore ses GPU. Que dites-vous à la personne qui veut ouvrir le chat aux utilisateurs ?**

Vous prenez l’astreinte du lab. Une **astreinte** est une période où une personne surveille le service et intervient en cas de problème. Vous allez suivre la remise en route du 27 décembre 2026 jusqu’à la fermeture du lab. L’enjeu est de distinguer la santé des machines, la capacité à lancer un calcul et la qualité de la réponse reçue.

## Première séance en 15 minutes

1. **Pendant 3 minutes**, ouvrez [l’atelier](atelier.html) depuis la copie locale du dépôt, en gardant `mesures.js` à côté. Cherchez quand le premier nœud GPU devient prêt. Si vous lisez ce cours sur GitHub, utilisez la [chronologie en tableau](../../../results/2026-12-27-aks-t4/README.md).
2. **Pendant 5 minutes**, notez le premier instant auquel vous accepteriez de dire « les deux cartes savent calculer », puis « les deux copies du modèle répondent ». Pour chaque phrase, citez une preuve.
3. **Pendant 5 minutes**, vérifiez votre raisonnement avec [le chapitre 03](03-observer.md). Cherchez une conclusion impossible à tirer de cinq questions.
4. **Pendant 2 minutes**, expliquez le résultat à une personne qui ne connaît pas les GPU. Enregistrez votre réponse si vous voulez la comparer après le parcours.

Aucun compte cloud requis. L’atelier et le corrigé fonctionnent hors ligne. Les commandes de consultation d’une plateforme active sont facultatives. Si un outil manque, gardez le support écrit et les mesures fournies. Le [glossaire](../../sre/GLOSSAIRE.md) aide à retrouver un mot.

## Cinq chapitres, deux séances

| Séance | Chapitre | Travail à produire | Durée indicative |
|---|---|---|---:|
| Comprendre | [01 · Architecture et responsabilités](01-architecture.md) | Dessiner une requête et nommer l’équipe à contacter à chaque étape | 20 min |
| Comprendre | [02 · Implémentation de la plateforme](02-implementation.md) | Rendre la configuration Helm et prédire le placement avec une ou deux cartes | 35 min |
| Comprendre | [03 · Observer le service](03-observer.md) | Relier la carte au pod, puis aux réponses du modèle | 35 min |
| Prendre l’astreinte | [04 · Diagnostiquer les incidents](04-incidents.md) | Choisir le prochain contrôle et justifier une intervention ou une attente | 40 min |
| Prendre l’astreinte | [05 · Reproduire le test et défendre la décision](05-entretien.md) | Recalculer les délais, contrôler les flux et présenter un bilan en 90 secondes | 35 min |

**Prévoyez 2 h 45 pour les deux séances.** Vous pouvez refaire les exercices en changeant de rôle. Une personne joue le responsable du service, une autre montre les preuves et une troisième cherche une hypothèse alternative.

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
