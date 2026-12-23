# Journal des séances SRE

[Accueil SRE](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Glossaire](GLOSSAIRE.md) · 5 minutes

Les **16 et 17 novembre 2026**, le lab a testé les délais de réponse et les alertes sur une carte de calcul NVIDIA T4 (GPU). Les machines ont depuis été supprimées. Les résultats restent consultables hors ligne. L’expérience du **23 décembre** est encore au stade du protocole.

| Si vous voulez comprendre… | Commencez par… |
|---|---|
| pourquoi deux tests identiques donnent des temps différents | [La répétition des mesures](ETAT-DES-LIEUX.md#3-bruit-de-mesure) |
| comment une réponse réussie peut arriver trop tard | [Le diagnostic sur 60 requêtes](PREMIER-DIAGNOSTIC.md) |
| comment repérer un GPU saturé | [La montée en charge](../gpu/07-resultats-seance.md#5-escalier-de-charge) |

## 16 et 17 novembre — Les premières mesures

Le serveur **vLLM** a fait tourner deux modèles Qwen2.5 sur Azure. Le 7B contient environ sept milliards de paramètres, le 1,5B environ un milliard et demi. Le banc de charge a simulé des utilisateurs en augmentant progressivement les requêtes par seconde (req/s).

Sur le 7B, la demande a augmenté de moitié, de 2 à 3 req/s. Le service a traité **1,47 puis 1,54 req/s**. Le débit a donc peu progressé. Pourtant, le délai pour que 95 % des réponses réussies commencent à s’afficher a bondi de **4,21 à 39,19 s**. C’est le *p95* du délai avant le premier morceau de réponse, ou *premier token*. Retrouvez les deux paliers dans les [mesures de référence](../BASELINE.md#sweep-paliers-de-charge).

## Séance 1 — La fiabilité des mesures

**17 novembre.** Trois répétitions avec le même réglage sur le 7B donnent des p95 de **1,65 s, 1,95 s et 2,85 s**. Cette variation s’appelle le *bruit de mesure*. Elle peut faire croire à une amélioration.

**Décision.** Écarter les 60 premières secondes d’échauffement et répéter les essais à durée et charge identiques. Le [cas pratique](ETAT-DES-LIEUX.md) montre comment vérifier le résultat.

La réinstallation du groupe de machines (le **cluster**) a permis de mesurer le **démarrage à froid**, de la création de la machine au moment où le modèle est prêt.

| Délai observé | Première installation, 7B | Seconde installation, 1,5B |
|---|---:|---:|
| Création de la machine → démarrage du pilote GPU | 590 s | 317 s |
| Fin du téléchargement du modèle → démarrage du conteneur vLLM | 215 s | 1 s |
| Création de la machine → modèle prêt | 20 min 28 s | 12 min 1 s |

Le pilote GPU démarre plus tôt et vLLM est téléchargé à l’avance. Les deux étapes sont incluses dans le total, qui baisse de **507 secondes**. Comme le modèle a aussi changé, la part exacte de chaque intervention reste inconnue. Voir les [horodatages](../formation/06-demarrage-a-froid.md).

<details>
<summary>Pourquoi certains compteurs du GPU semblaient absents</summary>

DCGM est l’outil NVIDIA qui collecte les mesures du GPU. Des compteurs absents lors du premier relevé sont apparus sur la seconde installation. Le [premier essai du 1,5B](../../results/2026-11-17-small-fp16-steady-noise-r1/server_window.json) montre bien l’activité des unités de calcul (`sm_active`, 0,9042), leur occupation (`sm_occupancy`, 0,1801) et l’activité des unités de calcul matriciel (`tensor`, 0,1216).

Le premier exporteur utilisait peut-être une ancienne liste de compteurs. Le premier cluster ayant été détruit, on ne peut plus le vérifier. Pour votre propre diagnostic, vérifiez d’abord que le compteur existe et que sa collecte fonctionne avant d’interpréter un graphique vide. Voir [le module de lecture du GPU](../formation/05-lire-un-gpu.md).

</details>

## Séance 2 — Les délais vus par les utilisateurs

**17 novembre.** Un chat doit commencer rapidement. Un traitement de nuit peut attendre davantage. Chaque usage, ou **classe de charge**, a ses propres délais.

Le tableau donne les **réponses réussies dans tous les délais** sur les envois retenus par le client. Les débits demandés varient selon les essais.

| Usage | 7B | 1,5B |
|---|---:|---:|
| Chat interactif | 300 / 300 | 600 / 600 |
| Question avec un long document (simulation RAG) | 53 / 60 | 137 / 150 |
| Conversation sur plusieurs tours | 128 / 150 | 144 / 150 |
| Traitement par lot | 191 / 431 | 1 112 / 1 112 |

- **Document long.** Les [60 requêtes du 7B](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json) ont toutes reçu une réponse. Cinq premiers tokens ont tardé plus de 10 s et deux autres réponses ont dépassé 30 s au total. Il reste 53 réponses dans les délais, soit 88,3 %.
- **Conversation.** À 0,5 req/s, chaque modèle a refusé six requêtes sur 150. L’historique de la conversation dépassait la taille acceptée.
- **Lot.** Sur le 1,5B, le banc visait 7 req/s. Il en a envoyé 4,16 et le serveur en a terminé 3,63 par seconde sur tout le palier. Les 1 112 réponses conformes correspondent aux 300 dernières secondes d’envoi, soit **3,707 requêtes utiles par seconde** sur cette fenêtre.

**Décision.** Mesurer chaque classe séparément dans LiteLLM, la passerelle qui reçoit les requêtes. Les [objectifs de service (SLO)](SLO.md) portent sur 30 jours. Ces huit essais courts donnent des points de repère.

<details>
<summary>Pourquoi le client et la passerelle signalent-ils des nombres d’erreurs différents ?</summary>

Pendant le [lot du 7B](../../results/2026-11-17-baseline-7b-batch-class/stage_1_lifecycle_metrics.json), le client a dépassé son temps d’attente maximal pour 282 envois sur 750. Le compte rendu initial mentionne 3 erreurs de serveur (HTTP 500) sur 591 requêtes côté LiteLLM. Le détail de ce relevé LiteLLM n’est pas archivé avec les mesures du client.

Un client peut abandonner avant que le serveur termine. Les deux relevés couvrent aussi des nombres de requêtes différents. Pour attribuer l’écart à une cause précise, il faudrait suivre les mêmes requêtes des deux côtés.

</details>

### L’alerte arrive-t-elle à destination ?

Si l’objectif est de servir 95 % des requêtes dans un délai donné, les 5 % de retard tolérés forment le **budget d’erreur**. Les alertes suivent la vitesse de consommation de ce budget.

La surcharge volontaire du 7B sur les longs documents a déclenché [l’alerte lente](../runbooks/LabSLOBurnSlow.md). Le récepteur du cluster l’a reçue. [L’alerte rapide](../runbooks/LabSLOBurnFast.md) a été vérifiée sur des données simulées, sans déclenchement observé sur le cluster. Les journaux `.log` de la séance étaient locaux. Consultez le [compte rendu des alertes](../formation/04-burn-rate-et-alertes.md#5-essai-sur-le-cluster) et les [cas de test](../../tests/promtool/lab_rules_test.yml).

## Séance GPU — Que signifie une carte très occupée ?

**17 novembre, après-midi.** Le banc a augmenté la charge sur le 7B en accès direct au moteur. Au [palier de 1,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json), la carte atteignait son plafond de puissance pendant toute la fenêtre observée, avec une file d’attente vide. Au [palier de 2,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/server_window.json), **38 requêtes attendaient en moyenne**. Sur l’ensemble des essais, échauffement compris, le délai médian avant le premier token est passé de [0,8 s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json) à [8,7 s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/summary_lifecycle_metrics.json).

**Décision.** Pour détecter la saturation, vérifier si le débit servi suit la demande et si la file et les délais augmentent. Le seul indicateur de puissance ne suffit pas.

<details>
<summary>Énergie, diagnostics de santé et incident de redémarrage</summary>

- **Énergie.** À 900 MHz, le débit de sortie a baissé d’environ 8 % et le délai médian avant le premier token a triplé. Le rendement estimé a augmenté de 21 %. Ce dernier chiffre est indicatif, car le débit inclut l’échauffement et la puissance moyenne porte sur 120 s. Il y a eu un seul essai par réglage. Les [mesures de puissance](../gpu/07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge) détaillent le calcul et la remise aux réglages initiaux.
- **Santé.** Une erreur GPU simulée (XID 79) est apparue dans Prometheus en environ 5 s. L’alerte critique s’est déclenchée après 1 min 9 s. Le [diagnostic approfondi sur GPU libre](../../results/session-gpu-2026-11-17/dcgm/diag-r3-gpu-libre.txt) a ensuite duré 348 s. Les contrôles exécutés ont réussi, `nvbandwidth` a été ignoré et le [rapport de santé](../../results/session-gpu-2026-11-17/dcgm/health-apres-diag-libre.txt) gardait la trace de l’erreur injectée.
- **Redémarrage.** Azure a recréé les machines. Les anciennes sources de téléchargement d’Istio étaient indisponibles, ce qui bloquait la passerelle. Les sources ont été changées ([décision D-41](../DECISIONS.md)). Le test de lecture des longs textes est passé par LiteLLM et le test de génération du texte a visé vLLM directement. Les deux trajets diffèrent.
- **Limites.** La séance n’a pas couvert une charge soutenue de 40 minutes, la comparaison de deux T4 ni la série complète de fréquences. Le [rapport GPU](../gpu/07-resultats-seance.md) conserve les essais et les fichiers associés.

</details>

## Temps et coût des séances de novembre

À l’époque, une machine T4 coûtait 0,526 $/h et la machine système 0,182 $/h, soit **0,708 $/h** ensemble. Ces estimations couvrent les machines actives. La facture Azure peut inclure d’autres ressources.

| Période couverte | Temps relevé | Estimation de séance |
|---|---|---:|
| Début de la séance 1 sur le premier cluster | environ 1 h, déjà comprise dans les premières mesures du lab | 0,7 $ pour cette heure |
| Fin de la séance 1 et séance 2, second cluster | environ 3 h 50 de cluster actif, dont 3 h 45 de T4 | 2,7 $ |
| Séance GPU | environ 2 h 38 de cluster actif, hors pause | 1,9 $ |

Le [budget mensuel](../../infra/terraform/variables.tf) de 40 unités dans la devise de l’abonnement vise le groupe principal. Les machines se trouvent dans un autre groupe et ce budget ne les arrête pas. Les notifications, le suivi d’inactivité (`idle`) et la sauvegarde des mesures (`snapshot-metrics`) restaient à vérifier ([décision D-28](../DECISIONS.md)).

## 23 décembre — Prochaine expérience préparée

Le [protocole V1](EXPERIENCE-V1.md) compare deux versions de vLLM sur les longs textes avec un seul T4. Le scénario est prêt. **Aucune mesure A/B n’a encore été réalisée.** La cause précise du délai sur les longs textes reste ouverte.

Pour continuer sans lancer de machine, faites le [premier diagnostic](PREMIER-DIAGNOSTIC.md) à partir des 60 requêtes déjà enregistrées.
