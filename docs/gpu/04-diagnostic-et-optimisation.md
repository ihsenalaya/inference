# 04 - Diagnostic et optimisation du GPU

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Lire les tableaux de bord](03-dashboards.md) · [Prendre l’astreinte](ASTREINTE.md)

**Quel est le problème à résoudre ?** Une alerte sur la carte et une réponse trop lente appellent des vérifications différentes. Ce guide vous entraîne à choisir la prochaine vérification à partir de deux essais archivés. Vous pouvez tout faire hors ligne.

- En cas d’alerte, commencez par **la santé** du GPU, sections 1 et 2.
- Si le service ralentit, cherchez **où les requêtes attendent**, section 3, puis choisissez **un seul changement à essayer**, section 4.

Les interventions sur un serveur en activité peuvent interrompre les réponses. Les exercices utilisent uniquement les fichiers du dépôt.

## 1. Les états de santé d'un GPU

Un **nœud** est une machine du cluster. Dans ce lab, chaque nœud GPU porte une carte NVIDIA T4. **DCGM** est le logiciel NVIDIA qui mesure son activité et signale ses erreurs.

Avant de classer le GPU, vérifiez que les [mesures arrivent sur le tableau 07](03-dashboards.md#2-dashboard-07---santé-du-gpu). Une température absente ou ancienne laisse la santé **inconnue**. Les cinq états ci-dessous aident à raisonner. Ils ne sont pas calculés automatiquement par le lab.

| État | Indice | Que faire en premier ? |
|---|---|---|
| Sain sur la période observée | Mesures récentes, températures normales, aucun défaut relevé | Si le service est lent, passez à la section 3. |
| Sous contrainte | Le GPU réduit sa fréquence pour respecter son plafond de puissance, signal `0x4` | Vérifiez les délais du service. Ce comportement est courant en charge. |
| Dégradé | Ralentissement thermique, retransmissions répétées sur la liaison PCIe ou zones mémoire à retirer | Datez le début et vérifiez si le phénomène persiste sur la même carte. |
| En défaut | Erreur mémoire non corrigée ou perte réelle du lien avec le GPU | Relevez les erreurs puis suivez la fiche correspondante, section 2. |
| Retiré du service | Le nœud a été vidé, ses applications ont été déplacées ou arrêtées | Vérifiez le matériel avant toute remise en service. |

<details>
<summary>Voir des exemples de passages d’un état à l’autre</summary>

```mermaid
stateDiagram-v2
  direction LR
  [*] --> SAIN
  SAIN: Sain
  SOUS_CONTRAINTE: Sous contrainte
  DEGRADE: Dégradé
  EN_DEFAUT: En défaut
  RETIRE: Retiré du service
  SAIN --> SOUS_CONTRAINTE : Plafond de puissance
  SOUS_CONTRAINTE --> SAIN : Charge en baisse
  SAIN --> DEGRADE : Ralentissement thermique
  SOUS_CONTRAINTE --> DEGRADE : Marge thermique faible
  DEGRADE --> SAIN : Cause traitée et contrôles réussis
  SAIN --> EN_DEFAUT : Erreur mémoire double
  DEGRADE --> EN_DEFAUT : Défaut grave confirmé
  EN_DEFAUT --> RETIRE : Nœud vidé
  RETIRE --> SAIN : Intervention et vérifications réussies
```

Un défaut peut apparaître sans signe préalable. La disparition d’une alerte après redémarrage ne suffit pas à valider le retour du service.

</details>

## 2. Arbre 1 · Le GPU signale-t-il un défaut ?

Sur le **07**, relevez l’heure, le nœud (`hostname`), la carte (`gpu`) et les signaux visibles juste avant l’alerte. Conservez les extraits utiles avant tout redémarrage. Vérifiez aussi l’effet sur les requêtes.

1. **Il manque des mesures.** Cherchez une température récente, comparez le nombre de GPU attendus et vus, puis vérifiez la collecte, le pilote et le composant qui déclare les cartes à Kubernetes. La [fiche GPU manquant](../runbooks/LabGPUMissing.md) détaille les contrôles.
2. **Un XID apparaît.** Un **XID** est un code d’erreur NVIDIA. Retrouvez le même code dans le journal du nœud en cherchant `NVRM: Xid`. Lisez aussi les lignes précédentes. DCGM expose le dernier code, et la tuile du 07 peut afficher zéro quand la série manque.
3. **La mémoire signale une erreur.** La protection **ECC** corrige certaines erreurs simples (`SBE`). Surveillez leur répétition. Une erreur double non corrigée (`DBE`) demande de suivre immédiatement la [fiche ECC double](../runbooks/LabGPUEccUncorrectable.md), même si le dernier XID a changé. Sur le T4, [retirer une page](../runbooks/LabGPUPageRetirementPending.md) revient à écarter une zone mémoire défaillante au redémarrage.
4. **La carte ralentit ou la liaison retransmet des données.** Distinguez le plafond logiciel du [bridage matériel ou thermique](../runbooks/LabGPUThrottling.md). Si des [rejeux PCIe](../runbooks/LabGPUPcieReplays.md) apparaissent, vérifiez s’ils se répètent sur le même lien entre la carte et le nœud.

<details>
<summary>Voir l’arbre de santé</summary>

```mermaid
flowchart TD
  A["Alerte GPU ou tableau 07"] --> B{"Mesures DCGM récentes ?"}
  B -- non --> C["Contrôler la collecte, le pilote et les GPU visibles"]
  B -- oui --> D{"Erreur ECC double ?"}
  D -- oui --> E["Fiche ECC double et historique des XID"]
  D -- non --> F{"XID signalé ?"}
  F -- oui --> G["Dater le code, vérifier les tests et consulter la table XID"]
  F -- non --> H{"Pages en attente de retrait ?"}
  H -- oui --> I["Vérifier les erreurs précédentes et planifier le redémarrage"]
  H -- non --> J{"Bridage matériel ou thermique ?"}
  J -- oui --> K["Contrôler la température et les causes du bridage"]
  J -- non --> L{"Rejeux PCIe ?"}
  L -- oui --> M["Dater les hausses et contrôler leur répétition"]
  L -- non --> N["Examiner les performances du service"]
```

</details>

### Cas réel · Le code 79 et un test réussi

Le 17 novembre 2026, voici trois observations faites sur la même carte. Le code **79** indique une perte de communication avec le GPU.

| Source | Résultat |
|---|---|
| [Mesure avant](../../results/session-gpu-2026-11-17/dcgm/s9-dmon-avant.txt) puis [après](../../results/session-gpu-2026-11-17/dcgm/s9-dmon-apres.txt) | Le champ `XIDER` passe de `N/A`, valeur indisponible, à `79`. |
| [Surveillance continue](../../results/session-gpu-2026-11-17/dcgm/s9-health-apres.txt) | `Failure`, avec le code 79. |
| [Diagnostic de niveau 1](../../results/session-gpu-2026-11-17/dcgm/s9-diag-r1-apres.txt) | `software: Pass`, le contrôle logiciel a réussi. |

**À vous.** Le diagnostic réussi annule-t-il l’alerte ? Quel fait manque avant de décider de remplacer le nœud ?

<details>
<summary>Voir le corrigé et la preuve dans le dépôt</summary>

Le test de niveau 1 porte sur le logiciel. Il n’efface aucune erreur enregistrée. Consultez le [journal de l’injection](../../results/session-gpu-2026-11-17/dcgm/s9-injection.txt) et la [chronologie S9](07-resultats-seance.md#9-injection-dun-xid). L’équipe a volontairement fait rapporter le code 79 à DCGM pour vérifier la chaîne d’alerte. Le test a modifié la mesure sans couper la liaison.

Le [rapport final](../../results/session-gpu-2026-11-17/dcgm/health-apres-diag-libre.txt) conserve l’erreur simulée. Pour un nouvel incident, vérifiez si une injection a réellement eu lieu sur **cette carte, à cette heure**. Sans preuve de simulation, traitez le signal comme un incident et suivez la [fiche XID](../runbooks/LabGPUXidError.md).

</details>

### La table XID (catalogue officiel NVIDIA)

Utilisez cette table pour retrouver un code, sans la mémoriser. Elle reprend les intitulés du [catalogue cité dans les sources](SOURCES.md) et les actions adaptées aux machines virtuelles Azure du lab. Les codes décrivent un événement. La cause précise reste à vérifier.

<details>
<summary>Consulter les codes 13 à 120 et les actions du lab</summary>

| Code et nom NVIDIA | Sens | Action sur le lab |
|---|---|---|
| 13 · Graphics Engine Exception | Erreur d’exécution, souvent liée à l’application | Redémarrez l’application touchée. En cas de récidive sur ce GPU, diagnostiquez la carte une fois libre. |
| 31 · GPU memory page fault | Accès mémoire invalide. L’application, le pilote ou le matériel peuvent être en cause. | Même démarche que pour 13. Comparez avec un autre GPU si disponible. |
| 43 · GPU stopped processing | Traitement interrompu, souvent par une erreur logicielle | Si le code est isolé, surveillez. |
| 45 · Preemptive cleanup | Nettoyage après l’arrêt d’une application | Recherchez le XID précédent et la raison de l’arrêt. |
| 48 · Double Bit ECC Error | Erreur mémoire non corrigée | Suivez la [fiche ECC double](../runbooks/LabGPUEccUncorrectable.md). Videz le nœud puis redémarrez-le ou remplacez-le, y compris si un 63 suit. |
| 63 · GPU memory remapping event | Retrait de pages sur le T4 | Seul, planifiez un redémarrage après avoir vidé le nœud. Après un 48, suivez la fiche ECC double. |
| 64 · GPU memory remapping failure | Échec du retrait | Remplacez le nœud et contactez le support. |
| 79 · GPU has fallen off the bus | Perte de communication sur PCIe | En cas de panne réelle, videz et remplacez le nœud puis contactez le support. |
| 94 · Contained memory error | Erreur limitée à l’application | Redémarrez l’application touchée. |
| 95 · Uncontained memory error | Erreur qui dépasse l’application | Videz le nœud et réinitialisez le GPU avant toute relance. Un redémarrage du nœud peut être nécessaire. |
| 119 / 120 · GSP RPC Timeout / GSP Error | Problème du processeur de contrôle du GPU | Redémarrez le nœud. En cas de récidive, vérifiez la version du pilote. |

Pour un code absent, consultez le [catalogue NVIDIA](https://docs.nvidia.com/deploy/xid-errors/analyzing-xid-catalog.html). Sur une machine virtuelle, la réinitialisation du seul GPU est souvent indisponible. Elle exige des droits d’administration et une carte libre. Les [sources sur le diagnostic](SOURCES.md) détaillent ces limites.

</details>

<details>
<summary>Avant la remise en service, comprendre « Pass », « Fail » et « Skip »</summary>

Les tests matériels DCGM demandent une carte libre. Même sans requête, le moteur vLLM peut réserver la mémoire du GPU. Le 17 novembre, le diagnostic de niveau 3 a donné ces résultats.

| Test | [Modèle chargé](../../results/session-gpu-2026-11-17/dcgm/diag-r3.txt) | [Carte libre](../../results/session-gpu-2026-11-17/dcgm/diag-r3-gpu-libre.txt) |
|---|---|---|
| Mémoire | `Skip`, test ignoré | `Pass`, réussi |
| Puissance ciblée | `Fail`, impossible de réserver 256 Mio | `Pass` |
| `nvbandwidth` | `Skip` | `Skip` |

Un échec d’allocation de mémoire pendant ce test ne suffit pas à diagnostiquer une panne d’alimentation. Un test ignoré reste sans résultat. Carte libre, le [niveau 2](../../results/session-gpu-2026-11-17/dcgm/diag-r2-gpu-libre.txt) a pris 10 s et le niveau 3 a pris 5 min 48 s. Prévoyez une interruption si vous devez libérer l’unique carte.

Après intervention, conservez le rapport, contrôlez à nouveau le tableau 07 puis vérifiez que le modèle répond et que les délais sont revenus au niveau habituel. En cas de défaut persistant, transmettez au support la chronologie, les codes et les diagnostics. Voir [la séance S8](07-resultats-seance.md#8-dcgm-autonome-et-santé).

</details>

## 3. Arbre 2 · Pourquoi le débit est-il bas ?

Le **débit** compte ce que le service traite par seconde. La **latence** mesure le temps que vous attendez. Un service peut terminer beaucoup de requêtes par seconde tout en faisant attendre chaque utilisateur.

Vérifiez d’abord ce que le client a demandé, réellement envoyé et reçu sans erreur. Repérez le modèle, le trajet des requêtes et la période. Sur le [tableau 08](03-dashboards.md#3-dashboard-08---efficacité-et-goulot-du-gpu), commencez par la file de **vLLM**, le moteur qui exécute le modèle.

| Observation | Question suivante | Pourquoi ? |
|---|---|---|
| La file reste vide | Le client envoie-t-il assez de travail ? La passerelle refuse-t-elle des requêtes ? | L’attente peut commencer avant le moteur. Comparez aussi les temps de lecture et de génération du tableau 01. |
| La file grossit et le cache KV approche de sa limite | Le moteur interrompt-il des requêtes pour faire de la place ? | Le cache KV contient le contexte des requêtes en cours. Ces interruptions, appelées **préemptions**, peuvent signaler un manque de place. |
| La file grossit mais les unités de calcul travaillent peu | Le processeur du nœud, la préparation des textes ou les arrivées sont-ils irréguliers ? | Ajouter un GPU risque de laisser le problème intact. |
| La file grossit, le cache a de la place et les unités travaillent beaucoup | À quelle fréquence le GPU accède-t-il à sa mémoire ? Quand l’utilisateur attend-il le plus ? | La vitesse de lecture de la mémoire et la capacité de calcul se vérifient différemment. |

<details>
<summary>Arbre de performance et repères numériques provisoires</summary>

`SM_ACTIVE` suit l’activité des unités de calcul. `DRAM_ACTIVE` mesure la part des cycles pendant lesquels la mémoire transfère des données. Le tableau 08 divise déjà cette valeur par 0,8, le maximum pratique utilisé dans le lab.

```mermaid
flowchart TD
  A["Service trop lent ou débit insuffisant"] --> B{"File vLLM durablement positive ?"}
  B -- non --> C["Vérifier les envois, les refus et les délais par étape"]
  B -- oui --> D{"Cache KV au-dessus de 90 % ou préemptions ?"}
  D -- oui --> E["Vérifier la taille des textes et le nombre de requêtes simultanées"]
  D -- non --> F{"SM_ACTIVE au moins égal à 0,8 ?"}
  F -- non --> G["Vérifier le processeur et les creux de charge"]
  F -- oui --> H{"DRAM_ACTIVE divisé par 0,8 au moins égal à 0,5 ?"}
  H -- oui --> I["Vérifier la piste mémoire avec le temps par token et la concurrence"]
  H -- non --> J["Vérifier la piste calcul avec le temps de lecture et la taille des groupes"]
```

Les seuils d’activité aident à choisir une piste. Dans les [huit essais de classe](01-signaux-du-gpu.md), le rapport `DRAM_ACTIVE ÷ 0,8` va de 0,64 à 0,88 en interactif et de **0,11 à 0,34** pour les lots et les questions accompagnées de documents (RAG). Le [RAG 7B](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/server_window.json) donne `0,0848 ÷ 0,8 = 0,106`. Le multi-tour du 1,5B atteint 0,54. Chaque cas a été mesuré une fois. Le [test S4](07-resultats-seance.md#4-decode-pur-contre-prefill-pur) compare aussi deux trajets et débits différents.

Pour les **alertes** du lab, les conditions par défaut sont précises. Une [file de plus de 4 requêtes](../runbooks/LabRequestsWaiting.md), un [cache KV au-dessus de 90 %](../runbooks/LabKVCacheSaturated.md) ou un [taux de préemptions supérieur à 0,1/s](../runbooks/LabPreemptions.md) doivent chacun persister 5 min pour déclencher leur alerte respective. Le taux de préemptions est lui-même calculé sur 5 min. Un pic ou une moyenne sur tout un essai ne prouve pas cette durée.

</details>

## 4. Les leviers d'optimisation, avec leurs preuves

Décidez du résultat recherché **avant** de changer un réglage. Pour le chat, mesurez le temps jusqu’au premier morceau de réponse, ou *token* (**TTFT**), puis le temps moyen par token suivant (**TPOT**). Pour un lot de requêtes traitées en arrière-plan, comptez les requêtes réussies dans le délai prévu, par seconde. C’est le **débit utile** (*goodput*).

1. Notez le réglage de départ et les chiffres à protéger, dont les erreurs et la qualité des réponses.
2. Choisissez **une seule** modification. Gardez les mêmes textes, le même rythme d’envoi, le même trajet et la même durée. Répétez les mesures pour évaluer la [variation entre essais](../formation/01-mesurer-sans-se-tromper.md).
3. Si les erreurs augmentent ou si les délais se dégradent au-delà de l’objectif, revenez au réglage initial. Conservez aussi les essais défavorables.

<details>
<summary>La mémoire manque ou la génération ralentit</summary>

- **Cache KV presque plein.** Essayez de limiter le nombre de requêtes simultanées (`max-num-seqs`) ou la taille des contextes (`max-model-len`). Vérifiez que les textes prévus restent acceptés et que la file ne s’allonge pas. Augmenter la fraction de mémoire réservée à vLLM (`gpu-memory-utilization`) peut empêcher son démarrage. Sur le même 7B, la capacité annoncée a varié de [113 760 à 130 512 tokens](../services/vllm.md).
- **Lecture fréquente des poids.** La quantification AWQ stocke les nombres du modèle sur quatre bits. Les [poids du 7B](../BASELINE.md) occupent 5,29 Gio. Un [calcul simplifié](01-signaux-du-gpu.md) estime 83 % de la bande passante de référence dans le test de démarrage. Le gain propre à la quantification et la qualité restent à [comparer à modèle identique](../sre/ETAT-DES-LIEUX.md).
- **Plusieurs requêtes à traiter ensemble.** Un groupe (*batch*) peut partager le travail de lecture des poids. Sur le 1,5B, le client compte [284 tokens utiles/s en interactif](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) et [933 en lot](../../results/2026-11-17-small-fp16-batch-class/goodput.json) sur les 300 dernières secondes d’envoi. En lot, la moitié des réponses commencent en environ 39 s ou moins. Les longueurs et les rythmes d’envoi diffèrent. Pour isoler le bénéfice du regroupement, conservez la même charge.

</details>

<details>
<summary>Le texte d’entrée est long ou la file ne se vide plus</summary>

- **Découper la lecture du texte**, appelée *prefill*. Sur le 1,5B, le temps médian par token vaut 19,7 ms en interactif et 203 ms en RAG dans [deux essais séparés](../formation/05-lire-un-gpu.md). Mesurez le trafic interactif seul puis avec les longs textes pour vérifier l’interférence. Si elle existe, essayez de modifier `max-num-batched-tokens` et comparez TTFT et TPOT.
- **Réutiliser le début des textes.** Le cache de préfixes garde le travail commun à plusieurs requêtes. Le [7B](../BASELINE.md) a mis 0,63 s avant le premier token en médiane sur `steady` et 0,14 s sur `shared-prefix`. Pour mesurer l’effet du cache, rejouez le même profil avec et sans cache.
- **Ajouter une copie du modèle**, appelée *réplica*. KEDA ajuste le nombre de copies. Le [deuxième serveur](../BASELINE.md) a été prêt 6 min 51 s après la décision, avec deux nœuds déjà disponibles. Fournir un nœud GPU supplémentaire demande une opération séparée et augmente la facture.
- **Essayer un modèle plus petit.** Le lot a donné [3,707 requêtes conformes/s sur le 1,5B](../../results/2026-11-17-small-fp16-batch-class/goodput.json) et [0,637 sur le 7B](../../results/2026-11-17-baseline-7b-batch-class/goodput.json). Le banc demandait respectivement 7 et 2,5 requêtes/s. Comparez à charge égale et relisez les réponses pour vérifier leur qualité.

</details>

<details>
<summary>Le GPU coûte cher ou consomme trop d’énergie</summary>

- **Temps sans trafic.** Le T4 [au repos](07-resultats-seance.md#3-le-gpu-au-repos) consommait environ 31 W avec le modèle chargé. Le coût horaire indicatif du nœud restait de 0,526 $. Avant une [pause du lab](../guide/06-cycle-de-vie-et-couts.md), vérifiez les usages prévus. La [reprise du service](../formation/03-slo-et-budget-derreur.md) peut être longue. Sur le 1,5B, le modèle était prêt 12 min 1 s après la création du nœud. Un changement de modèle avec image en cache a pris 3 min 34 s dans un autre essai.
- **Charge continue.** Dans [S5](07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge), limiter la puissance à 60 W ou verrouiller la fréquence à 900 MHz a donné respectivement +10 % et +21 % de tokens par joule, avec des débits en baisse de 6,5 % et 8 %. Ces rapports sont **indicatifs**. Le débit et la puissance couvrent des périodes différentes. Répétez avec des intervalles identiques pour les tokens et l’énergie, puis comparez les délais. À nombre de nœuds et durée identiques, réduire la puissance laisse le coût horaire inchangé.

</details>

### Ce que disent les articles de recherche (résumés, non reproduits ici)

<details>
<summary>Pourquoi tester des fréquences différentes ?</summary>

Les [notes bibliographiques du lab](SOURCES.md) résument quatre travaux. **GreenLLM** rapporte jusqu’à 34 % d’énergie économisée en adaptant la fréquence à la phase de calcul, avec moins de 3,5 % de violations supplémentaires des objectifs de service. **VoltanaLLM** souligne qu’une baisse de puissance peut aussi allonger le traitement. **RAPID** étudie la répartition de la puissance entre lecture et génération. **HALO** rapporte 39,4 % d’énergie GPU économisée après calibration. Ces résultats proviennent d’autres environnements. Le lab n’a pas reproduit ces études.

</details>

## 5. À retenir

Quand vous transmettez un diagnostic, séparez **ce que vous avez vu**, **ce que vous supposez** et **comment le vérifier**. Exemple à partir de l’alerte de la section 2.

> Le 17 novembre, le GPU 0 a signalé un XID 79. Une injection de test sur cette carte est documentée à la même heure. L’alerte a bien fonctionné. Le comportement de l’application en cas de perte réelle du GPU reste à tester.

## 6. Exercice (à faire vous-même)

Le 17 novembre, le banc de test demandait **2,5 requêtes par seconde** pour traiter un lot avec le modèle 7B. Une réponse est conforme si elle réussit en **300 s ou moins**. Le lot n’a pas d’objectif sur l’arrivée du premier token.

| Source | Mesures de l’essai |
|---|---|
| [Client, 300 dernières secondes d’envoi](../../results/2026-11-17-baseline-7b-batch-class/goodput.json) | 431 envois retenus, 238 erreurs, 2 réponses terminées trop tard |
| [Serveur, fenêtre estimée de 270 s](../../results/2026-11-17-baseline-7b-batch-class/server_window.json) | 92,8 requêtes en attente en moyenne, cache KV à 99,9 % au maximum, GPU occupé à 100 % en moyenne |

1. Combien de réponses sont conformes ? Quel est le débit utile ?
2. La file et le cache permettent-ils d’affirmer qu’une alerte a été déclenchée ?
3. Que vérifieriez-vous avant de recommander l’achat d’un GPU supplémentaire ?

<details>
<summary>Voir le corrigé et un exemple de compte rendu</summary>

**431 − 238 − 2 = 191** réponses conformes, soit **44,3 %** des envois retenus. Le débit utile vaut **191 ÷ 300 = 0,637 requête/s**. Vous pouvez vérifier les champs `good` et `goodput_req_s`. Les 2,5 requêtes/s représentent la consigne du banc.

La moyenne de la file et le maximum du cache suggèrent une surcharge. Les 270 s du résumé serveur ne couvrent même pas les 5 min exigées par les alertes. Vérifiez les courbes et l’historique des alertes. Examinez aussi les erreurs côté client avant de les attribuer au cache.

> En lot sur le 7B, 191 envois sur 431 respectent le délai. La file et le pic du cache KV suggèrent une pression sur la mémoire de contexte. Je vérifierais les causes des 238 erreurs et les préemptions, puis je comparerais le débit utile à un rythme d’envoi plus faible.

</details>

<details>
<summary>Pour aller plus loin · Cas fictif avec un cache KV à 35 %</summary>

La file reste positive, le cache KV est à 35 %, sans préemption. `SM_ACTIVE = 0,97`, `DRAM_ACTIVE = 0,22`. Une requête sur dix contient un long texte. Quelle hypothèse tester ?

**Corrigé.** `0,22 ÷ 0,8 = 0,275`. L’activité de calcul élevée et l’activité mémoire plus faible orientent vers le calcul. Mesurez la part du prefill et comparez le même trafic interactif avec puis sans les longs textes. Un modèle plus petit risque de dégrader la qualité et un réplica supplémentaire demande du temps et un GPU disponible.

</details>

**Étape suivante** · [Préparer une expérience dans le lab](05-simulations.md) ou [relire les essais archivés](07-resultats-seance.md).
