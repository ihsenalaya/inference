# Module 0 · Comprendre le service et le métier de SRE

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Glossaire complet](../sre/GLOSSAIRE.md)

> **La question du module.** « Le chat a mis quatre secondes à répondre. Est-ce grave ? »

| Fiche du module | |
|---|---|
| Niveau | Débutant, aucun prérequis |
| Durée | Environ 45 min |
| Vous saurez | Expliquer le métier de SRE, suivre une question de l’écran jusqu’au GPU, calculer les trois délais d’une réponse |
| Vous y gagnez | Vous ne direz plus « c’est lent ». Vous direz ce qui est lent, de combien, et pour qui |

## 1. Pourquoi commencer par là

### Le même chiffre peut cacher deux expériences

Alice et Samir posent chacun une question au chat. Les deux réponses sont complètes après 4 secondes.

- Alice voit les premiers mots après 0,2 seconde, puis le texte s’affiche au fur et à mesure.
- Samir regarde un écran vide pendant 3,8 secondes, puis tout arrive d’un coup.

La durée totale est la même. Alice trouve le chat rapide. Samir pense qu’il est en panne. Une équipe qui mesure seulement la durée totale ne voit pas le problème de Samir.

![Deux réponses de quatre secondes. Alice lit après 0,2 s, Samir attend 3,8 s devant un écran vide. En dessous, les trois délais d’une vraie réponse de 146 tokens.](img/00-chronometres.png)

*Figure 0.1 · En haut, deux échanges inventés. En bas, une vraie réponse du lab, que vous allez recalculer plus loin.*

### Ce que fait un SRE

**SRE** signifie *Site Reliability Engineering*, l’ingénierie de la fiabilité. Un SRE répond à quatre questions. L’ordre est logique : on mesure avant de juger, et on juge avant d’agir. Pendant une panne, on entre souvent par la question 3, quand l’alerte sonne.

1. **Que vit l’utilisateur ?** On mesure.
2. **Est-ce acceptable ?** On compare la mesure à un objectif fixé d’avance.
3. **Faut-il réagir maintenant ?** On règle des alertes qui préviennent au bon moment.
4. **Que change-t-on, et est-ce que cela a marché ?** On agit, puis on mesure à nouveau.

> **Référence.** Cette liste simplifie la boucle de Google : suivre les indicateurs, les comparer aux objectifs, choisir l’action utile, l’appliquer ([*SRE Book*, chapitre 4, « Control Measures »](https://sre.google/sre-book/service-level-objectives/)). La question 3 vient de la méthode d’alerte du [*SRE Workbook*, chapitre 5](https://sre.google/workbook/alerting-on-slos/). Le métier lui-même est présenté dans le [chapitre 1 du *SRE Book*](https://sre.google/sre-book/introduction/).

| Exploitation classique | Approche SRE |
|---|---|
| « Le serveur est allumé, donc tout va bien. » | « 95 % des réponses commencent en moins de 5 secondes, donc tout va bien. » |
| On vise zéro panne. | On fixe un niveau de fiabilité et on accepte une petite part d’échecs. |
| On surveille la machine. | On regarde d’abord ce que vit l’utilisateur, puis on remonte vers la machine. |
| On corrige à la main, à chaque fois. | On automatise ce qui se répète et on apprend de chaque incident. |

Un SRE surveille aussi son propre temps. Redémarrer le même programme chaque lundi matin ne rend pas le service plus fiable. Ce travail manuel et répétitif s’appelle le *toil*. Google demande à ses équipes SRE d’y consacrer moins de la moitié de leur temps, afin d’en garder assez pour corriger les causes.

> **Référence.** Google, [*SRE Book*, « Eliminating Toil »](https://sre.google/sre-book/eliminating-toil/).

### Pourquoi l’inférence demande une attention particulière

Faire répondre un modèle déjà entraîné s’appelle **l’inférence**. Ce service se comporte autrement qu’un site web habituel.

- **Le coût d’une requête varie beaucoup.** Une question courte et un document de dix pages n’occupent pas le GPU de la même façon (modules 2 et 5).
- **La réponse arrive par morceaux.** Il faut donc plusieurs chronomètres, et non un seul (ce module).
- **Le GPU est cher et vite plein.** On doit connaître sa limite avant les utilisateurs (module 5).
- **Une nouvelle machine met plusieurs minutes à être prête.** On ne peut pas improviser pendant un pic (module 6).

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Modèle (LLM)** | Programme qui a appris à produire du texte. | Qwen 7B, environ 7 milliards de paramètres. |
| **Token** | Morceau de texte que le modèle lit ou écrit. Un mot courant fait environ 1 à 2 tokens. | « Kubernetes » peut être découpé en plusieurs tokens. |
| **Prompt** | Tout le texte donné au modèle : la question, les consignes, l’historique, les documents. | Une question de 512 tokens. |
| **GPU** | Processeur capable de faire énormément de calculs en parallèle. | La carte NVIDIA T4 du lab. |
| **vLLM** | Le moteur : il charge le modèle sur le GPU et répond aux requêtes. | Il traite plusieurs requêtes en même temps. |
| **Pod** | Unité que Kubernetes place et démarre sur une machine. | Une copie de vLLM tourne dans un pod. |
| **Streaming** | La réponse s’affiche au fur et à mesure qu’elle est produite. | Ce que vous voyez dans un chat. |
| **Latence** | Temps d’attente d’une requête. | 2,7 secondes. |
| **Débit** | Quantité de travail terminée par seconde. | 2 réponses par seconde. |
| **Production** | L’environnement utilisé par les vrais utilisateurs. | Une erreur y touche des personnes, et non un test. |

## 3. Suivre une question, de l’écran au GPU

![Trajet d’une question. Le client l’envoie à LiteLLM, puis à Istio et llm-d, puis à vLLM, puis au GPU. La réponse revient par le même chemin, morceau par morceau.](img/00-trajet.png)

*Figure 0.2 · Le trajet d’une question dans le lab et les trois endroits où l’on peut mesurer.*

1. **Le client** envoie la question. Dans nos essais, un programme joue le rôle des utilisateurs. On l’appelle le banc de charge.
2. **LiteLLM** contrôle l’accès et reconnaît l’usage : chat, documents, conversation ou traitement par lot.
3. **Istio et llm-d** choisissent la copie du modèle qui va répondre.
4. **vLLM** place la requête dans sa file d’attente, puis la fait calculer.
5. **Le GPU** produit la réponse, qui revient au client par le même chemin.

### Les deux phases du calcul

Une fois sur le GPU, chaque requête passe par deux phases très différentes. Retenez-les, car elles expliquent la plupart des lenteurs.

| Phase | Ce que fait le modèle | Ce qui la rallonge | Ce que ressent l’utilisateur |
|---|---|---|---|
| **Prefill** | Il lit tout le prompt. | Une longue question, un document, un historique | L’écran reste vide plus longtemps. |
| **Decode** | Il écrit la réponse, token après token. | Une réponse longue, ou beaucoup de requêtes en même temps | Le texte avance lentement. |

> **Référence.** Le découpage en deux phases, avec un délai pour chacune (TTFT et TPOT), est expliqué dans Zhong et al., [*DistServe*](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin), OSDI 2024. L’article montre aussi que les deux phases se gênent quand elles partagent la même carte.

## 4. Les trois délais d’une réponse

On chronomètre trois choses. Chacune répond à une plainte différente.

| Délai | Question de l’utilisateur | Nom complet |
|---|---|---|
| **TTFT** | « Est-ce que ça marche ? » | *Time To First Token*, attente avant le premier morceau de texte |
| **TPOT** | « Pourquoi le texte avance-t-il si lentement ? » | *Time Per Output Token*, temps moyen entre deux tokens |
| **E2E** | « Quand aurai-je toute la réponse ? » | *End to end*, durée totale |

Prenons une vraie ligne du fichier de mesures du chat 1,5B, enregistrée le 17 novembre 2026.

```csv
start,end,input_tokens,output_tokens,ttft,tpot,error
18374.163805445,18376.890178425,512,146,0.21595455699934973,0.01719438781377715,0
```

`start` et `end` sont deux lectures d’une même horloge, en secondes. La question fait 512 tokens, la réponse 146. `error` vaut 0 : la requête a réussi.

#### Équation 0.1 · La durée totale

**À quoi elle sert.** Savoir quand l’utilisateur a reçu toute la réponse.

```math
\text{E2E} = t_{\text{fin}} - t_{\text{envoi}}
```

| Symbole | Signification | Unité |
|---|---|---|
| E2E | Durée totale de la réponse | seconde |
| t<sub>fin</sub> | Heure d’arrivée du dernier morceau | seconde |
| t<sub>envoi</sub> | Heure d’envoi de la question | seconde |

**Avec les chiffres du lab.** 18 376,890 − 18 374,164 = **2,73 s**.

**Comment lire le résultat.** Cette durée contient déjà l’attente du premier mot. On n’additionne donc jamais le TTFT et l’E2E.

**Ce qu’on y gagne.** Un chiffre que l’on peut comparer à une limite. Le lab accepte 30 secondes pour une réponse de chat complète. Celle-ci est largement à temps.

#### Équation 0.2 · Le temps par token

**À quoi elle sert.** Savoir si le texte avance assez vite, une fois la réponse commencée.

```math
\text{TPOT} = \frac{\text{E2E} - \text{TTFT}}{N - 1}
```

| Symbole | Signification | Unité |
|---|---|---|
| TPOT | Temps moyen entre deux tokens | seconde par token |
| TTFT | Attente avant le premier token | seconde |
| N | Nombre de tokens de la réponse | token |

**Pourquoi N − 1 ?** Entre 146 tokens, il y a 145 intervalles, comme il y a 4 espaces entre 5 doigts.

**Avec les chiffres du lab.** (2,73 − 0,216) ÷ 145 ≈ 0,0173 s, soit **17 millisecondes** par token. Le fichier indique 17,2 ms.

**Ce qu’on y gagne.** On sépare deux plaintes que tout le monde confond : « ça ne démarre pas » (TTFT) et « ça écrit lentement » (TPOT). Elles n’ont pas le même remède.

#### Équation 0.3 · Prévoir la durée totale

**À quoi elle sert.** Estimer la durée d’une réponse plus longue ou plus courte, sans refaire un test.

```math
\text{E2E} \approx \text{TTFT} + (N - 1) \times \text{TPOT}
```

Les symboles sont ceux de l’équation 0.2.

**Avec les chiffres du lab.** 0,216 + 145 × 0,0172 ≈ **2,71 s**. On retrouve la durée mesurée à 2 centièmes près.

**Ce qu’on y gagne.** On voit d’où vient l’attente. Ici, 8 % du temps se passe avant le premier mot et 92 % pendant l’écriture. Pour raccourcir cette réponse, il faudrait donc agir sur l’écriture ou sur la longueur du texte.

> **Côté utilisateur.** L’ergonome Jakob Nielsen donne trois repères. Jusqu’à 0,1 seconde, la réaction paraît immédiate. Jusqu’à 1 seconde, on garde le fil de sa pensée. Vers 10 secondes, l’attention décroche. Les limites du lab sont un choix à part : un premier mot en 5 secondes pour le chat et en 10 secondes pour les documents, deux durées que ses outils savent compter exactement (module 2, partie B).

> **Référence.** J. Nielsen, [*Response Times: The 3 Important Limits*](https://www.nngroup.com/articles/response-times-3-important-limits/), extrait de *Usability Engineering*, 1993. Il s’appuie sur des travaux de 1968 et de 1991, donc bien antérieurs aux chats d’IA.

> **Côté utilisateur.** Un adulte lit environ 238 mots par minute en anglais, soit 4 mots par seconde. À 1 ou 2 tokens par mot, cela fait 4 à 8 tokens par seconde. Tant que le TPOT reste sous 125 millisecondes, le texte s’affiche donc plus vite qu’on ne le lit. Au-delà de 250 millisecondes, le lecteur attend le modèle.

> **Référence.** Vitesse de lecture : M. Brysbaert, [*How many words do we read per minute?*](https://doi.org/10.1016/j.jml.2019.104047), *Journal of Memory and Language*, 2019. La conversion en tokens est un calcul de ce cours.

## 5. D’une réponse à 600

Notre ligne montre un TTFT de 0,216 seconde. Est-ce habituel ? Pour le savoir, il faut regarder les 600 questions envoyées pendant les cinq dernières minutes de cet essai.

| Sur 600 réponses du chat 1,5B | Attente du premier mot |
|---|---:|
| La plus rapide | 0,062 s |
| La moitié des réponses commence en moins de | 0,121 s |
| **La réponse que vous venez de lire** | **0,216 s** |
| La plus lente | 0,319 s |
| Limite fixée par le lab | 5 s |

Notre réponse fait partie des 23 plus lentes, et pourtant elle reste très loin de la limite. **Une seule requête ne décrit jamais un service.** Le module 1 vous apprend à résumer des centaines de mesures sans perdre l’essentiel.

## 6. En production

> **En production.** Personne ne lit les réponses une par une. vLLM compte en permanence les délais, et un outil appelé Prometheus les relève. Vous retrouvez les mêmes trois chronomètres sous d’autres noms.

| Délai | Nom de la mesure dans vLLM |
|---|---|
| TTFT | `vllm:time_to_first_token_seconds` |
| TPOT | `vllm:inter_token_latency_seconds` |
| E2E | `vllm:e2e_request_latency_seconds` |

Quand quelqu’un vous dit « le chat est lent », posez quatre questions avant de toucher à quoi que ce soit.

1. **Quoi ?** Le premier mot, le défilement du texte ou la fin de la réponse ?
2. **Pour qui ?** Tout le monde, ou seulement ceux qui envoient de longs documents ?
3. **Depuis quand ?** Depuis une mise à jour, une heure de pointe, toujours ?
4. **Combien ?** Quelques secondes ou une minute ? Une personne ou la moitié ?

## 7. S’entraîner

### Exercice 1 · Calculer un TPOT

Une réponse commence après 1 seconde et se termine après 5 secondes. Elle contient 21 tokens. Quel est son TPOT ? Le texte avance-t-il plus vite que la lecture ?

<details>
<summary>Corrigé de l’exercice 1</summary>

Il y a 21 − 1 = 20 intervalles, qui durent 5 − 1 = 4 secondes en tout. Le TPOT vaut 4 ÷ 20 = **0,2 seconde**, soit 200 millisecondes par token, ou 5 tokens par seconde. C’est proche de la vitesse de lecture. Un lecteur rapide sentira que le texte le ralentit.

</details>

### Exercice 2 · Juger selon l’usage

Voici une requête d’un traitement par lot, lancé en arrière-plan : départ à 20 841,781 s, fin à 20 916,545 s, premier token après 43,518 s, aucune erreur. Calculez sa durée totale. Le lab accepte 300 secondes pour un lot, et 30 secondes pour un chat. Que concluez-vous ?

<details>
<summary>Corrigé de l’exercice 2</summary>

20 916,545 − 20 841,781 = **74,8 secondes**. Pour un lot, c’est correct : personne ne regarde l’écran. Pour un chat, ce serait un échec complet, avec 43 secondes d’écran vide. Le même chiffre est bon ou mauvais selon l’usage. C’est l’idée centrale du module 2.

</details>

### Exercice 3 · Transformer une plainte en question précise

Un collègue écrit : « Le chat rame depuis ce matin. » Rédigez la réponse que vous lui envoyez pour obtenir les informations utiles.

<details>
<summary>Corrigé de l’exercice 3</summary>

Par exemple : « Est-ce que l’écran reste vide longtemps, ou est-ce que le texte défile lentement ? Est-ce que cela arrive sur toutes les questions ou seulement avec un document joint ? À quelle heure as-tu vu le problème pour la première fois ? » Avec ces trois réponses, vous savez quel délai mesurer, sur quelles requêtes et sur quelle période.

</details>

## 8. À retenir

- Un SRE part de ce que vit l’utilisateur, puis remonte vers la machine.
- **TTFT** : attente du premier mot. **TPOT** : vitesse d’écriture. **E2E** : durée totale.
- Le prefill (lecture du prompt) pèse sur le TTFT. Le decode (écriture) pèse sur le TPOT.
- Une durée totale ne suffit pas : deux réponses de 4 secondes peuvent être vécues de façon opposée.
- Une seule requête ne décrit pas un service.

## 9. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| La requête étudiée, premier mot : **0,216 s** | `0.21595455699934973` | [ligne 720](../../results/2026-11-17-small-fp16-interactive-class/requests.csv#L720) |
| Questions mesurées : **600** | `600` | [ligne 5](../../results/2026-11-17-small-fp16-interactive-class/goodput.json#L5) |
| La moitié commence en moins de : **0,121 s** | `0.12099438299992471` | [ligne 14](../../results/2026-11-17-small-fp16-interactive-class/goodput.json#L14) |
| Limite du premier mot : **5 s** | `5.0` | [ligne 21](../../results/2026-11-17-small-fp16-interactive-class/goodput.json#L21) |
| Limite de la réponse complète : **30 s** | `30.0` | [ligne 22](../../results/2026-11-17-small-fp16-interactive-class/goodput.json#L22) |

**Calculés dans le cours, donc absents des fichiers :** la durée totale (fin − envoi), la réponse la plus rapide et la plus lente des 600. Elles se retrouvent en triant `requests.csv`.

**Les fichiers complets :**
<!-- lignes:fin -->

- Requête étudiée : [fichier des 720 requêtes du chat 1,5B](../../results/2026-11-17-small-fp16-interactive-class/requests.csv), cherchez `18374.163805445`.
- Résumé des 600 dernières : [goodput.json](../../results/2026-11-17-small-fp16-interactive-class/goodput.json).
- Limites de 5 et 10 secondes : [décision D-31](../DECISIONS.md).

[Réviser dans l’atelier interactif](atelier.html#module-0) · [Suite : module 1, partie A](01-mesurer-sans-se-tromper.md)
