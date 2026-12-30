# Carnet de progression

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Atelier interactif](atelier.html)

**À quoi il sert.** Lire un cours donne l’impression de savoir. Ce carnet vérifie que vous savez vraiment. Après chaque module, fermez-le, puis cochez seulement ce que vous pouvez expliquer à voix haute. Complétez ensuite la phrase : c’est celle que vous direz un jour à un collègue.

## Où en suis-je ?

| Niveau | Vous savez… | Modules |
|---|---|---|
| **1 · Débutant** | mesurer ce que vit l’utilisateur et dire si c’est acceptable | 0, 1A, 2A, 3 |
| **2 · Confirmé** | comparer deux réglages, régler une alerte, trouver la limite d’un GPU, préparer un pic | 1B, 1C, 2B, 4, 5, 6 |
| **3 · Expert** | mener une enquête, arbitrer entre attente, énergie et coût, partager un cluster | 7, 8, ateliers A et B |

## Module 0

[Comprendre le service et le métier](00-premiers-pas.md)

- [ ] J’explique la différence entre TTFT, TPOT et E2E sans mes notes.
- [ ] Je décris le trajet d’une question, de l’écran au GPU.
- [ ] Je cite les quatre questions à poser quand quelqu’un dit « c’est lent ».

**Ma phrase.** « La réponse a commencé après ___ s et s’est terminée après ___ s. Pour un ___, la limite est de ___ s. »

## Module 1

[Partie A](01-mesurer-sans-se-tromper.md) · [Partie B](01-approfondir-mesures.md) · [Partie C](01-comparer-deux-reglages.md) · [Fiche des fichiers](01-lire-les-fichiers.md)

- [ ] J’explique pourquoi la moyenne cache les personnes mal servies.
- [ ] Je calcule un p95 à la main sur vingt valeurs.
- [ ] Je calcule un écart-type et un coefficient de variation.
- [ ] Je sais dire si un écart dépasse le bruit.
- [ ] Je ne lis plus jamais un délai sans regarder le taux d’échec.
- [ ] J’écris la règle de décision et les garde-fous avant l’essai.
- [ ] Je compare par paires, et je regarde de combien.
- [ ] Je vérifie que la charge atteint la limite testée, et que la température n’a pas changé.

**Ma phrase.** « L’écart vaut ___ ± ___ s. Il est donc ___ (prouvé, incertain). Les échecs sont ___. »

**Ma décision.** « On cherchait au moins ___. On observe ___ sur ___ paires. On ___ (adopte, garde), parce que ___. »

## Module 2

[Partie A](02-classes-de-charge-et-sli.md) · [Partie B](02-approfondir-les-indicateurs.md)

- [ ] J’écris un indicateur en une phrase, avec sa classe et sa limite.
- [ ] Je compte les réponses conformes sans retirer deux fois la même.
- [ ] J’explique pourquoi un p95 de Prometheus est une estimation.
- [ ] Je choisis entre client, passerelle et moteur selon la question.

**Ma phrase.** « Part des ___ dont ___ en ___ s ou moins, mesurée à ___. »

## Module 3

[Objectif et budget d’erreur](03-slo-et-budget-derreur.md)

- [ ] Je distingue SLI, SLO et SLA.
- [ ] Je calcule un nombre de retards autorisés, arrondi dans le bon sens.
- [ ] Je traduis un objectif en minutes de panne.
- [ ] Je dis ce que l’équipe fait quand le budget est épuisé.

**Ma phrase.** « Sur ___ réponses, l’objectif autorise ___ retards. Nous en avons ___, soit ___ % du budget. »

## Module 4

[Alerter au bon moment](04-burn-rate-et-alertes.md)

- [ ] Je calcule une vitesse de consommation.
- [ ] Je retrouve 14,4 et 6 sans les avoir appris par cœur.
- [ ] J’explique le rôle de chacune des deux fenêtres.
- [ ] Je prévois au bout de combien de temps une alerte partira.

**Ma phrase.** « L’alerte est muette parce que la vitesse vaut ___ sur ___, pour un seuil de ___. »

## Module 5

[Lire un GPU et trouver sa limite](05-lire-un-gpu.md)

- [ ] J’explique pourquoi un GPU à 100 % peut très bien servir tout le monde.
- [ ] J’utilise la loi de Little pour vérifier une mesure.
- [ ] Je distingue capacité maximale et capacité utile.
- [ ] Je calcule un nombre de cartes, avec une marge.

**Ma phrase.** « La carte est ___ (bien employée, saturée) parce que la file vaut ___ et le premier mot arrive en ___ s. »

## Module 6

[Être prêt avant le pic](06-demarrage-a-froid.md)

- [ ] J’écris une durée de démarrage avec ses deux bornes.
- [ ] Je découpe un démarrage et je trouve l’étape qui bloque.
- [ ] Je calcule l’heure à laquelle il faut décider.

**Ma phrase.** « Une copie est prête ___ après la décision. Pour un pic à ___, je décide à ___. »

## Module 7

[Santé et rendement du GPU](07-sante-et-efficacite-du-gpu.md)

- [ ] Je lis la raison d’un test échoué avant d’accuser la carte.
- [ ] Je distingue un diagnostic et un rapport de santé.
- [ ] Je calcule des tokens par joule et un coût par million de tokens.
- [ ] J’annonce toujours le gain **et** ce que l’utilisateur perd.

**Ma phrase.** « Ce réglage économise ___, mais l’attente passe de ___ à ___ s. »

### Astreinte GPU

[Choisir un incident dans le simulateur](../gpu/astreinte.html) · [Vérifier la reprise](../gpu/ASTREINTE.md#quand-annoncer-la-reprise-)

Remplissez ces quatre lignes avant de lire la relève proposée. Écrivez « inconnu » quand une preuve manque.

1. De ___ à ___ UTC, pour le modèle ___, ___ envois sur ___ ont subi ___.
2. Sur la machine ___, la carte ___ et le pod ___ montrent ___. Il manque encore ___.
3. Je propose ___ car ___. Si ___ se produit, j’annule ce changement en ___.
4. Le service est ___. Pour confirmer la reprise, je vérifie ___ et je préviens ___.

## Module 8

[Prendre l’astreinte](08-mise-en-situation.md)

- [ ] Je suis les six étapes dans l’ordre, même sous pression.
- [ ] Je sépare ce qui est établi, probable et inconnu.
- [ ] Je fixe une condition d’arrêt avant d’agir.
- [ ] J’écris une relève en cinq lignes.
- [ ] Je découpe la durée d’une panne : détecter, réagir, rétablir.

**Ma phrase.** « Je sais que ___. Je pense que ___. J’ignore encore ___. En attendant, je fais ___. »

## Ateliers

### TP llm-d

[Router entre deux GPU](tp-llmd-2t4.md)

- [ ] Je prouve par un compteur que le routeur a servi.
- [ ] J’explique comment une médiane peut s’améliorer pendant que le p95 se dégrade.

### TP KAI

[Partager les GPU](tp-kai-2t4.md)

- [ ] Je sépare l’attente et le calcul.
- [ ] Je distingue les trois décideurs : combien, où, laquelle.

## Modèles à recopier

**Une observation que quelqu’un d’autre peut vérifier**

> **Observation.** Le client compte ___ réponses conformes sur ___ en ___ minutes.
>
> **Interprétation.** Je pense que ___.
>
> **Vérification.** Je regarde ___. Si je vois ___, je me suis trompé.

**Une relève en cinq lignes**

```text
1. Impact     : sur [période], [combien] utilisateurs ont subi [quoi].
2. Établi     : [ce qui est prouvé, avec la source].
3. Hypothèse  : [ce qui est probable], confirmé si [mesure].
4. Action     : [fait], puis [à faire].
5. Garde-fou  : retour en arrière si [condition]. Prévenir [qui].
```

[Retour au sommaire](README.md)
