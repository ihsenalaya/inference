# Module 2, partie A · Choisir le bon indicateur

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Partie B : où mesurer](02-approfondir-les-indicateurs.md)

> **La question du module.** « Les 60 questions ont reçu une réponse, sans aucune erreur. Pourquoi des utilisateurs se plaignent-ils ? »

| Fiche du module | |
|---|---|
| Niveau | Débutant, après le module 1 |
| Durée | Environ 50 min |
| Vous saurez | Définir un indicateur de service (SLI), l’adapter à chaque usage, calculer un débit utile |
| Vous y gagnez | Un tableau de bord qui devient rouge quand les utilisateurs souffrent, et qui reste vert le reste du temps |

## 1. Pourquoi ce module existe

Pour un serveur, une requête réussit quand elle ne produit pas d’erreur. Pour un utilisateur, elle réussit quand la réponse arrive **assez vite pour être utile**.

Une réponse correcte qui arrive après 40 secondes est un succès technique et un échec humain. Si vous comptez seulement les erreurs, votre tableau de bord affiche 100 % pendant que les gens quittent le site.

Ce module vous apprend à construire un indicateur qui dit la même chose que l’utilisateur.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Classe de charge** | Groupe de requêtes qui ont le même usage et la même attente. | Les questions sur documents. |
| **RAG** | Question accompagnée de documents que le modèle doit lire avant de répondre. | « Résume ce contrat de dix pages. » |
| **Limite (seuil)** | Durée au-delà de laquelle une réponse est considérée comme tardive. | 10 secondes pour le premier mot. |
| **SLI** | *Service Level Indicator*, indicateur de service. C’est une part de bonnes réponses, en pourcentage. | 91,7 % des premiers mots arrivent à temps. |
| **Réponse conforme** | Réponse sans erreur, qui respecte toutes les limites de sa classe. | Premier mot en 4 s, fin en 20 s. |
| **Débit utile (goodput)** | Nombre de réponses conformes par seconde. | 0,088 réponse conforme par seconde. |

## 3. Étape 1 · Un usage, une attente

On n’attend pas la même chose d’un chat et d’un traitement de nuit. Le lab définit donc quatre classes, avec leurs propres limites.

| Classe | Ce que fait l’utilisateur | Premier mot | Réponse complète | Pourquoi ces limites |
|---|---|---:|---:|---|
| **Chat** | Il pose une question courte et regarde l’écran. | 5 s | 30 s | Il croit à une panne si rien ne bouge. |
| **Documents** | Il joint un long texte. | 10 s | 30 s | Il sait que la lecture prend du temps et patiente un peu plus. |
| **Conversation** | Il enchaîne les questions. | 5 s | 30 s | L’historique s’allonge, mais il attend la même vivacité. |
| **Lot** | Il lance un travail et revient plus tard. | aucune | 300 s | Personne ne regarde l’écran. Seule la fin compte. |

**Ce qu’on y gagne.** Une réponse qui commence après 7 secondes est bonne pour un document et mauvaise pour un chat. Si vous mélangez les deux dans un seul chiffre, vous ne savez plus quoi corriger.

> **Piège.** Une moyenne sur toutes les classes peut rester verte alors qu’une classe entière va mal. Imaginez 900 questions de chat parfaites et 100 questions sur documents toutes en retard. L’indicateur global affiche 90 %. Pour les utilisateurs de documents, le service est en panne à 100 %.

## 4. L’essai du lab

**Pourquoi cet essai ?** On voulait savoir si le modèle 7B peut servir des questions sur documents avec une seule carte T4.

**Ce qu’on a fait.** Le 17 novembre 2026, après une minute d’échauffement, le banc a envoyé 60 questions en dix minutes. Chacune contenait en moyenne 2 700 tokens à lire. Les envois étaient irréguliers, comme de vrais utilisateurs.

**Ce qu’on a trouvé.**

| Résultat | Nombre |
|---|---:|
| Questions envoyées | 60 |
| Erreurs | 0 |
| Premier mot après 10 secondes | 5 |
| Réponse complète après 30 secondes | 2 |
| Réponses conformes aux deux limites | 53 |

![À gauche, les 60 réponses selon l’attente du premier mot et la durée totale, avec les limites de 10 et 30 secondes. À droite, les cinq débuts tardifs partent dans la même période de 13 secondes.](img/02-documents.png)

*Figure 2.1 · Les 60 questions sur documents. Chaque point est une personne qui attend.*

## 5. Étape 2 · Construire l’indicateur

#### Équation 2.1 · L’indicateur de service (SLI)

**À quoi elle sert.** Transformer des centaines de réponses en un pourcentage que toute l’équipe comprend.

```math
\text{SLI} = \frac{\text{bons événements}}{\text{événements valides}} \times 100
```

| Terme | Ce qu’il faut décider | Choix du lab pour le premier mot |
|---|---|---|
| Bon événement | Quand dit-on « c’est bien » ? | Le premier mot arrive en 10 s ou moins. |
| Événement valide | Quelles requêtes compte-t-on ? | Les questions de la classe documents. |

**Avec les chiffres du lab.**

- Premier mot à temps : (60 − 5) ÷ 60 = 55 ÷ 60 = **91,7 %**.
- Fin à temps : (60 − 2) ÷ 60 = 58 ÷ 60 = **96,7 %**.

**Comment lire le résultat.** Le problème de ce service se situe au début de la réponse, et non à la fin. On cherchera donc du côté de la lecture du document et de la file d’attente. On ne touchera pas à la vitesse d’écriture.

**Ce qu’on y gagne par rapport à un p95.** Le p95 de cet essai vaut 13,2 secondes. Il dit que la limite de 10 secondes est dépassée, sans dire pour combien de personnes. Le SLI le dit : 5 personnes sur 60. En plus, un pourcentage s’additionne correctement d’une heure à l’autre et d’un serveur à l’autre, ce que le p95 ne permet pas.

> **Référence.** Google recommande aussi d’écrire un SLI comme un rapport entre bons événements et total : [*SRE Workbook*, chapitre 2, « What to Measure: Using SLIs »](https://sre.google/workbook/implementing-slos/).

## 6. Étape 3 · Appliquer deux limites à la même réponse

Une réponse peut commencer à temps et finir trop tard. Pour compter les réponses vraiment bonnes, on vérifie les deux limites **sur la même ligne**.

| | Fin à temps | Fin tardive | Total |
|---|---:|---:|---:|
| **Début à temps** | **53** | 2 | 55 |
| **Début tardif** | 5 | 0 | 5 |
| **Total** | 58 | 2 | 60 |

#### Équation 2.2 · Compter sans retirer deux fois

**À quoi elle sert.** Obtenir le nombre de réponses conformes sans compter deux fois une réponse en retard au début **et** à la fin.

```math
\text{conformes} = \text{réussies} - \text{débuts tardifs} - \text{fins tardives} + \text{réponses en retard des deux côtés}
```

**Avec les chiffres du lab.** 60 − 5 − 2 + 0 = **53**.

**Pourquoi le dernier terme ?** Une réponse en retard deux fois serait retirée deux fois. On la rajoute une fois. Ici, aucune réponse ne cumule les deux retards, mais vous ne pouvez le savoir qu’en ouvrant le fichier.

**Ce qu’on y gagne.** Un compte juste. Sans ce dernier terme, une seule personne mécontente en vaudrait deux.

## 7. Étape 4 · Le débit utile

#### Équation 2.3 · Le débit utile (goodput)

**À quoi elle sert.** Savoir combien de personnes **satisfaites** le service produit par seconde. C’est le chiffre qui sert à dimensionner et à calculer un coût.

```math
\text{débit utile} = \frac{\text{réponses conformes}}{\text{durée de la mesure}}
```

**Avec les chiffres du lab.** 53 ÷ 600 s ≈ **0,088 réponse conforme par seconde**, soit 5,3 par minute.

**Ne confondez pas les deux divisions.**

| Je divise 53 par… | J’obtiens | Je réponds à la question |
|---|---:|---|
| 60 questions | 88,3 % | Quelle **part** des utilisateurs est bien servie ? |
| 600 secondes | 0,088 par seconde | À quel **rythme** le service produit-il des réponses utiles ? |

**Ce qu’on y gagne.** Vous comparez deux réglages sur le service rendu, et non sur la quantité de texte produite.

> **Côté production.** Un service qui termine 100 réponses par seconde, dont 60 trop tard, a un débit utile de 40. Ajouter des utilisateurs peut augmenter le débit total et réduire le débit utile. Vous verrez ce phénomène au module 5.

> **Référence.** Le mot *goodput* n’a pas partout le même sens. Ici, on compte les réponses conformes d’un essai. Dans [*DistServe*](https://arxiv.org/abs/2401.09670) (OSDI 2024), c’est le débit **maximal** par GPU qui respecte les limites pour une part fixée des requêtes, par exemple 90 %. C’est plus proche de la « capacité utile » du module 5. Avant de comparer deux chiffres, demandez la définition.

## 8. Étape 5 · Regarder quand les retards arrivent

Les cinq débuts tardifs ne sont pas répartis au hasard. Les cinq questions sont parties en **13 secondes**, sur un essai de dix minutes (figure 2.1, à droite). Au moment du dernier de ces envois, le client avait 7 requêtes en cours. La moyenne de l’essai est de 1,2.

**Ce que cela change.** Le service n’est pas « un peu lent tout le temps ». Il est correct presque toujours et mauvais pendant une courte vague. La réponse n’est pas la même : on cherchera à absorber les vagues, et non à accélérer chaque requête.

**Ce que l’on ne sait pas encore.** Les fichiers montrent que les retards et la vague coïncident. Ils ne prouvent pas la cause. Il faudrait rejouer les mêmes documents, une fois à intervalles réguliers, une fois groupés.

## 9. En production

### Les quatre qualités d’un bon indicateur

1. **Il suit l’utilisateur.** Quand il baisse, quelqu’un souffre vraiment.
2. **Il se mesure en continu**, sans travail manuel.
3. **Il désigne une classe**, pour qu’on sache où agir.
4. **Il se dit en une phrase.** « Part des questions sur documents dont le premier mot arrive en 10 secondes ou moins. »

### Bons et mauvais candidats

| Candidat | Verdict | Pourquoi |
|---|---|---|
| Part des premiers mots à temps, par classe | Bon | Il décrit une attente réelle. |
| Part des réponses complètes à temps, par classe | Bon | Il complète le précédent. |
| Part des requêtes sans erreur | Nécessaire, mais insuffisant | Il ne voit pas les réponses trop lentes. |
| Utilisation du GPU | Mauvais indicateur de service | Un GPU à 100 % peut très bien servir tout le monde (module 5). |
| Tokens par seconde | Mauvais indicateur de service | Il monte quand les réponses s’allongent (module 1, partie B). |

> **En production.** Gardez deux ou trois indicateurs par classe, pas davantage. Le lab suit la disponibilité, le premier mot et la fin de la réponse. Les mesures de la machine restent indispensables, mais elles servent à **expliquer**, après coup.

> **Référence.** Google conseille lui aussi une poignée d’indicateurs : [*SRE Book*, chapitre 4, « What Do You and Your Users Care About? »](https://sre.google/sre-book/service-level-objectives/). Le chiffre de deux ou trois est un choix de ce cours.

**Ce que ces indicateurs ne disent pas.** Une réponse rapide peut être fausse. Le délai et l’absence d’erreur ne mesurent pas la justesse du texte. Il faut une évaluation séparée, avec des questions dont on connaît la bonne réponse. Le lab ne l’a pas encore faite.

## 10. S’entraîner

### Exercice 1 · Le même usage sur un modèle plus petit

Le modèle 1,5B a reçu 150 questions sur documents. Aucune erreur, 5 débuts tardifs, 8 fins tardives, 137 réponses conformes. Calculez les deux SLI. Combien de réponses étaient en retard des deux côtés ? Où se situe le problème de ce modèle ?

<details>
<summary>Corrigé de l’exercice 1</summary>

- Premier mot : 145 ÷ 150 = **96,7 %**. Fin : 142 ÷ 150 = **94,7 %**.
- Retards des deux côtés : 137 − 150 + 5 + 8 = **0**.
- Le problème se situe à la fin de la réponse, contrairement au 7B. Avec le même usage, les deux modèles n’appellent pas la même action.

On ne peut pas en déduire que l’un est meilleur : le 1,5B recevait 0,5 question par seconde et le 7B seulement 0,1.

</details>

### Exercice 2 · Garder les échecs dans le compte

Sur 150 envois en conversation, le 7B a produit 6 échecs, 7 débuts tardifs, 9 fins tardives et aucune réponse en retard des deux côtés. Combien de réponses conformes ? Quelle part des utilisateurs est bien servie ? Un collègue divise par 144. A-t-il raison ?

<details>
<summary>Corrigé de l’exercice 2</summary>

Réussies : 150 − 6 = 144. Conformes : 144 − 7 − 9 + 0 = **128**. Part bien servie : 128 ÷ 150 = **85,3 %**.

Diviser par 144 donne 88,9 %. Ce chiffre répond à une autre question : « parmi ceux qui ont reçu une réponse, combien l’ont eue à temps ? » Les six personnes sans réponse sont aussi des utilisateurs. Pour parler de leur expérience, gardez 150.

</details>

### Exercice 3 · Écrire un indicateur

Votre entreprise ouvre un assistant vocal basé sur le même modèle. Rédigez un indicateur en une phrase et proposez une limite. Justifiez-la du point de vue de l’utilisateur.

<details>
<summary>Corrigé de l’exercice 3</summary>

Par exemple : « Part des questions vocales dont la première phrase commence à être prononcée en 1 seconde ou moins. » À l’oral, un silence de plusieurs secondes fait croire que l’appareil n’a pas entendu. La limite doit donc être bien plus courte que pour un chat écrit. Elle se vérifie ensuite avec de vrais utilisateurs.

</details>

### Exercice 4 · Choisir une limite qui informe

Le 30 décembre 2026, le lab a mesuré 900 réponses du modèle 7B à une question par seconde. 438 ont commencé en 0,5 seconde ou moins, 888 en 1 seconde ou moins, et les 900 en 5 secondes ou moins. Calculez le SLI pour chacune des trois limites. Laquelle choisissez-vous pour le chat ?

<details>
<summary>Corrigé de l’exercice 4</summary>

| Limite | SLI | Ce qu’il vous apprend |
|---:|---:|---|
| 0,5 s | 438 ÷ 900 = **48,7 %** | Toujours rouge. Cette carte ne peut pas lire une longue question aussi vite. |
| 1 s | 888 ÷ 900 = **98,7 %** | Il bouge dès que l’attente s’allonge un peu. |
| 5 s | 900 ÷ 900 = **100 %** | Toujours vert, même si l’attente passait de 0,9 à 4 secondes. |

La limite se choisit avec l’utilisateur, et non pour obtenir un beau chiffre. On peut garder 5 secondes comme engagement et suivre 1 seconde en interne, pour voir venir une dégradation.

</details>

## 11. À retenir

- Une réponse sans erreur peut être une mauvaise réponse si elle arrive trop tard.
- Un SLI est une part : bons événements divisés par événements valides.
- Chaque usage a ses propres limites. On ne mélange pas les classes.
- On vérifie toutes les limites sur la même requête.
- Le débit utile compte les réponses conformes par seconde. C’est lui qui mesure la valeur produite.
- Les mesures de la machine expliquent. Les mesures de l’utilisateur décident.

## 12. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Questions envoyées : **60** | `60` | [ligne 5](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L5) |
| Erreurs : **0** | `0` | [ligne 6](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L6) |
| Premier mot après 10 secondes : **5** | `5` | [ligne 9](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L9) |
| Fin après 30 secondes : **2** | `2` | [ligne 10](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L10) |
| Réponses conformes : **53** | `53` | [ligne 7](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L7) |
| Part bien servie : **88,3 %** | `0.8833` | [ligne 8](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L8) |
| Débit utile : **0,088 par seconde** | `0.088` | [ligne 11](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L11) |
| p95 du premier mot : **13,2 s** | `13.20766266300052` | [ligne 15](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L15) |

**Calculés dans le cours, donc absents des fichiers :** les deux SLI (91,7 % et 96,7 %) et la vague de 13 secondes, à partir des heures d’envoi.

**Les fichiers complets :**
<!-- lignes:fin -->

- Les 60 requêtes : [requests.csv](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv) (lignes 8 à 67) et leur bilan, [goodput.json](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json).
- Les limites de chaque classe : [values.yaml](../../gitops/observability/config/values.yaml), section `slo`.
- Le programme qui classe les réponses : [tests/goodput.py](../../tests/goodput.py).
- Les 900 réponses de l’exercice 4 : passages B01, B02 et B03 du [dossier du 30 décembre](../../results/2026-12-30-aks-t4-rejeu-bc/README.md), colonne `ttft_s`.
- Le même usage avec le 1,5B : [goodput.json](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json).

[Réviser dans l’atelier interactif](atelier.html#module-2) · [Suite : module 2, partie B](02-approfondir-les-indicateurs.md)
