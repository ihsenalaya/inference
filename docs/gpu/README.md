# Débuter en SRE sur GPU

Le chat met plusieurs secondes à répondre. Un graphique indique que le GPU est occupé à 100 %. **Est-ce une panne, un excès de demandes ou un fonctionnement normal ?**

Un **GPU** est un processeur qui peut effectuer de nombreux calculs en parallèle. Dans ce lab, une carte NVIDIA T4 aide le modèle à lire la question et à produire sa réponse. Le travail de l’équipe qui veille à la fiabilité du service, ou **SRE**, commence par ce que ressent l’utilisateur.

Vous pouvez suivre tout le parcours ci-dessous **hors ligne**, sans compte Azure, sans GPU et sans installer de logiciel.

**[Quand une T4 est-elle prête à servir ?](../formation/aks-t4/README.md)** Suivez deux cartes depuis la compilation du pilote jusqu’aux réponses de Qwen. Le [lecteur hors ligne](../formation/aks-t4/atelier.html) permet de comparer les étapes sur les deux nœuds.

## Commencez ici

1. **[Premier diagnostic · 10 min](PREMIER-DIAGNOSTIC.md)**. Le chat ralentit sans renvoyer d’erreur. Comparez deux essais, proposez une explication puis ouvrez le corrigé.
2. **[01 · Lire les mesures du GPU](01-signaux-du-gpu.md)**. Découvrez pourquoi un GPU occupé à 100 % peut encore répondre à temps. Concentrez-vous sur l’activité, la mémoire et la file d’attente.
3. **[02 · Choisir les indicateurs utiles](02-kpi.md)**. Apprenez à compter les réponses qui arrivent dans les délais et à estimer l’énergie nécessaire.
4. **[03 · Lire les tableaux de bord](03-dashboards.md)** puis **[04 · Décider quoi faire](04-diagnostic-et-optimisation.md)**. Distinguez une surcharge d’un problème matériel et choisissez la prochaine vérification.

Au premier passage, vous pouvez laisser les détails techniques repliés. Revenez-y quand un exercice ou un incident vous donne une question précise.

## Prendre l’astreinte

Une **astreinte** est une période où vous devez répondre aux incidents. Gardez le [guide des premières minutes](ASTREINTE.md) sous la main et ouvrez [`astreinte.html`](astreinte.html) dans votre navigateur depuis le dépôt local. Chaque cas présente quatre décisions. Vous pouvez vous tromper, lire l’explication et réessayer. Copiez votre relève dans le [carnet](../formation/CARNET.md#astreinte-gpu) avant de recharger la page.

| Cas | Compétence à pratiquer | Origine |
|---|---|---|
| [Activité à 100 %](astreinte.html#activite) | Décider si les utilisateurs ont besoin d’une intervention. | Chat et lot mesurés en novembre |
| [Une température disparaît](astreinte.html#collecte) | Distinguer une perte de mesures d’une carte perdue. | Incident simulé |
| [L’alerte XID 79](astreinte.html#xid) | Confronter une alerte matérielle, un test logiciel et un événement volontaire. | Injection de test de novembre |
| [Deux T4, une seule copie répond](astreinte.html#deux-t4) | Vérifier le routage et la capacité restante avant de déplacer le trafic. | Incident simulé avec référence à la séance de décembre |

Si une alerte vient de se déclencher, passez directement au [tableau de décision](ASTREINTE.md#choisir-une-première-action). Les fiches associées précisent comment confirmer la reprise et quand demander de l’aide.

## Aide-mémoire

| Ce que vous voulez savoir | Mesure à lire | Comment l’interpréter |
|---|---|---|
| Combien de temps l’utilisateur attend-il ? | `TTFT`, en secondes | Temps entre l’envoi de la requête et le premier morceau de texte, appelé *token*. |
| À quelle vitesse le texte continue-t-il à s’afficher ? | `TPOT`, en millisecondes par token | Temps moyen entre deux tokens de sortie. Une valeur élevée indique une génération lente. |
| Le service suit-il la demande ? | Débit demandé et débit servi, en requêtes par seconde | Comparez le rythme des envois au nombre de réponses terminées. Précisez la période utilisée. |
| Des requêtes attendent-elles leur tour ? | `waiting` et `running` | Le premier compte les requêtes en file, le second celles déjà prises en charge par le moteur. |
| La carte travaille-t-elle ? | `GPU_UTIL`, en % | Part du temps où le GPU exécute au moins un calcul. Il faut regarder la file et les délais pour juger la saturation. |
| Le moteur manque-t-il de place ? | `kv_usage`, de 0 à 1 | Part occupée du cache qui conserve les calculs du texte déjà lu. Une valeur de 0,90 signifie 90 % de **ce cache**. |
| La carte signale-t-elle un problème ? | Température, erreurs mémoire, codes `XID` | Retrouvez le message exact, son heure et le GPU concerné. Vérifiez le contexte avant d’intervenir. |

### Une méthode en trois questions

La méthode **USE** aide à examiner une ressource comme le GPU. Appliquez-la à une même période, en gardant sous les yeux les délais des utilisateurs.

- **Utilisation.** La ressource est-elle occupée ? Regardez son activité.
- **Saturation.** Le travail s’accumule-t-il ? Regardez la file, les délais et le débit quand le nombre de demandes augmente.
- **Erreurs.** Des défauts ont-ils été signalés ? Vérifiez aussi que la collecte des mesures fonctionne.

Par exemple, dans [l’essai de chat du petit modèle](../../results/2026-11-17-small-fp16-interactive-class/server_window.json), le GPU était actif à 100 % avec une file moyenne de zéro. Les [600 envois retenus](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) ont tous reçu une réponse dans les délais. Une alerte fondée uniquement sur « GPU à 100 % » aurait été trompeuse.

<details>
<summary>Comment une mesure arrive-t-elle sur un graphique ou dans une alerte ?</summary>

**vLLM** est le programme qui exécute le modèle. **DCGM** est l’outil NVIDIA qui collecte les mesures de la carte. **Prometheus** interroge ces deux sources. Il permet ensuite de comparer une file d’attente du service et l’activité de la machine.

```mermaid
flowchart TD
  GPU["Carte T4 et pilote NVIDIA"] --> D["DCGM et dcgm-exporter"]
  D -->|Activité, température, erreurs| P["Prometheus"]
  V["vLLM"] -->|File, cache, tokens| P
  K["kube-state-metrics"] -->|GPU déclarés dans Kubernetes| P
  P --> G["Grafana · 07 Santé et 08 Efficacité"]
  P --> A["Alertmanager"]
  A --> R["Récepteur de test du lab"]
```

Grafana affiche les mesures. Prometheus évalue les [règles d’alerte](../../gitops/observability/config/templates/rules.yaml). Alertmanager regroupe les alertes et transmet les notifications. La réception d’un message permet de vérifier la chaîne d’alerte. L’identification de la cause et le choix d’une action nécessitent encore un diagnostic.

</details>

## Pour aller plus loin

Pour préparer un entretien, passez aux [dix laboratoires de plateforme GPU](../../labs/README.md). Commencez par la question 7 et cherchez une preuve de progression sur le bon pod.

| Votre objectif | Où aller |
|---|---|
| Vérifier les chiffres et les graphiques | [07 · Résultats de la séance du 17 novembre 2026](07-resultats-seance.md) |
| Préparer un essai, savoir ce qu’il coûte et comment revenir aux réglages initiaux | [05 · Simulations](05-simulations.md). La partie sur Azure est facultative et payante. Certaines actions modifient Git, le cluster ou les réglages du GPU. |
| Expliquer un diagnostic à un collègue ou en entretien | [06 · Compétences et exemples de restitution](06-competences-ncp-aio.md) |
| Retrouver la définition d’un compteur et vérifier la source d’un chiffre | [Sources et preuves du lab](SOURCES.md) · [Glossaire](../sre/GLOSSAIRE.md) |
| Définir les délais acceptables pour un utilisateur | [Parcours SRE](../sre/README.md) · [Objectifs de service](../sre/SLO.md) |

Le lab compare des modèles Qwen de 1,5 et 7 milliards de paramètres. La séance de santé GPU a étudié une T4. Les TP de décembre ont utilisé [deux T4 pour le routage](../formation/tp-llmd-2t4.md) et [l’attribution des cartes](../formation/tp-kai-2t4.md). Avant de comparer deux chiffres, vérifiez le modèle, le nombre de cartes et de copies, le type de requête et la durée de mesure.

**À vous de jouer** · [Pourquoi le chat ralentit-il alors que toutes les requêtes réussissent ?](PREMIER-DIAGNOSTIC.md)
