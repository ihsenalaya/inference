# Module 4 · Quand déclencher une alerte de burn rate ?

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-4) · [Glossaire](../sre/GLOSSAIRE.md)

**20 min avec les exercices · Hors ligne · Papier et calculatrice**

Vous êtes d’astreinte. Les personnes qui posent une question sur un document attendent toutes trop longtemps depuis quelques minutes. Pourtant, l’alerte urgente reste silencieuse. **Le système d’alerte a-t-il raté l’incident ?**

**Votre objectif** est de calculer la vitesse de consommation du budget d’erreur, de lire deux périodes ensemble et de vérifier la décision prise lors d’une surcharge du modèle 7B. Tous les chiffres utiles sont dans cette page.

## 1. Que signifie un burn rate de 4 ?

Au [module 3](03-slo-et-budget-derreur.md), la classe RAG regroupait les questions accompagnées de documents. Le délai jusqu’au premier morceau de réponse, ou **TTFT**, doit rester inférieur ou égal à 10 s pour au moins 95 % des observations sur 30 jours. Le **budget d’erreur** de cet objectif autorise donc 5 % de retards.

Le **burn rate** compare la fréquence des écarts observés à celle que l’objectif tolère. On peut le lire à voix haute comme un multiplicateur.

> **Burn rate = proportion hors objectif sur la période observée ÷ proportion tolérée.**

Prenez un exemple fictif avec **100 observations de TTFT** sur les cinq dernières minutes. Quatre-vingts premiers tokens sont arrivés en 10 s ou moins.

1. Nombre de retards · `100 − 80 = 20`.
2. Part de retards · `20 ÷ 100 = 20 %`.
3. Part tolérée · `100 % − 95 % = 5 %`.
4. Burn rate · `20 % ÷ 5 % = 4`.

**La proportion de retards atteint quatre fois la marge autorisée.** Le nombre 4 s’écrit sans signe %. Pour connaître la part du budget déjà utilisée, il faudrait compter les retards et le volume sur les 30 jours.

| Burn rate du TTFT | Part de retards avec une marge de 5 % | Ce que vous pouvez dire |
|---:|---:|---|
| 0 | 0 % | Aucune observation en retard parmi celles mesurées. |
| 1 | 5 % | La proportion de retards est juste à la limite. |
| 4 | 20 % | Une observation sur cinq est en retard. |
| 20 | 100 % | Toutes les observations sont en retard. C’est le maximum pour cette marge. |

### Exercice guidé · Choisir la bonne marge

Sur une même période, 3 % des requêtes admissibles échouent et 15 % des premiers tokens mesurés sont en retard. Le lab vise 99 % de **disponibilité**, la part de requêtes sans échec attribué au service, et 95 % de premiers tokens dans le délai.

Calculez les deux marges, puis les deux burn rates. Peut-on déduire qu’il y a autant de personnes touchées par les deux problèmes ?

<details>
<summary>Corrigé · Deux taux identiques pour deux problèmes différents</summary>

| Indicateur | Marge | Burn rate |
|---|---:|---:|
| Disponibilité | 100 % − 99 % = 1 % | 3 % ÷ 1 % = **3** |
| Premier token | 100 % − 95 % = 5 % | 15 % ÷ 5 % = **3** |

Chaque problème dépasse sa propre marge dans la même proportion. Les fréquences observées sont pourtant différentes. Et une requête qui échoue avant le premier token peut manquer dans les mesures de TTFT. Pour compter les personnes touchées, il faudrait connaître les requêtes individuelles et leurs utilisateurs.

</details>

## 2. Pourquoi lire deux périodes à la fois ?

Supposons qu’il soit midi. Pour l’alerte rapide, regardez la **dernière heure** et les **cinq dernières minutes**, toutes deux terminées à midi. Ce sont deux **fenêtres glissantes**. Elles avancent ensemble à chaque évaluation.

```text
11 h 00                                          11 h 55    12 h 00
|----------------------------------------------------|----------|
|<------------------ dernière heure --------------------------->|
                                                     |<- 5 min->|
```

- **La période longue** indique si les écarts représentent une part importante des observations récentes.
- **La période courte** vérifie si des observations encore plus récentes sont touchées. Une mauvaise heure suivie d’une reprise peut ainsi ne plus justifier une alerte urgente.

Pour chaque classe et **pour chaque indicateur séparément**, le lab applique deux règles. Retenez surtout le mot **ET**.

| Alerte | Condition au même instant | Réponse prévue |
|---|---|---|
| Rapide · [`LabSLOBurnFast`](../runbooks/LabSLOBurnFast.md) | **plus de 14,4** sur 1 h **ET** plus de 14,4 sur 5 min | Intervention urgente, souvent appelée *page*. |
| Lente · [`LabSLOBurnSlow`](../runbooks/LabSLOBurnSlow.md) | **plus de 6** sur 6 h **ET** plus de 6 sur 30 min | Dégradation à examiner et à suivre dans un ticket. |

L’égalité exacte ne suffit pas. Si la valeur affichée est arrondie à 14,4, consultez la valeur précise avant de décider. Les deux règles peuvent être vraies simultanément.

### Exercice · Deux incidents de dix minutes

Deux services fictifs ont fonctionné normalement pendant 50 min. Pendant les dix minutes suivantes, **tous** les premiers tokens dépassent 10 s. Vous regardez les compteurs à la fin de ces dix minutes. Le rythme est régulier à l’intérieur de chaque période.

| Observations de TTFT | Service A | Service B |
|---|---:|---:|
| 50 premières minutes, toutes à temps | 50 | 50 |
| 10 dernières minutes, toutes en retard | 10 | 150 |

Pour chaque service, calculez le burn rate sur 5 min puis sur 1 h. La règle rapide se déclenche-t-elle ? Essayez avant d’ouvrir le corrigé.

<details>
<summary>Corrigé · Une même durée peut avoir deux effets différents</summary>

Sur les **5 dernières minutes**, toutes les observations sont tardives. Les deux services ont un burn rate de `100 % ÷ 5 % = 20`.

Sur **1 heure**, il faut inclure les observations arrivées à temps.

| Service | Part de retards sur 1 h | Burn rate sur 1 h | Décision rapide |
|---|---:|---:|---|
| A | 10 ÷ (50 + 10) ≈ 16,67 % | (10 ÷ 60) ÷ 0,05 ≈ **3,33** | Non. Seule la période courte dépasse 14,4. |
| B | 150 ÷ (50 + 150) = 75 % | 75 % ÷ 5 % = **15** | Oui. Les deux valeurs dépassent 14,4. |

L’incident B concentre davantage de requêtes. **Il n’est pas nécessaire d’attendre une heure de panne.** La durée de la fenêtre indique jusqu’où le calcul remonte. La règle décide selon la proportion de requêtes touchées pendant cette fenêtre.

</details>

## 3. Retrouver les seuils de 14,4 et 6

Le lab choisit de réagir rapidement quand le rythme correspond à **2 % du budget de 30 jours en une heure**. Pour la dégradation lente, il choisit **5 % du budget en six heures**. Ces pourcentages portent sur la marge autorisée. Pour les interpréter comme une dépense sur une durée, on suppose un trafic régulier.

### Compter les requêtes pour comprendre le 14,4

Imaginez **100 observations par heure** et un objectif de premier token à 95 %.

1. Sur 30 jours, il y a `30 × 24 = 720` heures, donc `720 × 100 = 72 000` observations.
2. Le budget autorise `72 000 × 5 % = 3 600` retards.
3. Deux pour cent de ce budget représentent `3 600 × 2 % = 72` retards.
4. Si ces 72 retards surviennent dans une heure de 100 observations, la part de retards vaut **72 %**.
5. Le burn rate vaut alors `72 % ÷ 5 % = 14,4`. La règle exige de **dépasser** cette valeur dans les deux fenêtres.

Pour le seuil lent, 5 % du budget représentent `3 600 × 5 % = 180` retards sur 600 observations en 6 h. La part de retards vaut `180 ÷ 600 = 30 %`, soit un burn rate de `30 % ÷ 5 % = 6`.

### Passer du multiplicateur à ce que vivent les utilisateurs

Multipliez le seuil par la marge de l’indicateur. Voici les proportions à dépasser dans **chacune** des deux fenêtres de l’alerte.

| Indicateur | Marge | Rapide | Lente |
|---|---:|---:|---:|
| Disponibilité à 99 % | 1 % | 14,4 × 1 % = **14,4 % d’échecs** | 6 × 1 % = **6 % d’échecs** |
| TTFT ou durée totale à 95 % | 5 % | 14,4 × 5 % = **72 % de retards** | 6 × 5 % = **30 % de retards** |

Un retard sur cinq donne un burn rate de 4. **Même maintenu longtemps, ce niveau reste sous les deux seuils d’alerte** alors que la proportion de retards dépasse la cible de 5 %. Pensez à examiner l’indicateur de service même les jours où aucune alerte n’arrive.

<details>
<summary>Approfondir · Recalculer les seuils pour une autre durée</summary>

La [configuration du lab](../../gitops/observability/config/values.yaml) reprend deux choix du *SRE Workbook*. La [formule du modèle de déploiement](../../gitops/observability/config/templates/slo.yaml) emploie la part de budget visée (`budgetShare`), la durée de l’objectif (`windowDays`) et celle de la fenêtre longue. Exprimez les deux durées dans la même unité.

**Seuil = part du budget visée × durée de l’objectif ÷ durée de la fenêtre longue.**

| Durée de l’objectif | Seuil rapide | Seuil lent |
|---|---:|---:|
| 30 jours · 720 h | 0,02 × 720 ÷ 1 = **14,4** | 0,05 × 720 ÷ 6 = **6** |
| 7 jours · 168 h, exemple fictif | 0,02 × 168 ÷ 1 = **3,36** | 0,05 × 168 ÷ 6 = **1,4** |

À débit et taux de retard constants, un rythme de 14,4 consommerait l’équivalent d’un budget complet de 30 jours en `720 ÷ 14,4 = 50` heures. Pour connaître le budget réellement disponible, il faut aussi connaître le volume, les erreurs déjà présentes et celles qui sortiront de la fenêtre.

Dans ce dépôt, `windowDays` est commun à toutes les classes. Les [7 jours de conservation des mesures](../../gitops/observability/kube-prometheus-stack/values.yaml) ne changent pas le calcul des seuils. Ils limitent la possibilité de [faire le bilan sur 30 jours](../sre/SLO.md).

</details>

## 4. De la mesure à la notification

Quand une alerte manque, vérifiez successivement **la mesure, la décision et la livraison**.

| Étape | Qui intervient ? | Que vérifier ? |
|---|---|---|
| Mesure | **LiteLLM**, la passerelle du lab, compte les requêtes par classe. | La requête est-elle passée par LiteLLM avec l’alias `lab-rag` ? L’alias est le nom qui identifie la clé de la classe RAG. |
| Décision | **Prometheus** recueille les mesures et évalue les règles. | Au même instant, les deux fenêtres dépassent-elles le seuil pour la même classe et le même indicateur ? |
| Livraison | **Alertmanager** regroupe et transmet les alertes actives. | Le récepteur a-t-il reçu le message ? Par défaut, le lab l’écrit dans un journal interne appelé `alert-sink`. |

Une règle active dans Prometheus porte l’état `firing`. Le message peut parvenir après cette décision. Dans le lab, les mentions « urgente » et « ticket » décrivent le traitement souhaité. Le récepteur par défaut ne téléphone à personne et n’ouvre pas de ticket.

<details>
<summary>Voir comment LiteLLM et Prometheus comptent les retards et les échecs</summary>

Pour une durée, un **histogramme** regroupe les observations dans des compteurs cumulatifs, appelés *seaux*. Le compteur `le="10.0"` compte toutes les durées inférieures ou égales à 10 secondes. Le compteur `count` compte toutes les durées observées. Sur la même période, si le premier augmente de 80 et le second de 100, la part de retards vaut `1 − 80 ÷ 100 = 20 %`.

Les [règles du lab](../../gitops/observability/config/templates/slo.yaml) utilisent les rythmes d’augmentation de ces deux compteurs. Elles produisent la proportion d’écarts (`slo:error_ratio:rate5m` pour 5 min), la marge (`slo:error_budget`), puis le rapport des deux (`slo:burn_rate:5m`). La règle rapide et la règle lente n’ajoutent aucun délai de maintien supplémentaire (`for`).

- Pour le TTFT du RAG, cherchez `api_key_alias="lab-rag"` et `le="10.0"`. La borne doit exister. LiteLLM proposait notamment 1, 2, 5, 10, 30, 60, 120, 300, 420 et 600 s. Le premier choix de **3 s** ne renvoyait aucune série ([décision D-31](../DECISIONS.md)).
- Pour la disponibilité, les échecs `5xx` et `408` entrent au numérateur. Les codes `4xx`, dont `408`, sont exclus du dénominateur. Cette incohérence peut fausser le taux et donc le burn rate si des `408` surviennent.
- Un calcul manquant ou indéfini (`NaN`) peut venir d’une période sans observations. Vérifiez le trafic et la collecte. Vous ne pouvez pas le lire comme un zéro.

</details>

<details>
<summary>Lire les cinq tests avec données simulées, sans lancer de programme</summary>

Le fichier [lab_rules_test.yml](../../tests/promtool/lab_rules_test.yml) décrit des séries de mesures fabriquées pour `promtool`, l’outil de test des règles Prometheus. Dans le premier test de burn rate, chaque pas ajoute 10 observations et 2 premiers tokens dans le délai. Il reste 8 retards sur 10. À vous de retrouver le premier résultat avant de lire la suite.

| Cas simulé | Calcul | Décision vérifiée par le test |
|---|---|---|
| Chat, 80 % de premiers tokens tardifs | 80 % ÷ 5 % = 16 | Rapide active |
| Chat, 50 % de premiers tokens tardifs | 50 % ÷ 5 % = 10 | Rapide inactive |
| Chat, cinq minutes lentes après une heure saine | La proportion sur 1 h reste sous 72 % | Rapide inactive |
| Lot, 30 % d’échecs | 30 % ÷ 1 % = 30 | Rapide active |
| RAG, 10 % d’échecs pendant sept heures | 10 % ÷ 1 % = 10 | Lente active, rapide inactive |

Les tests qui vérifient seulement l’absence d’alerte rapide ne donnent pas le résultat de la lente. Ces tests s’arrêtent à la décision de Prometheus. Pour confirmer la livraison, il faut une preuve du côté du récepteur.

</details>

<details>
<summary>Si une alerte est active mais qu’aucun message n’arrive</summary>

La [configuration](../../gitops/observability/kube-prometheus-stack/values.yaml) prévoit une évaluation toutes les 30 s. Alertmanager attend 30 s pour un nouveau groupe, puis peut regrouper les mises à jour sur 5 min. Vérifiez le destinataire et son journal avant de conclure à une erreur de seuil.

Une *inhibition* empêche de transmettre certaines alertes lorsqu’une autre explique le problème. Ici, l’alerte de collecte manquante porte `component=scrape` et les deux alertes de burn rate portent `component=litellm`. La condition d’égalité des composants ne s’applique donc pas. Les alertes rapide et lente ont aussi des noms différents. La seconde inhibition ne les masque pas l’une en présence de l’autre. Voir la [fiche Alertmanager](../services/alertmanager.md).

</details>

## 5. Essai sur le cluster

Le **17 novembre 2026**, le lab a volontairement surchargé la classe RAG sur le 7B à **0,5 requête/s**. C’est un essai différent de celui du module 3 à 0,1 requête/s. Ici, les indicateurs viennent de LiteLLM.

### À vous de trancher · Premier essai

Après dix minutes de charge, les relevés pour le **TTFT** indiquent les valeurs suivantes.

| Période | Burn rate | À comparer à |
|---|---:|---:|
| 5 min | **20** | 14,4 |
| 1 h | **11,3** | 14,4 |
| 30 min | Valeur non fournie dans ce relevé | 6 |
| 6 h | **5,3** selon le compte rendu | 6 |

1. Quelle part de retards correspond à 20 ? Et à 11,3 ?
2. La règle rapide doit-elle se déclencher ? Et la lente, malgré la valeur manquante sur 30 min ?
3. Qu’allez-vous vérifier pour aider les utilisateurs ?

<details>
<summary>Corrigé · Expliquer le silence des deux alertes</summary>

Le budget du TTFT vaut 5 %. Sur 5 min, `20 × 5 % = 100 %` des observations sont tardives. Sur 1 h, `11,3 × 5 % ≈ 56,5 %`. Les valeurs du journal sont arrondies.

- **Rapide inactive.** 20 dépasse 14,4, mais 11,3 reste en dessous. La règle exige les deux dépassements ensemble.
- **Lente inactive.** 5,3 sur 6 h reste sous 6. Cette seule condition fausse suffit à écarter le déclenchement. On ne connaît pas la valeur exacte sur 30 min.

Vérifiez combien de requêtes ont contribué au calcul. Recherchez ensuite une hausse du débit entrant, du nombre de requêtes en file ou de la longueur des textes. Les deux règles ont pu rester silencieuses alors que les utilisateurs récents attendaient tous trop longtemps.

</details>

### Ce qui s’est passé ensuite

Après environ quatre minutes de surcharge supplémentaires, le journal s’arrête à **12 h 16 min 18 s**. Les deux indicateurs restent distincts.

| Indicateur | Sur 5 min | Sur 1 h | Décision rapide à cet instant |
|---|---:|---:|---|
| TTFT, début de réponse | 16,9 | 11,7 | Non |
| E2E, durée de la réponse complète | 20 | 12 | Non |

Le [compte rendu de la séance](../sre/SLO.md#6-comprendre-une-alerte-réelle) rapporte ensuite une **alerte lente** pour la durée totale à 12 h 16 min 33 s puis pour le TTFT à 12 h 17 min 33 s. Le récepteur du lab a reçu les notifications.

**Ce qui est démontré.** La chaîne de notification lente a fonctionné sur le cluster. Pour la rapide, le dépôt rapporte des tests sur données simulées. Les quelque 14 minutes de surcharge cumulée décrivent cette séance. Elles ne fixent aucun délai garanti pour la prochaine alerte.

<details>
<summary>Remonter aux sources et retrouver les deux fenêtres de l’alerte lente</summary>

Les journaux locaux de cette séance ne sont pas suivis dans Git. La [décision D-36](../DECISIONS.md) et le [journal des séances](../sre/SEANCES.md) conservent le résultat. Le [script de surcharge](../../tests/slo_alert_test.sh) affiche les burn rates RAG sur **1 h et 5 min** et les alertes SLO actives. Il ne donne pas les deux valeurs nécessaires pour recalculer la décision lente. Il n’est pas nécessaire de le lancer pour ce cours.

Le [tableau de bord 06](../../gitops/observability/config/dashboards/Lab/lab-slo.json) montre les burn rates sur 5 min, 1 h et 6 h. Son panneau « part de requêtes mauvaises » porte sur 5 min. Pour contrôler aussi les **30 min**, voici les deux mesures à lire au même instant dans Prometheus si le lab est en service.

```promql
slo:burn_rate:6h{class="rag",sli="ttft"}
```

```promql
slo:burn_rate:30m{class="rag",sli="ttft"}
```

Remplacez `ttft` par `e2e` pour vérifier la fin de réponse. Les champs `class` et `sli` identifient la classe et l’indicateur. Pour expliquer une alerte passée, choisissez son instant de déclenchement et vérifiez que les données de cette période sont encore conservées.

</details>

## 6. Exercice autonome · Décider avant de lire le journal

Imaginez quatre situations **fictives et indépendantes**. Le trafic peut varier au fil de l’heure. Les chiffres de chaque ligne sont les valeurs exactes des burn rates au même instant pour une classe et un indicateur. Pour chaque ligne, dites si la rapide et la lente sont actives. Quand les données manquent, précisez laquelle des décisions reste possible.

| Cas | Sur 5 min | Sur 1 h | Sur 30 min | Sur 6 h |
|---|---:|---:|---:|---:|
| A · TTFT | 18 | 14,4 | 11 | 7 |
| B · Durée totale | 2 | 16 | 5 | 7 |
| C · Disponibilité | 18 | 16 | 10 | 8 |
| D · TTFT | 17 | 10 | Absente du relevé | 8 |

<details>
<summary>Corrigé · Quatre décisions à justifier</summary>

| Cas | Rapide | Lente | Pourquoi ? |
|---|---|---|---|
| A | Non | Oui | 14,4 est exactement la limite. Les deux valeurs de la lente dépassent 6. |
| B | Non | Non | Les deux fenêtres courtes sont sous leur seuil. Vérifiez si le service a récupéré. |
| C | Oui | Oui | Les quatre valeurs dépassent les seuils associés. Vérifiez les codes d’échec et l’effet sur le client. |
| D | Non | Impossible à établir avec ce relevé | 10 sur 1 h suffit à écarter la rapide. Pour la lente, retrouvez la mesure sur 30 min. |

Dans le cas B, la dégradation est visible dans les fenêtres longues. Le relevé justifie de consulter les courbes même si les alertes sont inactives. Dans le cas D, une valeur absente du relevé peut très bien exister dans Prometheus.

</details>

<details>
<summary>Défi de calcul · Simuler un objectif de disponibilité à 99 % sur 14 jours</summary>

Conservez les deux parts de budget et les fenêtres d’alerte du lab. Quels multiplicateurs choisiriez-vous sur 14 jours ? Avec 7 % d’échecs sur 1 h et 7 % sur 5 min, la règle rapide serait-elle active ?

<details>
<summary>Voir les calculs</summary>

Quatorze jours valent 336 h. Le seuil rapide serait `0,02 × 336 ÷ 1 = 6,72` et le lent `0,05 × 336 ÷ 6 = 2,8`. Avec 1 % de marge, il faudrait dépasser 6,72 % d’échecs dans les deux fenêtres rapides. À 7 % dans les deux, la rapide serait active. Pour vérifier ce calcul sur papier, essayez aussi 6,72 % exactement, puis 6,73 % dans chacune des deux fenêtres.

Cet exercice est une simulation. Le lab garde sa fenêtre commune de 30 jours.

</details>

</details>

## Dans votre carnet

Complétez la fiche du [module 4](CARNET.md#module-4). Expliquez le **premier essai** à un collègue d’astreinte en précisant la classe, l’indicateur, les deux périodes de la règle rapide, sa décision et la première vérification à effectuer.

<details>
<summary>Comparer votre note à un exemple</summary>

> Pour le premier token du RAG 7B, le burn rate atteint 20 sur 5 min et 11,3 sur 1 h. L’alerte rapide reste inactive car seule la période courte dépasse 14,4. Je vérifierais le nombre de requêtes sur ces cinq minutes, puis l’évolution de la file du moteur et la longueur des documents au même moment.

</details>

[Réviser ce module dans l’atelier](atelier.html#module-4) · [Suivant · Lire un GPU et repérer une file d’attente](05-lire-un-gpu.md)
