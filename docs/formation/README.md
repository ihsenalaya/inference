# Formation · Exploiter un service d’inférence quand on débute

« Le chat répond lentement. Le GPU affiche 100 %. Est-ce qu’il nous faut une deuxième carte ? »

À la fin de ce parcours, vous saurez demander **ce qui est lent, pour qui, pendant combien de temps** et quelles mesures justifient une intervention. Vous travaillerez sur les résultats du lab, puis vous rédigerez une note de cinq lignes pour la personne qui prend votre relève.

Le **SRE** (*Site Reliability Engineering*) est la pratique qui consiste à mesurer la fiabilité d’un service et à agir quand elle se dégrade. Ici, le service utilise un modèle de langage déjà entraîné pour générer des réponses. C’est **l’inférence**.

## Commencez par un incident de notre AKS

Le 23 décembre, l’une de nos tâches finit en **56 secondes**. Son programme n’a pourtant tourné que **7 secondes**. Où sont passées les 49 secondes restantes ? Ouvrez [le cas KAI](../../nvidia-devops-labs/cas-aks.html#kai) et suivez la tâche B avant, pendant et après son placement.

```mermaid
flowchart LR
   Q["Tâche B créée"] -->|"49 s · aucun nœud"| D["T4 attribuée, le conteneur démarre"]
   D -->|"7 s · programme en cours"| F["Tâche terminée"]
```

Le délai est surtout dû à l’attente d’une place. Une T4 était réservée à Qwen. L’autre exécutait déjà le calcul A et la file de calcul n’avait droit qu’à un GPU. Même un programme instantané aurait laissé B attendre 49 secondes dans ces conditions. C’est pourquoi on commence par situer l’attente avant de choisir une solution. [Retrouver les heures et la règle de placement](tp-kai-2t4.md).

### Choisissez la question qui vous intéresse

| Si vous vous demandez… | Ouvrez cette explication |
|---|---|
| Comment une question devient-elle du texte ? | [Suivre une réponse du chat](00-premiers-pas.md) |
| Deux machines sont prêtes. Pourquoi le chat attend-il encore ? | [Lire le démarrage des T4 sur AKS](aks-t4/README.md) |
| Comment trois calculs peuvent-ils passer inaperçus à 0 % ? | [Observer CUDA sur une T4](../../nvidia-devops-labs/labs/S01/README.md) |
| Deux cartes servent-elles deux clients ou un seul calcul ? | [Comparer réplicas et calcul collectif](aks-t4/01-architecture.md) |
| Pourquoi la réponse habituelle arrive-t-elle plus vite alors que certaines personnes attendent davantage ? | [Lire les deux séries de 240 requêtes](tp-llmd-2t4.md) |
| Comment expliquer une panne et défendre une décision en entretien ? | [Parcours NVIDIA en douze chapitres](../../nvidia-devops-labs/README.md) |

Les [cinq cas illustrés](../../nvidia-devops-labs/cas-aks.html) se consultent en ouvrant le fichier local dans un navigateur. Les séances guidées ci-dessous expliquent ensuite les indicateurs du chat. Aucune connexion Azure n’est nécessaire.

## Pour apprendre les bases du SRE dans l’ordre

1. Ouvrez [le module 0 · Du clic au dernier mot](00-premiers-pas.md) et le [carnet de pratique](CARNET.md) côte à côte.
2. Lisez une ligne réelle du fichier des requêtes. Calculez le temps avant le premier morceau de texte, puis la durée totale.
3. Écrivez votre réponse dans vos notes avant de déplier le corrigé. Si vous savez expliquer pourquoi les deux temps diffèrent, passez au module 1.

**Tout le parcours se fait hors ligne.** Il suffit des fichiers du dépôt, d’une calculatrice et de quoi prendre des notes. Aucune connaissance préalable de Kubernetes, de Python ou des GPU n’est nécessaire. Les manipulations avec du code et les vérifications sur un lab déjà actif sont facultatives et signalées.

## Explorer les résultats à votre rythme

Ouvrez [`resultats.html`](resultats.html) depuis le dossier local de la formation. Le lecteur compare les 42 essais publiés, palier par palier. Pour commencer, choisissez [la saturation du 7B](resultats.html#paliers), puis passez de 3 à 4 requêtes par seconde. Le délai affiché diminue. Combien de réponses reste-t-il pour le mesurer ?

Le [guide des résultats](../../results/README.md) donne le corrigé et montre où vérifier chaque chiffre. Pour comprendre pourquoi les délais changent pendant un même essai, ouvrez [la conversation du 7B](resultats.html#conversation) et comparez les trois périodes.

## Quatre séances à votre rythme

Comptez environ **3 h** avec les exercices, hors approfondissements et atelier facultatif. Vous pouvez aussi faire un module par jour. Chaque module se termine par une note à conserver dans le carnet. Pour une première lecture, laissez les rubriques « Approfondir » et les défis facultatifs fermés.

### Séance 1 · Lire un essai de charge · 45 min

| Module | Décision à prendre | Durée |
|---|---|---:|
| [0 · Suivre une réponse](00-premiers-pas.md) | Quels délais décrivent ce que voit la personne devant le chat ? | 15 min |
| [1 · Pourquoi refaire trois fois le même test du chat ?](01-mesurer-sans-se-tromper.md) | Distinguer une fluctuation d’un gain et [comparer B et C sur les mêmes 300 demandes](01-mesurer-sans-se-tromper.md#rejeu). | 20 min |
| [2 · Combien de temps avant les premiers mots ?](02-classes-de-charge-et-sli.md) | Le chat a répondu aux 60 questions. Combien de fois l’écran est-il resté vide plus de 10 secondes ? | 10 min |

**Un nom de fichier vous bloque au module 1 ?** [Parcourez les 11 fichiers du premier essai](01-lire-les-fichiers.md). Chaque exemple part d’une question et montre où lire la réponse.

### Séance 2 · Fixer un objectif et répondre à une alerte · 40 min

| Module | Décision à prendre | Durée |
|---|---|---:|
| [3 · Objectif de service et budget d’erreur](03-slo-et-budget-derreur.md) | Combien de retards peut-on tolérer sur 60 envois ? | 20 min |
| [4 · Vitesse de consommation du budget](04-burn-rate-et-alertes.md) | Quand faut-il prévenir la personne d’astreinte ? | 20 min |

### Séance 3 · Examiner la capacité du service · 60 min

| Module | Décision à prendre | Durée |
|---|---|---:|
| [5 · Lire un GPU et sa file d’attente](05-lire-un-gpu.md) | Peut-on livrer 2 100 résultats en cinq minutes ? | 20 min |
| [6 · Démarrage à froid](06-demarrage-a-froid.md) | Une copie supplémentaire sera-t-elle prête pour un pic de quatre minutes ? | 20 min |
| [7 · Santé et efficacité du GPU](07-sante-et-efficacite-du-gpu.md) | Comment interpréter un test échoué et choisir un réglage pour le chat ? | 20 min |

**Entraînement facultatif · Astreinte GPU.** Dans le [simulateur hors ligne](../gpu/astreinte.html), prenez quatre décisions par incident. Commencez par le cas du GPU actif à 100 %. Pour chaque situation, rédigez une [relève dans le carnet](CARNET.md#astreinte-gpu) et comparez-la au [guide d’intervention](../gpu/ASTREINTE.md).

**TP facultatif · 20 min** — [Deux T4, 480 requêtes et un routeur llm-d](tp-llmd-2t4.md). À partir des mesures Azure, vérifiez qui a reçu le trafic et si le chat a répondu à temps. [Comparez la médiane et le p95 dans l’atelier](atelier.html#tp-llmd).

**TP facultatif · 10 min** — [Pourquoi KAI Scheduler a-t-il fait attendre le second calcul ?](tp-kai-2t4.md) Lisez les événements du cluster et [déplacez le curseur dans l’atelier](atelier.html#tp-kai) pour distinguer l’attente d’un GPU du temps d’exécution.

### Séance 4 · Assurer l’astreinte · 35 min

Dans [le module 8 · Le chat ralentit au fil de la conversation](08-mise-en-situation.md), partez d’un signalement, classez quatre requêtes, mesurez l’impact sur 150 envois, examinez les erreurs et proposez une action réversible. Rédigez la relève avant de lire les corrections. Huit critères vous indiquent les notions à retravailler.

## Réviser en manipulant les chiffres

L’[atelier interactif](atelier.html) propose **huit décisions**, une par module de 0 à 7. Comptez 10 à 15 minutes. Comparez les mesures, faites varier des hypothèses et obtenez une explication pour chaque réponse. Les deux TP sur T4 ont leur propre compteur. Ils restent facultatifs pour accéder au cas final du module 8.

Depuis chaque module, le lien « Réviser ce module » ouvre directement l’exercice correspondant dans une visionneuse qui accepte les pages locales. Dans votre copie du dépôt, ouvrez **`docs/formation/atelier.html`** avec un navigateur, par exemple en double-cliquant sur le fichier dans l’Explorateur Windows. Si une interface affiche le code de la page, ouvrez le fichier local directement. L’atelier fonctionne sans connexion, ne contacte aucun service et conserve la progression uniquement le temps de l’ouverture de la page. Pour garder vos réponses, utilisez le carnet.

## Comment vérifier les chiffres

Les exemples distinguent les mesures du lab, les règles configurées et les situations inventées pour apprendre. Quand vous hésitez, revenez à la question que la source permet de trancher.

| Ma question | Où regarder |
|---|---|
| Qu’a-t-on vraiment envoyé et reçu ? | [Archives de résultats](../../results/) et [mode d’emploi des fichiers](../reference/README.md) |
| Quels seuils applique le lab ? | [Objectifs par usage](../sre/SLO.md) et [configuration](../../gitops/observability/config/values.yaml) |
| Comment sont faits les calculs ? | [Réponses conformes côté client](../../tests/goodput.py) et [mesures côté serveur](../../tests/run_window.py) |
| Que signifie ce terme ? | [Glossaire](../sre/GLOSSAIRE.md) et [trajet d’une requête](../guide/02-architecture.md) |

Après la formation, utilisez le [dossier SRE](../sre/README.md) pour refaire un diagnostic, le [dossier GPU](../gpu/README.md) pour approfondir les compteurs et les [fiches des services](../services/00-index.md) pour retrouver le rôle d’un composant. Le [parcours général](../PARCOURS.md) situe ces lectures dans le reste du lab.
