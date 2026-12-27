# Module 7 · Vérifier la santé du GPU et choisir un réglage

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-7) · [Glossaire](../sre/GLOSSAIRE.md)

**20 min avec les exercices · Hors ligne · Papier et calculatrice**

Vous prenez la relève. Voici deux messages fictifs inspirés des mesures de la carte NVIDIA T4 du lab.

> « Le test de puissance a échoué. Faut-il remplacer la carte ? »
>
> « À 900 MHz, on gagne 21 %. Peut-on garder ce réglage pour le chat ? »

Vous allez examiner deux dossiers de la séance du 17 novembre 2026. Le premier concerne un diagnostic de santé. Le second compare deux réglages essayés **avant** ce diagnostic. Les pièces utiles sont reproduites ici. Vous n’avez aucune commande à exécuter.

Pour la deuxième décision, l’équipe fixe une priorité. **La médiane du délai avant le premier morceau de texte doit rester à une seconde ou moins côté client.** C’est une consigne de l’exercice. Les [objectifs du lab](../sre/SLO.md) utilisent d’autres critères.

## 1. Comprendre ce qui a échoué

**DCGM** est l’outil NVIDIA qui surveille le GPU. Il produit deux types de rapports. Un **diagnostic** indique quels tests ont pu s’exécuter et avec quel résultat. Le **rapport de santé** signale les événements que l’outil a enregistrés au fil du temps.

Ouvrez le [diagnostic de niveau 3 avec le modèle chargé](../../results/session-gpu-2026-11-17/dcgm/diag-r3.txt). Le premier message annonce que l’outil a exécuté le diagnostic. Descendez jusqu’au tableau pour juger chaque test.

| Ligne | Résultat | Ce que cela signifie |
|---|---|---|
| `software` | `Pass` | Les contrôles logiciels ont réussi. |
| `memory` | `Skip` | Le test mémoire a été ignoré. Son résultat reste inconnu. |
| `targeted_power` | `Fail` | Le test de puissance a échoué. Il faut lire le motif juste en dessous. |

Le message `cudaMalloc failed`, suivi de `out of memory`, indique que le test n’a pas pu réserver **268 435 456 octets** de mémoire. Pour lire cette quantité en mébioctets (Mio), divisez par 1 024 deux fois.

1. **268 435 456 ÷ 1 024 = 262 144** kibioctets.
2. **262 144 ÷ 1 024 = 256 Mio**.

Le test avait besoin de 256 Mio supplémentaires alors que le modèle occupait encore la carte. Avant de conclure à un défaut d’alimentation, cherchez le résultat du même test avec la carte libre.

## 2. Exercice 1 · Reconstituer la chronologie d’un incident

Les cinq pièces suivantes sont présentées dans l’ordre des événements. Les heures indiquées sont celles de Paris. Un **XID** est un code d’erreur NVIDIA. En situation réelle, le code 79 signale que la machine a perdu le contact avec la carte.

| Moment | Pièce de l’archive | Résultat à examiner |
|---|---|---|
| Avant la simulation | [Surveillance initiale](../../results/session-gpu-2026-11-17/dcgm/health-check-1.txt) | `Overall Health = Healthy` |
| 18 h 14 min 46 s | [Premier diagnostic, modèle chargé](../../results/session-gpu-2026-11-17/dcgm/diag-r3.txt) | `targeted_power = Fail`, mémoire insuffisante |
| 18 h 20 min 12 s | [Injection de test](../../results/session-gpu-2026-11-17/dcgm/s9-injection.txt) | DCGM accepte une valeur simulée de 79 pour le GPU 0. |
| 18 h 26 min 08 s | [Deuxième diagnostic, carte libre](../../results/session-gpu-2026-11-17/dcgm/diag-r3-gpu-libre.txt) | `targeted_power = Pass`, `memory = Pass`, `nvbandwidth = Skip` |
| Après le deuxième diagnostic | [Surveillance finale](../../results/session-gpu-2026-11-17/dcgm/health-apres-diag-libre.txt) | `Overall Health = Failure`, XID 79 |

### Comment lire deux rapports apparemment contradictoires

```mermaid
flowchart TB
  A["18 h 14 · diagnostic avec modèle chargé"] --> B["Allocation de 256 Mio refusée"]
  B --> C["Le contrôle de puissance signale Fail"]
  I["18 h 20 · injection volontaire de XID 79"] --> F["Le rapport de santé conserve une erreur"]
  D["18 h 26 · nouveau diagnostic sur carte libre"] --> E["Le contrôle de puissance réussit"]
```

Lisez les flèches comme des relations de cause à effet. Le premier programme voulait réserver une zone de mémoire avant sa mesure. Le rapport de santé, lui, conserve un historique d’événements. Notez sur votre feuille quel outil a produit chaque ligne, à quelle heure et dans quel état se trouvait la carte. Pour comparer avec un autre cas, [le pilote du 27 décembre](../../nvidia-devops-labs/labs/S04/README.md) a signalé une erreur pendant sa préparation. Cherchez quelle observation faite après le message permet de juger de ses conséquences.

**À vous.** Rédigez une réponse au premier message avant de déplier le corrigé.

1. Le code 79 peut-il expliquer l’échec du premier test ?
2. Le second diagnostic permet-il d’affirmer que tous les tests ont réussi ? Comment expliquez-vous le rapport final ?
3. Que vérifieriez-vous si la même alerte apparaissait demain sans simulation annoncée ?

<details>
<summary>Corrigé · Distinguer une erreur de test, une simulation et une panne</summary>

1. Le premier test a échoué avant l’injection. Son message indique une impossibilité de réserver de la mémoire. Avec la carte libre, le même test a réussi. Le dossier ne justifie donc pas un remplacement pour défaut d’alimentation.
2. Le second rapport indique sept réussites et **un test ignoré**, `nvbandwidth`. Il ne couvre donc pas tous les contrôles. La surveillance conserve le XID 79 simulé entre les deux diagnostics. La réussite d’un test ponctuel n’efface pas cet événement.
3. En dehors de cet exercice, vérifiez l’identité de la carte, l’heure, la collecte DCGM et la présence du code dans le journal du noyau de la machine. Vérifiez aussi l’existence d’un test planifié. Pour un code 79 réel, suivez la [fiche d’intervention XID](../runbooks/LabGPUXidError.md). Le fait qu’un cas précédent ait été simulé ne suffit jamais à classer une nouvelle alerte.

**Exemple de transmission.** « Le test de puissance a manqué de mémoire pendant que le modèle était chargé. Il a réussi une fois la carte libre. Le rapport final conserve le code 79 du test de surveillance. Je documente les deux événements séparément. »

</details>

<details>
<summary>Enquête facultative · Peut-on dater l’alerte à la seconde près ?</summary>

Le [CSV de Prometheus](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) utilise l’heure UTC, une heure de moins que Paris ce jour-là. Cherchez `2026-11-17T17:20:15Z` puis suivez la colonne `xid_errors`. Elle est vide à 17 h 20 min 15 s, puis vaut 79 à 17 h 20 min 30 s. La température est disponible aux deux instants.

- L’[état DCGM avant le test](../../results/session-gpu-2026-11-17/dcgm/s9-dmon-avant.txt) indique `N/A` et l’[état après](../../results/session-gpu-2026-11-17/dcgm/s9-dmon-apres.txt) indique 79. Une case vide dans le CSV signifie qu’il manque une valeur à cet instant.
- La [règle LabGPUXidError](../../gitops/observability/config/templates/rules.yaml) exige un code positif pendant une minute. La [chronologie de la séance](../gpu/07-resultats-seance.md#9-injection-dun-xid) rapporte une alerte observée active à 17 h 21 min 21 s UTC, soit 69 s après l’injection.
- Le CSV contient un point toutes les 15 s. Sa colonne `alerts_gpu_firing` compte les alertes GPU actives toutes causes confondues. Elle passe à 1 à 17 h 21 min 30 s. Cette colonne seule ne donne ni le nom exact de l’alerte ni l’heure de réception de la notification. Le journal du récepteur est resté local.

Le [diagnostic de niveau 1](../../results/session-gpu-2026-11-17/dcgm/s9-diag-r1-apres.txt) a aussi réussi après l’injection. Il vérifie le logiciel, tandis que le [rapport de santé](../../results/session-gpu-2026-11-17/dcgm/s9-health-apres.txt) conserve l’événement.

</details>

## 3. Comparer deux réglages sous la même charge demandée

Revenons aux essais de performance, réalisés plus tôt. Le banc, le programme qui simule les utilisateurs, envoie les requêtes directement au serveur **vLLM**. Dans les deux essais, le même modèle Qwen 7B tourne sur un seul T4. Le banc vise **1,5 requête par seconde**.

- **A · Référence à 70 W.** La limite de puissance vaut 70 watts. La carte adapte sa fréquence de calcul à la charge.
- **B · Fréquence fixée à 900 MHz.** La limite de puissance reste à 70 W. Cette fois, la fréquence de calcul est imposée. Les mégahertz indiquent la fréquence de travail des unités de calcul.

L’activité du GPU est la même dans les deux relevés, 87,5 %. Peut-on en déduire que les utilisateurs ont vécu la même expérience ?

| Mesure | [A · Serveur en automatique](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json) | [B · Serveur à 900 MHz](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/server_window.json) |
|---|---:|---:|
| Fréquence moyenne, `sm_clock_mhz` | 1 093 MHz | 900 MHz |
| Puissance moyenne, `power_w` | 64,61 W | 49,22 W |
| Température moyenne, `temp_c` | 64,5 °C | 57,5 °C |
| Requêtes en cours en moyenne, `running` | 30 | 85,5 |
| Requêtes en attente en moyenne, `waiting` | 0 | 0,25 |
| Durée du relevé, `window_s` | 120 s | 120 s |

Les deux files semblent presque vides. Pourtant, à 900 MHz, le nombre moyen de requêtes en cours est multiplié par **85,5 ÷ 30 = 2,85**. Une requête déjà admise peut encore prendre du temps à produire son premier token. Pour décider, il faut vérifier le délai du client.

<details>
<summary>Approfondissement · Faut-il s’inquiéter du plafond de puissance ?</summary>

Sur A, `sw_power_cap_part` vaut 1. Le logiciel a limité la fréquence pour respecter la puissance autorisée sur toutes les observations de cette règle. Ce **bridage** est courant en charge. La file moyenne est nulle. Sur B, le même signal vaut 0 et la fréquence est fixée à 900 MHz.

Pour les deux essais, `hw_slowdown_part` vaut 0. Aucun des motifs matériels ou thermiques suivis n’apparaît dans ces observations. La [limite de fonctionnement du T4](../../results/session-gpu-2026-11-17/nvidia-smi/q-par-section.txt) vaut 85 °C. La marge moyenne du cas A vaut donc 85 − 64,5 = **20,5 °C**. Il faudrait la température maximale dans le temps pour connaître la marge la plus faible.

Le [chapitre sur les signaux du GPU](../gpu/01-signaux-du-gpu.md) détaille les codes du pilote. Le [tableau de santé 07](../gpu/03-dashboards.md) rassemble les motifs de ralentissement, les erreurs mémoire et les codes XID. Le tableau 08 sert à comparer la charge et l’efficacité.

</details>

## 4. Exercice 2 · Appliquer la cible du client

Le **TTFT** mesure l’attente avant le premier token, le premier morceau de texte visible. Pour cet exercice, le **p50**, ou médiane, doit rester **inférieur ou égal à 1 s**.

Chaque essai compte 270 requêtes réussies, avec l’échauffement. Imaginez les 270 délais classés du plus court au plus long. Puisque 270 est pair, le résumé du banc prend la moyenne des deux valeurs centrales, aux places 135 et 136.

| TTFT triés, en secondes | [A · Requêtes en automatique](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/requests.csv) | [B · Requêtes à 900 MHz](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/requests.csv) |
|---|---:|---:|
| 135ᵉ délai | 0,791954 | 2,366870 |
| 136ᵉ délai | 0,797265 | 2,370570 |
| Nombre de premiers tokens reçus en 1 s ou moins | 164 | 43 |

Pour A, calculez **(0,791954 + 0,797265) ÷ 2 ≈ 0,795 s**. La valeur respecte la consigne.

1. Calculez la médiane de B. Par combien le délai médian a-t-il été multiplié ?
2. Quelle part des requêtes respecte la limite d’une seconde dans chaque cas ?
3. Que répondrez-vous si l’on vous demande un premier token en une seconde ou moins pour 95 % des requêtes ?

<details>
<summary>Corrigé · Ce que la médiane permet de promettre</summary>

Pour B, **(2,366870 + 2,370570) ÷ 2 ≈ 2,369 s**. L’attente médiane est presque triplée, car **2,369 ÷ 0,795 ≈ 2,98**. Seul A passe le critère de cet exercice.

- A · **164 ÷ 270 ≈ 60,7 %** des requêtes voient le texte commencer en une seconde ou moins.
- B · **43 ÷ 270 ≈ 15,9 %** respectent cette seconde.

Pour atteindre 95 % sur 270 requêtes, il en faudrait au moins 257, puisque 0,95 × 270 = 256,5. Aucun des deux essais ne les atteint. Le choix dépend bien du critère de service fixé au départ.

Dans les résumés client [A](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json) et [B](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/summary_lifecycle_metrics.json), retrouvez `successes`, puis `latency`, `time_to_first_token` et `median`. Le champ `p95` donne environ 2,63 s et 5,02 s. Les champs `vllm_ttft_p50` des relevés serveur correspondent à un autre point de mesure.

</details>

## 5. Exercice 3 · Vérifier les 21 % en autonomie

Le second message parle d’un « gain de 21 % ». À vous de nommer la grandeur qui a changé et de décider si cela suffit pour retenir B.

Un **joule** (J) est une quantité d’énergie. Un **watt** (W) vaut un joule par seconde. Si une carte produit 100 tokens par seconde en consommant 50 W sur la même période, elle produit **100 ÷ 50 = 2 tokens par joule**. Plus cette valeur est élevée, plus la carte produit de texte pour une même quantité d’énergie.

| Donnée à utiliser | [A · Résumé client](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json) | [B · Résumé client](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/summary_lifecycle_metrics.json) |
|---|---:|---:|
| Débit de sortie, `successes.throughput.output_tokens_per_sec` | 177,75 tokens/s | 163,41 tokens/s |
| Durée de l’essai, `benchmark_time_seconds` | 219,20 s | 250,95 s |
| Puissance moyenne du GPU reprise de la section 3 | 64,61 W sur 120 s | 49,22 W sur 120 s |

1. Calculez les deux rapports en tokens/J. Pour trouver la variation relative, divisez le rapport de B par celui de A, retirez 1, puis multipliez par 100.
2. Calculez de la même façon la variation du débit de sortie. Le modèle produit-il davantage de texte par seconde ?
3. Que manque-t-il pour parler d’une économie d’énergie mesurée ? Rédigez votre recommandation en tenant compte du p50 et de cette limite.

<details>
<summary>Indice · Choisir la bonne durée</summary>

Entourez d’abord les deux durées utilisées dans la colonne A. Le débit du client couvre l’essai complet. La puissance provient d’une partie de cet essai seulement. Quelle hypothèse feriez-vous en multipliant 64,61 W par 219,20 s ?

</details>

<details>
<summary>Corrigé · Arbitrer entre le délai et le rendement estimé</summary>

| Calcul | Résultat |
|---|---:|
| Rapport A | 177,75 ÷ 64,61 ≈ **2,75 tokens/J** |
| Rapport B | 163,41 ÷ 49,22 ≈ **3,32 tokens/J** |
| Variation du rapport | (3,32 ÷ 2,75 − 1) × 100 ≈ **+21 %** |
| Variation du débit | (163,41 ÷ 177,75 − 1) × 100 ≈ **−8 %** |

Le rapport indicatif augmente tandis que le débit diminue. Le premier chiffre décrit la quantité de texte par joule estimée. Le second décrit la quantité produite par seconde.

Les moyennes de puissance couvrent 120 s. Les débits incluent l’échauffement et la fin du traitement, sur 219,20 s et 250,95 s. Multiplier la puissance d’une fenêtre par la durée totale supposerait que cette fenêtre représente tout l’essai. Il n’y a eu qu’un passage par réglage. **L’économie réelle d’énergie reste à mesurer.**

Même si le gain de rendement de 21 % se confirmait, il faudrait inverser le rapport pour calculer l’énergie par token. À nombre de tokens identique, la baisse théorique serait alors de **(1 − 1 ÷ 1,21) × 100 ≈ 17 %**.

**Décision possible.** « Je garde la limite de 70 W avec fréquence automatique pour ce chat. Le TTFT médian de 0,795 s respecte la seconde demandée. À 900 MHz, il atteint 2,369 s. Le rapport estimé en tokens/J est meilleur à 900 MHz, mais il faut le vérifier sur des périodes identiques avant de le proposer pour un autre usage. »

</details>

<details>
<summary>Pour aller plus loin · Concevoir une mesure qui tranche</summary>

1. Reprenez le même modèle, le même trajet et les mêmes requêtes dans le même ordre. Les configurations [A](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/config.yaml) et [B](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/config.yaml) fixent le même profil, mais leurs valeurs `base_seed` diffèrent. On ne peut donc pas supposer que les textes synthétiques sont identiques.
2. Séparez l’échauffement, puis mesurez plusieurs fois chaque réglage, dans un ordre alterné. Les essais historiques prévoyaient 30 s d’échauffement et 150 s d’envoi, soit **45 + 225 = 270** requêtes à 1,5 req/s.
3. Choisissez un début et une fin communs aux compteurs de tokens générés et d’énergie. Soustrayez les valeurs initiales des valeurs finales en vérifiant que les compteurs n’ont pas redémarré. L’énergie DCGM est en millijoules. Divisez son augmentation par 1 000 pour obtenir les joules.
4. Rapportez les tokens produits aux joules consommés. Comparez aussi les erreurs, le p50, le p95 et les réponses conformes par seconde. Pour évaluer une facture, le tarif horaire du nœud et sa durée d’utilisation comptent aussi.

La [règle `lab:tokens_per_joule`](../../gitops/observability/config/templates/rules.yaml) combine les deux débits sur cinq minutes. Il faut donc une charge stable assez longue pour que les cinq minutes portent sur un seul réglage. Les [résultats de la séance](../gpu/07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge) détaillent aussi les essais à 60 W, 65 W et 750 MHz.

</details>

<details>
<summary>Défi facultatif · Un réglage à 65 W change-t-il votre décision ?</summary>

Dans le [résumé à 65 W](../../results/2026-11-17-gpu-health-steady-direct-s5-pl65/summary_lifecycle_metrics.json), retrouvez le TTFT médian et le débit des tokens de sortie. Lisez ensuite `power_w` dans le [relevé serveur correspondant](../../results/2026-11-17-gpu-health-steady-direct-s5-pl65/server_window.json). Le critère d’une seconde est-il respecté ? La puissance configurée suffit-elle pour calculer le rendement ?

<details>
<summary>Corrigé · Distinguer une consigne d’une mesure</summary>

La médiane vaut environ **0,970 s**, soit une marge de seulement 30 ms. Le débit atteint 176,65 tokens/s. Pendant les 120 s de mesure, la puissance moyenne observée vaut **68,22 W** malgré la consigne de 65 W. Le rapport indicatif vaut donc 176,65 ÷ 68,22 ≈ **2,59 tokens/J**, contre 2,75 pour A. Cette unique mesure ne justifie pas de préférer le réglage à 65 W. Vérifiez la limite réellement appliquée, les fluctuations de puissance et le choix de la période avant d’interpréter l’écart.

</details>

</details>

## Dans votre carnet

Dans le [carnet de pratique](CARNET.md#module-7), résumez le cas de santé en une phrase en distinguant l’échec du test et le XID simulé. Pour le chat, notez **la cible de p50, les deux médianes et le réglage choisi**. Ajoutez vos deux rapports en tokens/J, les durées comparées et la mesure qui manque pour confirmer le gain.

[Réviser ce module dans l’atelier](atelier.html#module-7) · [Pratiquer sur quatre incidents GPU](../gpu/astreinte.html) · [Suivant · Prendre l’astreinte sur un chat qui ralentit](08-mise-en-situation.md)
