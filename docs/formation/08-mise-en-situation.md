# Module 8 · Prendre l’astreinte

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Glossaire complet](../sre/GLOSSAIRE.md)

> **La question du module.** « Quand la conversation s’allonge, le chat ralentit. Parfois, il refuse ma question. On commande un deuxième GPU ? »

| Fiche du module | |
|---|---|
| Niveau | Avancé, après tous les autres modules |
| Durée | Environ 60 min |
| Vous saurez | Mener un diagnostic complet, choisir une action réversible, écrire une relève et un compte rendu d’incident |
| Vous y gagnez | Une méthode à suivre quand tout le monde vous regarde et que vous n’avez pas encore la réponse |

## 1. Pourquoi ce module existe

Pendant un incident, la pression pousse à agir vite. On redémarre un pod, on commande une carte, on change de modèle. Parfois, cela marche par hasard. Souvent, cela efface les preuves et déplace le problème.

Ce module réunit tout ce que vous avez appris dans une seule enquête. Les mesures sont réelles. Seul le message de l’utilisateur est inventé.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Incident** | Événement qui dégrade le service pour des utilisateurs. | Le chat refuse des questions. |
| **Impact** | Combien de personnes sont touchées, et comment. | 22 questions sur 150. |
| **Atténuer** | Réduire la douleur tout de suite, sans forcément connaître la cause. | Proposer de démarrer une nouvelle conversation. |
| **Hypothèse** | Explication possible, qu’un essai peut confirmer ou contredire. | « Les longs historiques ralentissent le modèle. » |
| **Retour arrière** | Annuler un changement et retrouver l’état précédent. | Remettre l’ancien réglage. |
| **Relève** | Message transmis à la personne qui prend la suite. | Cinq lignes claires. |
| **Compte rendu d’incident (post-mortem)** | Document écrit après coup, pour apprendre, sans chercher de coupable. | « Pourquoi aucune alerte n’est partie ? » |
| **MTTD** | *Mean Time To Detect*, temps moyen pour détecter un incident. | 9 minutes entre la panne et l’alerte. |
| **MTTR** | *Mean Time To Repair*, temps moyen pour rétablir le service. | 26 minutes entre la panne et le retour à la normale. |
| **Fenêtre de contexte** | Quantité maximale de texte que le modèle peut prendre en compte. | 4 096 tokens dans le lab. |

## 3. La méthode en six étapes

| Étape | Question | Modules utiles |
|---|---|---|
| 1. Qualifier | Quelle est exactement la plainte ? | 0 |
| 2. Mesurer l’impact | Combien de personnes sont touchées ? | 1 et 2 |
| 3. Juger la gravité | Est-ce que l’objectif est menacé ? | 3 et 4 |
| 4. Chercher la cause | Où et quand le problème apparaît-il ? | 5, 6 et 7 |
| 5. Agir | Que fait-on maintenant ? Peut-on revenir en arrière ? | 5 et 6 |
| 6. Transmettre et apprendre | Que doit savoir la personne suivante ? | ce module |

> **Référence.** Cette méthode adapte celle de Google : recevoir le problème, trier, examiner, diagnostiquer, tester, corriger ([*SRE Book*, chapitre 12, « Effective Troubleshooting »](https://sre.google/sre-book/effective-troubleshooting/)).

> **En production.** Si l’impact est grave, passez de l’étape 2 à l’étape 5 pour atténuer, puis reprenez l’enquête. **On protège d’abord les utilisateurs, on comprend ensuite.**

> **Référence.** Google fixe le même ordre : arrêter les dégâts, rétablir le service, garder les preuves ([*SRE Book*, chapitre 14, « Managing Incidents »](https://sre.google/sre-book/managing-incidents/)).

## 4. Étape 1 · Qualifier la plainte

**Le contexte.** Le modèle 7B tourne sur une carte T4. Un banc de charge simule des conversations : chaque nouvelle question renvoie aussi tout l’historique. Il envoie 150 questions en cinq minutes. Les limites de la classe conversation sont de 5 secondes pour le premier mot et de 30 secondes pour la fin.

Voici quatre lignes réelles. Pour chacune, dites si la réponse est conforme, en retard au début, en retard à la fin, ou en échec.

| Ligne | Tokens reçus | Premier mot | Durée totale | Erreur |
|---:|---:|---:|---:|---:|
| 66 | 1 220 | 0,73 s | 6,9 s | 0 |
| 140 | 3 010 | 2,33 s | 30,1 s | 0 |
| 161 | 0 | aucun | 0,1 s | 1 |
| 170 | 3 914 | 6,76 s | 29,5 s | 0 |

<details>
<summary>Corrigé de l’étape 1</summary>

- **66** : conforme.
- **140** : en retard à la fin, de 0,1 seconde.
- **161** : échec. Elle « répond » en 0,1 seconde, la plus rapide des quatre. **Un refus rapide reste un refus.** Dans une moyenne de durées, elle améliorerait le résultat.
- **170** : en retard au début. Sa fin arrive à temps.

La plainte contient donc **deux problèmes différents** : des réponses lentes et des questions refusées. Ils n’ont peut-être pas la même cause. On les suit séparément.

</details>

## 5. Étape 2 · Mesurer l’impact

| Sur 150 envois | Modèle 7B | Modèle 1,5B |
|---|---:|---:|
| Refus | 6 | 6 |
| Premier mot en retard | 7 | 0 |
| Fin en retard | 9 | 0 |
| Conformes | **128** | **144** |
| p95 du premier mot | 4,26 s | 0,81 s |
| p95 de la durée totale | 30,1 s | 6,4 s |

**À vous.**

1. Quelle part des envois du 7B est bien servie ?
2. Des réponses cumulent-elles les deux retards ?
3. Le p95 du premier mot (4,26 s) respecte la limite de 5 secondes. Faut-il s’en réjouir ?

<details>
<summary>Corrigé de l’étape 2</summary>

1. 128 ÷ 150 = **85,3 %**. Autrement dit, 22 questions sur 150 se passent mal : 6 refus et 16 retards.
2. Il y a 150 − 6 = 144 réussites, dont 128 conformes. Il manque 16 réponses. Or 7 + 9 = 16. **Aucune** ne cumule les deux retards.
3. Non. Ce p95 ne porte que sur les réussites. Les six personnes refusées n’y figurent pas. Et il ne dit rien de la fin des réponses.

</details>

## 6. Étape 3 · Juger la gravité

Appliquons les objectifs aux 144 réponses reçues. Le budget de 5 % autorise 144 × 0,05 = 7,2, donc **7 retards** par objectif.

| Objectif | Retards | Autorisés | Verdict sur cet essai |
|---|---:|---:|---|
| Premier mot en 5 s | 7 | 7 | Tenu, sans aucune marge |
| Fin en 30 s | 9 | 7 | Manqué |

**Une alerte serait-elle partie ?** Calculons la vitesse de consommation pour la fin des réponses : 9 ÷ 144 = 6,25 % de retards, et 6,25 ÷ 5 = **1,25**. On est très loin des seuils de 6 et de 14,4.

**Ce que cela vous apprend.** Une question sur sept se passe mal, et **aucune alerte ne se déclenche**. Les refus, eux, n’entrent même pas dans le calcul de disponibilité, car ils portent un code 400. C’est un utilisateur qui vous a prévenu, pas votre système. Notez ce point pour le compte rendu.

## 7. Étape 4 · Chercher la cause

### Pièce A · Le message des refus

Les six échecs portent le même texte : `400 - Context Window`. Le message précise une limite de 4 096 tokens et une entrée d’au moins 4 097 tokens.

#### Équation 8.1 · La place dans la fenêtre de contexte

**À quoi elle sert.** Prévoir à partir de quelle longueur une conversation sera refusée.

```math
\text{historique} + \text{question} + \text{réponse} \leq \text{fenêtre de contexte}
```

**Avec les chiffres du lab.** Les plus longues conversations servies atteignent 3 924 tokens en entrée. Il reste 4 096 − 3 924 = 172 tokens pour la réponse. Chaque échange ajoute environ 450 tokens. Au tour suivant, la conversation dépasse la limite, et la question est refusée.

**Ce qu’on y gagne.** Ce problème ne dépend ni de la charge ni du nombre de cartes. Une deuxième carte, avec la même limite, refuserait la même question.

### Pièce B · Quand et sur quelles requêtes ?

![À gauche, la durée des réponses augmente avec la longueur de l’historique. Tous les retards concernent des historiques d’au moins 3 000 tokens. À droite, les retards et les refus se concentrent dans les cent dernières secondes.](img/08-conversation.png)

*Figure 8.1 · Les 150 questions, selon la longueur de l’historique, puis selon le moment de l’envoi.*

| Longueur reçue | Réponses | Conformes | Durée médiane |
|---|---:|---:|---:|
| Moins de 1 000 tokens | 32 | 32 | 4,0 s |
| De 1 000 à 2 000 | 32 | 32 | 6,5 s |
| De 2 000 à 3 000 | 32 | 32 | 13,6 s |
| 3 000 et plus | 48 | **32** | 28,3 s |

### Pièce C · Que fait le serveur ?

| Mesure du serveur | Valeur |
|---|---:|
| Utilisation du GPU | 78 % |
| Requêtes en attente, en moyenne | 0 |
| Occupation maximale du cache | 43 % |

**À vous.** Quelle hypothèse expliquerait les retards ? La carte est-elle saturée ? Qu’est-ce qui vous empêche d’être certain ?

<details>
<summary>Corrigé de l’étape 4</summary>

**Ce qui est établi.** Les refus viennent de la limite de contexte. Tous les retards concernent des historiques d’au moins 3 000 tokens.

**Ce qui est probable.** Un historique long demande plus de lecture et plus de temps par réponse. Des réponses plus longues à produire se chevauchent davantage. La loi de Little le montre : au début de l’essai, le client avait environ 2 requêtes en cours. À la fin, il en avait 14. Chacune avance donc plus lentement.

**Ce qui reste inconnu.** Dans cet essai, les conversations s’allongent **au fil du temps**. La longueur, l’heure et le nombre de requêtes simultanées augmentent ensemble. On ne peut pas dire laquelle des trois agit. Pour les séparer, il faudrait envoyer des conversations longues dès le début, et des courtes à la fin.

**Et la saturation ?** Aucune file en moyenne, un cache à moitié vide : rien n’indique une carte qui déborde durablement. Une moyenne peut cacher une pointe courte, mais ce relevé ne justifie pas l’achat d’une carte.

</details>

## 8. Étape 5 · Agir

Comparons les propositions, au lieu de choisir la première venue.

| Proposition | Règle les refus ? | Règle les lenteurs ? | Risque |
|---|---|---|---|
| Ajouter un GPU | **Non**, même limite sur chaque copie | Peut-être | Un coût permanent, sans preuve |
| Passer au modèle 1,5B | **Non**, toujours 6 refus | Oui sur cet essai | La qualité des réponses n’a pas été mesurée |
| Agrandir la fenêtre de contexte | Repousse le problème | Non | Plus de mémoire par conversation, donc moins de place |
| Résumer ou raccourcir l’historique | **Oui** | Probable | Perdre une information importante |

**Une décision défendable.**

1. **Tout de suite, atténuer.** Afficher un message clair quand la limite approche, et proposer de continuer dans une nouvelle conversation avec l’essentiel. Personne ne reste bloqué sans explication.
2. **Ensuite, essayer.** Sur une petite part du trafic, résumer l’historique au-delà d’une longueur fixée.
3. **Fixer la condition d’arrêt avant de commencer.** On revient en arrière si une information importante disparaît des réponses, ou si les retards augmentent.

> **Côté utilisateur.** Un refus incompréhensible est la pire des réponses. « Votre conversation est trop longue. Voulez-vous repartir avec un résumé ? » transforme un échec en choix.

**Pourquoi « réversible » ?** Vous agissez sans être certain de la cause. Une action réversible coûte peu si vous vous trompez. L’achat d’une carte ne s’annule pas.

## 9. Étape 6 · Transmettre et apprendre

### La relève en cinq lignes

| Ligne | Contenu |
|---|---|
| 1. Impact | Qui est touché, combien, depuis quand |
| 2. Établi | Ce qui est prouvé, avec la source |
| 3. Hypothèse | Ce qui est probable, et ce qui le confirmerait |
| 4. Action | Ce qui est fait, ce qui reste à faire |
| 5. Garde-fou | Quand revenir en arrière, qui prévenir |

> **Référence.** Une relève n’est terminée que lorsque la personne suivante confirme qu’elle prend la suite : [*SRE Book*, chapitre 14, « Clear, Live Handoff »](https://sre.google/sre-book/managing-incidents/). Le format en cinq lignes est propre à ce cours.

<details>
<summary>Exemple de relève pour ce cas</summary>

> 1. Sur cinq minutes d’essai en conversation, 128 envois sur 150 ont été bien servis par le 7B. Six ont été refusés, seize sont arrivés en retard.
> 2. Les refus viennent de la limite de 4 096 tokens. Le modèle 1,5B en a autant : une deuxième carte ne les réglera pas.
> 3. Les retards concernent tous des historiques d’au moins 3 000 tokens. Longueur et nombre de requêtes simultanées augmentent ensemble : la cause reste à isoler. La file moyenne est nulle.
> 4. Message d’avertissement proposé aux utilisateurs. Essai préparé : résumer l’historique sur une petite part du trafic.
> 5. Retour en arrière si une information demandée disparaît ou si les retards augmentent. Aucune alerte n’était partie : à traiter dans le compte rendu.

</details>

### Le compte rendu d’incident

On l’écrit quelques jours plus tard. Il ne cherche pas de coupable : si une personne a pu se tromper, c’est que le système le permettait.

| Rubrique | Question | Pour ce cas |
|---|---|---|
| Impact | Qu’ont vécu les utilisateurs ? | Une question sur sept refusée ou en retard |
| Chronologie | Que s’est-il passé, et quand ? | Premiers retards 213 s après le début de la mesure, refus 74 s plus tard |
| Détection | Comment l’avons-nous appris ? | Par un utilisateur, et non par une alerte |
| Causes | Qu’est-ce qui a rendu l’incident possible ? | Aucune limite sur la longueur des conversations |
| Ce qui a bien marché | Que faut-il garder ? | Le client conserve le message exact des refus |
| Actions | Qui fait quoi, pour quand ? | Suivre les refus 400 à part ; résumer l’historique ; tester |

> **Référence.** Google, [*SRE Book*, « Postmortem Culture »](https://sre.google/sre-book/postmortem-culture/).

**L’action la plus utile est souvent celle sur la détection.** Ici, créer un indicateur « part des conversations refusées » aurait révélé le problème avant la plainte.

### Niveau expert · Où se perdent les minutes d’une panne

Le compte rendu sert aussi à raccourcir la prochaine panne. Il faut donc savoir où passent les minutes. Cette équation relie trois modules : l’alerte (4), le démarrage d’un GPU (6) et le budget (3).

#### Équation 8.2 · La durée d’une panne pour l’utilisateur

**À quoi elle sert.** Savoir quelle étape raccourcir en premier.

```math
T_{\text{panne}} = T_{\text{détecter}} + T_{\text{réagir}} + T_{\text{rétablir}}
```

| Symbole | Signification | D’où vient le chiffre |
|---|---|---|
| T<sub>détecter</sub> | De la panne à l’alerte | Calcul du module 4 |
| T<sub>réagir</sub> | De l’alerte à la première action | Supposé : 5 minutes |
| T<sub>rétablir</sub> | De l’action au modèle prêt | Mesuré au module 6 : 12 min 01 s, une fois la nouvelle machine GPU créée |

**Calcul.** La seule machine GPU tombe, et on la remplace. Le trafic est régulier.

| Objectif de disponibilité | Détecter | Réagir | Rétablir | Durée totale | Part du budget de 30 jours |
|---:|---:|---:|---:|---:|---:|
| 99 % | 8 min 38 s | 5 min | 12 min 01 s | **25 min 39 s** | 5,9 % |
| 99,9 % | 52 s | 5 min | 12 min 01 s | **17 min 53 s** | 41 % |

**Comment lire le résultat.** Avec un objectif de 99,9 %, deux pannes de ce type consomment 83 % du budget. La troisième fait perdre l’objectif.

**Ce qu’on y gagne.** Vous savez où investir. Dans les deux cas, l’étape la plus longue est la remise en service. Raccourcir le démarrage ou garder une copie de réserve rapporte plus qu’une alerte encore plus sensible.

> **Référence.** Google juge aussi une réponse à incident d’abord sur le temps de rétablissement, le MTTR : [*SRE Book*, chapitre 1, « Emergency Response »](https://sre.google/sre-book/introduction/).

> **Côté utilisateur.** Il ne voit ni l’alerte ni la réparation. Il voit une seule durée, du premier échec jusqu’au retour du service. C’est cette durée que vous devez réduire.

<a id="6-évaluer-votre-diagnostic"></a>
## 10. Évaluer votre diagnostic

Accordez-vous un point par ligne. Relisez le module indiqué quand il en manque un.

| J’ai… | Module |
|---|---|
| distingué un refus rapide, un début tardif et une fin tardive | 0 |
| cité un chiffre avec sa période et son nombre de requêtes | 1 |
| gardé les 150 envois pour parler de l’impact | 2 |
| comparé les retards au budget autorisé | 3 |
| calculé la vitesse et compris pourquoi aucune alerte ne part | 4 |
| regardé la file et le cache avant de parler de saturation | 5 |
| vérifié le délai et le coût d’une copie supplémentaire | 6 |
| fixé une condition de retour en arrière avant d’agir | 1 et 8 |

## 11. S’entraîner

### Exercice 1 · Deux alertes, une décision

À un autre moment, votre collègue vous transmet ces vitesses pour la fin des réponses en conversation. Quelle alerte est active ? Que faites-vous ?

| | Période longue | Période courte | Seuil |
|---|---:|---:|---:|
| Rapide | 13 sur 1 h | 16 sur 5 min | 14,4 |
| Lente | 6,5 sur 6 h | 7 sur 30 min | 6 |

<details>
<summary>Corrigé de l’exercice 1</summary>

La rapide n’est pas active : 13 est sous 14,4. La lente est active : 6,5 et 7 dépassent 6. On suit la fiche de l’alerte lente, et on vérifie que quelqu’un a bien reçu la notification. La valeur de 16 sur 5 minutes montre aussi que la situation s’aggrave. On ne laisse pas ce ticket attendre le lendemain.

</details>

### Exercice 2 · Une enquête complète, en autonomie

Voici un autre dossier réel, le traitement par lot du modèle 7B.

| Mesure | Valeur |
|---|---:|
| Envois sur les 300 dernières secondes | 431 |
| Abandons du client après 300 secondes d’attente | 238 |
| Réponses en retard | 2 |
| Utilisation du GPU | 100 % |
| Requêtes en cours, en moyenne | 153 |
| Requêtes en attente, en moyenne | 93 |
| Occupation maximale du cache | 99,9 % |
| Débit demandé | 2,5 questions/s |

Écrivez la relève en cinq lignes.

<details>
<summary>Corrigé de l’exercice 2</summary>

> 1. Sur le lot du 7B, 191 envois sur 431 ont abouti dans les 300 secondes, soit 44 %. 238 ont été abandonnés par le client.
> 2. Le serveur était saturé : 93 requêtes en attente en moyenne et un cache rempli à 99,9 %.
> 3. La mémoire est la première piste. Elle limite le nombre de requêtes traitées ensemble. Pour le confirmer, refaire l’essai avec un débit plus faible et suivre le cache et la file en même temps.
> 4. Dans l’immédiat, réduire le rythme d’envoi du lot : personne n’attend devant l’écran, on peut étaler le travail. Relancer les 238 demandes perdues.
> 5. Augmenter le rythme par paliers. S’arrêter dès que la file dépasse quelques requêtes de façon durable.

Remarquez la différence avec le cas du module : ici, la file et le cache prouvent la saturation. Même modèle, même carte, autre usage, autre cause.

</details>

### Exercice 3 · Le réflexe à combattre

Votre responsable vous écrit : « Redémarre le pod, on verra après. » Que répondez-vous ?

<details>
<summary>Corrigé de l’exercice 3</summary>

« Je note d’abord l’heure, la file d’attente, l’occupation du cache et les derniers messages d’erreur. Cela prend une minute, et le redémarrage les efface. Un redémarrage rend aussi le modèle indisponible pendant plusieurs minutes, alors que la plupart des utilisateurs sont encore servis. Je propose plutôt de limiter les nouvelles entrées pendant que je vérifie. »

</details>

## 12. À retenir

- Protégez d’abord les utilisateurs. Comprenez ensuite.
- Séparez toujours ce qui est établi, ce qui est probable et ce qui est inconnu.
- Un refus rapide reste un échec, même s’il améliore les moyennes.
- Une carte de plus ne règle pas une limite de contexte.
- Préférez une action réversible, avec une condition d’arrêt fixée à l’avance.
- Si un utilisateur vous prévient avant vos alertes, le premier travail est d’améliorer la détection.
- Une panne dure le temps de détecter, de réagir et de rétablir. Mesurez les trois pour savoir où agir.

## 13. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Ligne 66, premier mot : **0,73 s** | `0.7274733710000874` | [ligne 66](../../results/2026-11-17-baseline-7b-multi-turn-class/requests.csv#L66) |
| Ligne 140, premier mot : **2,33 s** | `2.3276085140023497` | [ligne 140](../../results/2026-11-17-baseline-7b-multi-turn-class/requests.csv#L140) |
| Ligne 170, premier mot : **6,76 s** | `6.76050434300123` | [ligne 170](../../results/2026-11-17-baseline-7b-multi-turn-class/requests.csv#L170) |
| 7B, envois : **150** | `150` | [ligne 5](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json#L5) |
| 7B, refus : **6** | `6` | [ligne 6](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json#L6) |
| 7B, premier mot en retard : **7** | `7` | [ligne 9](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json#L9) |
| 7B, fin en retard : **9** | `9` | [ligne 10](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json#L10) |
| 7B, conformes : **128** | `128` | [ligne 7](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json#L7) |
| 7B, p95 du premier mot : **4,26 s** | `4.26156519000142` | [ligne 15](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json#L15) |
| 7B, p95 de la durée totale : **30,1 s** | `30.131824048999988` | [ligne 19](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json#L19) |
| 1,5B, conformes : **144** | `144` | [ligne 7](../../results/2026-11-17-small-fp16-multi-turn-class/goodput.json#L7) |
| Utilisation du GPU : **78 %** | `77.7778` | [ligne 4](../../results/2026-11-17-baseline-7b-multi-turn-class/server_window.json#L4) |
| Requêtes en attente : **0** | `0.0` | [ligne 15](../../results/2026-11-17-baseline-7b-multi-turn-class/server_window.json#L15) |
| Occupation maximale du cache : **43 %** | `0.4337` | [ligne 16](../../results/2026-11-17-baseline-7b-multi-turn-class/server_window.json#L16) |

**Calculés dans le cours, donc absents des fichiers :** la part bien servie, la vitesse de consommation, les retards par longueur et la durée d’une panne.

**Les fichiers complets :**
<!-- lignes:fin -->

- Requêtes du 7B : [requests.csv](../../results/2026-11-17-baseline-7b-multi-turn-class/requests.csv), [goodput.json](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json), [server_window.json](../../results/2026-11-17-baseline-7b-multi-turn-class/server_window.json).
- Message des refus : [rapport de mesure](../../results/2026-11-17-baseline-7b-multi-turn-class/stage_1_lifecycle_metrics.json), cherchez `Context Window`.
- Comparaison avec le 1,5B : [goodput.json](../../results/2026-11-17-small-fp16-multi-turn-class/goodput.json).
- Lot du 7B : [goodput.json](../../results/2026-11-17-baseline-7b-batch-class/goodput.json) et [server_window.json](../../results/2026-11-17-baseline-7b-batch-class/server_window.json).
- Durée d’une panne : délai de l’alerte calculé au [module 4](04-burn-rate-et-alertes.md), remise en service mesurée au [module 6](06-demarrage-a-froid.md). Le temps de réaction est supposé.

[Atelier A : router entre deux GPU](tp-llmd-2t4.md) · [Atelier B : partager les GPU](tp-kai-2t4.md) · [Retour au sommaire](README.md)
