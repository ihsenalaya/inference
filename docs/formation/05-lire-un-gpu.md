# Module 5 · Lire un GPU et trouver sa limite

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Glossaire complet](../sre/GLOSSAIRE.md)

> **La question du module.** « Le GPU est à 100 %. Faut-il en acheter un deuxième ? »

| Fiche du module | |
|---|---|
| Niveau | Intermédiaire, après le module 4 |
| Durée | Environ 80 min |
| Vous saurez | Distinguer un GPU occupé d’un GPU saturé, utiliser la loi de Little, trouver la limite d’un service, calculer le nombre de cartes nécessaires, prévoir l’attente d’une question d’après sa longueur |
| Vous y gagnez | Vous achetez une carte quand elle est utile, et vous évitez une promesse impossible à tenir |

## 1. Pourquoi ce module existe

Un GPU coûte cher, qu’il travaille ou non. Deux erreurs reviennent sans cesse dans les équipes.

- « La carte est à 100 %, il en faut une autre. » On paie une carte inutile.
- « La carte est à 83 %, il reste 17 % de marge. » On accepte du travail en trop, et le service s’effondre.

Les deux raisonnements semblent logiques. Les deux sont faux. Ce module vous montre pourquoi, puis vous donne la bonne méthode.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Utilisation du GPU** | Part du temps pendant laquelle **au moins un** calcul tourne sur la carte. | 100 % |
| **Saturation** | Le travail arrive plus vite qu’il ne sort. Il s’accumule. | 89 requêtes en attente. |
| **Requêtes en cours (running)** | Requêtes que le moteur calcule en ce moment. | 5 |
| **Requêtes en attente (waiting)** | Requêtes arrivées, mais pas encore commencées. | 0 |
| **Traitement par groupe (batching)** | Le moteur fait avancer plusieurs requêtes ensemble, token par token. | 200 requêtes avancent en même temps. |
| **Cache KV** | Mémoire du GPU où le modèle garde ce qu’il a déjà lu de chaque conversation. | 6,97 Gio pour le modèle 7B. |
| **Préemption** | Le moteur interrompt une requête pour libérer de la mémoire. | Elle devra recalculer une partie de son travail. |
| **Capacité** | Débit maximal que le service peut tenir. | 1,5 réponse par seconde. |
| **DCGM** | Outil NVIDIA qui publie les mesures de la carte. | Température, puissance, activité. |

## 3. Étape 1 · 100 % ne veut pas dire « plein »

**Pourquoi cet essai ?** On a donné deux travaux très différents au même modèle 1,5B, sur la même carte T4. Le but : voir si le taux d’utilisation prédit l’attente.

**Ce qu’on a trouvé.**

| Mesure | Chat | Lot |
|---|---:|---:|
| Utilisation du GPU | **100 %** | **83 %** |
| Requêtes en cours, en moyenne | 5 | 200 |
| Requêtes en attente, en moyenne | 0 | 89 |
| Attente médiane du premier mot | 0,12 s | 39,2 s |

![Chat et lot comparés. Le chat occupe le GPU à 100 % sans aucune file, avec 0,1 seconde d’attente. Le lot l’occupe à 83 % avec 89 requêtes en attente et 39 secondes d’attente.](img/05-chat-lot.png)

*Figure 5.1 · La carte la plus « occupée » est celle qui sert le mieux.*

**Comment l’expliquer ?** L’utilisation répond à une seule question : « Est-ce qu’au moins un calcul tourne ? » Imaginez une cuisine de dix feux. Si un seul feu est allumé toute la journée, la cuisine est « active 100 % du temps ». Il reste pourtant neuf feux libres.

> **Référence.** Définition officielle : [documentation NVIDIA NVML](https://docs.nvidia.com/deploy/nvml-api/structnvmlUtilization__t.html).

**Comment lire les deux cas.**

- **Le chat** : la carte travaille sans arrêt, personne n’attend. C’est une carte bien employée. On n’achète rien.
- **Le lot** : 89 requêtes attendent leur tour. La carte est saturée, même à 83 %.

**La règle à retenir.** Ne regardez jamais l’utilisation seule. Regardez **la file d’attente et les délais**.

> **Piège.** À l’inverse, un relevé à 0 % ne prouve pas que la carte n’a rien fait. Lors d’un autre essai du lab, trois calculs très brefs sont passés entre deux relevés : l’outil affichait 0 %.

## 4. Étape 2 · Pourquoi le moteur traite plusieurs requêtes à la fois

vLLM fait avancer beaucoup de requêtes ensemble. Cela remplit mieux le GPU, mais chacune avance plus lentement.

| | Chat | Lot | Rapport |
|---|---:|---:|---:|
| Requêtes en cours | 5 | 200 | × 39 |
| Texte produit par seconde, au total | 284 tokens | 933 tokens | × 3,3 |
| Temps entre deux tokens, pour une personne | 20 ms | 273 ms | × 14 |

**Comment lire ce tableau.** Avec 39 fois plus de requêtes, la carte produit 3,3 fois plus de texte. Mais chaque personne voit son texte avancer 14 fois plus lentement.

> **Côté utilisateur.** À 20 millisecondes par token, le texte défile bien plus vite qu’on ne lit. À 273 millisecondes, le lecteur attend chaque mot. Pour un lot de nuit, cela n’a aucune importance. Pour un chat, c’est pénible.

**Ce qu’on y gagne.** Il n’existe pas de « meilleur réglage » du GPU. Il existe un réglage pour servir vite et un réglage pour produire beaucoup. On choisit selon l’usage. C’est aussi pourquoi on évite de mélanger le chat et le lot sur la même carte.

> **Référence.** L’article qui a présenté vLLM : W. Kwon et al., [*Efficient Memory Management for Large Language Model Serving with PagedAttention*](https://arxiv.org/abs/2309.06180), SOSP 2023. Il explique pourquoi un bon débit demande de grouper beaucoup de requêtes, et pourquoi le cache KV limite la taille du groupe (section 8).

## 5. Étape 3 · La loi de Little

Voici l’équation la plus utile de toute la formation. Elle relie trois nombres que vous mesurez déjà.

#### Équation 5.1 · La loi de Little

**À quoi elle sert.** Calculer combien de requêtes sont présentes en même temps dans le service. Elle permet de vérifier vos mesures et de repérer une file cachée.

```math
L = \lambda \times W
```

| Symbole | Signification | Unité |
|---|---|---|
| L | Nombre moyen de requêtes présentes (en cours et en attente) | requêtes |
| λ (lambda) | Rythme d’arrivée | requêtes par seconde |
| W | Durée moyenne d’une requête | secondes |

**Avec une boulangerie.** Deux clients entrent chaque minute et restent trois minutes. Il y a donc en moyenne 2 × 3 = 6 clients dans la boutique.

**Avec les chiffres du lab.** Le client mesure λ et W. Le moteur compte ses requêtes de son côté. Les deux chemins doivent donner le même nombre.

| Essai | Rythme λ | Durée moyenne W | Calcul λ × W | Compté par vLLM |
|---|---:|---:|---:|---:|
| Chat 7B | 1 /s | 4,84 s | **4,8** | **4,8** |
| Chat 7B, rejeu du 30 décembre | 1 /s | 9,06 s | **9,1** | **8,9** |
| Chat 1,5B | 2 /s | 2,97 s | 5,9 | 5,1 |
| Conversation 7B | 0,5 /s | 14,07 s | 7,0 | 6,3 |
| Documents 7B | 0,1 /s | 12,01 s | 1,2 | 0,9 |

**Comment lire le résultat.** Les deux dernières colonnes sont proches. Les mesures sont cohérentes. La deuxième ligne est la plus précise : trois passages avec les mêmes 300 questions (module 1, partie C). Les petits écarts viennent des périodes, qui ne coïncident pas exactement, et des requêtes encore en chemin.

**Ce qu’on y gagne en production.**

1. **Vérifier.** Si vous calculez 5 et que le moteur en compte 40, l’une des mesures est fausse, ou des requêtes attendent quelque part.
2. **Prévoir.** Si les réponses deviennent deux fois plus longues, il y aura deux fois plus de requêtes présentes, donc plus de mémoire occupée.
3. **Estimer un délai.** W = L ÷ λ. Avec 60 requêtes présentes et 1,5 réponse par seconde, il faut environ 40 secondes pour traverser le service.
4. **Savoir si un plafond agira.** Avec 9 requêtes présentes, limiter le moteur à 16 ne change rien. Le lab l’a vérifié en décembre (module 1, partie C).

**La condition.** La loi suppose un régime stable : autant de requêtes sortent qu’il en entre. Pendant une montée en charge, elle ne s’applique pas telle quelle.

> **Référence.** J. D. C. Little, [*A Proof for the Queuing Formula: L = λW*](https://doi.org/10.1287/opre.9.3.383), *Operations Research*, 1961. L’auteur est revenu sur ses usages, y compris en informatique, dans un [article de 2011](https://doi.org/10.1287/opre.1110.0940), plus facile à lire.

## 6. Étape 4 · Trouver la limite

**Pourquoi cet essai ?** La seule façon honnête de connaître la limite d’un service est de la chercher. On augmente la charge par paliers et on regarde à quel moment les délais s’envolent.

**Ce qu’on a fait.** Le 17 novembre 2026, on a envoyé au modèle 7B, sur une seule T4, 0,5 puis 1, 1,5, 2 et 3 questions par seconde. Chaque palier a duré 90 secondes.

**Ce qu’on a trouvé.**

| Demandé | Terminé | Premier mot, p95 | Réponse complète, p95 | Objectif de 30 s |
|---:|---:|---:|---:|---|
| 0,5 /s | 0,47 /s | 1,6 s | 12,0 s | Tenu |
| **1 /s** | **0,94 /s** | **2,2 s** | **16,6 s** | **Tenu** |
| 1,5 /s | 1,30 /s | 3,4 s | 44,3 s | Manqué |
| 2 /s | 1,47 /s | 4,2 s | 94,5 s | Manqué |
| 3 /s | 1,54 /s | 39,2 s | 151,0 s | Manqué |

![Montée en charge. Le nombre de réponses par seconde plafonne vers 1,5. Le p95 du premier mot reste sous 5 secondes jusqu’à 2 requêtes par seconde. Le p95 de la réponse complète dépasse 30 secondes dès 1,5 requête par seconde.](img/05-balayage.png)

*Figure 5.2 · Le débit plafonne, puis les délais explosent.*

**Lisez cette figure de gauche à droite.**

1. **Le débit terminé plafonne vers 1,5.** Doubler la demande de 1,5 à 3 ne produit que 0,24 réponse de plus par seconde. La carte ne peut pas aller plus vite.
2. **Le premier mot reste bon longtemps.** À 2 questions par seconde, il est encore sous les 5 secondes. Si vous ne surveillez que lui, vous ne voyez rien venir.
3. **La fin de la réponse se dégrade la première.** Dès 1,5 question par seconde, l’objectif de 30 secondes est perdu.

### Deux capacités différentes

| Nom | Définition | Pour ce service |
|---|---|---:|
| **Capacité maximale** | Ce que la carte produit quand on la pousse à fond | 1,5 réponse/s |
| **Capacité utile** | Ce qu’elle produit en respectant les objectifs | environ 1 réponse/s |

On s’engage toujours sur la **capacité utile**. Et on reste prudent : au module 1, partie B, l’un des trois essais répétés à 1 question par seconde atteignait déjà 33 secondes. Une question par seconde est donc un maximum, et non une valeur confortable.

#### Équation 5.2 · Le taux de charge

**À quoi elle sert.** Savoir à quelle distance de la limite on se trouve.

```math
\rho = \frac{\lambda}{\mu}
```

| Symbole | Signification | Ici |
|---|---|---|
| ρ (rho) | Taux de charge | à calculer |
| λ | Débit demandé | 1 /s |
| μ (mu) | Capacité maximale | 1,54 /s |

**Avec les chiffres du lab.** 1 ÷ 1,54 = **65 %**. À 1,5 par seconde, on atteint 97 %. À 2 par seconde, 130 % : la file ne peut que grandir.

**Ce qu’on y gagne.** « 65 % de charge » se compare d’un modèle à l’autre et d’une carte à l’autre. « Une question par seconde » ne dit rien tant qu’on ignore la capacité.

#### Équation 5.3 · Pourquoi garder de la marge

**À quoi elle sert.** Comprendre pourquoi les délais explosent **avant** 100 %.

```math
\text{durée multipliée par} \approx \frac{1}{1 - \rho}
```

| Taux de charge | Durée multipliée par |
|---:|---:|
| 50 % | 2 |
| 70 % | 3,3 |
| 80 % | 5 |
| 90 % | 10 |
| 95 % | 20 |

**Comment lire ce tableau.** ρ est le taux de charge de l’équation 5.2, écrit comme une part. Passer de 50 à 80 % de charge multiplie la durée par 2,5. Passer de 90 à 95 % la double. C’est un modèle théorique simple. vLLM s’en écarte, mais la forme de la courbe est la même. Entre 0,5 et 1 question par seconde, ce modèle prévoit une durée multipliée par 1,9. Le lab mesure 2,2 sur la médiane.

**Ce qu’on y gagne.** Une règle pratique : on vise 60 à 70 % de charge. Le reste n’est pas du gaspillage. C’est ce qui absorbe les vagues.

> **Référence.** Dean et Barroso notent aussi que les réponses lentes sont plus difficiles à contenir quand l’utilisation monte ([*The Tail at Scale*](https://research.google/pubs/pub40801/), 2013). La cible de 60 à 70 % est un repère de ce cours, à vérifier sur votre service.

#### Équation 5.4 · Le retard qui s’accumule

**À quoi elle sert.** Prévoir ce qui se passe quand la demande dépasse la capacité.

```math
\text{retard} = (\lambda - \mu) \times \text{durée du pic}
```

λ est le débit demandé pendant le pic et μ la capacité maximale, comme dans l’équation 5.2.

**Avec les chiffres du lab.** À 2 questions par seconde pendant 90 secondes : (2 − 1,54) × 90 ≈ 41 requêtes en retard à la fin des envois. Il faut encore 41 ÷ 1,54 ≈ 27 secondes pour les écouler. Le lab a mesuré 32 secondes.

**Ce qu’on y gagne.** Pendant un incident, vous annoncez une heure de retour à la normale calculée, et non devinée.

> **En production.** Un pic de cinq minutes peut dégrader le service pendant beaucoup plus longtemps. Le retard accumulé doit être rattrapé alors que de nouvelles questions arrivent. Quand la capacité est dépassée, refuser poliment quelques requêtes protège toutes les autres.

## 7. Étape 5 · Combien de cartes faut-il ?

#### Équation 5.5 · Le nombre de copies

**À quoi elle sert.** Dimensionner un service à partir d’une mesure, au lieu de deviner.

```math
\text{copies} = \left\lceil \frac{\text{débit au moment du pic}}{\text{capacité utile d'une copie}} \right\rceil + \text{copies de secours}
```

Les crochets signifient « arrondir à l’entier supérieur ».

**Exemple.** Votre chat reçoit 3 questions par seconde à l’heure de pointe. Une copie tient 1 question par seconde. Il faut 3 ÷ 1 = 3 copies. On en ajoute une pour survivre à la perte d’une machine : **4 cartes T4**. Au tarif retenu par le lab, 0,526 dollar par heure et par machine, cela représente 2,10 dollars par heure.

**Ce qu’on y gagne.** Un nombre de cartes que vous pouvez défendre devant la direction, avec son prix et ses hypothèses.

**Les limites du calcul.** La capacité utile vaut pour ce modèle, cette carte et ce type de questions. Avec des documents longs, il faut la mesurer à nouveau.

#### Équation 5.6 · La durée d’un lot

**À quoi elle sert.** Répondre à « ce sera prêt à quelle heure ? »

```math
\text{durée} = \frac{\text{nombre de requêtes}}{\text{débit terminé}}
```

**Avec les chiffres du lab.** On demandait 2 100 résultats en cinq minutes. Le service en termine 3,63 par seconde. 2 100 ÷ 3,63 ≈ 579 secondes, soit **9 min 39 s**.

**Ce qu’on y gagne.** On vérifie une promesse avant de la faire. Ici, une seule division montre que cinq minutes étaient impossibles à tenir avec une carte.

**Le piège de cet essai.** Chaque requête, prise séparément, respectait sa limite de 300 secondes. L’indicateur par requête affichait 100 %. Le travail complet arrivait pourtant avec presque cinq minutes de retard. Un indicateur juste peut répondre à la mauvaise question.

## 8. Niveau expert · Quand la mémoire est la vraie limite

Pour chaque conversation en cours, le modèle garde en mémoire ce qu’il a lu et écrit. C’est le **cache KV**. Quand il est plein, le moteur ne peut plus accepter personne, même si le GPU a du temps libre.

#### Équation 5.7 · La place d’un token dans le cache

**À quoi elle sert.** Savoir combien de conversations tiennent en même temps sur une carte.

```math
\text{octets par token} = 2 \times \text{couches} \times \text{têtes KV} \times \text{taille d'une tête} \times \text{octets par nombre}
```

| Terme | Ce que c’est | Qwen 2.5 7B |
|---|---|---:|
| 2 | Pour chaque token, le modèle garde deux séries de nombres : une clé (K) et une valeur (V). C’est l’origine du nom « KV ». | 2 |
| Couches | Étages de calcul que le texte traverse l’un après l’autre | 28 |
| Têtes KV | Groupes qui lisent le texte en parallèle, chacun avec sa propre mémoire | 4 |
| Taille d’une tête | Quantité de nombres gardés par groupe, pour chaque token | 128 |
| Octets par nombre | Place d’un nombre en mémoire, sur 16 bits | 2 |

**Avec les chiffres du lab.** 2 × 28 × 4 × 128 × 2 = 57 344 octets, soit **56 Kio par token**.

vLLM annonce au démarrage une place de 130 512 tokens. On vérifie : 130 512 × 57 344 octets ≈ **6,97 Gio**, exactement la taille du cache relevée dans le journal.

**Combien de requêtes cela fait-il ?** Dans l’essai de lot du 7B, une requête réussie occupe en moyenne 748 tokens, question et réponse comprises. 130 512 ÷ 748 ≈ 174 places.

**Ce qu’on y gagne.** Vous connaissez la limite de mémoire avant de lancer un essai. Voyons si le lab la confirme.

| Lot sur le modèle 7B | Mesure |
|---|---:|
| Occupation maximale du cache | 99,9 % |
| Requêtes en cours, en moyenne | 153 |
| Requêtes en attente, en moyenne | 93 |
| Requêtes abandonnées par le client | 238 sur 431 |

**Comment lire ce tableau.** Le cache était plein, avec un nombre de requêtes proche des 174 places calculées. Les suivantes attendaient dehors, et plus de la moitié ont dépassé le délai du client. Ces chiffres désignent la mémoire comme première piste. Pour le prouver, il faudrait refaire l’essai avec moins de requêtes simultanées.

**Et dans le chat ?** Dans les relevés du chat 7B, le cache ne dépasse jamais 3,5 %. La mémoire est presque vide : la première limite rencontrée sera le calcul. **Deux usages, deux limites, sur la même carte.**

<a id="lecture"></a>
## 9. Niveau expert · Prévoir l’attente d’après la longueur de la question

**Pourquoi cet essai ?** Le 30 décembre 2026, le lab a envoyé trois fois les mêmes 300 questions au modèle 7B, une par seconde. Aucune file ne s’est formée. L’attente du premier mot vient donc surtout du temps que met la carte à **lire** la question. C’est le prefill du module 0.

![900 réponses. L’attente du premier mot augmente en ligne presque droite avec la longueur de la question, de 0,2 seconde pour 128 tokens à environ 1 seconde pour 1 024 tokens. Seules les cinq questions les plus longues dépassent une seconde.](img/05-lecture.png)

*Figure 5.3 · Chaque point est une réponse. La droite résume la tendance.*

#### Équation 5.8 · Le temps de lecture d’une question

**À quoi elle sert.** Prévoir l’attente du premier mot avant même d’envoyer la question.

```math
\text{TTFT} \approx t_0 + \frac{\text{tokens lus}}{v}
```

| Symbole | Signification | Ici |
|---|---|---|
| t<sub>0</sub> | Temps fixe, quelle que soit la question | 0,03 s |
| v | Vitesse de lecture de la carte | 1 057 tokens par seconde |

**Avec les chiffres du lab.** Pour 512 tokens : 0,03 + 512 ÷ 1 057 ≈ **0,51 s**. Pour 1 024 tokens : 0,03 + 1 024 ÷ 1 057 ≈ **1,00 s**. Le lab a mesuré 1,05 s en médiane.

**Comment lire le résultat.** Cent tokens de plus à lire ajoutent environ un dixième de seconde d’écran vide.

**Ce qu’on y gagne.** On passe d’une limite de temps à une limite de longueur. Dans cet essai, toutes les questions de 913 tokens ou moins ont commencé en moins d’une seconde. On sait aussi quel bouton tourner : raccourcir la question, ou réutiliser ce qui a déjà été lu, comme dans l’atelier A.

> **Piège.** Une droite ne vaut que là où on l’a mesurée, ici de 128 à 1 024 tokens. Pour les documents de novembre, longs d’environ 2 700 tokens, elle annonce 2,6 secondes. Or le plus rapide des 60 a mis 3,1 secondes, et la moitié plus de 4,5. Le trajet et l’arrivée des questions n’étaient pas les mêmes non plus. Avant de prévoir plus loin, on mesure plus loin.

## 10. En production

### Les quatre signaux à surveiller

Google recommande de suivre quatre signaux pour tout service. Voici leur traduction pour l’inférence.

| Signal | Question | Mesure du lab |
|---|---|---|
| **Latence** | Combien de temps attend-on ? | `vllm:time_to_first_token_seconds`, `vllm:e2e_request_latency_seconds` |
| **Trafic** | Combien de demandes arrivent ? | `litellm_proxy_total_requests_metric_total` |
| **Erreurs** | Combien échouent ? | `litellm_proxy_failed_requests_metric_total` |
| **Saturation** | Est-ce que ça déborde ? | `vllm:num_requests_waiting`, `vllm:kv_cache_usage_perc` |

L’utilisation du GPU n’y figure pas. Ce n’est pas un oubli.

> **Référence.** Google, [*SRE Book*, chapitre 6, « The Four Golden Signals »](https://sre.google/sre-book/monitoring-distributed-systems/). La colonne de droite du tableau est l’adaptation du lab.

### Du symptôme à l’action

| Ce que je vois | Cause probable | Ce que je fais |
|---|---|---|
| GPU à 100 %, file vide, délais bons | La carte est bien employée | Rien |
| File qui monte, cache loin d’être plein | Le calcul ne suit plus | Limiter les entrées, puis ajouter une copie |
| File qui monte, cache proche de 100 % | La mémoire est pleine | Réduire le nombre de requêtes simultanées ou leur longueur |
| File vide, premier mot lent | Questions très longues, ou problème avant le moteur | Regarder la longueur des questions, puis la passerelle |
| File vide, texte qui défile lentement | Trop de requêtes dans le groupe | Vérifier que le nombre maximal de requêtes simultanées est atteint, puis le baisser |
| GPU peu utilisé, délais mauvais | Le problème est ailleurs | Vérifier le processeur, le réseau et le client |

> **Référence.** Quand le cache est plein, vLLM interrompt des requêtes et les recalcule. Sa [documentation, « Preemption »](https://docs.vllm.ai/en/v0.8.1/performance/optimization.html) conseille notamment de baisser `max_num_seqs`.

### Une astuce d’expert

Prometheus peut appliquer la loi de Little à votre place. Cette requête donne le nombre moyen de requêtes présentes dans le moteur.

```promql
sum(rate(vllm:e2e_request_latency_seconds_sum[5m]))
```

La somme des durées accumulées par seconde vaut exactement λ × W. Comparez-la à `sum(vllm:num_requests_running + vllm:num_requests_waiting)`. Si les deux courbes s’éloignent durablement, une mesure est fausse ou le service change de régime.

## 11. S’entraîner

### Exercice 1 · Quelle carte faut-il doubler ?

| | Carte X | Carte Y |
|---|---:|---:|
| Utilisation | 98 % | 71 % |
| Requêtes en attente | 0 | 45 |
| Premier mot, p95 | 0,8 s | 22 s |
| Cache KV | 20 % | 99 % |

<details>
<summary>Corrigé de l’exercice 1</summary>

La carte **Y**. Elle a une file, des délais très mauvais et une mémoire pleine. La carte X travaille beaucoup et sert bien ses utilisateurs. Avant d’acheter, on vérifie pour Y si les requêtes sont anormalement longues ou trop nombreuses en même temps.

</details>

### Exercice 2 · Utiliser la loi de Little

Un service reçoit 2 requêtes par seconde. Elles durent en moyenne 12 secondes. Combien de requêtes sont présentes en même temps ? Le moteur en compte 9 en cours et 0 en attente. Que cherchez-vous ?

<details>
<summary>Corrigé de l’exercice 2</summary>

L = 2 × 12 = **24 requêtes**. Le moteur n’en voit que 9. Quinze requêtes se trouvent ailleurs : probablement en attente dans la passerelle, avant d’atteindre le moteur. Le tableau de bord du moteur paraît parfait alors que les utilisateurs patientent. On va regarder les connexions et les files de la passerelle.

</details>

### Exercice 3 · Tenir une échéance

On vous demande 2 100 résultats en cinq minutes. Une carte termine 3,63 résultats par seconde. Combien de cartes proposez-vous ?

<details>
<summary>Corrigé de l’exercice 3</summary>

Il faut 2 100 ÷ 300 = 7 résultats par seconde. 7 ÷ 3,63 = 1,93, donc **2 cartes au minimum**. Avec 2 cartes, la durée prévue est de 2 100 ÷ 7,26 ≈ 289 secondes. Il ne reste que 11 secondes de marge, sans compter le démarrage. On propose 3 cartes, ou une échéance de six minutes avec 2 cartes, puis on vérifie par un essai.

</details>

### Exercice 4 · Prévoir un débordement

Votre service tient 1,5 réponse par seconde. Un événement amène 2,5 questions par seconde pendant 4 minutes. Combien de requêtes sont en retard à la fin ? Ensuite, le trafic retombe à 0,5 par seconde. En combien de temps le service rattrape-t-il son retard ?

<details>
<summary>Corrigé de l’exercice 4</summary>

Retard : (2,5 − 1,5) × 240 = **240 requêtes**. Ensuite, la carte termine 1,5 requête par seconde et en reçoit 0,5 : elle rattrape 1 requête par seconde. Il faut 240 ÷ 1 = 240 secondes, soit **4 minutes de plus**. Un pic de 4 minutes a dégradé le service pendant 8 minutes.

</details>

### Exercice 5 · Fixer une longueur maximale

L’équipe produit veut un premier mot en 0,8 seconde au plus, à une question par seconde. Avec l’équation 5.8, quelle longueur maximale proposez-vous ? Que faites-vous avant de la mettre en place ?

<details>
<summary>Corrigé de l’exercice 5</summary>

(0,8 − 0,03) × 1 057 ≈ **814 tokens**. C’est une prévision moyenne : la moitié des questions de cette taille attendront un peu plus. On prend une marge, par exemple 700 tokens, puis on vérifie par un essai. On prévoit aussi ce que voit l’utilisateur dont la question est trop longue : un message clair, et non un refus muet.

</details>

## 12. À retenir

- L’utilisation du GPU dit que la carte travaille. Elle ne dit pas qu’elle est pleine.
- La file d’attente et les délais disent la vérité.
- Plus on traite de requêtes ensemble, plus on produit de texte, et plus chacune avance lentement.
- **L = λ × W** : la loi de Little vérifie vos mesures et révèle les files cachées.
- On s’engage sur la capacité utile, celle qui respecte les objectifs.
- On garde 30 à 40 % de marge pour absorber les vagues.
- La limite peut être le calcul ou la mémoire. Ce n’est pas la même solution.
- Sans file d’attente, la longueur de la question décide de l’attente du premier mot.

## 13. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Chat, utilisation du GPU : **100 %** | `100.0` | [ligne 4](../../results/2026-11-17-small-fp16-interactive-class/server_window.json#L4) |
| Lot, utilisation du GPU : **83 %** | `83.3333` | [ligne 4](../../results/2026-11-17-small-fp16-batch-class/server_window.json#L4) |
| Chat, requêtes en cours : **5** | `5.1111` | [ligne 14](../../results/2026-11-17-small-fp16-interactive-class/server_window.json#L14) |
| Lot, requêtes en cours : **200** | `199.5556` | [ligne 14](../../results/2026-11-17-small-fp16-batch-class/server_window.json#L14) |
| Lot, requêtes en attente : **89** | `89.4444` | [ligne 15](../../results/2026-11-17-small-fp16-batch-class/server_window.json#L15) |
| Chat, attente médiane : **0,12 s** | `0.12099438299992471` | [ligne 14](../../results/2026-11-17-small-fp16-interactive-class/goodput.json#L14) |
| Lot, attente médiane : **39,2 s** | `39.22120794700095` | [ligne 14](../../results/2026-11-17-small-fp16-batch-class/goodput.json#L14) |
| Chat, texte par seconde : **284 tokens** | `283.6` | [ligne 13](../../results/2026-11-17-small-fp16-interactive-class/goodput.json#L13) |
| Lot, texte par seconde : **933 tokens** | `933.4` | [ligne 13](../../results/2026-11-17-small-fp16-batch-class/goodput.json#L13) |
| Montée en charge à 0,5 /s, terminé : **0,47 /s** | `0.465826567664641` | [ligne 113](../../results/2026-11-17-baseline-7b-sweep/stage_0_lifecycle_metrics.json#L113) |
| Montée en charge à 1 /s, terminé : **0,94 /s** | `0.9354039130811292` | [ligne 113](../../results/2026-11-17-baseline-7b-sweep/stage_1_lifecycle_metrics.json#L113) |
| Montée en charge à 1,5 /s, terminé : **1,30 /s** | `1.3043084399165048` | [ligne 113](../../results/2026-11-17-baseline-7b-sweep/stage_2_lifecycle_metrics.json#L113) |
| Montée en charge à 2 /s, terminé : **1,47 /s** | `1.4729653721926446` | [ligne 113](../../results/2026-11-17-baseline-7b-sweep/stage_3_lifecycle_metrics.json#L113) |
| Montée en charge à 3 /s, terminé : **1,54 /s** | `1.542770625461792` | [ligne 113](../../results/2026-11-17-baseline-7b-sweep/stage_4_lifecycle_metrics.json#L113) |
| Montée en charge à 0,5 /s, réponse complète p95 : **12,0 s** | `11.99535935859994` | [ligne 40](../../results/2026-11-17-baseline-7b-sweep/stage_0_lifecycle_metrics.json#L40) |
| Montée en charge à 1 /s, réponse complète p95 : **16,6 s** | `16.6316971882502` | [ligne 40](../../results/2026-11-17-baseline-7b-sweep/stage_1_lifecycle_metrics.json#L40) |
| Montée en charge à 1,5 /s, réponse complète p95 : **44,3 s** | `44.295711261899804` | [ligne 40](../../results/2026-11-17-baseline-7b-sweep/stage_2_lifecycle_metrics.json#L40) |
| Montée en charge à 2 /s, réponse complète p95 : **94,5 s** | `94.5444852672995` | [ligne 40](../../results/2026-11-17-baseline-7b-sweep/stage_3_lifecycle_metrics.json#L40) |
| Montée en charge à 3 /s, réponse complète p95 : **151,0 s** | `151.0169783536501` | [ligne 40](../../results/2026-11-17-baseline-7b-sweep/stage_4_lifecycle_metrics.json#L40) |
| Lot du 7B, cache occupé : **99,9 %** | `0.999` | [ligne 16](../../results/2026-11-17-baseline-7b-batch-class/server_window.json#L16) |
| Lot du 7B, requêtes en cours : **153** | `152.8889` | [ligne 14](../../results/2026-11-17-baseline-7b-batch-class/server_window.json#L14) |
| Lot du 7B, requêtes en attente : **93** | `92.7778` | [ligne 15](../../results/2026-11-17-baseline-7b-batch-class/server_window.json#L15) |
| Lot du 7B, abandons : **238** | `238` | [ligne 6](../../results/2026-11-17-baseline-7b-batch-class/goodput.json#L6) |
| Lot du 1,5B, réponses par seconde : **3,63** | `3.629233509429766` | [ligne 113](../../results/2026-11-17-small-fp16-batch-class/stage_1_lifecycle_metrics.json#L113) |

**Calculés dans le cours, donc absents des fichiers :** la loi de Little, le taux de charge, le nombre de copies, la taille d’un token en mémoire et la vitesse de lecture.

**Les fichiers complets :**
<!-- lignes:fin -->

- Chat et lot, côté serveur : [chat](../../results/2026-11-17-small-fp16-interactive-class/server_window.json), [lot](../../results/2026-11-17-small-fp16-batch-class/server_window.json).
- Montée en charge : [dossier de l’essai](../../results/2026-11-17-baseline-7b-sweep/), un rapport par palier.
- Loi de Little : λ et W calculés sur les fichiers `requests.csv`, comparés à `running` et `waiting` des fichiers `server_window.json` des quatre essais de novembre.
- Rejeu du 30 décembre et vitesse de lecture : `python3 tests/rejeu/lecture.py results/2026-12-30-aks-t4-rejeu-bc`, depuis la racine du dépôt ([le programme](../../tests/rejeu/lecture.py)).
- Lot du 7B : [serveur](../../results/2026-11-17-baseline-7b-batch-class/server_window.json) et [client](../../results/2026-11-17-baseline-7b-batch-class/goodput.json).
- Taille du cache : [mesures de référence, section 4](../BASELINE.md).

[Réviser dans l’atelier interactif](atelier.html#module-5) · [Suite : module 6](06-demarrage-a-froid.md)
