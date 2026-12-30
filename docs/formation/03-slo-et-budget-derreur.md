# Module 3 · S’engager : objectif de service et budget d’erreur

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Glossaire complet](../sre/GLOSSAIRE.md)

> **La question du module.** « 55 réponses sur 60 commencent à temps. Est-ce suffisant ? »

| Fiche du module | |
|---|---|
| Niveau | Débutant, après le module 2 |
| Durée | Environ 50 min |
| Vous saurez | Écrire un objectif de service, calculer un budget d’erreur, le traduire en minutes de panne, décider quand ralentir les changements |
| Vous y gagnez | La question « est-ce grave ? » reçoit une réponse chiffrée, décidée à l’avance et acceptée par toute l’équipe |

## 1. Pourquoi ce module existe

Au module 2, vous avez calculé un indicateur : 91,7 % des premiers mots arrivent à temps. Est-ce bien ? Sans objectif, chacun répond selon son humeur. L’équipe produit trouve que c’est trop lent. L’équipe technique trouve que c’est normal. Le débat recommence à chaque incident.

Un **objectif de service** règle la question une fois pour toutes, avant l’incident.

### Pourquoi ne pas viser 100 % ?

- **C’est impossible.** Une machine tombe, un réseau coupe, une mise à jour prend du temps.
- **C’est trop cher.** Passer de 99 % à 99,9 % divise par dix les pannes autorisées. Il faut souvent une deuxième machine GPU, allumée en permanence.
- **C’est inutile au-delà d’un certain point.** Si la connexion de l’utilisateur échoue plus souvent que votre service, il ne verra pas la différence.
- **Cela bloque tout progrès.** Chaque changement comporte un risque. Avec un objectif de 100 %, on ne change plus rien.

L’idée fondatrice du SRE est là : **on décide combien d’échecs on accepte, et on utilise cette marge pour avancer.**

> **Référence.** Google, [*SRE Book*, chapitre 3, « Embracing Risk »](https://sre.google/sre-book/embracing-risk/). Son exemple : sur un téléphone fiable à 99 %, l’utilisateur ne distingue pas un service à 99,99 % d’un service à 99,999 %.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **SLI** | Ce que je **mesure**. | 91,7 % des premiers mots sont à temps. |
| **SLO** | Ce que je **vise**. *Service Level Objective*, objectif de service. | Au moins 95 % sur 30 jours. |
| **SLA** | Ce que je **promets par contrat**, avec une pénalité. *Service Level Agreement*. | 90 % garantis, sinon remboursement. |
| **Budget d’erreur** | La part de mauvaises réponses que l’objectif autorise. | 5 %. |
| **Fenêtre glissante** | Les 30 derniers jours, recalculés en permanence. Chaque jour, le plus ancien sort et le nouveau entre. | Du 1er au 30, puis du 2 au 31. |
| **Disponibilité** | Part des requêtes sans échec du service. | 99 %. |

**Pour ne plus les confondre.** Le SLI est le thermomètre. Le SLO est la température à ne pas dépasser. Le SLA est le contrat signé avec le client. On fixe toujours le SLO plus exigeant que le SLA, pour réagir avant de payer.

> **Référence.** Google sépare SLO et SLA par une question : que se passe-t-il si l’objectif est manqué ? Sans conséquence écrite, c’est un SLO. Voir le [*SRE Book*, chapitre 4](https://sre.google/sre-book/service-level-objectives/), qui conseille aussi un objectif interne plus strict que celui annoncé.

## 3. Étape 1 · Écrire un objectif que l’on peut vérifier

« Le chat doit répondre vite » ne se vérifie pas. Un bon objectif répond à cinq questions.

| Question | Choix du lab pour les documents |
|---|---|
| Quelles requêtes ? | La classe documents |
| Mesurées où ? | À la passerelle LiteLLM |
| Qu’est-ce qu’une bonne réponse ? | Premier mot en 10 secondes ou moins |
| Quelle proportion ? | Au moins 95 % |
| Sur quelle période ? | Les 30 derniers jours |

Mis bout à bout, cela donne une phrase.

> **L’objectif du lab.** Sur les 30 derniers jours, au moins 95 % des questions sur documents reçoivent leur premier mot en 10 secondes ou moins, mesuré à la passerelle.

**D’où sortent ces chiffres ?** On part de l’utilisateur : combien de temps accepte-t-il d’attendre ? On vérifie ensuite que le service peut le tenir. Enfin, on accepte de réviser l’objectif après quelques semaines. Un objectif copié sur une autre entreprise ne vaut rien.

> **Référence.** Google conseille plutôt une fenêtre glissante de quatre semaines, soit 28 jours : [*SRE Workbook*, chapitre 2, « Choosing an Appropriate Time Window »](https://sre.google/workbook/implementing-slos/). Elle contient toujours le même nombre de week-ends. Le lab a choisi 30 jours.

Le lab ajoute deux autres objectifs par classe : 95 % de réponses complètes dans leur délai, et 99 % de disponibilité. **On juge chaque objectif séparément.** Une bonne fin ne rattrape pas un mauvais début.

## 4. Étape 2 · Calculer le budget d’erreur

#### Équation 3.1 · La part autorisée

**À quoi elle sert.** Transformer un objectif en droit à l’erreur.

```math
\text{budget} = 100\,\% - \text{SLO}
```

**Exemples.** Un objectif de 95 % donne un budget de **5 %**. Un objectif de 99 % donne **1 %**.

**Ce qu’on y gagne.** On remplace « aucune erreur n’est permise » par une réserve que l’on peut suivre et dépenser.

#### Équation 3.2 · Le nombre de mauvaises réponses autorisées

**À quoi elle sert.** Passer d’un pourcentage abstrait à un nombre de personnes.

```math
\text{autorisées} = N \times (1 - \text{SLO})
```

| Symbole | Signification | Ici |
|---|---|---|
| N | Nombre de réponses sur la période | 60 |
| SLO | Objectif écrit comme une part | 0,95 |

**Avec les chiffres du lab.** 60 × 0,05 = **3 retards autorisés**. Le modèle 7B en a produit 5.

**Ce qu’on y gagne.** « 5 % » ne parle à personne. « Trois personnes au maximum » fait comprendre l’enjeu à toute l’équipe.

![Soixante cases. 55 réponses à temps, 3 retards autorisés par le budget, 2 retards en trop.](img/03-budget.png)

*Figure 3.1 · Le budget rend la situation visible : deux personnes de trop ont attendu.*

**Attention à l’arrondi.** Le nombre de retards autorisés s’arrondit vers le **bas**. Pour 150 réponses, 150 × 0,05 = 7,5 : on autorise 7 retards. Avec 8, on serait à 94,7 %, sous l’objectif.

## 5. Étape 3 · Suivre la consommation du budget

#### Équation 3.3 · La part de budget consommée

**À quoi elle sert.** Savoir où l’on en est, comme on regarde ce qu’il reste sur un compte.

```math
\text{budget consommé} = \frac{\text{mauvaises réponses}}{\text{mauvaises réponses autorisées}} \times 100
```

**Avec les chiffres du lab.** 5 ÷ 3 × 100 = **167 %**. À l’échelle de cet essai, le budget est dépassé.

**Exemple sur 30 jours (chiffres inventés).** Le service a traité 1 000 questions, dont 28 en retard. Le budget autorise 1 000 × 0,05 = 50 retards. On a consommé 28 ÷ 50 = **56 %**. Il reste 22 retards avant la limite.

**Ce qu’on y gagne.** « 97,2 % de réponses à temps » rassure tout le monde et ne déclenche rien. « 56 % du budget consommé au milieu du mois » appelle une décision. Les deux phrases décrivent pourtant la même situation.

## 6. Étape 4 · Traduire le budget en minutes de panne

Pour la disponibilité, on aime raisonner en temps. Imaginons un trafic régulier et une panne totale.

#### Équation 3.4 · Le temps de panne autorisé

**À quoi elle sert.** Comparer votre objectif au temps qu’il vous faut pour réparer.

```math
\text{panne autorisée} = \text{durée de la période} \times (1 - \text{SLO})
```

**Exemple.** Trente jours représentent 30 × 24 × 60 = 43 200 minutes. À 99 %, on autorise 43 200 × 0,01 = 432 minutes.

| Objectif | Panne totale autorisée sur 30 jours |
|---:|---:|
| 95 % | 36 heures |
| 99 % (choix du lab) | 7 h 12 min |
| 99,9 % | 43 min |
| 99,99 % | 4 min 19 s |

**Le lien avec un cluster GPU.** Dans le lab, il a fallu 12 minutes et 1 seconde entre la création d’une machine GPU et un modèle prêt à répondre. Si cette machine est la seule, une panne coûte au moins ce temps.

| Objectif | Budget sur 30 jours | Part consommée par **une** panne de 12 min 1 s |
|---:|---:|---:|
| 99 % | 432 min | 2,8 % |
| 99,9 % | 43,2 min | 27,8 % |
| 99,99 % | 4,3 min | 278 %, objectif perdu |

**Ce qu’on y gagne.** Avec un seul GPU, promettre 99,99 % est impossible, quel que soit votre talent. Le calcul le montre avant la signature du contrat.

## 7. Étape 5 · Décider avec le budget

Le budget d’erreur est un outil de décision. L’équipe écrit la règle à l’avance, quand tout va bien.

| Budget restant | Ce que fait l’équipe |
|---|---|
| Plus de 50 % | On avance : nouveautés, essais, mises à jour. |
| De 20 à 50 % | On continue, avec des déploiements plus prudents. |
| Moins de 20 % | On reporte les changements risqués. On corrige les causes connues. |
| Épuisé | On arrête les nouveautés. Seules les corrections de fiabilité passent. |

Ces seuils sont un exemple. L’important est de les fixer ensemble et de les respecter.

> **Référence.** Un exemple de règle complète : Google, [*SRE Workbook*, « Error Budget Policy »](https://sre.google/workbook/error-budget-policy/). L’accord entre produit et exploitation est expliqué dans le [*SRE Book*, chapitre 3, « Motivation for Error Budgets »](https://sre.google/sre-book/embracing-risk/).

> **En production.** Le budget réconcilie deux équipes. Le produit veut livrer vite. L’exploitation veut de la stabilité. Tant qu’il reste du budget, on livre. Quand il est vide, on stabilise. Plus personne n’a besoin de se disputer.

> **Côté utilisateur.** Le budget l’oblige aussi à être vu. Une équipe qui consomme son budget sait que des personnes ont attendu, même si personne ne s’est plaint.

## 8. Étape 6 · Ne pas conclure trop vite

Notre essai a duré dix minutes. L’objectif porte sur 30 jours. Que peut-on dire ?

#### Équation 3.5 · Le poids d’une seule réponse

**À quoi elle sert.** Savoir si un résultat repose sur assez de réponses.

```math
\text{poids d'une réponse} = \frac{100}{N}
```

**Avec les chiffres du lab.** 100 ÷ 60 ≈ 1,7. Une seule réponse déplace l’indicateur de **1,7 point**. Deux réponses plus rapides auraient suffi pour atteindre 95 %.

**Ce qu’on y gagne.** Vous savez si vous avez le droit de conclure. Avec 60 réponses, un écart de 3 points tient à deux personnes. Avec 10 000 réponses, chacune ne pèse plus que 0,01 point.

| On peut dire | On ne peut pas dire |
|---|---|
| « Sur cet essai, le début des réponses dépasse le budget. Il faut l’examiner. » | « Le service ne tient pas son objectif. » |

Pour juger l’objectif, il faut 30 jours de mesures. Le Prometheus du lab n’en conserve que 7. **C’est un oubli fréquent** : on définit un objectif mensuel et on efface les données chaque semaine.

## 9. En production

### Compter les requêtes, pas les pourcentages

Imaginez deux périodes de cinq minutes. La nuit, 1 retard sur 10 requêtes, soit 10 %. Le jour, 1 retard sur 90 requêtes, soit 1,1 %.

- La moyenne des pourcentages donne (10 + 1,1) ÷ 2 = 5,6 %. L’objectif semble dépassé.
- Le vrai calcul donne 2 retards sur 100 requêtes, soit 2 %. L’objectif est tenu.

Un creux de trafic ne doit pas peser autant qu’une heure de pointe. On additionne d’abord les requêtes, puis on divise.

### La liste de contrôle d’un objectif

- [ ] Il tient en une phrase que le support client comprend.
- [ ] Il est mesuré automatiquement, au bon endroit.
- [ ] Les mesures sont conservées au moins aussi longtemps que la période.
- [ ] Quelqu’un a le droit d’arrêter les changements quand le budget est vide.
- [ ] Une date de révision est fixée.

## 10. S’entraîner

### Exercice 1 · Arrondir dans le bon sens

Le modèle 1,5B a reçu 150 questions sur documents : 5 débuts tardifs, 8 fins tardives, aucune erreur. L’objectif est de 95 % pour chaque délai. Lesquels sont tenus ? De combien ?

<details>
<summary>Corrigé de l’exercice 1</summary>

150 × 0,05 = 7,5, donc **7 retards autorisés** par objectif.

- Début : 5 retards. Objectif tenu, avec 2 retards de marge.
- Fin : 8 retards. Objectif manqué d’**une seule** réponse (142 ÷ 150 = 94,7 %).

À une réponse près, la conclusion change. On répète l’essai avant de décider.

</details>

### Exercice 2 · Faire glisser la fenêtre

Sur 30 jours, un service compte 1 000 questions et 28 retards. Le jour le plus ancien contenait 40 questions et 8 retards. Il sort de la fenêtre. La nouvelle journée apporte 40 questions et 30 retards. L’objectif est de 95 %. Où en est le budget ?

<details>
<summary>Corrigé de l’exercice 2</summary>

Questions : 1 000 − 40 + 40 = 1 000. Retards : 28 − 8 + 30 = **50**. Le budget autorise 50 retards. Il est consommé à **100 %** : l’objectif est tenu de justesse, et un retard de plus le ferait manquer. Une seule mauvaise journée a produit 30 des 50 retards autorisés, soit 60 % du budget de la période.

</details>

### Exercice 3 · Refuser une promesse

Un client demande 99,9 % de disponibilité. Vous avez un seul GPU, et il faut 12 minutes pour remettre le service en route après une panne de machine. Combien de pannes de ce type pouvez-vous subir par mois ? Que proposez-vous ?

<details>
<summary>Corrigé de l’exercice 3</summary>

Le budget est de 43,2 minutes. 43,2 ÷ 12 = 3,6, donc **3 pannes au maximum**, et plus rien pour les mises à jour ou les erreurs. C’est trop fragile. On peut proposer une deuxième copie du modèle sur une autre machine, avec son coût, ou un objectif de 99 % avec un seul GPU. Le client choisit en connaissance de cause.

</details>

### Exercice 4 · Une demi-panne

Deux copies du modèle se partagent le trafic. L’une s’arrête pendant 12 minutes et la moitié des requêtes échouent. L’objectif est de 99,9 %. Quelle part du budget est consommée ? Pourquoi ce calcul peut-il être faux ?

<details>
<summary>Corrigé de l’exercice 4</summary>

La moitié des requêtes pendant 12 minutes équivaut à 6 minutes de panne totale : 6 ÷ 43,2 ≈ **14 %** du budget.

En réalité, tout dépend de la copie restante. Si elle peut absorber tout le trafic, il n’y a aucun échec. Si elle ne suit pas, la file s’allonge et les réponses arrivent trop tard, sans produire d’erreur. L’objectif de disponibilité reste vert, et l’objectif de délai devient rouge. C’est pourquoi il faut les deux.

</details>

## 11. À retenir

- **SLI** : je mesure. **SLO** : je vise. **SLA** : je promets.
- Le budget d’erreur vaut 100 % moins l’objectif. C’est un droit à l’erreur, à dépenser avec intelligence.
- Le nombre de retards autorisés s’arrondit vers le bas.
- Comparez le temps de panne autorisé au temps nécessaire pour redémarrer un GPU.
- Un budget sans règle de décision ne sert à rien.
- Un essai de dix minutes donne une alerte, pas un bilan mensuel.

## 12. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Réponses de l’essai : **60** | `60` | [ligne 5](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L5) |
| Premiers mots en retard : **5** | `5` | [ligne 9](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L9) |
| Objectif de délai : **95 %** | `0.95` | [ligne 23](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L23) |
| Objectif de disponibilité : **99 %** | `0.99` | [ligne 25](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json#L25) |
| Période de l’objectif : **30 jours** | `30` | [ligne 44](../../gitops/observability/config/values.yaml#L44) |
| Conservation des mesures : **7 jours** | `7` | [ligne 25](../../gitops/observability/kube-prometheus-stack/values.yaml#L25) |

**Calculés dans le cours, donc absents des fichiers :** les retards autorisés, la part de budget consommée et les minutes de panne.

**Les fichiers complets :**
<!-- lignes:fin -->

- Les 60 réponses : [goodput.json](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json).
- Les objectifs configurés : [values.yaml](../../gitops/observability/config/values.yaml), section `slo`.
- La durée de démarrage : [module 6](06-demarrage-a-froid.md) et [mesures de référence](../BASELINE.md).
- La conservation de 7 jours : [configuration de Prometheus](../../gitops/observability/kube-prometheus-stack/values.yaml).

[Réviser dans l’atelier interactif](atelier.html#module-3) · [Suite : module 4](04-burn-rate-et-alertes.md)
