# Atelier B · Partager les GPU entre plusieurs travaux

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Atelier A : router entre deux GPU](tp-llmd-2t4.md)

> **La question de l’atelier.** « Le cluster a deux cartes. Pourquoi mon calcul attend-il ? »

| Fiche de l’atelier | |
|---|---|
| Niveau | Avancé, après le module 5 |
| Durée | Environ 30 min |
| Vous saurez | Expliquer pourquoi un pod reste en attente, séparer attente et calcul, distinguer les trois décideurs d’un cluster GPU |
| Vous y gagnez | Vous agissez sur l’attente, qui prend presque tout le temps, au lieu d’optimiser un calcul déjà court |

## 1. Pourquoi cet atelier

Un cluster GPU est presque toujours partagé. Le chat, un traitement de nuit et une équipe de recherche veulent les mêmes cartes. Quelqu’un doit décider qui passe en premier. Ce décideur s’appelle un **ordonnanceur**.

Quand un calcul attend, l’utilisateur voit seulement : « Mon travail met une heure. » Il croit que le GPU est lent. Très souvent, son travail n’a pas encore commencé.

## 2. Les mots de l’atelier

| Mot | Définition simple | Exemple |
|---|---|---|
| **Ordonnanceur** | Programme qui choisit quand et sur quelle machine un travail démarre. | KAI Scheduler. |
| **File** | Groupe de travaux soumis aux mêmes règles de partage. | `inflab-batch` |
| **Plafond** | Nombre maximal de cartes qu’une file peut utiliser. | 1 carte. |
| **`Pending`** | État d’un pod créé, mais pas encore placé. | Il attend une carte. |
| **`Running`** | État d’un pod en cours d’exécution. | Il calcule. |

## 3. L’essai du lab

**Pourquoi cet essai ?** Voir, seconde par seconde, ce que vit un travail quand les cartes sont déjà prises.

**Ce qu’on a fait.** Le 23 décembre 2026, le cluster possédait deux T4. La première était réservée par le modèle 7B. On a lancé deux calculs, A puis B, qui demandaient chacun une carte entière.

**Ce qu’on a trouvé.**

| Calcul | Créé | Placé sur une machine | Terminé |
|---|---|---|---|
| A | 16:20:17 | 16:20:19 | 16:21:10 |
| B | 16:20:24 | 16:21:13 | 16:21:20 |

![Le calcul A occupe la carte de la seconde 2 à la seconde 53. Le calcul B attend 49 secondes, puis calcule pendant 7 secondes.](img/B-kai.png)

*Figure B.1 · Le calcul B dure 7 secondes. Son utilisateur en a attendu 56.*

## 4. Où est passé le temps de B ?

#### Équation B.1 · La part d’attente

**À quoi elle sert.** Savoir s’il faut accélérer le calcul ou obtenir une carte plus tôt.

```math
\text{part d'attente} = \frac{\text{temps d'attente}}{\text{temps d'attente} + \text{temps de calcul}} \times 100
```

**Avec les chiffres du lab.** 49 ÷ (49 + 7) = 49 ÷ 56 = **87,5 %**.

**Ce qu’on y gagne.** Imaginez que vous rendiez le calcul deux fois plus rapide. B finirait en 49 + 3,5 = 52,5 secondes au lieu de 56. Vous gagnez 6 %, au prix d’un gros travail d’optimisation. **Le temps perdu se trouve dans l’attente.** C’est là qu’il faut agir.

## 5. Pourquoi B attendait-il ?

Les événements du cluster donnent la raison : `OverLimit`. La file de B avait atteint son plafond d’une carte, déjà utilisée par A.

| Hypothèse | Vrai ici ? | Comment le savoir |
|---|---|---|
| L’image se télécharge lentement | Non | B n’a encore aucune machine : rien ne peut se télécharger. |
| La file a atteint son plafond | **Oui** | Message `OverLimit` dans les événements. |
| Il n’y a plus de carte libre | **Oui aussi** | Le modèle 7B garde l’autre carte. |

**Le piège.** Monter le plafond à 2 n’aurait rien changé : la deuxième carte était prise par le chat. À l’inverse, une carte libre n’aurait rien changé non plus sans relever le plafond. **Deux verrous fermaient la même porte.** Il fallait ouvrir les deux.

Quand A s’est terminé, B a démarré 3 secondes plus tard, sans intervention. L’ordonnanceur a fait son travail.

> **Côté utilisateur.** Dites aux gens où en est leur travail : « en attente d’une carte, position 2 » est bien plus acceptable que le silence. L’attente expliquée paraît plus courte.

## 6. Les trois décideurs d’un cluster GPU

On confond souvent ces trois rôles. Chacun répond à une question différente.

| Décideur | Question | Quand | Dans le lab |
|---|---|---|---|
| **Mise à l’échelle** | **Combien** de copies du modèle faut-il ? | Quand la file grandit | KEDA (module 6) |
| **Ordonnanceur** | **Où** et **quand** un travail obtient-il une carte ? | Avant le démarrage | Kubernetes ou KAI (cet atelier) |
| **Routeur** | **Quelle copie** répond à cette question ? | À chaque question | llm-d (atelier A) |

**Un exemple.** Le chat ralentit. KEDA demande une copie de plus. L’ordonnanceur cherche une carte libre et n’en trouve pas : la copie reste en attente. Le routeur, lui, continue d’envoyer les questions à la seule copie prête. Régler le routeur ne servirait à rien. Il faut une carte.

## 7. En production

> **En production.** Trois mesures suffisent pour piloter un cluster partagé.

1. **Le temps d’attente avant le démarrage**, par file. C’est ce que vivent vos équipes.
2. **Les cartes réservées mais inactives.** Une carte peut être bloquée par un travail qui ne calcule pas.
3. **Les travaux refusés et leur raison.** `OverLimit` appelle une discussion sur le partage. Un manque de cartes appelle un achat ou un arrêt.

**Une règle de partage saine.** Le chat garde ses cartes, car des personnes attendent. Le lot utilise ce qui reste et accepte d’être interrompu. On l’écrit à l’avance, pour ne pas en débattre pendant un pic.

## 8. S’entraîner

### Exercice 1 · Lire un pod en attente

Un pod est `Pending` depuis dix minutes. Citez les trois premières choses que vous vérifiez.

<details>
<summary>Corrigé de l’exercice 1</summary>

1. La **raison** dans les événements du pod (`kubectl describe pod`) : plafond atteint, manque de cartes, contrainte de placement.
2. Les **cartes libres** : combien sont réservées, et par qui ?
3. Les **règles de la file** : quel est son plafond, et qui l’utilise en ce moment ?

On ne regarde pas les performances du calcul : il n’a pas commencé.

</details>

### Exercice 2 · Faut-il une troisième carte ?

Un travail attend 40 minutes et calcule 20 minutes. Il est lancé une fois par nuit, et le résultat est attendu à 8 heures. Calculez la part d’attente. Achetez-vous une carte ?

<details>
<summary>Corrigé de l’exercice 2</summary>

40 ÷ 60 ≈ **67 %** d’attente. Pourtant, si le travail part à 2 heures du matin, il est prêt à 3 heures. Personne n’attend le résultat avant 8 heures. On n’achète rien. Une attente n’est un problème que si elle menace un objectif.

</details>

## 9. À retenir

- Séparez toujours l’attente et le calcul avant d’optimiser.
- Un pod `Pending` n’a rien téléchargé et rien calculé.
- Lisez la raison donnée par l’ordonnanceur au lieu de la deviner.
- Combien de copies, où les placer, laquelle répond : trois décisions, trois outils.

## 10. Où vérifier les chiffres

- Heures de création, de placement et de fin : [file.json](../../results/2026-12-23-tp-kai-2t4/file.json).
- Message `OverLimit` : [evenements.json](../../results/2026-12-23-tp-kai-2t4/evenements.json).
- Réglages de l’essai : [tests/kai](../../tests/kai/).

[Réviser dans l’atelier interactif](atelier.html#tp-kai) · [Retour au sommaire](README.md)
