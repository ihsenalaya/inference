# Module 2 · Combien de temps avant les premiers mots ?

> « Quand je joins un document, j’attends longtemps avant de voir les premiers mots. »

**Sur 60 questions, combien de fois a-t-on attendu plus de 10 secondes avant les premiers mots ?** On va lire deux exemples du lab, puis compter les retards sur tout l’essai.

Pourquoi regarder le début de la réponse ? Parce que le chat peut finir à temps alors que les premiers mots ont tardé à apparaître.

## 1. Avant le test, choisir ce qu’on chronomètre

Imaginez que vous cliquez sur « Envoyer ». Le chronomètre démarre. On le lit deux fois.

```text
Envoi de la question       Premiers mots visibles        Réponse complète
        0 s ────────────────────────┬───────────────────────────┬
        └──── attente du début ─────┘                           │
        └──────────────── durée totale ─────────────────────────┘
```

Pour les documents, le lab autorise **10 secondes pour les premiers mots** et **30 secondes pour la réponse complète**. Les 30 secondes incluent l’attente du début.

Pour le chat court, la première limite est de 5 secondes. Chaque groupe de questions ayant le même usage forme une **classe de charge**. L’équipe a écrit [ses règles dans `values.yaml`](../../gitops/observability/config/values.yaml#L48-L57). Les documents y portent le nom `rag`.

## 2. Pendant le test, envoyer les questions

Sur Azure, **inference-perf** a simulé les utilisateurs. Ce programme envoyait chaque question avec un texte long au modèle Qwen 7B sur une carte NVIDIA T4. Le texte était déjà fourni. Le test ne mesurait donc pas la recherche de documents.

Le programme a enregistré le plan de l’essai dans [`config.yaml`](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/config.yaml#L42-L54). Sous `stages`, les deux valeurs de `duration` (60 puis 600 secondes) correspondent aux deux étapes de l’essai du 17 novembre.

1. **Échauffement** · En une minute, le programme a envoyé 6 questions pour préparer le service. On les écarte du calcul car on veut mesurer un service déjà en activité.
2. **Mesure** · Pendant les 10 minutes suivantes, il a envoyé les **60 questions** qui nous intéressent.

## 3. Après le test, lire deux réponses

La tâche de test a rangé les mesures dans [`requests.csv`](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv), un tableau avec une ligne par question. Pour retrouver les deux temps du schéma, lisez ces colonnes.

- **Début** · `ttft` donne le nombre de secondes avant que le programme reçoive le premier morceau de texte, appelé *token*. C’est notre estimation de l’attente devant l’écran.
- **Fin** · `end − start` donne la durée totale en secondes. On soustrait l’instant de l’envoi à celui de la fin.

| Ligne du tableau | Premiers mots | Réponse complète | Où est le retard ? |
|---|---:|---:|---|
| [Ligne 23](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv#L23) | **13,62 s** | 21,58 s | Au début. L’attente dépasse 10 s. |
| [Ligne 55](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv#L55) | 5,12 s | **30,92 s** | À la fin. Les premiers mots arrivent à temps. |

**La ligne 23 illustre la plainte.** Si on vérifiait seulement que la réponse arrive en 30 secondes, elle passerait le test.

## 4. Compter les 60 réponses et conclure

Le [programme `goodput.py`](../../tests/goodput.py) vérifie les deux délais sur chaque ligne et écrit le [bilan `goodput.json`](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L4-L11).

- **60** questions ont reçu une réponse sans erreur (`errors` vaut 0).
- **5** réponses ont commencé trop tard (`bad_ttft`). Il reste **60 − 5 = 55 débuts à temps**.
- Parmi ces 55, **2** réponses ont fini trop tard (`bad_e2e`). Il reste **55 − 2 = 53 réponses dans les deux délais** (`good`).

**On a attendu plus de 10 secondes avant les premiers mots 5 fois sur 60.** Les deux fins tardives ne changent rien à ce décompte.

La part des réponses qui commencent à temps est notre **indicateur de qualité de service** (SLI). Ici, il vaut **55 ÷ 60 × 100 ≈ 91,7 %**.

Au [module 3](03-slo-et-budget-derreur.md), on verra si ce résultat atteint l’objectif du lab.

[Refaire l’exercice](atelier.html#module-2) · [Mon carnet](CARNET.md#module-2) · [Pour aller plus loin](02-approfondir-les-indicateurs.md)
