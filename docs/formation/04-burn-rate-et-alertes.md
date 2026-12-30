# Module 4 · Alerter au bon moment

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Glossaire complet](../sre/GLOSSAIRE.md)

> **La question du module.** « Les utilisateurs attendent. L’alerte reste muette. Est-elle cassée ? »

| Fiche du module | |
|---|---|
| Niveau | Intermédiaire, après le module 3 |
| Durée | Environ 60 min |
| Vous saurez | Calculer la vitesse de consommation d’un budget, retrouver les seuils 14,4 et 6, prévoir le délai d’une alerte, vérifier qu’elle arrive à destination |
| Vous y gagnez | Des alertes qui réveillent quelqu’un quand il faut, et jamais pour rien |

## 1. Pourquoi ce module existe

Une alerte a un coût humain. Elle réveille une personne à trois heures du matin.

- **Trop d’alertes** : l’équipe s’habitue, puis les ignore. Le jour du vrai incident, personne ne regarde.
- **Pas assez d’alertes** : l’équipe apprend la panne par les utilisateurs.

Une bonne alerte signifie : « une personne doit agir maintenant ». Deux idées simples viennent à l’esprit. Aucune ne marche.

| Idée | Ce qui se passe en vrai |
|---|---|
| Alerter dès que l’attente dépasse la limite pendant une minute | Une courte vague suffit, comme celle du module 2. On réveille quelqu’un pour un problème déjà terminé. |
| Alerter quand le budget du mois est épuisé | Il est trop tard. Les utilisateurs souffrent depuis des jours. |

La solution du SRE consiste à surveiller la **vitesse** à laquelle le budget disparaît.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Astreinte** | Période pendant laquelle une personne doit pouvoir intervenir. | Une semaine sur quatre. |
| **Appel (page)** | Alerte urgente : on réveille la personne d’astreinte. | Le service ne répond plus. |
| **Ticket** | Alerte non urgente : on traite pendant la journée. | Le service se dégrade doucement. |
| **Vitesse de consommation (burn rate)** | De combien de fois on dépasse le rythme d’erreurs autorisé. | 4 : quatre fois trop de retards. |
| **Fenêtre longue, fenêtre courte** | Deux périodes regardées en même temps, terminées maintenant. | La dernière heure et les 5 dernières minutes. |
| **Alertmanager** | Outil qui reçoit les alertes et les envoie à la bonne personne. | Il les écrit ici dans un journal de test. |
| **Fiche d’intervention (runbook)** | Marche à suivre écrite à l’avance pour une alerte. | « Vérifier d’abord la file d’attente. » |

## 3. Étape 1 · Mesurer la vitesse

#### Équation 4.1 · La vitesse de consommation

**À quoi elle sert.** Savoir si la situation actuelle est plus grave que ce que l’objectif autorise.

```math
\text{vitesse} = \frac{\text{part de mauvaises réponses observée}}{\text{part autorisée par le budget}}
```

**Exemple.** Sur les cinq dernières minutes, 20 premiers mots sur 100 sont en retard, soit 20 %. L’objectif est de 95 %, donc le budget vaut 5 %. La vitesse vaut 20 ÷ 5 = **4**.

**Comment lire le résultat.**

| Vitesse | Retards observés, budget de 5 % | Ce que cela veut dire |
|---:|---:|---|
| 0 | 0 % | Aucun retard en ce moment. |
| 1 | 5 % | On dépense exactement ce que l’on a prévu. |
| 4 | 20 % | On dépense quatre fois trop vite. |
| 20 | 100 % | Tout le monde attend. |

Pensez au réservoir d’une voiture prévu pour 30 jours. À vitesse 1, il dure 30 jours. À vitesse 4, il est vide en une semaine environ.

**Ce qu’on y gagne.** Une vitesse se compare d’un indicateur à l’autre. Avec 3 % d’échecs pour un budget de 1 %, et 15 % de retards pour un budget de 5 %, on obtient 3 dans les deux cas. Les deux problèmes dépassent leur limite dans la même proportion.

## 4. Étape 2 · Combien de temps reste-t-il ?

#### Équation 4.2 · Le temps avant l’épuisement

**À quoi elle sert.** Transformer une vitesse en urgence. C’est ce chiffre qui décide si l’on réveille quelqu’un.

```math
\text{temps restant} = \frac{\text{période de l'objectif}}{\text{vitesse}}
```

Le calcul suppose un budget plein, un trafic régulier et une vitesse constante.

| Vitesse | Budget de 30 jours épuisé en | Réaction logique |
|---:|---:|---|
| 1 | 30 jours | Aucune, c’est le rythme prévu |
| 6 | 5 jours | Un ticket, à traiter dans la journée |
| 14,4 | 50 heures | Un appel, à traiter maintenant |
| 20 | 36 heures | Un appel |

**Ce qu’on y gagne.** La vitesse dit maintenant **quand** agir. S’il reste 50 heures de réserve, on se lève. S’il reste cinq jours, on attend le matin.

![Budget restant selon la vitesse. À vitesse 1, il dure 30 jours. À vitesse 6, cinq jours. À vitesse 14,4, 50 heures. À vitesse 20, 36 heures.](img/04-vitesse.png)

*Figure 4.1 · Plus la pente est raide, plus il faut réagir vite.*

## 5. Étape 3 · D’où viennent 14,4 et 6 ?

Ces deux nombres paraissent sortis de nulle part. Ils viennent d’une décision simple : **quelle part du budget accepte-t-on de perdre avant de prévenir quelqu’un ?** Le lab reprend deux seuils recommandés par Google.

- **Alerte rapide** : prévenir quand on perd 2 % du budget mensuel en une heure.
- **Alerte lente** : prévenir quand on perd 5 % du budget mensuel en six heures.

> **Référence.** Google, [*SRE Workbook*, chapitre 5, « Alerting on SLOs »](https://sre.google/workbook/alerting-on-slos/), tableau 5-8. **Une différence à connaître** : Google fait un **appel** pour ces deux seuils, et garde le ticket pour une troisième alerte, 10 % du budget perdus en trois jours (vitesse 1). Traiter l’alerte lente comme un ticket est un choix du lab.

#### Équation 4.3 · Le seuil d’alerte

**À quoi elle sert.** Calculer vos propres seuils si votre objectif porte sur 7, 14 ou 90 jours.

```math
\text{seuil} = \text{part du budget} \times \frac{\text{période de l'objectif}}{\text{durée de la fenêtre}}
```

**Avec les choix du lab.** Trente jours représentent 720 heures.

- Alerte rapide : 0,02 × 720 ÷ 1 = **14,4**.
- Alerte lente : 0,05 × 720 ÷ 6 = **6**.

**Vérifions avec des personnes.** Imaginons 100 questions par heure et un objectif de 95 %.

1. En 30 jours : 720 × 100 = 72 000 questions.
2. Retards autorisés : 72 000 × 0,05 = 3 600.
3. Deux pour cent de ce budget : 3 600 × 0,02 = 72 retards.
4. En une heure de 100 questions, 72 retards représentent 72 %.
5. Vitesse : 72 ÷ 5 = **14,4**. On retrouve le seuil.

Retenez surtout l’étape 4. Pour que l’alerte rapide parte, il faut plus de **72 % de retards**.

**Ce qu’on y gagne.** Vos seuils découlent d’un choix que vous pouvez expliquer et modifier. Vous ne copiez plus deux nombres trouvés sur internet.

## 6. Étape 4 · Pourquoi deux fenêtres

Une seule fenêtre ne suffit pas.

| Si on regarde seulement… | Problème |
|---|---|
| Les 5 dernières minutes | La moindre vague déclenche l’alerte. |
| La dernière heure | Après la réparation, l’alerte reste active pour rien : 17 minutes avec un objectif de 95 %, presque une heure avec 99,9 %. |

On exige donc que les **deux** dépassent le seuil en même temps. La fenêtre longue dit « c’est sérieux ». La fenêtre courte dit « c’est encore en cours ».

| Alerte du lab | Condition | Réaction prévue |
|---|---|---|
| Rapide, `LabSLOBurnFast` | Plus de 14,4 sur 1 heure **et** sur 5 minutes | Appel |
| Lente, `LabSLOBurnSlow` | Plus de 6 sur 6 heures **et** sur 30 minutes | Ticket |

> **Référence.** La fenêtre courte vaut un douzième de la longue : 5 minutes pour 1 heure, 30 minutes pour 6 heures. C’est le repère donné par Google dans le [même chapitre](https://sre.google/workbook/alerting-on-slos/).

![Simulation d’une panne totale d’une heure. La mesure sur cinq minutes monte tout de suite. La mesure sur une heure atteint 14,4 après 43 minutes. L’alerte est active entre ces deux moments et s’arrête dès que la panne est réparée.](img/04-fenetres.png)

*Figure 4.2 · Panne totale simulée de la minute 60 à la minute 120. L’alerte n’est active que dans la zone rouge.*

## 7. Étape 5 · La limite cachée d’un objectif à 95 %

Regardez de nouveau la figure 4.2. La panne est totale, et pourtant l’alerte rapide attend **43 minutes**. Ce n’est pas un défaut de réglage. C’est une conséquence du calcul, que beaucoup d’équipes découvrent en plein incident.

#### Équation 4.4 · La vitesse maximale

**À quoi elle sert.** Vérifier qu’un seuil peut réellement être atteint.

```math
\text{vitesse maximale} = \frac{1}{1 - \text{SLO}}
```

Quand toutes les réponses sont mauvaises, la part observée vaut 100 %. Avec un budget de 5 %, la vitesse ne dépasse donc jamais 100 ÷ 5 = **20**. Le seuil de 14,4 est tout proche de ce plafond.

**Ce qu’on y gagne.** Vous repérez une alerte qui ne sonnera jamais. Avec un objectif de 90 %, la vitesse plafonne à 10. Une alerte réglée à 14,4 resterait donc muette, même pendant une panne totale.

> **Référence.** Google donne le même exemple : avec un objectif de 90 %, l’alerte à 2 % du budget en une heure ne peut jamais partir ([*SRE Workbook*, chapitre 5](https://sre.google/workbook/alerting-on-slos/)).

#### Équation 4.5 · Le délai avant l’alerte

**À quoi elle sert.** Savoir combien de temps les utilisateurs souffriront avant que quelqu’un soit prévenu.

```math
\text{délai} = \text{fenêtre longue} \times \frac{\text{seuil}}{\text{vitesse réelle}}
```

Le calcul suppose un trafic régulier et aucun retard avant l’incident.

**Exemple.** Panne totale, objectif de 95 % : 60 × 14,4 ÷ 20 = **43 minutes**.

| Objectif | Vitesse maximale | Délai de l’alerte rapide, panne totale | Délai de l’alerte lente, panne totale |
|---:|---:|---:|---:|
| 95 % | 20 | 43 min | 1 h 48 min |
| 99 % | 100 | 8 min 38 s | 21 min 36 s |
| 99,9 % | 1 000 | 52 s | 2 min 10 s |

**Comment lire le résultat.** Le seuil de 14,4 convient très bien à un objectif de 99 % ou de 99,9 %. Avec 95 %, il réagit lentement.

**Ce qu’on y gagne.** Vous connaissez ce délai avant l’incident. L’équipe peut décider s’il est acceptable pour les utilisateurs.

**Que faire avec un objectif de 95 % ?**

- Garder un objectif de disponibilité à 99 % en parallèle : une vraie panne déclenche alors l’alerte en moins de neuf minutes.
- Baisser le seuil rapide, après avoir vérifié sur l’historique qu’il ne sonne pas pour rien.
- Ajouter une alerte sur un signe avant-coureur, comme la file d’attente du moteur. Le lab en possède une : plus de 4 requêtes en attente pendant 5 minutes.

<a id="5-essai-sur-le-cluster"></a>
## 8. L’essai du lab : pourquoi l’alerte est restée muette

**Pourquoi cet essai ?** Une alerte jamais testée est une supposition. On a voulu voir la chaîne fonctionner en vrai.

**Ce qu’on a fait.** Le 17 novembre 2026, on a surchargé volontairement le modèle 7B avec des questions sur documents : 0,5 question par seconde, cinq fois plus que dans l’essai du module 2.

**Ce qu’on a trouvé, après dix minutes de surcharge.**

| Fenêtre | Vitesse mesurée | Seuil | Dépassé ? |
|---|---:|---:|---|
| 5 minutes | 20 | 14,4 | Oui |
| 1 heure | 11,3 | 14,4 | **Non** |
| 6 heures | 5,3 | 6 | **Non** |

**Comment lire ce tableau.**

- Sur 5 minutes, la vitesse vaut 20, le maximum. Tous les utilisateurs attendaient trop longtemps.
- Sur 1 heure, 11,3 × 5 % = 56,5 % des réponses étaient en retard. C’est énorme, mais il faut dépasser 72 %.
- L’alerte rapide est restée muette. **Elle n’était pas cassée. Elle appliquait la règle.**

Après environ quatre minutes de surcharge supplémentaires, l’alerte **lente** s’est déclenchée. Le récepteur de test a bien reçu le message.

| Ce qui est prouvé | Ce qui ne l’est pas |
|---|---|
| L’alerte lente fonctionne de bout en bout sur le cluster. | L’alerte rapide n’a jamais été observée en vrai. Elle a seulement été testée sur des données simulées. |

> **Côté utilisateur.** À la fin de ces dix minutes, toutes les questions sur documents dépassaient les 10 secondes d’attente depuis au moins cinq minutes, et aucune alerte n’était partie. Un SRE regarde donc ses indicateurs chaque jour, même quand tout est silencieux.

## 9. Étape 6 · De la mesure au téléphone

Une alerte traverse trois étapes. Chacune peut casser.

| Étape | Qui s’en charge | Que vérifier si rien n’arrive |
|---|---|---|
| **Mesurer** | LiteLLM compte, Prometheus relève. | La requête passe-t-elle par LiteLLM avec la bonne clé ? Y a-t-il du trafic ? |
| **Décider** | Prometheus compare aux seuils. | Les deux fenêtres dépassent-elles, au même instant, pour la même classe ? |
| **Livrer** | Alertmanager transmet. | Le destinataire a-t-il reçu le message ? |

Dans le lab, le destinataire est un journal de test. Aucun téléphone ne sonne. En production, on branche un outil d’astreinte, puis on **déclenche une fausse alerte** pour vérifier que quelqu’un la reçoit vraiment.

## 10. En production

Voici la vraie règle rapide du lab.

```yaml
- alert: LabSLOBurnFast
  expr: |
    (slo:burn_rate:1h > 14.4) and (slo:burn_rate:5m > 14.4)
  labels: { severity: critical }
```

`slo:burn_rate:1h` contient déjà le calcul de l’équation 4.1, préparé à l’avance pour chaque classe et chaque indicateur.

> **En production.** Cinq règles pour des alertes utiles.

1. **Alertez sur ce que vit l’utilisateur**, pas sur la température ou le taux d’utilisation d’une carte.
2. **Chaque appel demande une action.** S’il n’y a rien à faire, supprimez l’alerte ou transformez-la en ticket.
3. **Chaque alerte pointe vers une fiche d’intervention.**
4. **Testez l’alerte** avec des données simulées, puis une fois en vrai.
5. **Faites le tri chaque mois.** Une alerte ignorée trois fois de suite est une mauvaise alerte.

> **Référence.** Les deux premières règles viennent de Google : prévenir sur le symptôme plutôt que sur la cause, et seulement si une personne doit agir ([*SRE Book*, chapitre 6, « Monitoring Distributed Systems »](https://sre.google/sre-book/monitoring-distributed-systems/)). Les autres sont des conseils de ce cours.

## 11. S’entraîner

### Exercice 1 · Deux incidents de dix minutes

Deux services ont fonctionné normalement pendant 50 minutes. Ensuite, pendant 10 minutes, tous les premiers mots sont en retard. L’objectif est de 95 %.

| Questions reçues | Service A | Service B |
|---|---:|---:|
| 50 premières minutes, toutes à temps | 50 | 50 |
| 10 dernières minutes, toutes en retard | 10 | 150 |

Calculez les vitesses sur 5 minutes et sur 1 heure. Laquelle des deux alertes rapides se déclenche ?

<details>
<summary>Corrigé de l’exercice 1</summary>

Sur 5 minutes, tout est en retard dans les deux cas : 100 ÷ 5 = **20**.

| Service | Retards sur 1 heure | Vitesse | Alerte rapide |
|---|---:|---:|---|
| A | 10 ÷ 60 = 16,7 % | 3,3 | Non |
| B | 150 ÷ 200 = 75 % | 15 | **Oui** |

La durée de l’incident est la même. Le nombre de personnes touchées est différent. L’alerte compte les personnes, pas les minutes. C’est pour cela qu’un incident en heure de pointe est détecté plus vite.

</details>

### Exercice 2 · Quatre situations

Pour chaque ligne, dites si l’alerte rapide et l’alerte lente sont actives.

| Cas | 5 min | 1 h | 30 min | 6 h |
|---|---:|---:|---:|---:|
| A | 18 | 14,4 | 11 | 7 |
| B | 2 | 16 | 5 | 7 |
| C | 18 | 16 | 10 | 8 |
| D | 17 | 10 | inconnue | 8 |

<details>
<summary>Corrigé de l’exercice 2</summary>

| Cas | Rapide | Lente | Explication |
|---|---|---|---|
| A | Non | Oui | 14,4 est égal au seuil : il faut le **dépasser**. 11 et 7 dépassent 6. |
| B | Non | Non | Les deux fenêtres courtes sont redescendues : le service a sans doute récupéré. |
| C | Oui | Oui | Les quatre valeurs dépassent. On traite l’urgence d’abord. |
| D | Non | On ne sait pas | 10 suffit à écarter la rapide. Pour la lente, il manque la mesure sur 30 minutes. |

</details>

### Exercice 3 · Prévoir un délai

Un service a un objectif de disponibilité de 99 %. Soudain, la moitié des requêtes échouent. Le trafic est régulier. Au bout de combien de temps l’alerte rapide part-elle ?

<details>
<summary>Corrigé de l’exercice 3</summary>

Vitesse réelle : 50 % ÷ 1 % = 50. Délai : 60 × 14,4 ÷ 50 ≈ **17 minutes**. Si ce délai est trop long pour vous, raccourcissez la fenêtre et recalculez le seuil avec l’équation 4.3.

</details>

### Exercice 4 · Changer de période

Votre objectif porte sur 14 jours. Vous gardez les mêmes parts de budget : 2 % en 1 heure et 5 % en 6 heures. Quels sont les nouveaux seuils ?

<details>
<summary>Corrigé de l’exercice 4</summary>

Quatorze jours valent 336 heures. Rapide : 0,02 × 336 ÷ 1 = **6,72**. Lente : 0,05 × 336 ÷ 6 = **2,8**. Copier 14,4 et 6 sans refaire le calcul rendrait ces alertes environ deux fois trop lentes.

</details>

## 12. À retenir

- Une alerte signifie : une personne doit agir maintenant.
- La vitesse dit de combien de fois on dépasse le rythme autorisé.
- 14,4 et 6 viennent d’un choix : perdre 2 % du budget en une heure, ou 5 % en six heures.
- Il faut deux fenêtres : la longue pour le sérieux, la courte pour l’actualité.
- Avec un objectif de 95 %, l’alerte rapide attend au moins 43 minutes à trafic régulier.
- Une alerte jamais testée est une supposition.
- Le silence des alertes ne prouve pas que tout va bien.

## 13. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Alerte rapide, part du budget : **2 %** | `0.02` | [ligne 45](../../gitops/observability/config/values.yaml#L45) |
| Alerte lente, part du budget : **5 %** | `0.05` | [ligne 46](../../gitops/observability/config/values.yaml#L46) |
| Période de l’objectif : **30 jours** | `30` | [ligne 44](../../gitops/observability/config/values.yaml#L44) |

**Calculés dans le cours, donc absents des fichiers :** les seuils 14,4 et 6 (équation 4.3) et tous les délais. Les vitesses de la surcharge (20 ; 11,3 ; 5,3) viennent du compte rendu cité ci-dessous.

**Les fichiers complets :**
<!-- lignes:fin -->

- La surcharge : [compte rendu](../sre/SLO.md#6-comprendre-une-alerte-réelle), [décision D-36](../DECISIONS.md) et [script d’essai](../../tests/slo_alert_test.sh). Les journaux détaillés n’ont pas été publiés.
- Les règles : [slo.yaml](../../gitops/observability/config/templates/slo.yaml) et leurs [tests sur données simulées](../../tests/promtool/lab_rules_test.yml).
- Les fiches d’intervention : [alerte rapide](../runbooks/LabSLOBurnFast.md) et [alerte lente](../runbooks/LabSLOBurnSlow.md).
- La figure 4.2 et le tableau des délais sont des calculs, avec un trafic régulier.

[Réviser dans l’atelier interactif](atelier.html#module-4) · [Suite : module 5](05-lire-un-gpu.md)
