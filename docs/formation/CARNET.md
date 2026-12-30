# Carnet de pratique · Mon premier diagnostic d’inférence

[Formation](README.md) · [Atelier de révision](atelier.html) · [Glossaire](../sre/GLOSSAIRE.md)

Gardez cette page ouverte à côté du cours. Copiez les fiches dans vos notes ou répondez sur papier. **Trois phrases par étape suffisent.** Écrivez d’abord votre réponse, puis ouvrez le corrigé dans le module. Si vous changez d’avis, gardez la première réponse et notez le chiffre qui vous a fait changer.

## Une bonne note permet à quelqu’un de refaire le calcul

Imaginez un test de deux minutes avec 20 envois. Il y a 18 réussites à temps et deux refus. Voici un exemple de note.

> **Observation.** Le client compte 18 réponses conformes sur 20 en deux minutes, soit 90 %. Les deux autres envois ont été refusés.
>
> **Interprétation.** Ces refus expliquent ici tout l’écart à 100 %. Leur cause reste à vérifier.
>
> **Vérification.** Je cherche la catégorie et le message des deux erreurs dans le rapport de la période mesurée. Si les messages diffèrent, je sépare les deux cas.

Un chiffre sans unité, une fraction sans dénominateur ou une hypothèse sans moyen de la vérifier sont de bons indices qu’il manque une ligne.

## Première séance · Lire ce qui s’est passé

### Module 0

[Une réponse du chat](00-premiers-pas.md)

- Le client a vu la réponse commencer après ___ ms et se terminer après ___ s.
- Pour cette requête, le seuil de début est ___ et celui de fin est ___.
- Pour juger l’ensemble des envois, j’ouvre ___ et je regarde ___.

### Module 1

[Relire le cours](01-mesurer-sans-se-tromper.md) · [Retrouver un fichier](01-lire-les-fichiers.md) · [Comparer les essais dans l’atelier](atelier.html#module-1)

**Ma question.** Le chat commence à répondre une demi-seconde plus tôt après un réglage. Est-ce qu’une telle différence peut apparaître quand on répète simplement le même test ?

1. J’ouvre [`meta.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/meta.json). Le modèle testé est ___ et les questions passent par ___.
2. Je lis [`stages` dans le plan](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L45-L53). À un envoi par seconde, j’écarte les ___ premières questions car ___. Je garde les ___ suivantes.
3. Je vérifie [les envois et les réussites](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L1-L26) puis [les échecs](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L255-L257). Sur ___ demandes, ___ ont réussi et ___ ont échoué.
4. Le p95 de [`request_latency`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L28-L40) vaut 23,48 s. Celui de [`time_to_first_token`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L88) vaut 1,652 s. Pour une plainte sur l’écran vide, je choisis ___ car ___.

**À moi de comparer.** Dans chaque rapport, je retrouve le p95 du premier token. L’[unité](../../results/2026-11-17-baseline-7b-steady-noise-r1/inference-perf.partial.stage_1.yaml#L50-L63) est la seconde.

| Rapport des 300 questions | Attente du premier texte au p95 |
|---|---:|
| [Essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L91) | 1,652 s |
| [Essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L76-L91) | ___ s |
| [Essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L76-L91) | ___ s |

Le plus grand délai moins le plus petit donne ___ − ___ = ___ s. Avant de conclure que le réglage m’a fait gagner 0,5 s, je propose de ___.

**Calcul du bruit.** En suivant [les trois étapes du cours](01-mesurer-sans-se-tromper.md#bruit), je trouve une moyenne de ___ s et un écart-type de ___ s. Je divise l’écart-type par la moyenne puis je multiplie par 100. Le coefficient de variation vaut ___ %. Quelles sont les trois observations que je viens de comparer ?

<details>
<summary>Vérifier mes réponses</summary>

Le modèle `qwen-7b-awq` est derrière LiteLLM. Les 60 premières questions servent d’échauffement. Sur les 300 mesurées, 300 ont réussi, aucune n’a échoué. Le TTFT décrit l’attente avant le début du texte. Les 23,48 s concernent la réponse complète.

Les trois p95 valent 1,652 s, 1,954 s et 2,855 s. Leur écart maximal est **2,855 − 1,652 = 1,203 s**. Un écart de 0,5 s sur un seul passage reste difficile à attribuer au réglage. Je propose de comparer plusieurs fois l’ancien et le nouveau réglage à charge identique.

Je compare les **trois p95**, un par essai. Avec le tableau arrondi, le calcul donne **0,626 ÷ 2,154 × 100 ≈ 29,1 %**. Le résultat décrit la dispersion des p95 autour de leur moyenne.

</details>

<details>
<summary>Défi facultatif · Produire 5,5 % de texte en plus par seconde réduit-il l’attente ?</summary>

Dans [l’essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L108-L115) et [l’essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L108-L115), cherchez `throughput`, la quantité produite par seconde.

- Texte produit (`output_tokens_per_sec`) · Je divise l’écart par le débit de départ. `(148,7 − 140,9) ÷ 140,9 × 100 ≈ ___ %`.
- Réponses terminées (`requests_per_sec`) · Le débit passe de ___ à ___ réponse/s. Une réponse contient en moyenne ___ puis ___ tokens (`output_len.mean`).
- Attente du premier texte · Au p95, l’écart entre les essais 3 et 2 vaut `2,855 − 1,954 = ___ s`. L’attente a donc ___.

[Comparer avec le corrigé](01-approfondir-mesures.md#debit)

</details>

**À moi de décider sur la T4.** Dans le [graphique de décembre](../../results/2026-12-30-aks-t4-rejeu-bc/ecarts-p95.svg), C est plus rapide dans ___ paires sur trois. Quel réglage garder si je veux gagner au moins 300 ms ? Pourquoi le septième passage ne donne-t-il pas une quatrième comparaison ?

<details>
<summary>Corrigé · Regarder de combien on gagne</summary>

C gagne 0,811 et 1,364 ms sur deux paires, mais perd 13,060 ms sur la première. En moyenne, l’attente au p95 augmente d’environ 3,6 ms. Je garde B à un envoi par seconde. C04 est un passage réussi auquel il manque un B04 pour former une paire. [Relire la décision et ouvrir les fichiers](01-mesurer-sans-se-tromper.md#rejeu).

</details>

### Module 2

[Combien de temps avant les premiers mots ?](02-classes-de-charge-et-sli.md)

1. Une personne dit « l’écran reste vide ». Je chronomètre le temps entre ___ et ___.
2. À la [ligne 23 du tableau de l’essai](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv#L23), le premier texte arrive après ___ s. Le délai de 10 s est-il respecté ?
3. Sur 60 réponses, 5 commencent trop tard. J’en compte donc ___ qui commencent à temps. Parmi elles, 2 finissent trop tard. Il en reste ___ qui respectent les deux délais.

**Ma conclusion en une phrase.** Pour répondre à la plainte, je retiens ___ sur 60 parce que ___.

## Deuxième séance · Choisir quand agir

### Module 3

[Un objectif pour le RAG](03-slo-et-budget-derreur.md)

- Pour la classe ___, au moins ___ % des observations de ___ doivent respecter ___ s au cours de ___ jours, d’après ___.
- Appliqué aux ___ envois du client, cet objectif demanderait au moins ___ réponses à temps. J’en compte ___. Il manque ___.
- Je peux dire ___ sur cet essai. Pour juger la période complète, il me manque ___.

### Module 4

[Une surcharge et une alerte](04-burn-rate-et-alertes.md)

- Premier essai de surcharge. Classe ___, indicateur ___, vitesse sur 5 min ___ et sur 1 h ___.
- La règle rapide demande ___. Elle est donc ___ parce que ___.
- Même si aucune notification ne me parvient, je vérifie d’abord ___.

**Avant la pause.** Expliquez à voix haute comment une personne peut subir une forte dégradation alors que la règle rapide reste inactive.

## Troisième séance · Examiner la machine et la capacité

### Module 5

[Chat et lot sur le même type de GPU](05-lire-un-gpu.md)

| Mesure du 1,5B | Chat | Lot |
|---|---|---|
| Activité moyenne du GPU (%) | ___ | ___ |
| Requêtes en attente en moyenne | ___ | ___ |
| Délai client choisi, avec son unité | ___ | ___ |
| Source et durée de la mesure | ___ | ___ |

- Pour le chat, je recommande ___ car ___.
- Pour les 2 100 résultats en cinq minutes, je réponds ___ car la durée observée est ___.
- Si mon hypothèse ___ est vraie, en modifiant seulement ___ je devrais voir ___. Je la remets en cause si ___.

### Module 6

[Une deuxième copie avant le pic](06-demarrage-a-froid.md)

- Du moment où ___ au moment où ___, le délai passe de ___ à ___ s. La différence vaut ___ s.
- Plusieurs choses ont changé en même temps, dont ___. Pour isoler une cause, je garderais ___ constant.
- La copie supplémentaire a demandé ___ après la décision. Pour un pic de quatre minutes, je propose ___ et je vérifierais ___.

### Module 7

[Santé de la carte et réglage pour le chat](07-sante-et-efficacite-du-gpu.md)

- Lors du contrôle de santé, ___ a échoué. L’événement XID était ___. Je peux conclure ___.
- L’exercice demande un p50 du premier token de ___ au plus. Les médianes sont ___ et ___. Je retiens ___.
- Mes rapports sont ___ et ___ tokens/J. Le débit couvre ___, la puissance ___. Pour confirmer le gain, il faut ___.

**Avant la pause.** Citez un exemple où l’indicateur de la machine semble s’améliorer tandis que l’expérience de l’utilisateur se dégrade.

### Astreinte GPU

[Choisir un incident](../gpu/astreinte.html) · [Vérifier la reprise](../gpu/ASTREINTE.md#quand-annoncer-la-reprise)

Avant de lire la relève proposée par le simulateur, remplissez ces quatre lignes. Indiquez « inconnu » lorsqu’une preuve manque.

1. De ___ à ___ UTC, pour le modèle ___, ___ envois sur ___ ont subi ___.
2. Sur le nœud ___, la carte ___ et le pod ___ montrent ___. Il manque encore ___.
3. Je propose ___ car ___. Si ___ se produit, j’annule ce changement en ___.
4. Le service est ___ et peut encore ___. Pour confirmer la reprise, je vérifie ___ et je préviens ___.

**Après la correction**, notez la mesure qui vous a fait changer d’avis. Auriez-vous pris la même décision avec une seule T4 prête ?

## Deux exercices facultatifs sur les T4

### TP llm-d

[Comparer les délais](atelier.html#tp-llmd) · [Retrouver les mesures du TP](tp-llmd-2t4.md)

- Sur ___ requêtes par trajet, le premier token médian arrive ___ ms plus tôt via ___.
- Au p95, le trajet le plus rapide est ___ avec ___ ms d’avance. Ma recommandation est ___.
- Pour isoler l’effet du routeur, je garderais ___ constant et je ferais varier ___.

### TP KAI

[Déplacer le curseur](atelier.html#tp-kai) · [Retrouver les événements du TP](tp-kai-2t4.md)

- À la seconde 16, B attend depuis ___ s, car il a été créé à la seconde ___.
- Quand A se termine, il reste encore ___ s avant le démarrage de B. Je le vérifie avec ___.
- La durée totale de B se décompose en ___ s d’attente et ___ s de conteneur actif.

## Quatrième séance · Préparer la relève

### Module 8

[Prendre l’astreinte sur un chat qui ralentit](08-mise-en-situation.md)

**Ma première intuition avant de consulter les archives** — ___

| Calculs à garder sous la main | Mon résultat |
|---|---|
| Classement des lignes 66, 140, 161 et 170 | ___ |
| Envois, échecs, réussites et réponses conformes du 7B | ___ |
| Part conforme et réponses conformes par seconde | ___ |
| Parmi les réussites, part à temps au début puis à la fin | ___ |
| Nombre de réponses qui cumulent les deux retards | ___ |
| Part hors délai parmi les réussites à entrée longue | ___ |
| Verdict de chaque règle dans la simulation | ___ |

### Message à transmettre en cinq lignes

```text
1. Sur [période], [population] a subi [impact chiffré, source].
2. Les erreurs viennent de […]. Pour aider maintenant, je propose […].
3. Les retards se concentrent […]. Je soupçonne […], il reste à vérifier […].
4. Dans la simulation, la règle […] justifie […]. Mon prochain essai sera […].
5. Je valide si […] et je reviens en arrière si […].
```

### Après le corrigé

- Ma première intuition a tenu ou changé parce que ___.
- La mesure que j’avais oubliée est ___.
- Sur les huit preuves du [bilan final](08-mise-en-situation.md#6-évaluer-votre-diagnostic), j’en retrouve ___ dans ma copie.
- À la prochaine séance, je reprends le module ___ et je refais ___ sans mes notes.

[Retour au parcours](README.md) · [Revoir les décisions dans l’atelier](atelier.html)
