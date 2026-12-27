# SLO · Le service répond-il assez vite ?

[Accueil SRE](README.md) · [Exercice sur trois requêtes](PREMIER-DIAGNOSTIC.md) · [Glossaire](GLOSSAIRE.md)

Le modèle 7B a répondu aux **60 questions** du test. Pour **5 d’entre elles**, le client a attendu plus de 10 secondes avant le premier morceau de texte. Comment décider si ce délai est acceptable ?

Pour une première lecture, suivez l’exemple des questions sur documents jusqu’à la section 3, puis passez au [budget d’erreur](#5-budget-derreur-et-vitesse-de-consommation) et aux [alertes](#6-comprendre-une-alerte-réelle).

## 1. De l’attente de l’utilisateur à un objectif

Prenons un utilisateur qui pose une question accompagnée de documents. Le lab appelle cet usage **RAG** et le simule avec un long texte d’entrée.

| Question | Terme | Application au RAG |
|---|---|---|
| Que chronométrer pour une requête ? | **TTFT**, temps jusqu’au premier token | L’utilisateur attend 8 s avant de voir le texte apparaître. |
| Quelle part des requêtes respecte le délai ? | **SLI** (*Service Level Indicator*), l’indicateur mesuré | On compte les premiers tokens arrivés en 10 s ou moins et on divise par le nombre de requêtes prises en compte. |
| Quel niveau veut-on atteindre, et sur quelle période ? | **SLO** (*Service Level Objective*), l’objectif | Au moins 95 % en 10 s ou moins sur les 30 derniers jours. |
| Combien de retards peut-on tolérer ? | **Budget d’erreur**, la marge par rapport à 100 % | 100 % − 95 % = 5 %. Pour 1 000 requêtes, cela autorise 50 retards. |

Sur les 60 envois du test, le client observe **55 ÷ 60 = 91,7 %** de premiers tokens à temps. Pour atteindre 95 % sur cet échantillon, il en aurait fallu **57**. Le résultat mérite une investigation. Pour juger l’objectif du service, il faut aussi mesurer la bonne population pendant les 30 jours prévus.

### Quels délais retenir selon l’usage ?

Une **classe de charge** regroupe les requêtes qui répondent au même besoin. Pour toutes les classes, la cible de **disponibilité** est de 99 % de requêtes sans erreur imputée au service. Les deux objectifs de délai se jugent **séparément**, chacun sur 95 % des observations.

| Classe dans le lab | Ce que veut l’utilisateur | Premier token (TTFT) | Réponse terminée (E2E) |
|---|---|---:|---:|
| Chat (`interactive`) | Voir rapidement le début d’une réponse | ≤ 5 s | ≤ 30 s |
| Documents (`rag`) | Poser une question sur un texte long | ≤ 10 s | ≤ 30 s |
| Conversation (`multiturn`) | Continuer un échange avec son historique | ≤ 5 s | ≤ 30 s |
| Traitement par lot (`batch`) | Récupérer un résultat complet en arrière-plan | Aucun objectif | ≤ 300 s |

La durée **E2E** (*end to end*) va de l’envoi à la fin de la réponse, attente initiale comprise. Pour un lot, une première sortie après 39 s peut convenir si la réponse complète arrive en moins de cinq minutes.

Les [valeurs du lab](../../gitops/observability/config/values.yaml) sont des objectifs de départ. Le bloc `slo.classes` fixe les seuils en secondes (`le` signifie « inférieur ou égal ») et les proportions visées (`0.95` signifie 95 %). Les essais ne couvrent pas les *embeddings*, qui transforment un texte en vecteur de nombres.

## 2. Mesures par classe

Le 17 novembre 2026, le lab a testé deux modèles à tour de rôle sur une carte de calcul NVIDIA T4 (GPU). Le 1,5B et le 7B ont respectivement environ 1,5 et 7 milliards de paramètres. Un programme a envoyé les requêtes à la place des utilisateurs.

**Lecture du tableau.** Une réponse est conforme côté client si elle a réussi **et** respecté tous les délais de sa classe. Le *goodput* est le nombre de ces réponses divisé par la durée de la période d’envoi. Chaque ligne mène au résumé de l’essai.

| Usage | Débit demandé | Réponses conformes / envois | Part conforme | Goodput en requêtes/s |
|---|---:|---:|---:|---:|
| [Chat 1,5B](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) | 2 req/s | 600 / 600 | 100 % | 2 |
| [Chat 7B](../../results/2026-11-17-baseline-7b-interactive-class/goodput.json) | 1 req/s | 300 / 300 | 100 % | 1 |
| [RAG 1,5B](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json) | 0,5 req/s | 137 / 150 | 91,3 % | 0,457 |
| [RAG 7B](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json) | 0,1 req/s | 53 / 60 | 88,3 % | 0,088 |
| [Conversation 1,5B](../../results/2026-11-17-small-fp16-multi-turn-class/goodput.json) | 0,5 req/s | 144 / 150 | 96 % | 0,480 |
| [Conversation 7B](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json) | 0,5 req/s | 128 / 150 | 85,3 % | 0,427 |
| [Lot 1,5B](../../results/2026-11-17-small-fp16-batch-class/goodput.json) | 7 req/s | 1 112 / 1 112 | 100 % | 3,707 |
| [Lot 7B](../../results/2026-11-17-baseline-7b-batch-class/goodput.json) | 2,5 req/s | 191 / 431 | 44,3 % | 0,637 |

Ici, `0,1 req/s` représente en moyenne un envoi toutes les dix secondes. Les débits demandés diffèrent entre modèles. Pour comparer leur performance à charge égale, il faudrait les soumettre au même rythme.

Le banc prévoit 60 s d’échauffement. Le client sélectionne les envois des 300 dernières secondes, ou 600 s pour le RAG 7B. Il attend leur résultat pour les classer. [Le premier diagnostic](PREMIER-DIAGNOSTIC.md) montre comment refaire le calcul.

<details>
<summary>Approfondir · Lire les percentiles et retrouver les tableaux complets</summary>

Le **p50** est la médiane. Environ la moitié des réponses sont plus rapides. Le **p95** décrit les réponses lentes. Pour le RAG 7B, l’attente du premier token atteint 4,59 s au p50 et 13,2 s au p95. Le **TPOT** mesure l’intervalle moyen entre deux tokens de sortie. Il aide à repérer une réponse qui s’affiche lentement après avoir démarré.

Dans les tableaux ci-dessous, les percentiles et les retards concernent les réponses réussies. Les échecs restent dans le total des envois. Une réponse peut dépasser les deux délais. Le tiret indique un délai sans objectif.

`GPU util` est la part du temps où le GPU a exécuté un calcul. `KV max` est le pic d’occupation de la mémoire que le moteur réserve aux calculs réutilisables du texte, le cache KV. Une fraction de 0,999 vaut 99,9 %. Ces mesures serveur couvrent une période différente de celle du client.

Les valeurs viennent de `goodput.json` et de `server_window.json`. [Le générateur des tableaux](../../tests/slo_table.py) conserve le point décimal des fichiers et les noms techniques des essais.

### 2.1 Modèle Qwen2.5-1.5B FP16 (`small-fp16`)

| Classe | Run | Envois | Échecs | Hors délai TTFT / durée | Conformes côté client | Goodput req/s | Goodput tok/s | TTFT p50 / p95 | TPOT p50 | Durée p95 | GPU util (%) | KV max (fraction) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| interactive | `2026-11-17-small-fp16-interactive-class` | 600 | 0 | 0 / 0 | 100.0 % | 2.0 | 283.6 | 0.121 / 0.205 s | 0.0197 s | 5.664 s | 100.0 | 0.0074 |
| rag | `2026-11-17-small-fp16-long-prompt-class` | 150 | 0 | 5 / 8 | 91.3 % | 0.457 | 18.0 | 3.13 / 8.81 s | 0.203 s | 30.04 s | 72.2222 | 0.1414 |
| multiturn | `2026-11-17-small-fp16-multi-turn-class` | 150 | 6 | 0 / 0 | 96.0 % | 0.48 | 61.4 | 0.44 / 0.813 s | 0.0237 s | 6.412 s | 61.1111 | 0.0353 |
| batch | `2026-11-17-small-fp16-batch-class` | 1112 | 0 | — / 0 | 100.0 % | 3.707 | 933.4 | 39.2 / 42.9 s | 0.273 s | 146.4 s | 83.3333 | 0.5175 |

### 2.2 Modèle Qwen2.5-7B AWQ (`baseline-7b`)

| Classe | Run | Envois | Échecs | Hors délai TTFT / durée | Conformes côté client | Goodput req/s | Goodput tok/s | TTFT p50 / p95 | TPOT p50 | Durée p95 | GPU util (%) | KV max (fraction) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| interactive | `2026-11-17-baseline-7b-interactive-class` | 300 | 0 | 0 / 0 | 100.0 % | 1.0 | 129.8 | 0.315 / 0.574 s | 0.0343 s | 10.31 s | 94.4444 | 0.0353 |
| multiturn | `2026-11-17-baseline-7b-multi-turn-class` | 150 | 6 | 7 / 9 | 85.3 % | 0.427 | 54.5 | 1.03 / 4.26 s | 0.0703 s | 30.13 s | 77.7778 | 0.4337 |
| batch | `2026-11-17-baseline-7b-batch-class` | 431 | 238 | — / 2 | 44.3 % | 0.637 | 146.9 | 146 / 173 s | 0.424 s | 293.1 s | 100.0 | 0.999 |
| rag | `2026-11-17-baseline-7b-long-prompt-class-nominal` | 60 | 0 | 5 / 2 | 88.3 % | 0.088 | 3.0 | 4.59 / 13.2 s | 0.1 s | 28.71 s | 47.3684 | 0.1418 |

Les profils du [banc de charge](../services/bench.md) utilisent de 64 à 512 tokens en entrée pour le chat, de 2 000 à 3 500 pour le RAG et de 256 à 1 024 pour le lot. Le [profil de conversation](../../gitops/bench/profiles/multi-turn.yaml) prévoit deux consignes partagées par huit utilisateurs chacune. Le profil RAG 7B porte le nom `long-prompt` et le suffixe `nominal`.

</details>

## 3. Ce que les mesures disent

### RAG · À quel moment attend-on ?

| Modèle | Premier token en 10 s ou moins | Réponse terminée en 30 s ou moins | Les deux délais |
|---|---:|---:|---:|
| 1,5B | 145 / 150 (96,7 %) | 142 / 150 (94,7 %) | 137 / 150 (91,3 %) |
| 7B | 55 / 60 (91,7 %) | 58 / 60 (96,7 %) | 53 / 60 (88,3 %) |

Si vous utilisez 95 % comme repère sur ces essais, le **début** de réponse mérite l’attention sur le 7B et la **durée totale** sur le 1,5B. Les deux modèles ont répondu à toutes les requêtes RAG. Mesurer uniquement les erreurs aurait masqué les deux problèmes.

### Le cas limite du p95

Sur les documents du **1,5B**, le [rapport du palier](../../results/2026-11-17-small-fp16-long-prompt-class/stage_1_lifecycle_metrics.json) donne un p95 de **29,9985 s** pour la réponse complète. Le [bilan client](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json) affiche **30,0367 s**. Ces deux chiffres viennent des mêmes 150 réponses. Le premier passe juste sous la limite et le second juste au-dessus.

**Pour trancher**, ouvrez le [CSV](../../results/2026-11-17-small-fp16-long-prompt-class/requests.csv). Sur les 150 envois de la fenêtre étudiée, 142 ont une durée `end − start` inférieure ou égale à 30 s. Il en fallait au moins 143, puisque 95 % de 150 vaut 142,5. Il manque donc **une réponse à temps** pour atteindre ce repère sur l’échantillon.

<details>
<summary>Pourquoi le calcul du p95 change-t-il le résultat ?</summary>

Triez les 150 durées. La 142ᵉ vaut 29,9518 s et la 143ᵉ vaut 30,0367 s. Le rang calculé est `1 + 0,95 × (150 − 1) = 142,55`.

- Le rapport du palier donne la valeur obtenue en parcourant 55 % de l’écart entre les deux durées. C’est une **interpolation**.
- Le [script du bilan client](../../tests/goodput.py) arrondit ici au rang 143 et conserve la durée de cette réponse.

Pour répondre à « combien de personnes ont eu leur réponse en 30 s ? », comptez directement les réponses sous la limite, borne incluse. Si on exige aussi un début en 10 s, cinq autres réponses sont exclues et il en reste **137 sur 150**. [Voir le découpage dans le lecteur local](../formation/resultats.html#rag).

</details>

### Chat, conversation et lot · Que vérifier en premier ?

- **Chat.** Les deux essais n’ont enregistré ni erreur ni retard. Pour rechercher la capacité maximale, il faudrait augmenter le débit progressivement et surveiller la file.
- **Conversation.** Chaque modèle a rejeté 6 envois sur 150 avec le code HTTP 400. La conversation dépassait la longueur admise par le modèle. Vérifiez la taille de l’historique avant de demander davantage de GPU.
- **Lot 7B.** Sur 431 envois, le client compte 238 erreurs et deux réponses trop lentes. Il reste 191 réponses conformes. Le cache KV a atteint 99,9 %. Comparez la file, l’occupation du cache et les erreurs dans le temps pour tester l’hypothèse d’une saturation.

### Quatre débits pour un même lot

Le [palier du 1,5B](../../results/2026-11-17-small-fp16-batch-class/stage_1_lifecycle_metrics.json) est la phase où le banc vise un débit constant. Voici pourquoi le [résumé du client](../../results/2026-11-17-small-fp16-batch-class/goodput.json) donne un chiffre différent.

| Question | Calcul | Résultat |
|---|---|---:|
| Quel débit le banc devait-il produire ? | 2 100 requêtes prévues en 300 s | 7 req/s |
| À quel rythme les a-t-il envoyées ? | 2 100 envois en 504,62 s | 4,16 req/s |
| Combien de requêtes ont abouti par seconde ? | 2 100 succès en 578,63 s, dernières réponses comprises | 3,63 req/s |
| Quel débit utile le client a-t-il mesuré ? | 1 112 envois conformes dans les 300 dernières secondes d’envoi | 3,707 req/s |

Le débit utile dépasse ici le débit servi du palier parce que les périodes diffèrent. On retrouve cette différence avec **933,4 tokens de sortie/s** pour les envois retenus et **918,7 tokens/s** sur tout le palier. Ces mesures ne démontrent pas que le service peut tenir 7 requêtes par seconde.

## 4. Pourquoi le client et le serveur ne comptent pas la même chose

Le **client** est le programme qui envoie les requêtes. **LiteLLM** est la passerelle qui les reçoit et reconnaît leur classe grâce à la clé utilisée. **vLLM** est le moteur qui produit le texte. Chacun chronomètre la partie du trajet qu’il peut observer.

| Question | Où regarder | Limite à connaître |
|---|---|---|
| Cette requête précise a-t-elle réussi dans les deux délais ? | Le fichier `requests.csv` du client, une ligne par requête | Une erreur ou un abandon du client suffit pour exclure la requête du débit utile. |
| Quelle part des premiers tokens arrive à temps pour la classe RAG ? | Le compteur de LiteLLM pour le seuil de 10 s | Il faut utiliser la bonne clé de classe. Les compteurs de début et de fin ne permettent pas de retrouver chaque requête. |
| Le moteur accumule-t-il une file d’attente ? | La mesure `waiting` de vLLM | Une moyenne peut masquer un pic bref. |

**Exemple.** Sur le [palier complet du lot 7B](../../results/2026-11-17-baseline-7b-batch-class/stage_1_lifecycle_metrics.json), le client a cessé d’attendre 282 fois pour 750 envois. Il compte 238 de ces abandons parmi les 431 envois de la fenêtre de mesure. Le [journal de la séance](SEANCES.md#séance-2--les-délais-vus-par-les-utilisateurs) rapporte aussi trois erreurs serveur de code 500 côté LiteLLM. Avant de comparer ces chiffres, vérifiez qui a compté quoi et sur quelle période.

<details>
<summary>Approfondir · Compteurs, codes HTTP et périodes de mesure</summary>

- **Disponibilité.** La [règle du lab](../../gitops/observability/config/templates/slo.yaml) compte les erreurs serveur `5xx` et le code `408` au numérateur. Elle retire tous les codes `4xx` du dénominateur, y compris les `408`. Cette incohérence peut fausser le ratio lorsque des `408` surviennent. Un code `400` de contexte trop long compte comme échec chez le client et reste hors du calcul de disponibilité serveur.
- **Délais.** Un histogramme cumule les observations jusqu’à chaque borne, par exemple 5 s, puis 10 s. En divisant le compteur à 10 s par le total des observations, on obtient directement la part mesurée dans ce délai. Le p95 est une estimation à l’intérieur d’une tranche.
- **Périodes.** [Le script serveur](../../tests/run_window.py) place la fin de sa fenêtre 15 s avant l’heure enregistrée dans `meta.json`, après récupération des résultats. Il examine 270 s, ou 570 s sur le RAG 7B. Le client remonte depuis le dernier **envoi**. Un long délai avant les dernières réponses peut décaler les deux périodes.
- **Conséquence.** En chat 1,5B, le p95 de durée totale vaut [5,66 s côté client](../../results/2026-11-17-small-fp16-interactive-class/goodput.json), contre [8,96 s chez LiteLLM et 8,92 s chez vLLM](../../results/2026-11-17-small-fp16-interactive-class/server_window.json). Les périodes diffèrent et les estimations serveur utilisent la tranche de 5 à 10 s. Soustraire les p95 ne mesure pas le temps passé sur le réseau.

</details>

## 5. Budget d’erreur et vitesse de consommation

Le **burn rate** compare les erreurs observées à la marge autorisée. Pour un objectif de délai, une erreur au sens de cet indicateur est une réponse trop lente, même si le serveur a bien répondu.

> **Burn rate = proportion hors objectif sur la période observée ÷ proportion tolérée.**

Exemple fictif avec un objectif de 95 %. Si 20 requêtes sur 100 dépassent le délai, la part de retards vaut 20 %. La marge est de 5 %. Le burn rate vaut **20 % ÷ 5 % = 4**. Il y a quatre fois plus de retards que la proportion tolérée.

- **0** signifie qu’aucun retard n’a été observé parmi les requêtes mesurées.
- **1** signifie que la proportion de retards correspond exactement à la marge.
- **4** indique un rythme préoccupant s’il persiste. Pour connaître la part du budget mensuel déjà utilisée, il faut aussi connaître le nombre de requêtes concernées sur le mois.

**À vous.** Avec une disponibilité cible de 99 %, 3 % des requêtes prises en compte échouent. Quel est le burn rate ?

<details>
<summary>Vérifier la réponse</summary>

La marge de disponibilité vaut 100 % − 99 % = 1 %. Le burn rate vaut **3 % ÷ 1 % = 3**. Ici, on utilise la marge de disponibilité. La marge de 5 % concerne les délais.

</details>

## 6. Comprendre une alerte réelle

**Prometheus** recueille les mesures et évalue les règles d’alerte. Pour limiter les alertes causées par un pic bref, le lab vérifie que le problème est visible sur une période longue et qu’il reste présent sur une période courte.

| Alerte | Condition pour la même classe et le même indicateur | Fiche à ouvrir |
|---|---|---|
| Rapide, intervention urgente | Burn rate supérieur à **14,4** sur **1 h** et sur **5 min** | [LabSLOBurnFast](../runbooks/LabSLOBurnFast.md) |
| Lente, dégradation persistante | Burn rate supérieur à **6** sur **6 h** et sur **30 min** | [LabSLOBurnSlow](../runbooks/LabSLOBurnSlow.md) |

Ces seuils sont calculés à partir de la durée du SLO. Le [module sur les alertes](../formation/04-burn-rate-et-alertes.md) détaille les calculs et les [cinq scénarios de test](../../tests/promtool/lab_rules_test.yml).

### Ce qui s’est passé le 17 novembre 2026

1. **Dix minutes de surcharge RAG.** Le burn rate a atteint 20 sur 5 min, mais seulement 11,3 sur 1 h. La première valeur dépasse 14,4. La seconde reste en dessous. L’alerte rapide ne s’est donc pas déclenchée. Sur 6 h, la valeur de 5,3 restait sous le seuil lent.
2. **Environ quatre minutes de surcharge supplémentaires.** Le compte rendu relève le déclenchement de l’alerte lente pour la durée totale à 12 h 16 min 33 s, puis pour le TTFT à 12 h 17 min 33 s. **Alertmanager**, qui transmet les alertes, a envoyé les notifications au récepteur de test du cluster.
3. **Vérification.** L’alerte rapide a été testée sur des données simulées avec `promtool`. Son déclenchement sur le cluster reste à démontrer. Les journaux détaillés de cet [essai de surcharge](../../tests/slo_alert_test.sh) sont locaux et ne figurent pas dans Git.

Les 14 minutes cumulées décrivent cette séance. Elles ne constituent pas un délai de déclenchement garanti. Le trafic antérieur et la proportion de requêtes en retard influencent les deux périodes.

### Que faire si vous recevez cette alerte ?

1. Lisez la classe et l’indicateur. Par exemple, `class=rag` et `sli=ttft` désignent le début des réponses aux longs textes.
2. Dans le [tableau de bord 06](../../gitops/observability/config/dashboards/Lab/lab-slo.json), vérifiez les deux périodes. Contrôlez aussi le trafic et la collecte des métriques. Une absence de données peut venir d’une classe sans trafic ou d’une panne de collecte.
3. Consultez la fiche de l’alerte. Pour un premier token lent, examinez la file, le débit entrant et la taille des textes reçus pendant la même période. Notez ce que vous observez avant de modifier un réglage.

## 7. Peut-on conclure sur 30 jours ?

**Les mesures disponibles ne suffisent pas.** La cible est définie sur 30 jours glissants, donc les 30 jours qui précèdent chaque évaluation. Les essais ne durent que quelques minutes et la [configuration de Prometheus](../../gitops/observability/kube-prometheus-stack/values.yaml) prévoit **7 jours de conservation locale**.

Les panneaux « budget consommé » du tableau de bord font la moyenne des proportions d’erreurs de disponibilité sur 5 minutes, puis divisent cette moyenne par la marge. Une période avec très peu de trafic y pèse autant qu’une période chargée. Pour évaluer un objectif par requête sur 30 jours, il faudrait conserver les compteurs sur toute la période, vérifier la continuité de la collecte et rapporter le total des erreurs au total des requêtes admissibles.

Sur les 60 envois RAG du 7B, **une seule requête change le résultat de 1,67 point**. Avant de choisir un modèle ou de déclarer une amélioration, répétez les essais à charge comparable.

**Étape suivante** · [Pourquoi les chiffres changent-ils sans modification du service ?](ETAT-DES-LIEUX.md#3-bruit-de-mesure)
