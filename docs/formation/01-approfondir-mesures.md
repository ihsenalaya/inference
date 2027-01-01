# Module 1, partie B · Savoir si un résultat est solide

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Partie A : résumer 300 attentes](01-mesurer-sans-se-tromper.md) · [Partie C : mener une vraie comparaison](01-comparer-deux-reglages.md) · [Fiche : lire les fichiers](01-lire-les-fichiers.md)

> **La question du module.** « Le chat commence à répondre une demi-seconde plus tôt. Est-ce grâce à mon réglage ? »

| Fiche du module | |
|---|---|
| Niveau | Débutant, après la partie A |
| Durée | Environ 60 min |
| Vous saurez | Mesurer le bruit d’un test, calculer un écart-type et un coefficient de variation, comparer deux réglages, lire une marge d’erreur |
| Vous y gagnez | Vous ne déploierez plus un changement qui ne change rien, et vous verrez celui qui dégrade le service |

## 1. Pourquoi ce module existe

**La situation.** Vous changez un réglage de vLLM. Vous lancez un test. L’attente du premier mot passe de 2,4 à 1,9 seconde. L’équipe veut installer ce réglage partout ce soir.

**Le risque.** Si vous relancez le même test sans rien changer, vous obtiendrez un autre chiffre. Le gain vient peut-être du hasard. Déployer sur cette base fait courir trois dangers.

- On ajoute de la complexité pour rien.
- On croit le problème réglé, alors que les utilisateurs attendent toujours autant.
- On peut même dégrader le service sans le voir.

**Ce que vous allez apprendre.** Avant de mesurer un changement, on mesure d’abord de combien le résultat bouge tout seul. Ensuite seulement, on compare.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Réglage A** | La configuration actuelle. On l’appelle aussi la référence. | vLLM tel qu’il tourne aujourd’hui. |
| **Réglage B** | La même configuration avec un seul changement. | Une limite différente sur le nombre de requêtes simultanées. |
| **Répétition** | Le même test, relancé sans rien changer. | Trois essais identiques. |
| **Bruit de mesure** | La variation du résultat quand rien n’a changé. | 1,65 s au premier essai, 2,86 s au troisième. |
| **Étendue** | Différence entre le plus grand et le plus petit résultat. | 1,203 s. |
| **Écart-type** | Distance habituelle entre un résultat et la moyenne. | 0,626 s. |
| **Coefficient de variation (CV)** | L’écart-type exprimé en pourcentage de la moyenne. | 29,1 %. |
| **Marge d’erreur** | Zone d’incertitude autour d’un écart mesuré. | ± 0,59 s. |
| **Débit de texte** | Nombre de tokens produits par seconde, toutes réponses confondues. | 148,7 tokens/s. |

<a id="comparabilite"></a>
## 3. Étape 1 · Répéter le même test sans rien changer

**Pourquoi cet essai ?** Pour connaître la taille des variations « naturelles ». C’est l’étalon auquel vous comparerez tous les gains annoncés.

**Ce qu’on a fait.** Le 17 novembre 2026, le lab a lancé trois fois le même test : même modèle 7B, même carte T4, même rythme d’une question par seconde, même durée, même échauffement. Aucun réglage n’a changé entre les trois. Seules les questions, tirées au hasard à chaque essai, variaient un peu : leur longueur moyenne va de 509 à 522 tokens. En production aussi, les questions changent d’une heure à l’autre.

**Ce qu’on a trouvé.** Chaque essai résume 300 questions par un seul p95.

| Essai | Questions mesurées | Attente du premier mot, p95 |
|---|---:|---:|
| 1 | 300 | 1,652 s |
| 2 | 300 | 1,954 s |
| 3 | 300 | 2,855 s |

![Trois essais identiques. Les p95 valent 1,652, 1,954 et 2,855 secondes autour d’une moyenne de 2,153 secondes.](img/01b-trois-essais.png)

*Figure 1.2 · Trois mesures du même service. La zone bleue montre la dispersion habituelle autour de la moyenne.*

#### Équation 1.6 · L’étendue

**À quoi elle sert.** Voir en une soustraction jusqu’où le résultat peut bouger.

```math
\text{étendue} = \text{maximum} - \text{minimum}
```

**Avec les chiffres du lab.** 2,855 − 1,652 = **1,203 s**.

**Ce qu’on y gagne.** Votre gain d’une demi-seconde est plus petit que cette variation spontanée. Avec un seul essai de chaque côté, il ne prouve rien.

<a id="variation"></a>
<a id="bruit"></a>
## 4. Étape 2 · Donner un chiffre au bruit

L’étendue ne regarde que les deux extrêmes. On veut un chiffre qui utilise tous les essais. On l’obtient en trois calculs : la moyenne, l’écart-type, puis le pourcentage.

#### Équation 1.7 · La moyenne

**À quoi elle sert.** Trouver le centre des mesures.

```math
\bar{x} = \frac{x_1 + x_2 + \dots + x_n}{n}
```

| Symbole | Signification | Ici |
|---|---|---|
| x̄ (« x barre ») | Moyenne des mesures | à calculer, en secondes |
| x<sub>1</sub>, x<sub>2</sub>… x<sub>n</sub> | Chaque mesure, dans l’ordre des essais | 1,652 ; 1,954 ; 2,855 s |
| n | Nombre d’essais | 3 |

**Avec les chiffres du lab.** (1,652 + 1,954 + 2,855) ÷ 3 = **2,154 s**. Le programme du lab, qui garde toutes les décimales, trouve 2,153 s.

**Ce qu’on y gagne.** Un point de repère. Sans lui, on ne peut pas dire si un essai est haut ou bas.

#### Équation 1.8 · L’écart-type

**À quoi elle sert.** Dire de combien une mesure s’éloigne habituellement du centre, dans la même unité que la mesure.

```math
s = \sqrt{\frac{(x_1 - \bar{x})^2 + (x_2 - \bar{x})^2 + \dots + (x_n - \bar{x})^2}{n - 1}}
```

| Symbole | Signification | Ici |
|---|---|---|
| s | Écart-type | à calculer, en secondes |
| x̄ (« x barre ») | Moyenne des mesures | 2,154 s |
| x − x̄ | Écart d’une mesure à la moyenne | une ligne du tableau |
| n | Nombre d’essais | 3 |

**Le calcul, pas à pas.**

| Essai | p95 | Écart à la moyenne | Écart au carré |
|---|---:|---:|---:|
| 1 | 1,652 s | −0,502 s | 0,252 |
| 2 | 1,954 s | −0,200 s | 0,040 |
| 3 | 2,855 s | +0,701 s | 0,491 |
| Somme | | ≈ 0 | **0,783** |

1. **On met les écarts au carré.** Sans cela, les écarts négatifs et positifs s’annulent, et la somme vaut toujours zéro. Le carré rend tout positif et donne plus de poids aux grands écarts.
2. **On divise par n − 1 = 2.** On obtient 0,783 ÷ 2 ≈ 0,392. Ce nombre s’appelle la **variance**. On divise par 2 et non par 3, car la moyenne a été calculée avec ces mêmes trois valeurs. Une fois la moyenne et deux valeurs connues, la troisième est imposée. Il ne reste que deux informations libres.
3. **On prend la racine carrée** pour revenir en secondes. √0,392 ≈ **0,626 s**.

**Comment lire le résultat.** D’un essai à l’autre, le p95 s’écarte de la moyenne d’environ 0,6 seconde, alors que rien n’a changé.

**Ce qu’on y gagne.** Une règle pour juger un gain annoncé. Un gain de 0,02 seconde disparaît à côté de 0,6. Une demi-seconde est du même ordre que le bruit : on ne peut pas conclure.

#### Équation 1.9 · Le coefficient de variation

**À quoi elle sert.** Comparer le bruit de deux mesures qui n’ont ni la même taille ni la même unité.

```math
\text{CV} = \frac{s}{\bar{x}} \times 100
```

Ici, s est l’écart-type et x̄ la moyenne, calculés juste avant.

**Avec les chiffres du lab.** 0,626 ÷ 2,154 × 100 ≈ **29,1 %**.

| Ce que 29,1 % veut dire | Ce que 29,1 % ne veut pas dire |
|---|---|
| Le p95 bouge habituellement d’environ 29 % autour de sa moyenne. | 29 % des utilisateurs attendent trop longtemps. |
| Un gain de 10 % sur un seul essai est invisible. | Un gain de 30 % est automatiquement prouvé. |

**Ce qu’on y gagne.** On peut comparer le bruit de deux mesures différentes. Des secondes et des tokens ne se comparent pas. Deux pourcentages, si.

### Toutes les mesures ne sont pas aussi bruyantes

Le même calcul, appliqué aux mêmes trois essais, donne des résultats très différents selon l’indicateur.

![Bruit de sept indicateurs. Les réponses par seconde varient de 0,2 %, le débit de texte de 2,7 %, la médiane du premier mot de 10,5 %, le p95 du premier mot de 29,1 %.](img/01b-bruit.png)

*Figure 1.3 · Plus on regarde les cas extrêmes, plus le chiffre bouge d’un essai à l’autre.*

<!-- bruit-debits:debut -->
**D’où viennent ces pourcentages ?** Voici les résultats des trois essais pour trois des sept indicateurs. Cliquez sur une valeur pour la voir dans le fichier. Les trois dernières colonnes sont calculées avec toutes les décimales.

| Indicateur | Essai 1 | Essai 2 | Essai 3 | Moyenne | Écart-type | **Bruit (CV)** |
|---|---:|---:|---:|---:|---:|---:|
| Réponses par seconde | [0,979](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L113) | [0,977](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L113) | [0,980](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L113) | 0,978 | 0,0017 | **0,2 %** |
| Débit de texte, en tokens/s | [146,0](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L111) | [140,9](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L111) | [148,7](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L111) | 145,2 | 3,96 | **2,7 %** |
| Attente du premier mot, p95, en secondes | [1,652](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L88) | [1,954](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L88) | [2,855](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L88) | 2,153 | 0,626 | **29,1 %** |

**Le calcul pour le débit de texte.** Ce sont les équations 1.7, 1.8 et 1.9, avec d’autres nombres.

1. **La moyenne.** (146,0 + 140,9 + 148,7) ÷ 3 = **145,2 tokens/s**.
2. **Les écarts à la moyenne.** +0,8, −4,3 et +3,5 tokens/s.
3. **L’écart-type.** Les carrés valent 0,64, 18,49 et 12,25. Leur somme vaut 31,38. On divise par 2, puis on prend la racine : √15,69 ≈ **3,96 tokens/s**.
4. **Le bruit.** 3,96 ÷ 145,2 × 100 ≈ **2,7 %**.

**Comment s’en servir.** Le réglage n’a pas changé entre les trois essais. Ces écarts sont donc du bruit, pas un progrès. Après un changement de réglage, comparez l’écart obtenu à ce bruit.

| Vous observez, sur un seul essai | Bruit habituel | Ce que vous pouvez en dire |
|---|---:|---|
| Le p95 du premier mot baisse de 10 % | 29,1 % | Rien. Il bouge davantage tout seul. |
| Le débit de texte monte de 20 % | 2,7 % | L’écart dépasse nettement le bruit. Il reste à vérifier la longueur des réponses ([étape 3](#debit)) et à répéter. |

Trois essais donnent une estimation grossière du bruit. Pour refaire le tableau, lancez depuis la racine du dépôt `python3 tests/noise.py "results/2026-11-17-baseline-7b-steady-noise-r[123]"` et lisez la colonne `CV (%)`.
<!-- bruit-debits:fin -->

**Pourquoi le p95 bouge-t-il autant ?** Classez les 300 attentes de la plus courte à la plus longue. Le p95 se trouve vers la 285ᵉ : il reste 15 réponses derrière. Quelques questions longues qui arrivent en même temps suffisent à le déplacer.

*Exemple inventé.* Une attente normale ne dépasse pas 1,6 seconde. Une attente lente dure 3 secondes.

| Réponses lentes sur 300 | p95 |
|---:|---:|
| 14 | 1,6 s |
| 20 | 3 s |

Six réponses lentes de plus, et le p95 double presque.

**Pourquoi le nombre de réponses par seconde bouge-t-il si peu ?** Le banc de charge envoie toujours une question par seconde. Tant que la carte n’est pas saturée, il sort donc environ une réponse par seconde, quelle que soit l’attente. Ce chiffre dit si le service suit la demande. Il ne dit pas si quelqu’un attend.

**Ce qu’on y gagne.** Vous savez combien de répétitions prévoir. Pour juger un débit, trois essais donnent déjà une bonne idée. Pour juger un p95, il en faut beaucoup plus. L’étape 4 montre comment calculer ce nombre.

> **Piège.** Le service terminait 0,98 réponse par seconde à chaque essai, avec un bruit de 0,2 %. Sur ce seul indicateur, tout semble parfaitement stable. Pendant ce temps, l’attente au p95 passait de 1,65 à 2,86 secondes. Un indicateur stable ne garantit pas une expérience stable.

<a id="debit"></a>
<a id="reference"></a>
## 5. Étape 3 · Ne pas confondre débit et rapidité

**La situation.** Quelqu’un compare les essais 2 et 3 et annonce : « Le débit de texte a augmenté de 5,5 %. Notre service est plus rapide. » Vérifions.

#### Équation 1.10 · La variation en pourcentage

**À quoi elle sert.** Exprimer un changement par rapport au point de départ.

```math
\text{variation} = \frac{\text{nouvelle valeur} - \text{ancienne valeur}}{\text{ancienne valeur}} \times 100
```

**Avec les chiffres du lab.** Le débit passe de 140,9 à 148,7 tokens/s. On calcule (148,7 − 140,9) ÷ 140,9 × 100 = 7,8 ÷ 140,9 × 100 ≈ **+5,5 %**.

**Pourquoi diviser par l’ancienne valeur ?** On cherche ce que représentent les 7,8 tokens gagnés par rapport à ce qu’on avait au départ. Si vous changez de point de départ, le pourcentage change. Entre les essais 1 et 3, la hausse tombe à 1,9 %.

**Ce qu’on y gagne.** Un ordre de grandeur que tout le monde comprend. Donnez toujours les deux valeurs à côté : une hausse de 100 % sur 0,1 seconde ne gêne personne.

**Le calcul est juste, mais la conclusion est fausse.** Pour le voir, il faut ouvrir le débit de texte en deux.

#### Équation 1.11 · De quoi est fait le débit de texte

**À quoi elle sert.** Savoir si le service répond à plus de monde, ou s’il écrit simplement des réponses plus longues.

```math
\text{débit de texte} = \text{réponses par seconde} \times \text{longueur moyenne d'une réponse}
```

| | Essai 2 | Essai 3 | Variation |
|---|---:|---:|---:|
| Réponses par seconde | 0,977 | 0,980 | +0,3 % |
| Longueur moyenne d’une réponse | 144,2 tokens | 151,7 tokens | +5,2 % |
| **Débit de texte** (produit des deux) | **140,9 tokens/s** | **148,7 tokens/s** | **+5,5 %** |

<!-- longueur:debut -->
**D’où viennent les réponses par seconde ?** On divise le nombre de réponses par la durée de l’essai.

| | Essai 2 | Essai 3 |
|---|---:|---:|
| Réponses reçues | 300 | 300 |
| Durée de l’essai | 307,14 s | 306,11 s |
| **Réponses par seconde** | 300 ÷ 307,14 = **0,977** | 300 ÷ 306,11 = **0,980** |

**Pourquoi pas exactement 1 ?** Le banc de charge envoie une question par seconde pendant environ 300 secondes. Il faut encore 6 à 8 secondes pour finir les dernières réponses. La durée totale est donc un peu plus longue.

**D’où vient la longueur moyenne ?** C’est une simple moyenne. Le banc de charge compte les tokens de chaque réponse, additionne, puis divise par le nombre de réponses. Pour l’essai 2, 43 273 tokens ÷ 300 réponses ≈ 144,2 tokens.

**D’où vient l’équation ?** Le débit de texte est un nombre de tokens divisé par un temps. On le coupe en deux : (réponses ÷ secondes) × (tokens ÷ réponses). « Réponses » apparaît en haut puis en bas, et se simplifie.

**Pourquoi la longueur change-t-elle ?** Le banc de charge tire au hasard une longueur entre [64 et 256 tokens](../../results/2026-11-17-baseline-7b-steady-noise-r2/config.yaml#L24) pour chaque réponse. Le tirage de l’essai 3 était un peu plus long.

**D’où viennent les variations ?** De l’équation 1.10. Ce sont des calculs du cours, absents des fichiers.

| Ligne du tableau | Calcul | Variation |
|---|---|---:|
| Réponses par seconde | (0,980 − 0,977) ÷ 0,977 × 100 | +0,3 % |
| Longueur moyenne | (151,7 − 144,2) ÷ 144,2 × 100 | +5,2 % |
| Débit de texte | (148,7 − 140,9) ÷ 140,9 × 100 | +5,5 % |

**Voir les chiffres dans les fichiers.** Cliquez sur la ligne : GitHub la surligne.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Réponses de l’essai 2 : **300** | `300` | [ligne 26](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L26) |
| Réponses de l’essai 3 : **300** | `300` | [ligne 26](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L26) |
| Durée de l’essai 2 : **307,14 s** | `307.13925998099967` | [ligne 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L2) |
| Durée de l’essai 3 : **306,11 s** | `306.1067645680005` | [ligne 2](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L2) |
| Longueur moyenne, essai 2 : **144,2 tokens** | `144.24333333333334` | [ligne 217](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L217) |
| Longueur moyenne, essai 3 : **151,7 tokens** | `151.71666666666667` | [ligne 217](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L217) |
| Réponses par seconde, essai 2 : **0,977** | `0.9767556255053772` | [ligne 113](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L113) |
| Réponses par seconde, essai 3 : **0,980** | `0.9800502136023724` | [ligne 113](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L113) |
| Débit de texte, essai 2 : **140,9 tokens/s** | `140.89048727498061` | [ligne 111](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L111) |
| Débit de texte, essai 3 : **148,7 tokens/s** | `148.68995157370662` | [ligne 111](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L111) |

Le total de 43 273 tokens est recalculé (144,2433 × 300). Le fichier contient aussi un [total de 43 299 tokens](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L233), issu d’un autre comptage. L’écart est de 0,06 %. Le débit de texte utilise le premier.
<!-- longueur:fin -->

**Comment lire le résultat.** Le service n’a pas servi plus de monde. Les réponses contenaient simplement plus de texte. Presque toute la hausse vient de là.

**Ce qu’on y gagne.** Devant un débit de texte qui monte, vous avez un réflexe : regarder d’abord la longueur des réponses.

**Et la personne devant son écran ?**

![De l’essai 2 à l’essai 3, le débit de texte gagne 5,5 % mais l’attente du premier mot au p95 augmente de 46,1 % et celle de la réponse complète de 46 %.](img/01b-debit-attente.png)

*Figure 1.4 · Le même changement vu par la machine, puis par la personne.*

L’attente du premier mot au p95 passe de 1,954 à 2,855 secondes, soit **0,9 seconde de plus**. Pendant que le tableau de bord de la machine s’améliore, l’expérience se dégrade.

> **Côté utilisateur.** Personne ne perçoit des tokens par seconde. On perçoit un écran vide, puis un texte qui avance. À côté de chaque mesure de la machine, placez toujours une mesure de l’attente.

**Le verdict du lab.** Ces deux essais utilisent le même réglage. Aucun des deux n’est « meilleur ». La différence de 5,5 % comme celle de 46 % font partie du bruit et de la longueur des réponses.

## 6. Étape 4 · Comparer deux réglages pour de bon

### Les six règles d’une comparaison honnête

| Règle | Pourquoi |
|---|---|
| 1. Choisir l’indicateur **avant** le test | Sinon, on retient celui qui nous arrange. |
| 2. Fixer d’avance le gain utile | Un gain réel de 0,02 seconde ne vaut pas un déploiement. |
| 3. Changer **une seule** chose entre A et B | Avec deux changements, on ne sait pas lequel a agi. |
| 4. Garder le reste identique : questions, rythme, durée, échauffement | Des questions plus longues suffisent à ralentir le service. |
| 5. Répéter A et B en alternance : A, B, A, B… | Si la machine change au fil des heures, les deux réglages le subissent autant. La partie C en donne un exemple mesuré : la température de la carte. |
| 6. Vérifier aussi les échecs et le débit | Un meilleur p95 peut cacher des requêtes perdues (étape 5). |

#### Équation 1.12 · La marge d’erreur d’une comparaison

**À quoi elle sert.** Savoir à partir de quel écart on peut croire à une vraie différence entre A et B.

```math
\text{marge} = t \times s \times \sqrt{\frac{2}{n}}
```

| Symbole | Signification | Ici |
|---|---|---|
| t | Coefficient de Student. Il est plus grand quand on a peu d’essais. Il se lit dans une table. | 2,776 pour 3 essais de chaque côté |
| s | **Le bruit de l’indicateur comparé** : son écart-type d’un essai à l’autre ([équation 1.8](#bruit)) | 0,626 s, pour le p95 du premier mot |
| n | Nombre d’essais **de chaque côté** | 3 |

**Le lien avec le bruit.** Le bruit dit de combien un essai bouge tout seul. La marge dit de combien l’écart entre A et B peut se tromper à cause de ce bruit. Deux fois moins de bruit donne une marge deux fois plus petite. Prenez bien s en secondes (0,626 s), pas le CV de 29,1 %, qui exprime le même bruit en pourcentage de la moyenne.

**Avec les chiffres du lab, pour le p95 du premier mot.** 2,776 × 0,626 × √(2 ÷ 3) ≈ **1,42 s**.

**Quel bruit choisir ?** Chaque indicateur a le sien. Prenez l’écart-type de l’indicateur que vous comparez, dans son unité.

| Vous comparez A et B sur | s à utiliser | Marge avec 3 essais de chaque côté |
|---|---:|---:|
| **Attente du premier mot, p95** (l’exemple ci-dessus) | **0,626 s** | **1,42 s** |
| Attente du premier mot, médiane | 0,073 s | 0,17 s |
| Réponse complète, p95 | 5,82 s | 13,2 s |
| Débit de texte | 3,96 tokens/s | 9,0 tokens/s |
| Réponses par seconde | 0,0017 | 0,004 |

*Exemple inventé.* A produit 145 tokens/s en moyenne et B 150. L’écart de 5 est plus petit que la marge de 9 : on ne peut pas conclure.

**Comment lire le résultat.** Avec trois essais de A et trois essais de B, un gain inférieur à 1,42 seconde reste invisible. Votre demi-seconde est perdue dans le bruit.

> **Référence.** Comparaison de deux moyennes : [manuel statistique du NIST, section 7.3.1](https://itl.nist.gov/div898/handbook/prc/section3/prc31.htm). La formule de ce cours en est la version simple : autant d’essais de chaque côté et la même dispersion.

**Combien d’essais faut-il ?** La marge diminue quand on répète.

| Essais de A et de B | Marge sur le p95 du premier mot | Un gain de 0,5 s est-il visible ? |
|---:|---:|---|
| 3 et 3 | 1,42 s | Non |
| 5 et 5 | 0,91 s | Non |
| 10 et 10 | 0,59 s | Non |
| **14 et 14** | **0,49 s** | **Oui, de justesse** |
| 20 et 20 | 0,40 s | Oui |

**Ce qu’on y gagne.** Vous savez avant de commencer combien d’essais prévoir. Vingt-huit essais de six minutes représentent presque trois heures de test. C’est le prix d’une réponse sûre. Trois solutions permettent de le réduire.

- **Allonger chaque essai**, pour que le p95 repose sur plus de réponses.
- **Rejouer exactement les mêmes questions** pour les deux réglages. Le lab l’a essayé en décembre, et la marge est tombée à environ 15 millisecondes. C’est le sujet de la partie C.
- **Suivre un indicateur plus stable**, par exemple la médiane, si elle répond à la question posée. Avec trois essais de chaque côté, sa marge n’est que de 0,17 seconde.

Ces chiffres supposent que B varie autant que A et que les essais sont indépendants. Après le test, refaites le calcul avec les écarts-types réellement observés.

### Lire un intervalle

On présente le résultat sous la forme « écart mesuré ± marge ». Pour une attente, un écart négatif est une bonne nouvelle : B attend moins que A.

![Trois intervalles mesurés au lab. De B à C, l’intervalle va de −0,017 à +0,024 seconde et contient zéro. Du 7B au 1,5B, celui du p95 va de −3,30 à −0,20 seconde et celui de la médiane de −0,68 à −0,32 seconde, au-delà du gain visé de 0,3 seconde.](img/01b-intervalles.png)

*Figure 1.5 · Trois intervalles calculés avec les essais du lab, comparés à un gain utile de 0,3 seconde.*

Les écarts portent sur l’attente du premier mot. Ils se lisent « second moins premier ».

| Cas | Ce qu’on compare | Intervalle | Ce que l’on sait | Décision |
|---|---|---|---|---|
| 1 | B, réglage par défaut, et C, `--max-num-seqs 16` (p95) | de −0,017 à +0,024 s | L’intervalle contient zéro : C peut aider ou gêner. Il reste loin de −0,3 s. | On garde B. |
| 2 | Le modèle 7B et le modèle 1,5B (**p95**) | de −3,30 à −0,20 s | Le 1,5B répond plus tôt, mais peut-être de 0,2 seconde seulement. | On répète si l’enjeu le mérite. |
| 3 | Les mêmes essais (**médiane**) | de −0,68 à −0,32 s | Le 1,5B fait gagner au moins 0,32 seconde. | Gain utile confirmé. On vérifie ensuite les échecs et la qualité. |

**Les mêmes essais donnent les cas 2 et 3.** Au p95, l’écart moyen est plus grand (−1,75 s contre −0,50 s), mais la marge aussi (1,55 s contre 0,18 s). Le p95 du 7B est trop bruyant pour garantir 0,3 seconde. La médiane, plus stable, le permet tout juste.

| Attente du premier mot | 7B, essais 1, 2 et 3 | 1,5B, essais 1, 2 et 3 | Écart ± marge |
|---|---|---|---:|
| p95 | [1,652](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L88) ; [1,954](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L88) ; [2,855](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L88) s | [0,428](../../results/2026-11-17-small-fp16-steady-noise-r1/stage_1_lifecycle_metrics.json#L88) ; [0,375](../../results/2026-11-17-small-fp16-steady-noise-r2/stage_1_lifecycle_metrics.json#L88) ; [0,416](../../results/2026-11-17-small-fp16-steady-noise-r3/stage_1_lifecycle_metrics.json#L88) s | −1,75 ± 1,55 s |
| Médiane | [0,653](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L85) ; [0,666](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L85) ; [0,786](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L85) s | [0,204](../../results/2026-11-17-small-fp16-steady-noise-r1/stage_1_lifecycle_metrics.json#L85) ; [0,196](../../results/2026-11-17-small-fp16-steady-noise-r2/stage_1_lifecycle_metrics.json#L85) ; [0,200](../../results/2026-11-17-small-fp16-steady-noise-r3/stage_1_lifecycle_metrics.json#L85) s | −0,50 ± 0,18 s |

**À ne pas oublier en lisant ces chiffres.**

- **Deux choses changent entre le 7B et le 1,5B :** le modèle et la charge, 1 puis 2 requêtes par seconde. C’est un exercice de lecture. La règle 3 n’est pas respectée. Le 1,5B répond pourtant plus tôt avec deux fois plus de requêtes.
- **La qualité des réponses n’a pas été comparée.** Ces chiffres ne suffisent pas pour déployer le 1,5B.
- **Le seuil de 0,3 seconde** avait été fixé d’avance pour B et C. On le reprend ici pour les deux modèles, après les mesures.
- **Trois essais par côté** donnent une marge approximative. Pour B et C, le protocole prévoyait dix paires.

<details>
<summary>D’où viennent ces marges ?</summary>

**Cas 1.** B et C ont reçu les mêmes questions. On calcule la marge sur les écarts de chaque paire, soit 20 ms. La [partie C](01-comparer-deux-reglages.md) détaille ce calcul.

**Cas 2 et 3.** L’équation 1.12 suppose le même bruit des deux côtés. Ce n’est pas le cas : au p95, l’écart-type vaut 0,626 s pour le 7B et 0,028 s pour le 1,5B. On utilise la variante de Welch, qui garde les deux bruits.

```math
\text{marge} = t \times \sqrt{\frac{s_A^2}{n} + \frac{s_B^2}{n}}
```

- **p95.** 4,29 × √(0,626² ÷ 3 + 0,028² ÷ 3) ≈ **1,55 s**.
- **Médiane.** 4,28 × √(0,0733² ÷ 3 + 0,0041² ÷ 3) ≈ **0,18 s**.

Le coefficient t passe de 2,776 à environ 4,3, car presque tout le bruit vient des trois essais du 7B.

</details>

## 7. Étape 5 · Le piège des survivants

Voici deux paliers d’un même essai de montée en charge sur le modèle 7B.

| Débit demandé | Attente du premier mot, p95 |
|---:|---:|
| 3 req/s | 39,2 s |
| 4 req/s | 6,5 s |

Avec plus de charge, l’attente a été divisée par six. Le service s’est-il amélioré ? Ajoutons une colonne.

| Débit demandé | p95 des réponses réussies | Questions envoyées | Réponses reçues | Échecs |
|---:|---:|---:|---:|---:|
| 3 req/s | 39,2 s | 270 | 270 | 0 % |
| 4 req/s | 6,5 s | 360 | 15 | **95,8 %** |

**Le service s’est effondré.** Le p95 ne porte que sur les 15 réponses qui ont survécu. Les 345 personnes sans réponse ont disparu du calcul.

**Ce qu’on y gagne.** Une règle à appliquer toute votre carrière : on ne lit jamais un délai sans lire le taux d’échec juste à côté.

## 8. Niveau expert · Deux mesures bougent-elles ensemble ?

<a id="covariance"></a>

Dans les trois essais, quand l’attente du premier mot augmente, la durée totale augmente-t-elle aussi ? La covariance et la corrélation répondent à cette question.

#### Équation 1.13 · Covariance et corrélation

**À quoi elle sert.** Savoir si deux indicateurs évoluent dans le même sens. Cela aide à choisir ceux qui méritent chacun leur courbe.

```math
\text{cov}(x, y) = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{n - 1}
\qquad
r = \frac{\text{cov}(x, y)}{s_x \, s_y}
```

| Symbole | Signification | Ici |
|---|---|---|
| x | p95 du premier mot, un par essai | 1,652 ; 1,954 ; 2,855 s |
| y | p95 de la durée totale, un par essai | 23,48 ; 22,71 ; 33,15 s |
| r | Corrélation, toujours entre −1 et +1 | à calculer |

**Avec les chiffres du lab.** La covariance vaut **+3,47 s²**. Les écarts-types valent 0,626 s et 5,82 s. La corrélation vaut 3,47 ÷ (0,626 × 5,82) ≈ **0,95**.

**Comment lire le résultat.** Une valeur proche de +1 signifie que les deux attentes montent ensemble. Ici, l’essai 3 est le plus lent des deux côtés. Avec trois points seulement, un seul essai suffit à créer cette impression. C’est un indice à suivre, et rien de plus. Une corrélation ne dit jamais laquelle des deux mesures entraîne l’autre.

> **Référence.** Google range cette confusion parmi les pièges classiques d’une enquête : [*SRE Book*, chapitre 12, « Common Pitfalls »](https://sre.google/sre-book/effective-troubleshooting/).

**Ce qu’on y gagne.** Des tableaux de bord plus courts. Si deux courbes montent ensemble pendant des semaines, une seule suffit souvent pour alerter. Si elles se séparent, gardez les deux.

## 9. En production

> **En production.** On n’installe pas un nouveau réglage partout d’un coup. On l’envoie d’abord à une petite part du trafic. Cette méthode s’appelle un déploiement **canari**. Elle applique exactement les règles de ce module.

| Moment | Ce que fait le SRE |
|---|---|
| **Avant** | Il écrit l’indicateur suivi, le gain attendu et la condition d’arrêt. |
| **Pendant** | Il compare la nouvelle version et l’ancienne **au même moment**, sur le même type de trafic. Comparer aujourd’hui avec hier mélange le réglage et l’heure de pointe. |
| **Arrêt** | Il revient en arrière dès que les échecs ou les attentes dépassent la limite fixée. |
| **Après** | Il note le résultat, y compris quand le réglage n’a rien changé. |

> **Référence.** Google, [*SRE Workbook*, chapitre 16, « Canarying Releases »](https://sre.google/workbook/canarying-releases/). La section « Before/After Evaluation Is Risky » explique pourquoi on compare les deux versions au même moment.

Pour comparer deux copies en direct, on calcule le p95 séparément pour chaque pod.

```promql
histogram_quantile(0.95,
  sum by (le, pod) (rate(vllm:time_to_first_token_seconds_bucket[30m])))
```

### Le modèle de conclusion

Une bonne conclusion tient en quatre phrases. Vous pouvez reprendre celle-ci.

> À 1 requête par seconde, sur ___ essais de chaque côté, le p95 du premier mot passe de ___ à ___ secondes. L’écart vaut ___ ± ___ seconde. Les échecs et le débit sont ___. Nous décidons de ___.

## 10. S’entraîner

### Exercice 1 · Calculer un bruit de A à Z

Les trois essais donnent aussi un p95 de la durée totale : 23,48 s, 22,71 s et 33,15 s. Calculez la moyenne, l’écart-type et le coefficient de variation.

<details>
<summary>Corrigé de l’exercice 1</summary>

- **Moyenne.** (23,48 + 22,71 + 33,15) ÷ 3 = **26,45 s**.
- **Écarts.** −2,97 ; −3,74 ; +6,70. **Carrés** : 8,8 ; 14,0 ; 44,9. Somme : 67,7.
- **Variance.** 67,7 ÷ 2 = 33,9. **Écart-type** : √33,9 ≈ **5,8 s**.
- **CV.** 5,8 ÷ 26,45 × 100 ≈ **22 %**.

La durée totale au p95 est donc un indicateur bruyant, un peu moins que l’attente du premier mot.

</details>

### Exercice 2 · Changer de point de départ

Refaites la comparaison avec l’essai 1 comme point de départ et l’essai 3 comme arrivée. Le débit de texte vaut 146,0 puis 148,7 tokens/s. L’attente au p95 vaut 1,652 puis 2,855 s. Que deviennent les pourcentages ? Votre conclusion change-t-elle ?

<details>
<summary>Corrigé de l’exercice 2</summary>

- Débit : (148,7 − 146,0) ÷ 146,0 × 100 ≈ **+1,9 %** avec toutes les décimales.
- Attente : (2,855 − 1,652) ÷ 1,652 × 100 ≈ **+73 %**.

Les pourcentages changent parce que le point de départ change. La conclusion reste la même : ces trois essais décrivent le bruit d’un seul réglage. Aucun ne prouve une amélioration.

</details>

### Exercice 3 · Décider avec une marge

Vous comparez A et B. L’écart mesuré vaut −0,40 seconde, avec une marge de 0,25 seconde. L’équipe avait fixé un gain utile de 0,3 seconde. Donnez l’intervalle, puis votre décision.

<details>
<summary>Corrigé de l’exercice 3</summary>

L’intervalle va de −0,40 − 0,25 = **−0,65 s** à −0,40 + 0,25 = **−0,15 s**. Il ne contient pas zéro : B aide vraiment. Mais le gain pourrait n’être que de 0,15 seconde, sous la cible. On écrit : « B réduit l’attente. Nous avons besoin de plus d’essais pour savoir si le gain atteint 0,3 seconde. »

</details>

### Exercice 4 · Repérer le piège

Après une mise à jour, le p95 passe de 8 à 3 secondes. Le nombre de réponses par minute passe de 60 à 22, pour le même nombre de questions. Que faites-vous en premier ?

<details>
<summary>Corrigé de l’exercice 4</summary>

On cherche les 38 réponses manquantes. Elles ont probablement échoué ou expiré. Le p95 s’améliore parce que seules les requêtes rapides ont survécu. On revient à l’ancienne version pendant l’analyse.

</details>

## 11. À retenir

- Avant de mesurer un gain, mesurez le bruit : répétez le même test sans rien changer.
- L’écart-type donne le bruit en secondes. Le CV le donne en pourcentage.
- Un p95 est beaucoup plus bruyant qu’une médiane ou qu’un débit.
- Plus de texte par seconde ne veut pas dire moins d’attente.
- Un écart sans marge d’erreur n’est pas une preuve.
- On ne lit jamais un délai sans le taux d’échec.

## 12. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Essai 1, p95 du premier mot : **1,652 s** | `1.651653312549479` | [ligne 88](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L88) |
| Essai 2, p95 du premier mot : **1,954 s** | `1.9538395646504796` | [ligne 88](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L88) |
| Essai 3, p95 du premier mot : **2,855 s** | `2.8548818824500817` | [ligne 88](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L88) |
| Essai 1, p95 de la durée totale : **23,48 s** | `23.477003373249865` | [ligne 40](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L40) |
| Essai 2, p95 de la durée totale : **22,71 s** | `22.71016186449979` | [ligne 40](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L40) |
| Essai 3, p95 de la durée totale : **33,15 s** | `33.15435730649993` | [ligne 40](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L40) |
| Palier à 3 req/s, p95 du premier mot : **39,2 s** | `39.18544587214956` | [ligne 88](../../results/2026-11-17-baseline-7b-sweep/stage_4_lifecycle_metrics.json#L88) |
| Palier à 4 req/s, p95 du premier mot : **6,5 s** | `6.546518029400521` | [ligne 88](../../results/2026-11-17-baseline-7b-sweep/stage_5_lifecycle_metrics.json#L88) |
| Palier à 4 req/s, réponses reçues : **15** | `15` | [ligne 26](../../results/2026-11-17-baseline-7b-sweep/stage_5_lifecycle_metrics.json#L26) |
| Palier à 4 req/s, échecs : **345** | `345` | [ligne 256](../../results/2026-11-17-baseline-7b-sweep/stage_5_lifecycle_metrics.json#L256) |

**Calculés dans le cours, donc absents des fichiers :** l’étendue, l’écart-type, le CV, les marges, la covariance et toutes les variations en pourcentage. Leur calcul est montré dans le module.

**Les fichiers complets :**
<!-- lignes:fin -->

- Les trois rapports : [essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L91), [essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L76-L91), [essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L76-L91).
- Le programme qui calcule le bruit : [tests/noise.py](../../tests/noise.py). Depuis la racine du dépôt, lancez `python3 tests/noise.py "results/2026-11-17-baseline-7b-steady-noise-r[123]"`.
- La montée en charge : [palier à 3 req/s](../../results/2026-11-17-baseline-7b-sweep/stage_4_lifecycle_metrics.json) et [palier à 4 req/s](../../results/2026-11-17-baseline-7b-sweep/stage_5_lifecycle_metrics.json).

[Réviser dans l’atelier interactif](atelier.html#module-1) · [Suite : module 1, partie C](01-comparer-deux-reglages.md)
