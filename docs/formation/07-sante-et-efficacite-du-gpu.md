# Module 7 · Santé et rendement du GPU

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Glossaire complet](../sre/GLOSSAIRE.md)

> **Les deux questions du module.** « Le test de la carte a échoué. Faut-il la remplacer ? » et « Avec ce réglage, on gagne 21 % d’énergie. On le garde ? »

| Fiche du module | |
|---|---|
| Niveau | Intermédiaire, après le module 6 |
| Durée | Environ 55 min |
| Vous saurez | Lire un diagnostic NVIDIA, interpréter un code XID, calculer un rendement et un coût par million de tokens |
| Vous y gagnez | Vous ne remplacez plus une carte saine, et vous ne vendez plus une économie qui ralentit les utilisateurs |

## 1. Pourquoi ce module existe

Les modules précédents regardaient le service. Celui-ci regarde la carte elle-même, à travers deux décisions que tout SRE de cluster GPU doit prendre un jour.

- **La santé.** Un message d’erreur apparaît. Faut-il arrêter la machine, prévenir le fournisseur ou ne rien faire ? Remplacer une carte saine coupe le service pour rien. Ignorer une vraie panne expose tous les utilisateurs.
- **Le rendement.** Quelqu’un propose un réglage qui « économise 21 % ». Vingt et un pour cent de quoi ? Et qui paie la différence ?

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **DCGM** | Outil NVIDIA qui teste et surveille les cartes. | Il publie température, puissance et erreurs. |
| **Diagnostic** | Une série de tests lancée à un moment donné. | « Test de puissance : échec. » |
| **Rapport de santé** | Un journal des événements passés de la carte. | « Une erreur a été vue ce matin. » |
| **XID** | Numéro d’erreur NVIDIA. | XID 79 : la machine a perdu le contact avec la carte. |
| **PCIe** | Liaison qui relie la carte au reste de la machine. | Avec un XID 79, la carte ne répond plus sur cette liaison. |
| **Bridage** | La carte ralentit d’elle-même pour respecter une limite. | Trop chaud, ou trop de puissance. |
| **Fréquence (MHz)** | Vitesse de travail des unités de calcul. | 900 MHz. |
| **Watt (W)** | Puissance : l’énergie consommée chaque seconde. | La T4 est limitée à 70 W. |
| **Joule (J)** | Quantité d’énergie. Un watt vaut un joule par seconde. | 50 W pendant 2 s = 100 J. |

## 3. Santé, étape 1 · Lire un diagnostic sans paniquer

**Pourquoi cet essai ?** On voulait savoir ce que vaut un diagnostic lancé pendant que le modèle tourne.

**Ce qu’on a trouvé.** Le 17 novembre 2026, le diagnostic complet a donné ce résultat.

| Test | Modèle chargé (18 h 14) | Carte libre (18 h 26) |
|---|---|---|
| Logiciel | Réussi | Réussi |
| Mémoire | **Ignoré** | Réussi |
| Calcul | Réussi | Réussi |
| Bande passante (`nvbandwidth`) | Ignoré | Ignoré |
| Liaison PCIe | Réussi | Réussi |
| Vitesse de la mémoire | Réussi | Réussi |
| Charge ciblée | Réussi | Réussi |
| **Puissance** | **Échec** | **Réussi** |

La colonne de gauche fait peur. Avant de commander une carte, on lit la raison écrite sous l’échec : `cudaMalloc failed ... out of memory ... for 268435456 bytes`. Le test voulait réserver de la mémoire et n’en a pas trouvé.

#### Équation 7.1 · Des octets aux mébioctets

**À quoi elle sert.** Rendre lisible un nombre que les journaux donnent en octets.

```math
\text{Mio} = \frac{\text{octets}}{1\,024 \times 1\,024}
```

**Avec les chiffres du lab.** 268 435 456 ÷ 1 048 576 = **256 Mio**.

**Comment lire le résultat.** Le modèle occupait déjà la carte. Il ne restait pas 256 Mio pour le test. L’échec concerne **le test**, et non la carte. Douze minutes plus tard, avec la carte libre, le même test réussit.

**Ce qu’on y gagne.** Une carte saine reste en service, et personne n’attend une pièce de rechange inutile.

> **Piège.** `Skip` ne veut pas dire « réussi ». Il veut dire « on ne sait pas ». Un rapport avec sept réussites et un test ignoré ne garantit pas que tout va bien.

## 4. Santé, étape 2 · Distinguer une photo et un journal

L’équipe a ensuite simulé une panne, pour tester les alertes. Voici la suite des événements.

| Heure | Événement | Résultat |
|---|---|---|
| Avant 18 h 14 | Rapport de santé | Carte saine |
| 18 h 14 | Diagnostic, modèle chargé | Échec du test de puissance |
| 18 h 20 | **Panne simulée** : on injecte un code XID 79 | L’outil l’enregistre |
| 18 h 26 | Diagnostic, carte libre | Aucun échec, un test ignoré |
| Après | Rapport de santé | **En échec, XID 79** |

Le dernier diagnostic ne signale aucun échec, et le rapport de santé dit « en échec ». Ils ne se contredisent pas.

- **Le diagnostic est une photo.** Il dit comment va la carte au moment du test.
- **Le rapport de santé est un journal.** Il garde la trace de l’événement de 18 h 20.

**Ce qu’on y gagne.** Devant deux outils qui semblent se contredire, demandez-vous toujours : est-ce une photo ou un journal ?

### Que faire devant un code XID ?

| Code | Sens | Première action |
|---|---|---|
| 13, 31 | Erreur pendant un calcul, souvent causée par le programme | Redémarrer le programme. Si cela revient sur la même carte, la tester une fois libre. |
| 45 | Nettoyage après l’arrêt d’un programme | Chercher le code précédent : c’est lui qui explique l’arrêt. |
| 48 | Erreur de mémoire non corrigée | Vider la machine, puis la redémarrer ou la remplacer. |
| 63 | Une zone de mémoire est mise de côté | Prévoir un redémarrage, une fois la machine vidée. |
| 79 | La machine a perdu le contact avec la carte | Si la panne est réelle : vider et remplacer la machine, prévenir le fournisseur. |

> **Référence.** Tous les codes et les actions conseillées : [catalogue XID de NVIDIA](https://docs.nvidia.com/deploy/xid-errors/analyzing-xid-catalog.html).

« Vider la machine » signifie déplacer d’abord le trafic et les pods ailleurs.

**Les quatre vérifications avant de décider.** L’heure exacte, l’identité de la carte, la présence du code dans le journal de la machine, et l’existence d’un test prévu à ce moment-là. Un code 79 simulé hier n’excuse jamais un code 79 inexpliqué aujourd’hui.

## 5. Rendement, étape 1 · Produire plus de texte avec moins d’énergie

**Pourquoi cet essai ?** On voulait savoir si ralentir la carte permet d’économiser de l’énergie sans gêner le chat.

**Ce qu’on a fait.** Même modèle 7B, même carte, même demande de 1,5 question par seconde. Deux réglages.

- **A** : fréquence automatique, limite de puissance à 70 W. C’est le réglage d’origine.
- **B** : fréquence bloquée à 900 MHz.

| Mesure | A · Automatique | B · 900 MHz | Variation |
|---|---:|---:|---:|
| Puissance moyenne | 64,6 W | 49,2 W | −24 % |
| Température moyenne | 64,5 °C | 57,5 °C | −7 °C |
| Débit de texte | 177,7 tokens/s | 163,4 tokens/s | −8 % |

#### Équation 7.2 · Le rendement énergétique

**À quoi elle sert.** Comparer deux réglages qui n’ont ni la même vitesse ni la même consommation.

```math
\text{tokens par joule} = \frac{\text{tokens par seconde}}{\text{watts}}
```

**Pourquoi cette division fonctionne.** Un watt est un joule par seconde. Les secondes se simplifient. Il reste des tokens par joule.

**Avec les chiffres du lab.** A : 177,7 ÷ 64,6 = **2,75**. B : 163,4 ÷ 49,2 = **3,32**. Le gain vaut (3,32 − 2,75) ÷ 2,75 ≈ **+21 %**.

**Ce qu’on y gagne.** Un seul nombre pour comparer deux réglages de la carte. Il manque encore l’utilisateur : c’est l’étape suivante.

#### Équation 7.3 · L’énergie d’un token

**À quoi elle sert.** Traduire un rendement en économie réelle.

```math
\text{joules par token} = \frac{1}{\text{tokens par joule}}
```

**Avec les chiffres du lab.** A : 1 ÷ 2,75 = 0,364 J. B : 1 ÷ 3,32 = 0,301 J. L’énergie par token baisse de **17 %**.

**Pourquoi 17 et non 21 ?** Produire 21 % de texte en plus avec la même énergie revient à dépenser 17 % d’énergie en moins pour le même texte. Les deux chiffres sont exacts. Le premier est plus flatteur.

**Ce qu’on y gagne.** Vous annoncez la bonne économie. Pour un même volume de texte, c’est 17 %, et non 21 %, que l’on retrouverait sur le compteur électrique.

## 6. Rendement, étape 2 · Qui paie la différence ?

Regardons maintenant les personnes devant leur écran.

| Mesure côté client | A · Automatique | B · 900 MHz | Variation |
|---|---:|---:|---:|
| Attente médiane du premier mot | 0,79 s | 2,37 s | **× 3** |
| Premiers mots en 1 seconde ou moins | 61 % | 16 % | |
| Requêtes en cours dans le moteur | 30 | 86 | × 2,9 |

**Comment l’expliquer ?** La demande n’a pas changé, mais la carte calcule moins vite. Chaque requête dure plus longtemps, donc les requêtes s’empilent. C’est la loi de Little du module 5.

![Sept essais comparés selon leur rendement et l’attente médiane. Le réglage d’origine donne 2,75 tokens par joule et 0,8 seconde d’attente. À 900 MHz, le rendement monte à 3,3 et l’attente à 2,4 secondes.](img/07-compromis.png)

*Figure 7.1 · Sept essais sur la même carte. Aller vers la droite économise de l’énergie. Aller vers le haut fait attendre.*

**Ce que montre la figure.** Presque tous les réglages qui améliorent le rendement augmentent l’attente. Un réglage est même perdant : 750 MHz fait attendre bien plus que 60 W, pour un rendement inférieur.

**La décision.** L’exercice fixe une limite : une seconde d’attente médiane au maximum. A la respecte, B non. **On garde A pour le chat.** Pour un traitement de nuit, où personne n’attend, B mériterait d’être étudié.

> **Côté utilisateur.** « Nous économisons 17 % d’énergie » et « vous attendrez trois fois plus longtemps » décrivent le même réglage. Un SRE donne toujours les deux phrases ensemble.

## 7. Rendement, étape 3 · Et la facture ?

#### Équation 7.4 · Le coût d’un million de tokens

**À quoi elle sert.** Parler d’argent avec des personnes qui ne parlent pas de tokens par seconde.

```math
\text{coût} = \frac{\text{prix par heure}}{\text{tokens par seconde} \times 3\,600} \times 1\,000\,000
```

**Avec les chiffres du lab**, à 0,526 dollar par heure pour la machine T4 :

- A : 0,526 ÷ (177,7 × 3 600) × 1 000 000 ≈ **0,82 $**
- B : 0,526 ÷ (163,4 × 3 600) × 1 000 000 ≈ **0,89 $**

**La surprise.** Le réglage qui économise de l’énergie coûte **9 % plus cher**. Dans le cloud, on loue la machine à l’heure. L’électricité est comprise. Une carte plus lente produit moins pour le même loyer.

**Ce qu’on y gagne.** Les fournisseurs d’API affichent leurs prix dans cette unité. Vous pouvez donc comparer votre cluster à une offre du marché. Attention : ce calcul compte seulement les tokens produits, et non les tokens lus.

| Où tourne votre carte ? | Ce qui réduit vraiment la facture |
|---|---|
| Dans le cloud | Produire plus par heure, ou éteindre plus tôt |
| Dans votre centre de données | La consommation électrique et le refroidissement comptent aussi |

### Le token le moins cher est celui qui fait le plus attendre

| Charge demandée | Coût par million de tokens | Premier mot, p95 |
|---:|---:|---:|
| 0,5 question/s | 2,37 $ | 0,9 s |
| 1,5 question/s | 0,82 $ | 2,6 s |
| 2,5 questions/s | 0,69 $ | **82 s** |

Plus la carte est chargée, moins chaque token coûte cher. Mais à 2,5 questions par seconde, le service est inutilisable. **On cherche donc le coût le plus bas parmi les réglages qui respectent l’objectif**, et jamais le coût le plus bas tout court.

## 8. Ce que ces mesures ne prouvent pas

- **Un seul passage par réglage.** Le bruit du module 1, partie B, s’applique ici aussi.
- **Deux périodes différentes.** La puissance est mesurée sur 120 secondes, le débit sur l’essai complet, soit 219 secondes pour A et 251 pour B. Le rendement est donc une estimation.
- **Des questions différentes.** Elles ont été tirées au hasard pour chaque essai.

Pour trancher, il faudrait alterner A et B plusieurs fois, avec les mêmes questions, et mesurer énergie et tokens sur la même période.

## 9. En production

> **En production.** Santé et rendement ne se suivent pas de la même façon. La santé déclenche des alertes. Le rendement se regarde une fois par semaine ou par mois.

| À surveiller en continu | Seuil du lab | Pourquoi |
|---|---|---|
| Code XID | Tout code pendant 1 minute | Il peut annoncer une panne. |
| Température | 85 °C | Au-delà, la carte sort de sa plage de fonctionnement et ralentit. |
| Erreurs de mémoire non corrigées | Plus de 0 | Les résultats peuvent être faux. |
| Cartes attendues mais invisibles | Au moins 1 | Une carte a disparu du cluster. |

| À regarder chaque mois | Question posée |
|---|---|
| Coût par million de tokens | Est-ce que nos cartes produisent assez ? |
| Heures d’inactivité | Peut-on éteindre une carte la nuit ? |
| Tokens par joule | Utile surtout dans son propre centre de données |

**Le bridage est-il grave ?** Dans l’essai A, la carte atteignait sa limite de 70 W en permanence et réglait sa fréquence en conséquence. C’est normal sous forte charge. On s’inquiète si le bridage vient de la température ou du matériel, ou si les délais se dégradent.

> **Référence.** NVIDIA distingue les causes d’un bridage, par exemple la limite de puissance (*SW Power Cap*) ou la température (*SW* et *HW Thermal Slowdown*) : [documentation NVML, « Clocks Event Reasons »](https://docs.nvidia.com/deploy/nvml-api/group__nvmlClocksEventReasons.html).

### Une carte chaude ralentit bien avant l’alerte

Le 30 décembre 2026, le lab a envoyé sept fois les mêmes 300 questions au modèle 7B. Voici le passage le plus froid et le passage le plus chaud.

| | Passage le plus froid | Passage le plus chaud | Variation |
|---|---:|---:|---:|
| Température moyenne | 71,8 °C | 75,7 °C | +3,9 °C |
| Fréquence moyenne | 1 073 MHz | 1 017 MHz | −5 % |
| Durée moyenne d’une réponse | 8,68 s | 9,48 s | **+9 %** |

**Comment lire ce tableau.** L’alerte du lab attend 85 °C. La carte n’a jamais dépassé 77 °C, et pourtant les réponses duraient déjà 9 % de plus. Aucune alerte ne pouvait le dire.

**Ce qu’on y gagne.** Devant un ralentissement sans file d’attente, on regarde aussi la température et la fréquence. Et on ne compare jamais deux réglages mesurés sur une carte froide, puis sur une carte chaude. La partie C du module 1 raconte comment le lab s’en est aperçu.

## 10. S’entraîner

### Exercice 1 · Un troisième réglage

À 65 W, l’attente médiane vaut 0,97 seconde, le débit 176,7 tokens/s et la puissance mesurée 68,2 W. La limite de l’exercice est d’une seconde. Calculez le rendement. Ce réglage est-il intéressant ?

<details>
<summary>Corrigé de l’exercice 1</summary>

176,7 ÷ 68,2 ≈ **2,59 tokens par joule**, contre 2,75 pour le réglage d’origine. L’attente respecte la limite de justesse. Ce réglage n’apporte rien : il est un peu plus lent et un peu moins efficace. Remarquez aussi que la puissance mesurée dépasse la consigne de 65 W. **Une consigne n’est pas une mesure.** On vérifie toujours la valeur réelle.

</details>

### Exercice 2 · Rédiger une relève

Vous prenez votre astreinte. Le diagnostic de 18 h 14 affiche un échec du test de puissance. Le rapport de santé affiche XID 79. Rédigez un message de quatre lignes pour votre collègue.

<details>
<summary>Corrigé de l’exercice 2</summary>

Par exemple :

> 1. Le test de puissance a échoué à 18 h 14, faute de mémoire libre : le modèle occupait la carte.
> 2. Relancé à 18 h 26 avec la carte libre, il a réussi. Aucun signe de défaut d’alimentation.
> 3. Le code XID 79 vient de notre simulation de 18 h 20. Il reste inscrit dans le rapport de santé.
> 4. Un test, `nvbandwidth`, a été ignoré dans les deux cas. Je ne remplace pas la carte.

</details>

### Exercice 3 · Répondre au directeur financier

On vous dit : « Baissons la fréquence des cartes, nous économiserons 21 %. » Vos cartes sont louées dans le cloud. Répondez en deux phrases.

<details>
<summary>Corrigé de l’exercice 3</summary>

« Nous payons les cartes à l’heure, électricité comprise : les ralentir augmenterait le coût de chaque réponse d’environ 9 % et triplerait l’attente du premier mot. Pour réduire la facture, je propose plutôt d’éteindre les cartes inutilisées la nuit. »

</details>

### Exercice 4 · Un XID à trois heures du matin

Une alerte signale un XID 79 sur une carte qui sert le chat. Aucune simulation n’est prévue. Donnez vos trois premières actions.

<details>
<summary>Corrigé de l’exercice 4</summary>

1. **Protéger les utilisateurs.** Vérifier si des réponses échouent, puis diriger le trafic vers une autre copie si elle existe.
2. **Conserver les preuves.** Noter l’heure, la machine, la carte et le code. Chercher `NVRM: Xid` dans le journal de la machine, **avant** tout redémarrage.
3. **Confirmer.** Vérifier avec `nvidia-smi -L` si la machine voit encore la carte. Si la panne est réelle, vider la machine, la remplacer et prévenir le fournisseur.

</details>

### Exercice 5 · Placer un nouvel essai

Le 30 décembre, à une question par seconde, le même modèle produit 142,8 tokens/s pour une puissance moyenne de 66,6 W. Calculez le rendement et le coût d’un million de tokens. Comparez avec le réglage A à 1,5 question par seconde : 177,7 tokens/s et 64,6 W.

<details>
<summary>Corrigé de l’exercice 5</summary>

- Rendement : 142,8 ÷ 66,6 ≈ **2,1 tokens par joule**, contre 2,75.
- Coût : 0,526 ÷ (142,8 × 3 600) × 1 000 000 ≈ **1,02 $**, contre 0,82 $.

La puissance est presque la même dans les deux cas. Une carte moins chargée consomme presque autant et produit moins de texte. C’est pour cela qu’une carte peu utilisée coûte cher. Les deux essais n’ont ni les mêmes questions ni le même programme d’envoi : la comparaison donne un ordre de grandeur.

</details>

## 11. À retenir

- Un test qui échoue ne prouve pas qu’une carte est en panne. Lisez la raison.
- `Skip` signifie « on ne sait pas ».
- Un diagnostic est une photo. Un rapport de santé est un journal.
- Tokens par joule = tokens par seconde ÷ watts.
- +21 % de rendement équivaut à −17 % d’énergie par token.
- Dans le cloud, ralentir une carte augmente le coût de chaque token.
- Une carte plus chaude calcule moins vite, bien avant le seuil d’alerte.
- On cherche le réglage le moins cher **parmi ceux qui respectent l’objectif**.

## 12. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| A, puissance : **64,6 W** | `64.6126` | [ligne 11](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json#L11) |
| B, puissance : **49,2 W** | `49.2233` | [ligne 11](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/server_window.json#L11) |
| A, température : **64,5 °C** | `64.5` | [ligne 13](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json#L13) |
| B, température : **57,5 °C** | `57.5` | [ligne 13](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/server_window.json#L13) |
| B, fréquence : **900 MHz** | `900.0` | [ligne 12](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/server_window.json#L12) |
| A, requêtes en cours : **30** | `30.0` | [ligne 14](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json#L14) |
| B, requêtes en cours : **86** | `85.5` | [ligne 14](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/server_window.json#L14) |
| A, débit de texte : **177,7 tokens/s** | `177.7466965047604` | [ligne 108](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json#L108) |
| B, débit de texte : **163,4 tokens/s** | `163.41158084100482` | [ligne 108](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/summary_lifecycle_metrics.json#L108) |
| A, attente médiane : **0,79 s** | `0.7946093434998147` | [ligne 82](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json#L82) |
| B, attente médiane : **2,37 s** | `2.3687203089998548` | [ligne 82](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/summary_lifecycle_metrics.json#L82) |
| Alerte de température : **85 °C** | `85` | [ligne 18](../../gitops/observability/config/values.yaml#L18) |

**Calculés dans le cours, donc absents des fichiers :** les tokens par joule, les joules par token, le coût d’un million de tokens et les moyennes du 30 décembre.

**Les fichiers complets :**
<!-- lignes:fin -->

- Diagnostics : [modèle chargé](../../results/session-gpu-2026-11-17/dcgm/diag-r3.txt), [carte libre](../../results/session-gpu-2026-11-17/dcgm/diag-r3-gpu-libre.txt), [rapport de santé final](../../results/session-gpu-2026-11-17/dcgm/health-apres-diag-libre.txt).
- Réglage A : [client](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json) et [serveur](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json).
- Réglage B : [client](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/summary_lifecycle_metrics.json) et [serveur](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/server_window.json).
- Codes XID : [table du lab](../gpu/04-diagnostic-et-optimisation.md).
- Température et durée le 30 décembre : `python3 tests/rejeu/lecture.py results/2026-12-30-aks-t4-rejeu-bc`, depuis la racine du dépôt. Relevés de la carte : [carte.csv](../../results/2026-12-30-aks-t4-rejeu-bc/carte.csv).
- Seuils des alertes : [values.yaml](../../gitops/observability/config/values.yaml).

[Réviser dans l’atelier interactif](atelier.html#module-7) · [S’exercer sur quatre incidents GPU](../gpu/astreinte.html) · [Suite : module 8](08-mise-en-situation.md)
