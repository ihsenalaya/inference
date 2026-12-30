# Module 1, partie C · Mener une vraie comparaison

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Partie B : savoir si un résultat est solide](01-approfondir-mesures.md) · [Dossier de la séance](../../results/2026-12-30-aks-t4-rejeu-bc/README.md)

> **La question du module.** « En limitant vLLM à 16 requêtes à la fois, le chat commence-t-il à répondre plus vite ? »

| Fiche du module | |
|---|---|
| Niveau | Intermédiaire, après la partie B |
| Durée | Environ 60 min |
| Vous saurez | Écrire une règle de décision, rejouer les mêmes questions, comparer par paires, comprendre un résultat nul, repérer une variable cachée |
| Vous y gagnez | Une décision que vous pouvez défendre, même quand le réglage testé ne change rien |

## 1. Pourquoi ce module existe

La partie B s’est terminée sur un problème. Avec les essais de novembre, trois passages de chaque côté ne montrent aucun gain inférieur à 1,42 seconde. Une solution était proposée : rejouer exactement les mêmes questions.

Le lab l’a fait le 30 décembre 2026. C’est une vraie comparaison entre deux réglages, sur une seule carte T4. Elle montre toute la démarche, y compris ce qui arrive souvent dans ce métier : **le réglage n’a rien changé, et il faut comprendre pourquoi.**

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Protocole** | Texte écrit avant l’essai : ce qu’on teste, comment, et ce qui fera décider. | « On adopte C si le p95 baisse d’au moins 300 ms. » |
| **Rejeu** | On renvoie les mêmes questions, dans le même ordre, au même rythme. | 300 questions fixes, une par seconde. |
| **Empreinte (SHA-256)** | Suite de 64 caractères calculée à partir d’un contenu. Si le contenu change, elle change. | `b454ceb12c61…` pour la première question. |
| **Paire** | Un passage de chaque réglage, faits l’un après l’autre avec les mêmes questions. | B01 et C01. |
| **Plafond de requêtes (`max-num-seqs`)** | Nombre maximal de requêtes que vLLM fait avancer ensemble. Les suivantes attendent. | 16 dans le réglage C. |
| **Garde-fou** | Mesure qui ne doit pas se dégrader, même si l’indicateur principal s’améliore. | Les échecs, la durée totale. |
| **Variable cachée** | Chose qui change pendant l’essai sans qu’on l’ait décidé, et qui modifie le résultat. | La température de la carte. |

<a id="protocole"></a>
## 3. Étape 1 · Écrire la décision avant l’essai

**Pourquoi ?** Une fois les chiffres connus, on trouve toujours une bonne raison de garder son réglage préféré. Une règle écrite à l’avance nous protège de nous-mêmes.

**L’idée testée.** Si vLLM fait avancer moins de requêtes ensemble, chacune pourrait avancer plus vite. Mais les suivantes devraient attendre leur tour. Seul un essai peut dire quel effet l’emporte.

| Élément du protocole | Choix du lab | Pourquoi |
|---|---|---|
| Référence | **B** : vLLM sans plafond imposé | C’est le point de départ. |
| Variante | **C** : la même commande avec `--max-num-seqs 16` | Une seule chose change. |
| Indicateur | p95 du premier mot | Il suit les personnes les moins bien servies. |
| Gain utile | Au moins 300 ms de moins | Un gain plus petit ne justifierait pas un déploiement. |
| Garde-fous | Pas plus d’échecs. Durée totale et débit dégradés de 5 % au plus. | Un gain au début ne doit pas se payer à la fin. |
| Ordre | B puis C, C puis B, B puis C… | Si la machine change en cours de séance, les deux réglages le subissent autant. |
| Nombre | Dix paires | Assez pour calculer une marge. |

La lettre A désigne les essais de novembre, faits avec d’autres questions. C’est pourquoi la comparaison s’appelle ici B contre C.

**Ce qu’on y gagne.** Le jour du résultat, la discussion est déjà faite. On compare un chiffre à une règle.

**Ce qui s’est vraiment passé.** La séance s’est arrêtée après sept passages : trois paires complètes et un passage isolé, C04. Gardez cette limite en tête jusqu’à la fin.

<a id="rejeu"></a>
## 4. Étape 2 · Rejouer exactement les mêmes questions

**Pourquoi cet essai ?** En novembre, les questions changeaient à chaque passage. Une partie du bruit pouvait venir de là.

**Ce qu’on a fait.** Un programme a fabriqué 300 questions et les a enregistrées avant de contacter le serveur. À chaque passage, il envoie cette liste dans le même ordre, une question par seconde, après 60 questions d’échauffement. Ces questions sont artificielles : elles mesurent la vitesse, et non la qualité des réponses.

Suivez la première question dans deux passages.

| Même question, `m001` | B01 | C01 |
|---|---:|---:|
| Tokens lus | 388 | 388 |
| Tokens écrits | 184 | 184 |
| Premier mot | 0,311 s | 0,312 s |
| Réponse complète | 9,9 s | 10,9 s |

**Pourquoi vérifier une empreinte ?** Deux questions différentes peuvent avoir la même longueur. L’empreinte prouve que le contenu est le même. C’est elle qui permet d’écrire « mêmes questions » dans un rapport.

**Ce qu’on a trouvé.**

![Un point par passage. En novembre, les trois p95 s’étalent de 1,65 à 2,85 secondes. En décembre, les trois points de B et les quatre points de C se superposent autour de 0,86 seconde.](img/01c-bruit.png)

*Figure 1.6 · Le bruit avant et après. En décembre, on ne distingue plus les passages à l’œil nu.*

| Trois passages | p95 moyen | Écart-type | CV (équation 1.9) |
|---|---:|---:|---:|
| A · novembre | 2,153 s | 0,626 s | 29,1 % |
| B · décembre | 0,858 s | 0,007 s | **0,8 %** |
| C · décembre | 0,862 s | 0,003 s | **0,3 %** |

**Comment lire le résultat.** D’un passage à l’autre, le p95 ne bouge presque plus.

**Ce qu’on y gagne.** On peut voir des écarts beaucoup plus petits. Avec l’équation 1.12, trois passages de chaque côté et l’écart-type de B, la marge tombe de 1,42 seconde à environ 15 millisecondes.

> **Piège.** N’écrivez pas « figer les questions a supprimé le bruit ». Entre les deux dates, au moins quatre choses ont changé : les questions, le trajet (sans passerelle en décembre), le cache de préfixes (éteint en décembre) et le programme d’envoi. L’ensemble donne une mesure stable. On ne sait pas quelle part revient à chacun. Pour la même raison, le passage de 2,15 à 0,86 seconde n’est le mérite d’aucun réglage.

## 5. Étape 3 · Comparer par paires

#### Équation 1.14 · L’écart d’une paire

**À quoi elle sert.** Mesurer l’effet d’un réglage en effaçant ce que les deux passages ont en commun.

```math
d = \text{p95}_{\text{C}} - \text{p95}_{\text{B}}
```

| Symbole | Signification | Unité |
|---|---|---|
| d | Écart de la paire. Négatif : C répond plus tôt. Positif : C répond plus tard. | milliseconde |
| p95<sub>B</sub>, p95<sub>C</sub> | p95 du premier mot dans chaque passage | milliseconde |

**Avec les chiffres du lab.**

| Paire | Ordre | B | C | Écart d |
|---:|---|---:|---:|---:|
| 1 | B puis C | 850,6 ms | 863,6 ms | **+13,1 ms** |
| 2 | C puis B | 859,4 ms | 858,6 ms | **−0,8 ms** |
| 3 | B puis C | 863,8 ms | 862,5 ms | **−1,4 ms** |

La moyenne des écarts vaut (13,1 − 0,8 − 1,4) ÷ 3 ≈ **+3,6 ms**.

**Comment lire le résultat.** C gagne deux fois sur trois et perd en moyenne. Ce n’est pas contradictoire. Ses deux gains valent 2,2 ms à eux deux. Sa seule perte vaut 13,1 ms. On ne compte pas les victoires. On regarde **de combien**.

![Les trois écarts et leur moyenne sont collés à zéro : +13,1, −0,8 et −1,4 ms. La zone du gain espéré commence 300 ms plus à gauche.](img/01c-paires.png)

*Figure 1.7 · Les trois écarts, dessinés à l’échelle du gain espéré.*

**Ce qu’on y gagne.** Les deux passages partagent les mêmes questions et se suivent de près. Il reste moins de choses pour brouiller la comparaison.

**Et C04 ?** Ce passage a réussi, mais il n’a pas de B04 en face. On le garde dans le dossier et on ne le compare pas.

#### Équation 1.15 · La marge d’une comparaison par paires

**À quoi elle sert.** Savoir si la moyenne des écarts peut venir du hasard. C’est la version « par paires » de l’équation 1.12.

```math
\text{marge} = t \times \frac{s_d}{\sqrt{n}}
```

| Symbole | Signification | Ici |
|---|---|---|
| t | Coefficient de Student, lu dans une table | 4,303 pour trois paires, 2,262 pour dix |
| s<sub>d</sub> | Écart-type des écarts | 8,2 ms |
| n | Nombre de paires | 3 |

**Avec les chiffres du lab.** 4,303 × 8,2 ÷ √3 ≈ **20 ms**. L’intervalle va donc d’environ −17 à +24 ms.

**Comment lire le résultat.** L’intervalle contient zéro : on ne sait pas si C aide ou gêne. Mais il reste très loin de −300 ms. Le gain espéré n’est pas là.

**La limite.** Le protocole demandait dix paires. Avec trois, ce calcul est un entraînement, et non un verdict. Changer la règle après avoir vu les chiffres serait exactement l’erreur que le protocole devait éviter.

**Ce qu’on y gagne.** On connaît le prix d’une réponse plus fine. Avec dix paires et la même dispersion, la marge tomberait vers 6 ms, pour près de deux heures de machine en plus. Ici, cela n’en vaut pas la peine : aucun utilisateur ne perçoit 6 millisecondes.

<a id="decision"></a>
## 6. Étape 4 · Décider

On reprend la règle écrite avant l’essai, ligne par ligne.

| Condition pour adopter C | Observé | Remplie ? |
|---|---|---|
| p95 du premier mot réduit d’au moins 300 ms | +3,6 ms | **Non** |
| Pas plus d’échecs | 0 sur 900 de chaque côté | Oui |
| p95 de la durée totale dégradé de 5 % au plus | +1,3 % (de 17,50 à 17,72 s) | Oui |
| Débit réduit de 5 % au plus | 0,973 réponse/s des deux côtés | Oui |
| Marge calculée sur dix paires | Trois paires seulement | Non vérifiable |

**La décision : on garde B.** Un réglage de plus à maintenir, sans gain, est un coût.

| On écrit | On n’écrit pas |
|---|---|
| « À une question par seconde, C n’apporte pas le gain recherché. » | « Les deux réglages sont équivalents. » |
| « Trois paires ne suffisent pas pour dire si C ralentit. » | « C ralentit le service de 3,6 ms. » |
| « Valable pour cette charge, ce modèle et cette carte. » | « Ce plafond ne sert à rien. » |

> **Côté utilisateur.** Le premier mot arrive après 858 millisecondes avec B et 862 avec C. Cette différence de 4 millisecondes est vingt-cinq fois plus petite que le dixième de seconde sous lequel une réaction paraît immédiate. Personne ne la verra.

> **Référence.** Le repère du dixième de seconde vient de [J. Nielsen](https://www.nngroup.com/articles/response-times-3-important-limits/), déjà vu au module 0.

## 7. Étape 5 · Pourquoi rien n’a changé

Un résultat nul n’est pas un échec. C’est une question : pourquoi ? Regardons combien de requêtes étaient en cours.

![Nombre de requêtes en cours pendant le passage C01. Il varie entre 3 et 15, avec 9 en moyenne, et reste sous le plafond de 16.](img/01c-plafond.png)

*Figure 1.8 · Requêtes en cours pendant le passage C01, vues par le client.*

**Le plafond n’a jamais servi.** Sur 889 relevés du moteur, il n’y a jamais eu plus de 14 requêtes en cours, et jamais une seule en attente. Limiter une route à 130 km/h ne change rien pour une voiture qui roule à 90.

> **Référence.** La [documentation de vLLM, « Preemption »](https://docs.vllm.ai/en/v0.8.1/performance/optimization.html) conseille de baisser `max_num_seqs` quand la mémoire des conversations (cache KV, module 5) déborde. Ici, elle ne débordait pas.

**On pouvait le prévoir.** La loi de Little, que vous verrez au module 5, donne le nombre de requêtes présentes : rythme × durée. Ici, 1 question par seconde × 9,1 secondes ≈ **9 requêtes** en moyenne. Le plafond laissait sept places libres.

**Ce qu’on y gagne.** Un réflexe avant tout essai de plafond : **la charge du test l’atteint-elle ?** Sinon, on augmente la charge ou on abaisse le plafond, et on écrit un nouveau protocole.

> **Piège.** Cet essai ne dit rien d’une heure de pointe. Si 40 requêtes sont présentes ensemble, un plafond de 16 agira, en bien ou en mal. Il faut un autre essai pour le savoir.

<a id="temperature"></a>
## 8. Étape 6 · La variable cachée : la température

Un détail intrigue. Les questions sont identiques, et pourtant la durée moyenne d’une réponse varie de 9 % entre les passages. Les voici dans l’ordre de la séance.

| Passage | Le moteur vient d’être relancé ? | Température moyenne de la carte | Durée moyenne d’une réponse |
|---|---|---:|---:|
| B01 | Oui | 71,8 °C | 8,68 s |
| C01 | Oui | 73,2 °C | 8,93 s |
| C02 | Non | 75,6 °C | 9,40 s |
| B02 | Oui | 74,2 °C | 9,12 s |
| B03 | Non | 75,4 °C | 9,39 s |
| C03 | Oui | 74,3 °C | 9,14 s |
| C04 | Non | 75,7 °C | 9,48 s |

![Sept passages. La durée moyenne d’une réponse augmente avec la température moyenne de la carte, de 8,68 secondes à 71,8 degrés jusqu’à 9,48 secondes à 75,7 degrés. Les points des deux réglages suivent la même tendance.](img/01c-temperature.png)

*Figure 1.9 · Les deux réglages suivent la même ligne : plus la carte est chaude, plus les réponses durent.*

**Comment l’expliquer ?** Pendant la relance du moteur, la carte se repose et refroidit. Sans relance, le passage suivant commence sur une carte déjà chaude. Or une carte chaude calcule moins vite : sa fréquence moyenne passe de 1 073 MHz pendant B01 à 1 017 MHz pendant C04.

**Comment le vérifier ?** C01 et C02 ont le même réglage et les mêmes questions. C02 a commencé 22 secondes après la fin de C01, sur une carte encore chaude. Comparons-les minute par minute.

| Minute du passage | La carte est plus chaude de | Chaque token prend plus de temps |
|---:|---:|---:|
| 1 | 5,5 °C | +8,0 % |
| 2 | 3,5 °C | +5,9 % |
| 3 | 2,0 °C | +4,2 % |
| 4 | 1,0 °C | +2,9 % |
| 5 | 0,2 °C | +0,7 % |

**Comment lire le résultat.** Quand la température devient la même, l’écart disparaît. C’est un indice très fort, mais pas encore une preuve. Pour trancher, il faudrait recommencer en attendant chaque fois la même température de départ.

**Et dans nos trois paires ?** La durée suit la température, et non le réglage. Dans les paires 1 et 2, C tournait sur une carte plus chaude d’environ 1,4 °C, et ses réponses duraient 3 % de plus. Dans la paire 3, C tournait sur une carte plus froide de 1,1 °C, et ses réponses duraient 3 % de moins.

**Pourquoi c’est important.** Imaginez trois passages B sur une carte froide, puis trois passages C sur une carte chaude. On aurait annoncé : « C ralentit les réponses. » La phrase aurait été fausse, et très convaincante.

> **Référence.** Google décrit le même piège pour les mises en production : comparer avant et après, c’est aussi comparer deux moments différents ([*SRE Workbook*, chapitre 16, « Before/After Evaluation Is Risky »](https://sre.google/workbook/canarying-releases/)).

**Ce qu’on y gagne.** Trois réflexes : relever la température pendant chaque essai, alterner l’ordre, et attendre que la carte soit stable avant de mesurer. L’échauffement d’une minute prépare le moteur, mais pas la carte : pendant B01, elle chauffait encore cinq minutes plus tard.

<a id="une-seconde"></a>
## 9. Étape 7 · Qui attend toujours ?

Dans la partie A, on supposait que les lenteurs tombent au hasard. Avec des questions fixes, on peut enfin le vérifier. Combien de questions ont attendu plus d’une seconde ?

| Passage | B01 | B02 | B03 | C01 | C02 | C03 |
|---|---:|---:|---:|---:|---:|---:|
| Plus d’une seconde, sur 300 | 3 | 4 | 5 | 4 | 4 | 4 |

**Ce sont toujours les mêmes.** Cinq questions seulement apparaissent dans ces listes, et ce sont les cinq plus longues : 946 tokens ou plus. Le hasard n’y est pour rien. Le modèle doit lire la question avant de répondre, et les plus longues prennent plus de temps à lire.

**Ce que cela change.** On voulait raccourcir l’attente en agissant sur le nombre de requêtes simultanées. Or, dans cet essai, l’attente vient de la **lecture de la question**. On a tourné le mauvais bouton.

**Ce qu’on y gagne.** La prochaine idée à tester. Le module 5 montre comment prévoir le temps de lecture. L’atelier A montre comment l’éviter quand plusieurs questions commencent par le même texte.

> **Côté utilisateur.** Les personnes mal servies ne changent pas chaque jour. Ici, ce sont toujours celles qui envoient un long texte. Pour elles, le chat est lent à chaque fois. Derrière un p95 se cache parfois un groupe précis : cherchez ce qu’il a en commun.

## 10. En production

> **En production.** Renvoyer des questions enregistrées vers une copie de test s’appelle un **rejeu de trafic**. On essaie un réglage sans risque pour les utilisateurs, avec des questions qui ressemblent aux leurs.

| À vérifier | Pourquoi |
|---|---|
| Les données personnelles sont retirées | Une question de chat peut contenir un nom, une adresse ou un contrat. |
| Une heure de pointe est incluse | Une file ou un plafond ne se voient qu’à forte charge. |
| Le test atteint la limite étudiée | Sinon, il ne peut rien montrer (étape 5). |
| Température, fréquence et file sont relevées | Pour repérer une variable cachée (étape 6). |
| Un déploiement canari suit | Le rejeu ne reproduit pas tout (partie B). |

### La fiche de décision

Un résultat nul s’écrit aussi. Sinon, quelqu’un refera le même essai dans six mois.

> **Question.** Limiter vLLM à 16 requêtes réduit-il le p95 du premier mot d’au moins 300 ms, à une question par seconde ?
>
> **Résultat.** Non. Écart moyen de +3,6 ms sur trois paires, sans aucun échec.
>
> **Décision.** On garde le réglage actuel.
>
> **Explication.** À cette charge, le plafond n’est jamais atteint : 14 requêtes au maximum.
>
> **À tester ensuite.** Le même plafond à une charge de pointe, puis un moyen de réduire le temps de lecture des longues questions.

## 11. S’entraîner

### Exercice 1 · Refaire un p95 officiel

Dans B01, les 300 attentes sont rangées de la plus courte à la plus longue. Le rang 285 vaut 0,850314 s et le rang 286 vaut 0,855214 s. Calculez le rang du p95, puis sa valeur.

<details>
<summary>Corrigé de l’exercice 1</summary>

Rang : 1 + 0,95 × 299 = 285,05. Valeur : 0,850314 + 0,05 × (0,855214 − 0,850314) = **0,850559 s**, soit 850,6 ms. C’est le chiffre du tableau des paires.

</details>

### Exercice 2 · Que faire de C04 ?

C04 donne un p95 de 868,8 ms. Un collègue propose de le comparer à B03 (863,8 ms) pour obtenir une quatrième paire. Que répondez-vous ?

<details>
<summary>Corrigé de l’exercice 2</summary>

Non. B03 sert déjà dans la paire 3. L’utiliser deux fois lui donnerait un double poids. On garde C04 pour décrire le réglage C, et on note qu’il manque B04.

</details>

### Exercice 3 · Construire un essai qui répond

En novembre, à 1,5 question par seconde, une réponse du même modèle durait en moyenne 21,4 secondes. Combien de requêtes étaient présentes ? Un plafond de 16 aurait-il agi ?

<details>
<summary>Corrigé de l’exercice 3</summary>

1,5 × 21,4 ≈ **32 requêtes** en moyenne. Avec un plafond de 16, la moitié aurait attendu dehors. À cette charge, l’essai peut montrer un effet. Il faudrait aussi surveiller la file d’attente, car c’est là que le premier mot prendrait du retard.

</details>

### Exercice 4 · Une conclusion trop rapide

Un collègue lance trois passages B le matin, puis trois passages C l’après-midi. Les réponses de C durent 4 % de plus. Il conclut que C ralentit le modèle. Que vérifiez-vous ? Que lui proposez-vous ?

<details>
<summary>Corrigé de l’exercice 4</summary>

On compare d’abord la température et la fréquence de la carte pendant les six passages, puis les empreintes des questions. Dans notre séance, les réponses duraient 9 % de plus sur une carte plus chaude de 4 °C, quel que soit le réglage. On propose de recommencer en alternant B et C, avec la même température de départ.

</details>

### Exercice 5 · Des garde-fous qui servent

Exemple inventé. Sur dix paires, une variante réduit le p95 du premier mot de 340 ms, avec une marge de 25 ms. Les échecs passent de 0 à 12 sur 3 000 et le p95 de la durée totale augmente de 9 %. Avec le protocole de ce module, l’adoptez-vous ?

<details>
<summary>Corrigé de l’exercice 5</summary>

Le gain est réel : l’intervalle va de −365 à −315 ms, entièrement au-delà de 300 ms. Mais deux garde-fous sont franchis : il y a plus d’échecs, et la durée totale se dégrade de plus de 5 %. **On n’adopte pas la variante.** On cherche d’où viennent les 12 échecs avant d’aller plus loin.

</details>

## 12. À retenir

- On écrit la règle de décision avant l’essai, avec le gain utile et les garde-fous.
- Rejouer les mêmes questions dans les mêmes conditions rend la mesure très stable.
- On compare par paires, et on regarde de combien, pas combien de fois.
- Un plafond ne change rien tant que la charge ne l’atteint pas. La loi de Little le dit avant l’essai.
- Une carte plus chaude calcule moins vite. On relève la température et on alterne l’ordre.
- Les personnes les moins bien servies sont parfois toujours les mêmes. On cherche ce qu’elles ont en commun.
- Un résultat nul bien expliqué est un bon résultat.

## 13. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| B01, p95 du premier mot : **850,6 ms** | `0.8505590000000001` | [ligne 176](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L176) |
| B02, p95 du premier mot : **859,4 ms** | `0.8593901` | [ligne 201](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L201) |
| B03, p95 du premier mot : **863,8 ms** | `0.8638165` | [ligne 226](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L226) |
| C01, p95 du premier mot : **863,6 ms** | `0.86361865` | [ligne 327](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L327) |
| C02, p95 du premier mot : **858,6 ms** | `0.8585792` | [ligne 352](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L352) |
| C03, p95 du premier mot : **862,5 ms** | `0.8624527000000002` | [ligne 377](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L377) |
| Moyenne des trois écarts : **+3,6 ms** | `0.0036283166666667053` | [ligne 692](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L692) |
| B, bruit (CV) du p95 : **0,8 %** | `0.786738381769` | [ligne 244](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L244) |
| C, bruit (CV) du p95, trois paires : **0,3 %** | `0.306211452837` | [ligne 632](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L632) |
| B, p95 de la durée totale : **17,50 s** | `17.495312233333337` | [ligne 564](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L564) |
| C, p95 de la durée totale : **17,72 s** | `17.722180033333338` | [ligne 636](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json#L636) |
| Requêtes en cours au maximum, avec C : **14** | `14.0` | [ligne 218](../../results/2026-12-30-aks-t4-rejeu-bc/controles.json#L218) |
| Relevés du moteur avec B : **381** | `381` | [ligne 203](../../results/2026-12-30-aks-t4-rejeu-bc/controles.json#L203) |
| Relevés du moteur avec C : **508** | `508` | [ligne 214](../../results/2026-12-30-aks-t4-rejeu-bc/controles.json#L214) |

**Calculés dans le cours, donc absents des fichiers :** les 889 relevés (381 + 508), la marge de 20 ms, les températures moyennes et les durées moyennes par passage.

**Les fichiers complets :**
<!-- lignes:fin -->

- La séance : [compte rendu](../../results/2026-12-30-aks-t4-rejeu-bc/README.md), [protocole](../../results/2026-12-30-aks-t4-rejeu-bc/protocole.json) et [ordre des passages](../../results/2026-12-30-aks-t4-rejeu-bc/seance.json).
- Les p95, les écarts et les garde-fous : [bilan.json](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json). Les 889 relevés du moteur : [controles.json](../../results/2026-12-30-aks-t4-rejeu-bc/controles.json).
- La question `m001` : [B01, ligne 62](../../results/2026-12-30-aks-t4-rejeu-bc/b01.csv#L62) et [C01, ligne 62](../../results/2026-12-30-aks-t4-rejeu-bc/c01.csv#L62).
- La température, la comparaison minute par minute et les cinq questions les plus longues ont été calculées pour ce cours. Depuis la racine du dépôt, lancez `python3 tests/rejeu/lecture.py results/2026-12-30-aks-t4-rejeu-bc` ([le programme](../../tests/rejeu/lecture.py)).
- Durée moyenne à 1,5 question par seconde en novembre : [rapport du palier](../../results/2026-11-17-baseline-7b-sweep/stage_2_lifecycle_metrics.json).

[Suite : module 2, partie A](02-classes-de-charge-et-sli.md)
