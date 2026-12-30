# Même demande, même T4, deux réglages de vLLM

[Retour au module 1](../../docs/formation/01-mesurer-sans-se-tromper.md#rejeu) · [Scripts et vérification hors ligne](../../tests/rejeu/README.md)

**On garde B à un envoi par seconde.** Sur trois paires, le p95 du premier texte atteint en moyenne **857,9 ms en B** et **861,6 ms en C**. Limiter le moteur à 16 séquences n’a pas apporté le gain recherché de 300 ms. Les demandes sont synthétiques. La séance ne mesure ni la qualité des textes ni la capacité maximale de la carte.

## 1. Pourquoi refaire l’expérience ?

Le 17 novembre, les questions variaient à chaque passage. Le [premier essai A](../2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L73-L78) a conservé les statistiques et les réglages. Le champ `per_request: false` explique pourquoi on ne peut pas retrouver les 300 demandes originales.

Le 30 décembre, on a donc fabriqué **un nouveau jeu** et gardé de quoi le rejouer à l’identique. La première question de B est aussi la première de C. Même contenu envoyé, même longueur, même instant prévu. On veut savoir si limiter le nombre de séquences que vLLM traite ensemble réduit le temps avant le premier fragment de réponse.

| | A · Historique | B · Référence du jour | C · Variante du jour |
|---|---|---|---|
| Modèle et matériel | Qwen 7B AWQ sur T4 | Qwen 7B AWQ sur une T4 | Même modèle sur la même carte que B |
| Client et trajet | inference-perf via LiteLLM | Client Python vers vLLM en direct | Identique à B |
| Demandes | Tirages différents | Jeu fixe, dans l’ordre | Même jeu, même ordre |
| Cache de préfixes | Activé dans le profil historique | Désactivé | Désactivé |
| Limite de séquences | Défaut du moteur | Défaut du moteur | `--max-num-seqs 16` |
| Période de mesure | 300 envois après 60 d’échauffement | Même nombre, départs espacés d’une seconde | Identique à B |

**Pourquoi 16 ?** Dans A, la somme des durées des demandes divisée par la durée de l’essai donne environ 11 à 13 demandes en cours en moyenne côté client. Le plafond de 16 permet de tester une limite proche de cet ordre de grandeur. Les séquences que vLLM exécute sur la carte ne recouvrent pas exactement les demandes en cours côté client. Il faut donc vérifier les compteurs du moteur.

Le [protocole](protocole.json) consigne les hypothèses, l’ordre et la règle de décision choisis avant les mesures. Le [relevé matériel](materiel.json) enregistre les deux machines, les images des Pods et la révision du modèle. La machine CPU envoie les requêtes. La seule carte T4 calcule les réponses. L’accès direct retire la passerelle du trajet pour cette comparaison.

```text
Paire 01       Paire 02       Paire 03       Passage isolé
B01 → C01      C02 → B02      B03 → C03      C04 → arrêt

Chaque passage commence par 60 envois distincts d’échauffement.
On attend la fin de ces réponses avant le premier des 300 envois mesurés.
```

Le [journal de séance](seance.json) fixe les sept passages réellement exécutés dans l’ordre du plan. L’arrêt demandé après C04 laisse trois paires sur les dix prévues. Le moteur redémarre quand on change de réglage. Deux passages consécutifs de la même variante utilisent le même moteur. Un contrôle préalable de trois envois a vérifié la réception des fragments et le décompte des tokens. On l’exclut des résultats.

## 2. Suivre une question de la consigne au résultat

### Avant l’envoi · `grille.csv`

Le programme [`client.py`](../../tests/rejeu/client.py) génère les identifiants de tokens à partir de valeurs de départ fixes. Il a écrit [`grille.csv`](grille.csv) avant de contacter le serveur. Chaque ligne décrit ce qui doit partir. Les lignes `w001` à `w060` préparent le moteur. Les lignes `m001` à `m300` servent aux mesures.

Ouvrez [la ligne 62](grille.csv#L62). La ligne 1 porte les titres des colonnes et les 60 suivantes sont les échauffements. La première entrée mesurée s’appelle donc `m001`.

| Champ | Valeur pour `m001` | Sens |
|---|---|---|
| `input_tokens` | 388 | La demande contient 388 tokens. |
| `max_tokens` | 184 | On demande 184 tokens de sortie. L’arrêt anticipé sur le marqueur de fin est désactivé. |
| `offset_s` | 0 | Première demande à l’instant zéro de la mesure. La suivante est prévue une seconde plus tard. |
| `sha256` | `b454ceb12c61…` | Début de l’empreinte du corps envoyé. On compare les 64 caractères avant chaque passage. |

Le fichier permet de vérifier ce qui est envoyé. Les instructions pour [afficher le corps de la requête](../../tests/rejeu/README.md) utilisent le même générateur que le client. Les entrées synthétiques servent à tester les délais. Il faudrait une autre évaluation pour juger la qualité des textes.

### Après l’envoi · `b01.csv` et `c01.csv`

Le client du Pod CPU inscrit les observations dans un CSV par passage. La lettre donne le réglage, les chiffres le numéro de paire. Cherchez toujours l’identifiant `m001`. L’ordre d’arrivée des réponses pourrait être différent de l’ordre des demandes.

Dans [`b01.csv`, ligne 62](b01.csv#L62), l’envoi est parti avec un retard de **0,000285 s**, soit **0,285 ms** par rapport au plan (`lag_s`). Le serveur confirme 388 tokens reçus et 184 produits (`prompt_tokens` et `output_tokens`). Le code HTTP est 200 et le champ `error` est vide.

```text
Envoi                    Premier texte                     Fin du flux
0 s                      0,310851 s                        9,915989 s
├────── ttft_s ──────────┤                                 │
├────────────────────── total_s ───────────────────────────┤
```

La colonne `output_sha256` est l’empreinte du texte reçu. Elle est différente de la colonne `sha256`, qui identifie la demande. Deux textes de même longueur peuvent avoir des empreintes différentes.

<a id="calcul-p95"></a>
## 3. Peut-on refaire le calcul du p95 ?

Oui. Dans le premier passage B, gardez les lignes `phase = measure` réussies et triez les 300 valeurs de `ttft_s` par ordre croissant. Le programme [`analyse_rejeu.py`](../../tests/analyse_rejeu.py) utilise une interpolation entre deux valeurs voisines.

| Rang après tri | Demande | Délai |
|---|---|---:|
| 285 | [`m244`](b01.csv#L305) | 0,850314 s |
| 286 | [`m193`](b01.csv#L254) | 0,855214 s |

Il y a 299 intervalles entre 300 valeurs. À 95 % du chemin, on arrive au rang **1 + 299 × 0,95 = 285,05**. On prend le délai du rang 285 et on ajoute 5 % de la distance au suivant.

**0,850314 + 0,05 × (0,855214 − 0,850314) = 0,850559 s**.

C’est le p95 du premier passage B. Multipliez par 1 000 pour retrouver **850,559 ms** dans le tableau.

## 4. Quelle différence le réglage fait-il ?

Les liens ouvrent les relevés du client. L’écart se calcule avant d’arrondir. Un signe positif indique une attente plus longue avec C.

| Paire | p95 B en ms | p95 C en ms | C − B en ms | Réponses dont le texte diffère |
|---|---:|---:|---:|---:|
| 1 | [850,559](b01.csv) | [863,619](c01.csv) | +13,060 | 25 sur 300 |
| 2 | [859,390](b02.csv) | [858,579](c02.csv) | −0,811 | 25 sur 300 |
| 3 | [863,817](b03.csv) | [862,453](c03.csv) | −1,364 | 20 sur 300 |

![Les trois différences de p95 du premier texte entre C et B](ecarts-p95.svg)

La moyenne des trois écarts vaut **+3,628 ms**. Le [passage C04](c04.csv) a un p95 de **868,840 ms**. On le conserve pour décrire C. Il n’existe aucun B04 à lui soustraire. Réutiliser B03 donnerait deux fois du poids au même essai.

**Que reste-t-il du bruit ?** En B, le p95 passe de 850,559 à 863,817 ms entre les deux extrêmes, soit **13,258 ms** d’écart. Même sur la même carte avec les mêmes entrées, on ne retrouve pas exactement le même chronométrage. Sur les trois passages appariés par réglage, le coefficient de variation du p95 vaut **0,79 % pour B** et **0,31 % pour C**. Le [calcul de A](../../docs/formation/01-mesurer-sans-se-tromper.md#bruit) donnait 29,1 %. On a changé plusieurs conditions entre les deux dates. Impossible de savoir quelle part de la baisse de dispersion vient du seul fait de figer les questions.

**Les réponses sont-elles les mêmes ?** À chaque passage, le moteur a traité 154 223 tokens d’entrée et produit 44 038 tokens sur la phase mesurée. Chaque sortie a la longueur demandée. Mais le contenu change parfois, même entre B01 et B02 où 21 empreintes de texte diffèrent sur 300. On ne peut donc pas attribuer toutes les différences du tableau au plafond de 16.

**Comment retrouver les 12 retards sur 900 de l’exercice ?** Dans [`bilan.json`](bilan.json), cherchez `ttft_over_1s`. Ce champ compte les réponses réussies qui ont commencé après une seconde. Additionnez B01, B02 et B03, soit 3 + 4 + 5. Faites de même pour C01, C02 et C03, soit 4 + 4 + 4. Une seconde est ici un seuil pédagogique choisi pour illustrer le calcul.

## 5. Quelles vérifications soutiennent la décision ?

| Question | Ce que disent les fichiers |
|---|---|
| Les erreurs ont-elles masqué des demandes lentes ? | Les 2 100 demandes mesurées et les 420 échauffements ont abouti. Le plus grand retard de départ atteint 6,688 ms pour une seconde prévue entre les départs. |
| Est-ce que le client et le serveur comptent le même travail ? | À chaque passage, les compteurs du moteur augmentent de 360 réponses. Les totaux d’entrée et de sortie concordent avec ceux du client, échauffements compris. |
| La limite est-elle visible ? | Sur 889 relevés du moteur, on observe au plus 14 demandes en cours, aucune en attente et aucune préemption. Une préemption interrompt le travail en cours sur une demande. Des pointes de file entre deux relevés peuvent échapper à la mesure. |
| Le reste du service change-t-il ? | Sur les trois paires, le p95 moyen de fin passe de 17,495 à 17,722 s, soit environ +1,3 %. Le débit servi reste proche de 0,973 réponse/s pour les deux réglages. |
| Le GPU est-il occupé ? | La T4 atteint 100 % d’activité sur certains relevés. Ce compteur décrit l’activité pendant la période observée. Il ne donne pas le nombre de demandes en attente. |

Le [protocole initial](protocole.json) demandait un gain d’au moins 300 ms sur le premier texte, avec une vérification d’incertitude sur dix paires et des contrôles de durée, de débit et d’erreurs. **L’écart observé ne justifie pas de passer à C.** Les trois paires ne permettent pas d’appliquer la règle statistique prévue. On ne conclut ni à l’équivalence des réglages ni à un ralentissement certain.

## 6. D’où vient chaque fichier ?

| Fichier à ouvrir | Qui le produit et comment le lire |
|---|---|
| [`b01.json`](b01.json) et les autres fichiers par passage | Le pilote récupère les heures, les arguments du moteur et les empreintes des deux CSV. Dans [`c01.json`](c01.json), cherchez `--max-num-seqs` pour voir la différence avec B. |
| [`b01-serveur.csv`](b01-serveur.csv) | Le [superviseur](../../tests/rejeu/superviseur.py) lit les compteurs de vLLM environ toutes les trois secondes. Regardez `num_requests_running` et `num_requests_waiting`. Pour un compteur cumulatif, soustrayez la première valeur de la dernière. |
| [`carte.csv`](carte.csv) | La commande `nvidia-smi` relève toutes les 15 secondes l’activité, la mémoire, la température, la puissance et la fréquence de la T4. Le relevé continu inclut les transitions entre passages. |
| [`bilan.json`](bilan.json) | [L’analyse](../../tests/analyse_rejeu.py) calcule les p95 de chaque passage. Pour comparer à nombre égal, utilisez `paired.summary`. La rubrique `C.summary` contient aussi C04. `session.valid` vérifie les passages déclarés. `paired.valid` reste faux tant que les dix paires du protocole ne sont pas validées. `ci95_s` reste vide. |
| [`controles.json`](controles.json) | Le [vérificateur](../../tests/rejeu/verifier.py) régénère les demandes, contrôle les empreintes et compare les totaux du moteur au client. Les horodatages permettent de rattacher les relevés de la carte aux passages. |
| [`ecarts-p95.svg`](ecarts-p95.svg) | Le [script du graphique](../../tests/rejeu/graphique.py) vérifie les fichiers avant de dessiner une ligne par paire complète. |
| [`arret-azure.json`](arret-azure.json) | Le contrôle Azure après suppression des Pods de test relève `Stopped` sur AKS et zéro instance sur les groupes CPU et GPU. |
