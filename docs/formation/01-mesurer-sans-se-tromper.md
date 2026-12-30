# Module 1 · Pourquoi refaire trois fois le même test du chat ?

[Formation](README.md) · [Bruit de mesure](#bruit) · [Calcul des 5,5 %](#debit) · [Mêmes 300 demandes sur la T4](#rejeu) · [Exercice](CARNET.md#module-1)

> « Le chat commence à répondre une demi-seconde plus tôt. Est-ce grâce à mon nouveau réglage ? »

**Pour le savoir, on a d’abord testé trois fois le chat sans changer le réglage.** On voulait voir de combien l’attente pouvait varier toute seule. C’est cette variation entre répétitions qu’on appelle ici le **bruit de mesure**.

Le lab s’est déroulé en deux temps. Vous pouvez refaire tous les calculs sans démarrer de machine.

| Séance | Qu’a-t-on envoyé ? | Qu’est-ce qu’on cherche ? |
|---|---|---|
| **A** · 17 novembre | Trois fois 300 demandes. Les questions changent à chaque passage. | De combien les résultats changent-ils sans toucher au réglage ? |
| **[B et C](#rejeu)** · 30 décembre | On prépare une nouvelle liste de 300 demandes et on la rejoue à chaque passage. | Avec les mêmes entrées, est-ce que limiter le travail simultané du moteur réduit l’attente ? |

**300 demandes par essai** indique combien on envoie. Pour savoir si on a envoyé **les mêmes**, il faut aussi vérifier le contenu de chaque demande.

## 1. Qu’a-t-on chronométré ?

Imaginez que vous envoyez « Explique-moi Kubernetes ». Dans cet exemple fictif, le premier morceau de texte arrive après 2 secondes et la réponse est complète après 12 secondes.

```text
Envoi                 Premier texte                    Fin
0 s                   2 s                              12 s
├── écran vide ────────┤                                │
├────────── durée totale de la réponse ─────────────────┤
```

Pour mesurer le temps passé devant **l’écran vide**, on retient les **2 secondes**. Ce délai s’appelle le **TTFT** (*Time To First Token*). Un *token* est un morceau de texte, parfois une partie de mot.

Sur notre cluster Kubernetes dans Azure (AKS), le programme **inference-perf** a joué le rôle des utilisateurs. Il envoyait des questions au modèle Qwen 7B, exécuté sur une carte NVIDIA T4, et chronométrait les réponses.

## 2. Comment passe-t-on de 300 questions à un chiffre ?

Dans [`config.yaml`](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L45-L53), inference-perf a conservé le plan du premier essai. On y retrouve le rythme (`rate`) et la durée en secondes (`duration`). On a envoyé **une question par seconde**.

```text
1 minute pour préparer le service  →  60 questions écartées du calcul
5 minutes pour mesurer l’attente   → 300 questions retenues
```

Après ces cinq minutes, inference-perf a regroupé les mesures dans [`stage_1_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L91). Le programme numérote les étapes à partir de zéro. L’échauffement s’appelle `stage_0` et la mesure `stage_1`.

Les [300 demandes](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L3-L26) ont abouti. **Ouvrez le rapport et cherchez `time_to_first_token`**, puis `p95` juste en dessous. À la ligne 88, vous lirez `1.651653312549479`, soit environ **1,652 s**.

Imaginez les 300 attentes classées de la plus courte à la plus longue.

```text
Environ 285 réponses commencent dans ce délai   15 commencent plus tard
├─────────────────────────────────────────────┤─────┤
                                            1,652 s
```

Le **p95**, ou 95ᵉ percentile, est ce délai. On se situe vers la 285ᵉ place car 300 × 95 ÷ 100 = 285. On suit ce chiffre pour voir ce que vivent les personnes qui attendent longtemps.

<a id="collecte"></a>
**Comment le fichier est-il arrivé sur le poste ?** Le script du lab l’a extrait du journal de la tâche Kubernetes. [Voir les commandes de collecte](01-lire-les-fichiers.md#origine) · [Lire les autres champs du JSON](01-lire-les-fichiers.md#lecture-json).

<a id="3-comment-a-t-on-récupéré-les-mesures-depuis-aks-"></a>
<a id="bruit"></a>
## 3. Comment a-t-on calculé le bruit de 29,1 % ?

Chaque essai donne **un p95 pour le premier token**. Pour mesurer le bruit, on compare donc **trois nombres**. Cliquez sur un essai pour retrouver le chiffre dans son rapport.

| A · Même réglage sur la T4 | Questions mesurées | Attente au p95 |
|---|---:|---:|
| [Essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L88) | 300 | 1,652 s |
| [Essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L76-L88) | 300 | 1,954 s |
| [Essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L76-L88) | 300 | 2,855 s |

**Premier constat.** Entre les deux extrêmes, il y a **2,855 − 1,652 = 1,203 s** d’écart. C’est l’**étendue**. On voit déjà que le résultat a bougé de plus d’une seconde avec le même réglage.

**Pourquoi calculer aussi un pourcentage ?** Un écart de 0,6 s compte beaucoup pour une attente de 2 s, beaucoup moins pour une attente de 60 s. On veut savoir quelle place occupe la variation par rapport à la durée habituelle.

### A. Trouver la moyenne des trois essais

On additionne les trois p95 et on divise par trois. Avec les valeurs arrondies du tableau, **(1,652 + 1,954 + 2,855) ÷ 3 ≈ 2,154 s**.

### B. Mesurer de combien les résultats s’écartent de cette moyenne

| Essai | p95 moins la moyenne | Écart multiplié par lui-même |
|---|---:|---:|
| 1 | 1,652 − 2,154 = −0,502 s | 0,2520 s² |
| 2 | 1,954 − 2,154 = −0,200 s | 0,0400 s² |
| 3 | 2,855 − 2,154 = +0,701 s | 0,4914 s² |

Pourquoi multiplier chaque écart par lui-même ? Avec les valeurs exactes, les avances et les retards s’annulent quand on les additionne. En multipliant −0,502 par −0,502, on obtient un nombre positif, environ **0,2520**. Les secondes multipliées par des secondes donnent des secondes au carré (s²).

1. On additionne les carrés. **0,2520 + 0,0400 + 0,4914 = 0,7834 s²**.
2. On divise par **3 − 1 = 2**. On a utilisé les trois mesures pour calculer leur moyenne. Une fois la moyenne connue, deux écarts suffisent à retrouver le troisième. La **variance de l’échantillon** vaut donc **0,7834 ÷ 2 = 0,3917 s²**.
3. On prend la racine carrée pour revenir aux secondes. **√0,3917 ≈ 0,626 s**. Ce nombre s’appelle l’**écart-type**. Il résume la dispersion des trois p95 autour de leur moyenne.

### C. À quoi servent les 29,1 % ?

Imaginez que vous attendez le premier mot du chat. **Une variation de six dixièmes de seconde, est-ce beaucoup ?** Tout dépend de votre attente habituelle.

| Exemple | Délai moyen | Même écart-type | Quelle place prend cet écart ? |
|---|---:|---:|---:|
| Un service lent, exemple fictif | 60 s | 0,626 s | 0,626 ÷ 60 × 100 ≈ **1 %** |
| Notre chat, sur les trois essais A | 2,154 s | 0,626 s | 0,626 ÷ 2,154 × 100 ≈ **29 %** |

Dans la première ligne, 0,626 s est une petite partie d’une minute. Dans la deuxième, c’est presque **un tiers** de notre délai moyen. Voilà pourquoi on divise par la moyenne.

**Refaites le calcul du lab sur une calculatrice.**

1. Tapez **0,626 ÷ 2,154**. Le premier nombre mesure la dispersion des trois p95. Le second est leur moyenne. Vous obtenez environ **0,2906**.
2. Multipliez par **100** pour lire cette proportion en pourcentage. Vous obtenez **29,06 %**, soit **29,1 %** après arrondi.

Ce pourcentage s’appelle le **coefficient de variation (CV)**. On l’utilise ici pour juger si on retrouve à peu près le même résultat en répétant le test.

| Que mesure-t-on ? | Essai 1 | Essai 2 | Essai 3 | Ce qu’on remarque |
|---|---:|---:|---:|---|
| Réponses terminées par seconde | 0,979 | 0,977 | 0,980 | Presque le même rythme. CV ≈ 0,2 %. |
| Attente au p95 avant le premier texte | 1,652 s | 1,954 s | 2,855 s | Plus d’une seconde entre les extrêmes. CV ≈ 29,1 %. |

Le service peut donc terminer autant de réponses par seconde tout en faisant attendre certaines personnes plus longtemps. **29,1 % ne veut pas dire que 29 personnes sur 100 ont attendu trop longtemps.** On a comparé trois résultats de test. Pour compter les demandes en retard, il faut choisir un délai puis ouvrir le détail de chaque demande. [Essayez avec un délai d’une seconde](#une-seconde).

<a id="4-décider-si-un-changement-a-un-effet-doc-calcul"></a>
<a id="4-que-peut-on-conclure-pour-le-chat-"></a>
### D. Est-ce qu’on a vraiment gagné une demi-seconde ?

Imaginez que vous lisiez nos résultats **dans l’ordre inverse**.

```text
Essai 3      2,855 s
Essai 2      1,954 s     →  0,901 s de moins
```

On pourrait annoncer « le chat répond presque une seconde plus tôt ». Pourtant, on **n’a changé aucun réglage** entre ces deux essais. Les questions variaient, et on ignore ce qui explique précisément l’écart.

**Voilà le piège pour le SRE.** Une seule comparaison qui montre 0,5 s de mieux ne suffit pas pour donner le mérite au nouveau réglage. Dans [la séance B et C](#rejeu), on a donc fixé les demandes, changé un seul réglage et vérifié que les réponses lentes ne disparaissaient pas du calcul à cause d’erreurs.

<a id="covariance"></a>
**Pour aller plus loin** · [Vérifier les 29,1 % avec le script du lab](01-approfondir-mesures.md#variation) · [Les essais qui commencent lentement finissent-ils aussi plus tard ? Comprendre la covariance](01-approfondir-mesures.md#covariance).

<a id="3-enquêter-sur-les-55--annoncés"></a>
<a id="debit"></a>
## 4. Comment avons-nous calculé les 5,5 % ?

Nous avons comparé **les essais 2 et 3**. Cette fois, on compte combien de morceaux de texte (tokens) le serveur produit chaque seconde, toutes réponses confondues. C’est le **débit de texte**.

```text
Essai 2    ████████████████████████████    140,9 tokens/s
Essai 3    ██████████████████████████████  148,7 tokens/s
```

**Où retrouver ces deux valeurs ?** Dans les rapports `stage_1_lifecycle_metrics.json` produits par inference-perf, ouvrez [l’essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L108-L115) et [l’essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L108-L115). Sous `throughput` (« débit »), lisez `output_tokens_per_sec`. On arrondit ici à une décimale.

### Étape A — Calculer la différence

On soustrait le débit de départ (essai 2) au débit d’arrivée (essai 3).

**148,7 − 140,9 = 7,8 tokens/s supplémentaires.**

### Étape B — Calculer le pourcentage

**Pourquoi diviser par 140,9 ?** Parce que c’est notre valeur de départ. On cherche combien représentent les 7,8 tokens/s supplémentaires par rapport à ce que le serveur produisait déjà à l’essai 2.

La formule générale s’applique à toute variation par rapport à une valeur de départ positive.

```math
\text{Variation en pourcentage} = \frac{\text{Nouvelle valeur} - \text{Ancienne valeur}}{\text{Ancienne valeur}} \times 100
```

Remplaçons les deux valeurs par celles du lab.

```math
\frac{148{,}7 - 140{,}9}{140{,}9} \times 100
= \frac{7{,}8}{140{,}9} \times 100
\approx \boxed{5{,}5\%}
```

Sur une calculatrice, tapez **7,8 ÷ 140,9**. Vous obtenez environ **0,05536**. Multipliez par 100 pour obtenir **5,536 %**, soit **5,5 %** après arrondi.

Le calcul est correct. **Mais avons-nous réellement amélioré notre service ?**

### Étape C — Vérifier ce que les utilisateurs ont gagné

Les deux essais ont terminé **300 réponses**. Pour comprendre pourquoi le serveur a produit plus de texte, regardons la longueur de ces réponses.

<details>
<summary>Exemple simple · Comment produire plus de texte avec autant de réponses ?</summary>

Imaginez deux séries de dix questions. Dans la première, on demande une définition courte. Dans la seconde, on demande aussi un exemple. Les chiffres ci-dessous sont fictifs. Chaque carré représente 100 tokens, des morceaux de texte.

```text
                          Texte produit en une minute
10 réponses courtes       ■■■■■■■■■■              1 000 tokens
10 réponses détaillées    ■■■■■■■■■■■■■■■■■■■■    2 000 tokens
```

Le **débit de texte** double, de 1 000 ÷ 60 ≈ **16,7 tokens/s** à 2 000 ÷ 60 ≈ **33,3 tokens/s**. Pourtant, dans les deux cas, on termine dix réponses en une minute. Pour savoir quand la première ligne apparaît, il nous manque encore le chronomètre.

</details>

Dans les mêmes rapports, lisez `output_len` puis `mean`. C’est le nombre moyen de tokens par réponse selon le client. Il passe de [144,24](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L216-L218) à [151,72](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L216-L218). Voici comment on retrouve les débits.

```mermaid
flowchart TD
    A["Même consigne · 1 question par seconde"] --> B["Essai 2 · 300 réponses"]
    A --> C["Essai 3 · 300 réponses"]
    B --> D["144,24 tokens par réponse en moyenne"]
    C --> E["151,72 tokens par réponse en moyenne"]
    D --> F["43 273 tokens en 307,14 s"]
    E --> G["45 515 tokens en 306,11 s"]
    F --> H["140,9 tokens par seconde"]
    G --> I["148,7 tokens par seconde"]
```

On utilise les moyennes avant arrondi pour calculer les totaux. La durée inclut la fin des réponses encore en cours après les cinq minutes d’envoi. [Refaire les calculs avec les champs du JSON](01-approfondir-mesures.md#debit).

**La longueur moyenne a augmenté de (151,72 − 144,24) ÷ 144,24 × 100 ≈ 5,2 %.** Le service a terminé 300 réponses en presque autant de temps. L’essentiel des 5,5 % vient donc du fait que les réponses contenaient davantage de texte. Ce test à une question par seconde ne mesure pas combien d’utilisateurs le service pourrait accepter au maximum.

### Que voit la personne devant son écran ?

Le **p95** est le délai dans lequel environ 95 % des réponses réussies commencent ou finissent, selon la colonne du rapport. Comparez les valeurs de [l’essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L25-L115) et de [l’essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L25-L115).

| Mesure | Essai 2 | Essai 3 | Ce qu’on observe |
|---|---:|---:|---|
| Texte produit par seconde | 140,9 tokens | 148,7 tokens | +5,5 % de texte |
| Réponses terminées par seconde | 0,977 | 0,980 | +0,3 %, presque stable |
| Attente avant le premier texte au p95 (TTFT) | 1,954 s | 2,855 s | **0,901 s de plus** |
| Attente jusqu’à la fin au p95 | 22,71 s | 33,15 s | **10,44 s de plus** |
| Échecs | 0 sur 300 | 0 sur 300 | Toutes les demandes ont abouti |

Pour la plainte sur l’écran vide, on compare les deux TTFT. **2,855 − 1,954 = 0,901 s**. Rapportée à l’attente de départ, la hausse vaut **0,901 ÷ 1,954 × 100 ≈ 46,1 %**. Ce pourcentage décrit la hausse du délai au p95. Il ne donne pas la proportion d’utilisateurs touchés.

<details>
<summary>À vous · Retrouver la variation du nombre de réponses par seconde et du temps total</summary>

Pour chaque ligne, soustrayez la valeur de l’essai 2 à celle de l’essai 3. Divisez l’écart par la valeur de l’essai 2, puis multipliez par 100.

- **Réponses terminées par seconde** · (0,980 − 0,977) ÷ 0,977 × 100 ≈ **+0,3 %**. Les deux essais ont servi presque autant de demandes par seconde.
- **Temps total au p95** · (33,15 − 22,71) ÷ 22,71 × 100 ≈ **+46 %**. Le délai jusqu’à la fin a augmenté lui aussi.

</details>

**Verdict du lab.** À l’essai 3, le service a produit davantage de texte par seconde et les utilisateurs ont attendu plus longtemps au p95. Les réponses plus longues expliquent l’essentiel du gain de débit. La cause de l’attente supplémentaire reste inconnue. Les trois essais répètent la même configuration de référence. Aucune nouvelle version de vLLM n’a été évaluée ici.

<details>
<summary>En production, faut-il poursuivre le déploiement ?</summary>

**Scénario fictif.** Vous testez une nouvelle version de vLLM sur une petite part du trafic. L’équipe a fixé comme objectif un p95 du premier token inférieur ou égal à **2 s**. Vous observez les mêmes valeurs que dans le tableau. La version actuelle tient l’objectif à 1,954 s. La nouvelle le dépasse à 2,855 s. Que faites-vous ?

```mermaid
flowchart TD
    A["La nouvelle version respecte-t-elle le délai de 2 s au p95 ?"] -->|Non| B["Suspendre l’extension du déploiement"]
    A -->|Oui| C["Vérifier la durée totale, les erreurs et les expirations"]
    C -->|Dégradation| B
    C -->|Objectifs tenus| D["Étendre progressivement et surveiller"]
    B --> E["Limiter l’impact puis comparer les deux versions à charge égale"]
```

1. **Protéger les utilisateurs.** Garder la version actuelle disponible. Si les retards persistent sur la nouvelle version, rediriger le trafic concerné vers l’ancienne après avoir vérifié sa capacité.
2. **Vérifier la comparaison.** Rejouer les mêmes questions sur chaque version, au même rythme, avec les mêmes limites de longueur. Contrôler les longueurs réellement obtenues et répéter les tests.
3. **Chercher où le temps se perd.** Si le premier texte tarde, vérifier la file d’attente et le temps de traitement de la question. Si le texte commence vite puis avance lentement, regarder [le temps entre les tokens](01-approfondir-mesures.md#entre-tokens). Vérifier aussi l’activité du GPU et la mémoire disponible sur la carte pendant la même période.

**À dire en entretien** · « Sur notre T4, le débit de texte a augmenté de 5,5 %. Les réponses étaient 5,2 % plus longues et le TTFT au p95 a augmenté de 0,901 seconde. Avant d’annoncer un gain pour les utilisateurs, je comparerais les deux versions à charge identique et je vérifierais les délais et les échecs. »


</details>

<a id="rejeu"></a>
## 5. Que se passe-t-il quand on rejoue les mêmes 300 demandes ?

**Décision à prendre sur notre T4** · Faut-il limiter à 16 le nombre de séquences que vLLM traite ensemble pour que le chat commence à répondre plus tôt ? Une séquence correspond ici à une demande dont le moteur traite le texte. Une limite plus basse pourrait laisser davantage de ressources à chacune. Elle pourrait aussi faire attendre les suivantes.

### Étape 1 — Fixer les demandes

En A, le [réglage `per_request: false`](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L73-L78) a laissé des statistiques par essai, sans la liste des demandes. On a donc créé **300 nouvelles entrées synthétiques distinctes**. La première est identique d’un passage à l’autre, la deuxième aussi, et ainsi de suite jusqu’à la 300ᵉ.

```text
                  60 envois pour échauffer le moteur
                  On attend que ces réponses soient finies.
                                     ↓
                  Même liste, une demande par seconde
                     ↙                          ↘
          B · réglage de vLLM            C · limite de 16
          m001, m002 … m300              m001, m002 … m300
                     ↘                          ↙
                   Comparer les deux p95 du premier texte
```

Le programme [`client.py`](../../tests/rejeu/client.py) écrit le plan dans [`grille.csv`](../../results/2026-12-30-aks-t4-rejeu-bc/grille.csv#L62). Un CSV est un tableau. Chaque ligne donne une demande. Ouvrez la ligne `m001` dans les deux relevés du client.

| Même demande | Tokens envoyés | Tokens reçus | Premier texte après |
|---|---:|---:|---:|
| [B01, ligne 62](../../results/2026-12-30-aks-t4-rejeu-bc/b01.csv#L62) | 388 | 184 | 0,310851 s |
| [C01, ligne 62](../../results/2026-12-30-aks-t4-rejeu-bc/c01.csv#L62) | 388 | 184 | 0,311839 s |

Deux questions différentes peuvent avoir la même longueur. La colonne `sha256` est une **empreinte** calculée sur le contenu envoyé. Le [contrôle](../../tests/rejeu/verifier.py) a retrouvé la même empreinte pour chaque demande à chacun des sept passages. L’empreinte de la **réponse** est dans une autre colonne, `output_sha256`. Elle peut changer.

### Étape 2 — Comparer les passages deux par deux

Pour chaque passage, on trie les 300 attentes et on relève le p95. [Refaire le calcul de B01 avec les deux lignes du CSV](../../results/2026-12-30-aks-t4-rejeu-bc/README.md#calcul-p95). Une **paire** réunit un passage B et un passage C. On alterne l’ordre pour que B ne passe pas systématiquement en premier.

```text
Paire 1        Paire 2        Paire 3        Passage seul
B01 → C01      C02 → B02      B03 → C03      C04 → arrêt
```

**On soustrait toujours B à C**, même quand C passe en premier. Un signe moins signifie que le texte apparaît plus tôt avec C. Une milliseconde (ms) vaut un millième de seconde.

![Paire 1, C attend 13,060 ms de plus. Paires 2 et 3, C gagne 0,811 et 1,364 ms.](../../results/2026-12-30-aks-t4-rejeu-bc/ecarts-p95.svg)

**Pourquoi C gagne-t-il deux fois sur trois et perd-il en moyenne ?** Ses deux gains additionnés valent à peine 2,175 ms. Ils ne compensent pas les 13,060 ms perdues au premier passage. Avec les valeurs arrondies, **(13,060 − 0,811 − 1,364) ÷ 3 ≈ +3,6 ms**. C04 reste disponible dans le [bilan](../../results/2026-12-30-aks-t4-rejeu-bc/bilan.json). Il manque B04 pour calculer un quatrième écart.

### Étape 3 — Décider quoi faire en production

| Moyenne des trois passages comparés | A · Repère historique | B · Référence du jour | C · Limite de 16 |
|---|---:|---:|---:|
| Premier texte au p95 | 2,153 s | 0,858 s | 0,862 s |
| Fin de réponse au p95 | 26,45 s | 17,50 s | 17,72 s |
| Réponses terminées par seconde | 0,978 | 0,973 | 0,973 |
| Échecs mesurés | 0 sur 900 | 0 sur 900 | 0 sur 900 |

**Pourquoi ne pas annoncer un gain de plus d’une seconde entre A et B ?** En A, les demandes passaient par une passerelle, LiteLLM. En B et C, le client contacte directement vLLM. Le jeu de demandes et le réglage du cache ont changé aussi. On peut décrire les deux séances. On ne peut pas attribuer l’écart à une cause précise.

**Je garde B à un envoi par seconde.** On cherchait à gagner au moins 300 ms. On observe un petit écart dans l’autre sens. Les trois paires ne suffisent pas à établir que C ralentit systématiquement le service.

<a id="une-seconde"></a>
<details>
<summary>Combien de demandes ont vraiment attendu plus d’une seconde ?</summary>

Prenons une seconde comme exemple de délai acceptable. Dans le [tableau B01](../../results/2026-12-30-aks-t4-rejeu-bc/b01.csv), gardez les lignes `phase = measure` et comptez celles où `ttft_s` dépasse 1. Vous en trouverez **3 sur 300**, soit **1 %**. Les trois passages B en comptent 3, 4 et 5. Les trois passages C comparés en comptent 4, 4 et 4.

Au total, **12 demandes sur 900** de chaque côté dépassent une seconde, soit **1,33 %**. Ce pourcentage compte des demandes. Le coefficient de variation compare des p95 entre passages. Ce sont deux questions différentes. [Continuer avec le module 2](02-classes-de-charge-et-sli.md).

</details>

**Pourquoi la limite de 16 a-t-elle pu si peu jouer ?** Les [relevés du moteur](../../results/2026-12-30-aks-t4-rejeu-bc/controles.json) montrent au maximum **14 demandes en cours** et aucune en attente aux instants observés. Si le moteur en traite 14, un plafond à 16 laisse encore deux places. Une pointe entre deux relevés reste possible.

En production, si l’attente monte aux heures de pointe, regardez **au même moment** combien de demandes sont en cours, combien attendent et combien échouent. Si la file grandit au plafond de 16, comparez les deux réglages avec une charge de pointe représentative avant de modifier le service. Un pic d’activité GPU à 100 % ne suffit pas pour choisir ce plafond.

[Retrouver les fichiers, les calculs et les limites de la séance](../../results/2026-12-30-aks-t4-rejeu-bc/README.md) · [Vérifier les résultats sur votre ordinateur](../../tests/rejeu/README.md)

### Si vous voulez vérifier un autre chiffre

- [Quel fichier ouvrir parmi les 11 du dossier ?](01-lire-les-fichiers.md) Retrouvez les réglages, les unités, les avertissements et les rapports du serveur.
- [Pourquoi le gain de 5,5 % change-t-il si on part du premier essai ?](01-approfondir-mesures.md#reference) Changer la valeur de départ et refaire le calcul.
- [Puis-je recalculer le p95 moi-même ?](01-approfondir-mesures.md#recalculer) Utiliser un essai qui a conservé le détail de chaque question.

[Refaire le calcul dans le carnet](CARNET.md#module-1) · [Comparer les trois essais](atelier.html#module-1) · [Passer au module 2](02-classes-de-charge-et-sli.md)
