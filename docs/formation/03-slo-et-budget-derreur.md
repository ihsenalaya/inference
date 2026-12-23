# Module 3 · Fixer un objectif de service et calculer son budget d’erreur

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-3) · [Glossaire](../sre/GLOSSAIRE.md)

**20 min avec les exercices · Hors ligne · Papier et calculatrice**

« On a reçu les 60 réponses. Peut-on dire que le service a tenu son objectif ? » Au [module 2](02-classes-de-charge-et-sli.md), vous avez compté **55 réponses qui commencent à temps** et **53 qui respectent les deux délais**. Lequel de ces nombres faut-il citer ?

**Votre objectif** est de rédiger une cible vérifiable, de calculer combien de retards elle autorise et de dire ce qu’un essai de dix minutes permet de conclure sur les trente derniers jours.

## 1. Écrire une phrase que vous pourrez vérifier

L’utilisateur pose une question avec un long document. Le lab appelle cet usage **RAG**. Il veut voir rapidement le premier morceau de réponse, appelé *token*. L’attente avant ce premier token se nomme **TTFT** (*Time To First Token*).

« Répondre vite » ne donne aucun critère pour juger un essai. Voici les décisions à prendre pour rendre la demande mesurable.

| Question | Choix du lab pour le début des réponses RAG |
|---|---|
| Quelles requêtes ? | Celles de la classe `rag`, identifiée par `lab-rag` à la passerelle. |
| Où mesurer ? | Dans LiteLLM, le logiciel qui reçoit la requête et la transmet au modèle. |
| Quand une observation est-elle dans le délai ? | Le premier token arrive en **10 s ou moins**. À 10 s exactement, il est à temps. |
| Quelle proportion veut-on atteindre ? | **Au moins 95 %** des observations de TTFT. |
| Sur quelle période ? | Les **30 derniers jours**. |

La part réellement mesurée est l’**indicateur de service**, ou **SLI**. La cible fixée pour cet indicateur sur une période est l’**objectif de service**, ou **SLO**.

> **SLO du lab** · Sur les 30 derniers jours, au moins 95 % des délais de premier token mesurés par LiteLLM pour la classe RAG doivent être inférieurs ou égaux à 10 secondes.

Les 30 jours forment une **fenêtre glissante**. Si vous refaites le calcul demain à la même heure, la journée la plus ancienne sort et une nouvelle entre. On ne repart pas de zéro au début du mois.

**Et le 7B ?** C’est le modèle testé ici. La règle regroupe les mesures par classe d’usage et par indicateur. Si deux modèles servent successivement la même classe, vérifiez quel modèle était actif avant de lui attribuer le résultat.

## 2. Séparer les trois questions de l’utilisateur

1. **Ai-je reçu une réponse ?** La *disponibilité* mesure la part des requêtes admissibles sans échec attribué au service.
2. **Quand le texte a-t-il commencé à apparaître ?** C’est le TTFT.
3. **Quand la réponse a-t-elle été complète ?** La durée totale, ou **E2E** (*end to end*), comprend déjà l’attente du premier token.

Le lab propose **99 % de disponibilité** pour chaque classe sur 30 jours. Il évalue chaque délai séparément avec une cible de **95 % d’observations à temps** sur ces mêmes 30 jours.

| Classe | Début de réponse | Fin de réponse | Pourquoi cette différence ? |
|---|---:|---:|---|
| Chat (`interactive`) | ≤ 5 s | ≤ 30 s | Une personne attend devant l’écran. |
| Documents (`rag`) | ≤ 10 s | ≤ 30 s | Le modèle lit un long texte avant de commencer. |
| Conversation (`multiturn`) | ≤ 5 s | ≤ 30 s | L’utilisateur attend le tour suivant. |
| Lot (`batch`) | Aucun objectif | ≤ 300 s | Le travail se fait en arrière-plan. Le résultat complet est prioritaire. |

Une réponse RAG qui commence à **12 s** et finit à **20 s** a réussi. Elle est en retard pour le TTFT et à temps pour la durée totale. La bonne fin de réponse ne compense pas le retard initial.

<details>
<summary>Comment défendre ces valeurs et les retrouver dans le dépôt ?</summary>

Partez du besoin de l’utilisateur, puis vérifiez que le service peut y répondre à la charge prévue. Les chiffres ci-dessous viennent d’essais courts. Le **p95** est le délai avant lequel arrivent environ 95 % des observations.

- **Chat.** Sur le [7B à une requête par seconde](../../results/2026-11-17-baseline-7b-interactive-class/goodput.json), le TTFT p95 vaut 0,57 s. Sur un [autre profil répété trois fois](../sre/ETAT-DES-LIEUX.md#3-bruit-de-mesure), il varie d’environ 1,65 à 2,85 s au même débit demandé. La limite de 5 s laisse une marge dans ces essais.
- **RAG.** Pour le [1,5B à 0,5 requête/s](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json), le TTFT p95 vaut 8,81 s, proche des 10 s. Vous allez tester cette limite sur le 7B.
- **Lot.** Sur le [1,5B](../../results/2026-11-17-small-fp16-batch-class/goodput.json), le délai médian avant le premier token atteint 39,2 s. Les 1 112 envois retenus ont tous abouti en 300 s ou moins.

Dans la [configuration](../../gitops/observability/config/values.yaml), cherchez `slo`, puis `classes` et `rag`. Le champ `le: "10.0"` signifie « inférieur ou égal à 10 secondes » et `objective: 0.95` signifie « au moins 95 % ». Les valeurs sont des points de départ pour le lab. Une décision de service demanderait aussi de vérifier auprès des utilisateurs ce qu’ils acceptent et de répéter les mesures. Le lab n’a pas d’objectif pour la conversion de textes en vecteurs (*embeddings*), usage non déployé.

</details>

## 3. Exercice guidé · Combien de réponses manquent au 7B ?

Reprenez le [résultat du 17 novembre 2026](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json). Le client a retenu **60 envois en 600 secondes**, sans erreur. Il a compté cinq débuts tardifs (`bad_ttft`) et deux fins tardives (`bad_e2e`).

Nous appliquons la cible de 95 % à cet échantillon **côté client** pour repérer une difficulté. Le client et la passerelle ont des points de mesure différents.

### Calculez la limite avant de regarder le résultat

1. Convertissez 95 % en fraction, soit `95 ÷ 100 = 0,95`.
2. Multipliez par le nombre d’observations. Il faut au minimum `60 × 0,95 = 57` réponses à temps.
3. Comptez les retards tolérés. Il peut y en avoir `60 − 57 = 3`.

Cette marge s’appelle le **budget d’erreur**. Pour le TTFT, une erreur au sens du budget est un retard. La part tolérée vaut **100 % − 95 % = 5 %**. Pour la disponibilité, une erreur correspond à un échec et la marge vaut **100 % − 99 % = 1 %**.

**À vous.** Comparez séparément les débuts et les fins à la limite de 57. Un collègue propose de citer `good = 53` pour le premier token. Que lui répondez-vous ?

<details>
<summary>Corrigé · Compter les écarts en requêtes</summary>

| Question | Dans le délai | Part | Comparaison au minimum de 57 |
|---|---:|---:|---|
| Premier token en 10 s ou moins | 60 − 5 = **55** | 55 ÷ 60 ≈ **91,7 %** | Il en manque 2. |
| Réponse terminée en 30 s ou moins | 60 − 2 = **58** | 58 ÷ 60 ≈ **96,7 %** | Il y en a 1 de plus. |

Le client a vu **5 retards au démarrage pour 3 tolérés** sur cet échantillon. Pour atteindre le minimum, il aurait fallu que deux des réponses tardives commencent plus tôt. Une seule réponse change le résultat de `100 ÷ 60 ≈ 1,67` point de pourcentage.

Le chiffre **53** répond à la question « Combien ont réussi en respectant **les deux** délais ? ». Il sert à calculer le débit utile du client. Le SLO de premier token porte sur le premier délai seul.

</details>

### Quel budget reste-t-il sur 30 jours ?

Avec cet essai seul, **on l’ignore**. Il manque le reste du trafic et les compteurs de LiteLLM sur les 30 jours. Une requête observée par le client peut même ne jamais atteindre la passerelle.

Le lab conserve localement **7 jours** de mesures dans [Prometheus](../../gitops/observability/kube-prometheus-stack/values.yaml), l’outil qui collecte les compteurs. Fixer la cible à 30 jours ne prolonge pas leur conservation. Pour juger la période complète, il faudrait conserver les compteurs sur toute sa durée, vérifier les interruptions de collecte et compter les observations admissibles.

<details>
<summary>Pourquoi le nombre d’erreurs du client peut différer de la disponibilité du service</summary>

Le client compte tout envoi en échec. La [règle de disponibilité LiteLLM](../../gitops/observability/config/templates/slo.yaml) sélectionne les réponses selon leur code HTTP, le nombre qui décrit le résultat de la requête.

- En conversation, les essais du [1,5B](../../results/2026-11-17-small-fp16-multi-turn-class/goodput.json) et du [7B](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json) comptent chacun 6 erreurs sur 150 envois. Il s’agit de [codes 400 liés à des textes trop longs](../sre/SLO.md#3-ce-que-les-mesures-disent). Ils sont exclus du calcul de disponibilité de la passerelle. L’utilisateur subit quand même le refus.
- **Limite de la règle actuelle.** Elle compte les échecs `5xx` et `408` au numérateur, mais exclut tous les `4xx` du dénominateur, y compris les `408`. Dans un exemple fictif avec 99 succès et un seul 408, ces filtres donnent `1 ÷ 99` au lieu de `1 ÷ 100` si l’on veut inclure le 408 dans les deux comptes. Vérifiez la présence de ces codes avant d’interpréter le ratio.

</details>

## 4. Exercice autonome · Le même objectif, un autre modèle

Le [RAG sur le 1,5B](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json) donne 150 envois, aucune erreur, 5 débuts tardifs et 8 fins tardives. Le client compte 137 réponses conformes aux deux délais.

1. Combien de réponses à temps faut-il pour atteindre **au moins** 95 % ? Que faire si vous obtenez une demi-réponse ?
2. Quel délai mérite votre attention en premier ? Justifiez par un nombre de requêtes.
3. Les deux modèles ont chacun cinq débuts tardifs. Ont-ils le même taux de retard ? Peut-on choisir le meilleur modèle à partir de ces deux essais ?

<details>
<summary>Corrigé · Arrondir dans le bon sens</summary>

Il faut `150 × 0,95 = 142,5` réponses à temps. **Arrondissez le minimum vers le haut**, à 143. Avec 142, on reste sous 95 %. On tolère donc au maximum **7 retards**.

- Début de réponse · `150 − 5 = 145`, soit **96,7 %**. La cible est atteinte sur cet échantillon.
- Fin de réponse · `150 − 8 = 142`, soit **94,7 %**. Il manque **une** réponse à temps. Vérifiez la durée de génération et l’attente totale.
- Les cinq débuts tardifs représentent **3,3 %** des 150 envois du 1,5B et **8,3 %** des 60 envois du 7B.

La priorité change selon l’essai. Le banc demandait 0,5 requête/s pour le 1,5B et 0,1 pour le 7B. Pour choisir un modèle, répétez les mesures à charge comparable et vérifiez aussi la qualité des réponses.

</details>

## 5. Compter une période entière

Imaginons **30 jours complets** pour la même classe RAG. Les chiffres de cet exercice sont fictifs.

| Partie de la période | Observations de TTFT | Au-delà de 10 s |
|---|---:|---:|
| Jour le plus ancien | 40 | 8 |
| 29 jours suivants | 960 | 20 |
| Total | 1 000 | 28 |

Sur ces 1 000 observations, la cible de 95 % tolère **50 retards**. Avec 28 retards, la part à temps est `(1 000 − 28) ÷ 1 000 = 97,2 %`. Vous avez utilisé **28 ÷ 50 = 56 % du budget**. Vous êtes à **22 retards** de la limite pour ce volume.

**À vous.** Demain, la première ligne sort du calcul. La nouvelle journée apporte 40 observations dont 30 retards. Quel sera le nouveau résultat ? Un retard de plus serait-il acceptable à volume égal ?

<details>
<summary>Corrigé · Faire avancer la fenêtre</summary>

Retirez les observations du jour qui sort avant d’ajouter celles du jour qui entre.

1. Volume · `1 000 − 40 + 40 = 1 000`.
2. Retards · `28 − 8 + 30 = 50`.
3. À temps · `950 ÷ 1 000 = 95 %`. L’objectif est atteint exactement. Le budget est entièrement utilisé.

Avec un retard de plus, le résultat tomberait à **94,9 %**. Si le volume avait changé, il aurait fallu recalculer la limite elle aussi.

</details>

<details>
<summary>Piège pratique · Pourquoi la moyenne des pourcentages peut tromper</summary>

Imaginez deux intervalles de même durée. Le premier compte 1 retard sur 10 observations et le second 1 sur 90. Faire la moyenne des pourcentages donne `(10 % + 1,11 %) ÷ 2 ≈ 5,56 %`. Compter les requêtes donne `2 ÷ 100 = 2 %`. Le premier calcul donne le même poids aux deux moments. Le second donne le même poids à chaque requête.

Dans le [tableau de bord 06](../../gitops/observability/config/dashboards/Lab/lab-slo.json), les panneaux « budget consommé » font une moyenne des proportions d’échecs de **disponibilité** calculées sur 5 min, rapportée à la marge. Pour un bilan par requête, reprenez les totaux de l’indicateur voulu sur toute la période.

</details>

## 6. Combien de minutes représente une panne ?

Passons à la **disponibilité**. Imaginez un trafic régulier, une interruption qui fait échouer toutes les requêtes, des envois toujours comptés pendant la panne et aucun autre échec. Dans ce cas seulement, une part de requêtes peut se traduire directement en durée d’interruption totale.

- 30 jours représentent `30 × 24 × 60 = 43 200` minutes.
- À 99 % de disponibilité, la marge vaut 1 %. L’équivalent en temps est `43 200 × 0,01 = 432` minutes, soit **7 h 12 min**.
- À 99,9 %, la marge vaut 0,1 %. Il reste **43,2 minutes**, soit **43 min 12 s**.

Pour voir la différence, prenez un [démarrage mesuré sur le 1,5B](06-demarrage-a-froid.md). Il s’est écoulé **721 s** entre la création de la machine équipée du GPU et le moment où le serveur du modèle était prêt. Si le service restait totalement indisponible pendant ces 721 s, il utiliserait `721 ÷ (43,2 × 60) ≈ 0,278`, soit **27,8 %** du budget à 99,9 %.

**Cette durée est une mesure de démarrage.** La part de budget est une simulation. En fonctionnement réel, il faut aussi connaître le nombre de requêtes touchées, le temps de détection et la capacité de secours. Une interruption en heure de pointe peut coûter davantage qu’une interruption de même durée la nuit.

<details>
<summary>Comparer quatre objectifs et trois durées observées sur un seul GPU</summary>

À deux requêtes par seconde pendant 30 jours, on compte `2 × 30 × 24 × 3 600 = 5 184 000` requêtes. Les nombres d’échecs tolérés sont arrondis vers le bas.

| Disponibilité envisagée | Marge | Échecs tolérés | Durée équivalente à trafic constant |
|---|---:|---:|---:|
| 95 % | 5 % | 259 200 | 36 h |
| 99 % (lab) | 1 % | 51 840 | 7 h 12 min |
| 99,9 % | 0,1 % | 5 184 | 43 min 12 s |
| 99,99 % | 0,01 % | 518 | environ 4 min 19 s |

| Durée observée | Temps | Part simulée du budget à 99 % | À 99,9 % |
|---|---:|---:|---:|
| [Changement de modèle, image déjà disponible](../guide/06-cycle-de-vie-et-couts.md) | 3 min 34 s | 0,8 % | 8,3 % |
| [Création du nœud GPU → serveur 1,5B prêt](../BASELINE.md) | 12 min 1 s | 2,8 % | 27,8 % |
| [Début de la création de l’infrastructure → serveur prêt](06-demarrage-a-froid.md) | 18 min 55 s | 4,4 % | 43,8 % |

Les deux dernières durées se recouvrent. Ne les additionnez pas. Quatre interruptions complètes de 721 s dans la même période représenteraient **48 min 4 s**, au-delà du budget à 99,9 % dans cette simulation.

</details>

<details>
<summary>Défi · Avec deux serveurs, perdre la moitié de la capacité signifie-t-il perdre la moitié des requêtes ?</summary>

Un service de support utilise deux copies du modèle, ou *réplicas*, chacune sur son GPU. Pendant 12 min, seule une copie reste disponible. On vise 99,9 % de disponibilité sur 30 jours. Estimez le coût si la moitié des requêtes échouent pendant cette période. Expliquez ensuite pourquoi cette hypothèse peut être fausse.

<details>
<summary>Voir une réponse possible</summary>

À trafic constant, perdre la moitié des requêtes pendant 12 min équivaut à **6 min** d’interruption totale, soit `6 ÷ 43,2 ≈ 13,9 %` du budget. Si la copie restante peut traiter tout le trafic, il peut n’y avoir aucun échec. Si la file grossit, les utilisateurs peuvent attendre trop longtemps même si toutes les réponses arrivent.

Avant de proposer 99,9 %, mesurez sur une seule copie le débit réellement servi, les échecs, la file et le délai du premier token à la charge de pointe. Évaluez ensuite si limiter les arrivées protège les délais et combien de requêtes seraient refusées.

</details>

</details>

## Dans votre carnet

Complétez la fiche du [module 3](CARNET.md#module-3). Écrivez en trois phrases l’objectif de premier token pour la classe RAG, le résultat du 7B avec sa marge en requêtes et la limite de votre conclusion.

<details>
<summary>Comparer votre note à un exemple</summary>

> Pour la classe RAG, le lab vise au moins 95 % de premiers tokens en 10 s ou moins selon LiteLLM sur les 30 derniers jours. Dans le test du 7B, le client en compte 55 sur 60 en dix minutes, contre 57 requis, soit cinq retards pour trois tolérés à ce volume. L’essai signale une attente initiale à examiner, mais ses dix minutes et les sept jours de conservation locale ne permettent pas de dresser le bilan sur 30 jours.

</details>

[Réviser ce module dans l’atelier](atelier.html#module-3) · [Suivant · Quand déclencher une alerte de burn rate ?](04-burn-rate-et-alertes.md)
