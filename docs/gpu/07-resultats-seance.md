# 07 · Ce que le T4 nous a appris le 17 novembre 2026

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Préparer une expérience](05-simulations.md)

**Les 450 requêtes du dernier palier ont réussi. Seules 33 réponses ont commencé en 5 secondes ou moins et fini en 30 secondes ou moins.** Au [§5](#5-escalier-de-charge), apprenez à compter les réponses qui arrivent à temps. Au [§6](#6-limite-de-puissance-et-verrouillage-dhorloge), utilisez le même critère pour décider si une baisse de puissance vaut le temps d’attente supplémentaire.

Vous pouvez vérifier les résultats **hors ligne**, sans carte graphique ni abonnement Azure. Les numéros S0, S1… désignent les [expériences du chapitre 05](05-simulations.md#2-les-expériences). Toutes les commandes citées ici décrivent la séance passée. Les [fichiers du dépôt](#12-où-sont-les-données) et les [exercices corrigés](#13-exercices-à-faire-vous-même) suffisent pour travailler.

## 1. Ce qui a été fait, et ce qui ne l'a pas été

Nous avons testé **une carte T4** avec un modèle de langage d’environ 7 milliards de paramètres. Un programme, le **banc de charge**, envoie des questions au modèle et mesure le délai de réponse. Un second système, **Prometheus**, enregistre régulièrement ce qui se passe sur la machine. Ces deux points de vue se complètent.

| Ce que vous voulez comprendre | Expérience | Résultat |
|---|---|---|
| Les limites inscrites dans le pilote | S0 | [§2 · Température, puissance et fréquence](#2-les-vraies-limites-du-t4-confirmées) |
| La consommation sans requêtes | S1 | [§3 · Modèle chargé ou carte au repos profond](#3-le-gpu-au-repos) |
| La lecture de la question et la génération de texte | S4 | [§4 · Deux profils de requêtes](#4-decode-pur-contre-prefill-pur) |
| Les délais quand le trafic augmente | S2 | [§5 · Trois paliers de trafic](#5-escalier-de-charge) |
| Le coût d’une réduction de puissance en temps d’attente | S5 | [§6 · Quatre réglages comparés à la référence](#6-limite-de-puissance-et-verrouillage-dhorloge) |
| L’arrivée d’une alerte quand la carte reste inutilisée | S7 | [§7 · Alerte d’inactivité](#7-gpu-alloué-mais-inactif) |
| L’effet d’un modèle chargé sur un test de santé | S8 | [§8 · Diagnostics NVIDIA](#8-dcgm-autonome-et-santé) |
| La différence entre une erreur simulée et une panne | S9 | [§9 · Alerte XID](#9-injection-dun-xid) |

**Ce qui reste inconnu.** La séance n’a couvert ni 40 minutes de charge constante (S3), ni la comparaison de deux T4 (S6). Nous avons testé deux fréquences fixes sur les cinq envisagées. Chaque réglage n’a fait l’objet que d’un essai.

<details>
<summary>Matériel, versions et chemin suivi par les requêtes</summary>

Le service fonctionnait sur AKS 1.34, le service Kubernetes d’Azure. La machine `Standard_NC4as_T4_v3` disposait d’un T4 et de quatre processeurs virtuels. Le pilote 580.95.05 affichait CUDA 13.0. Le lab utilisait GPU Operator v26.7.2 et `dcgm-exporter` 4.6.1-4.8.4.

Le moteur **vLLM** v0.32.0 exécutait `Qwen2.5-7B-Instruct-AWQ`. AWQ réduit la place nécessaire pour stocker les poids du modèle. Le [scénario gpu-health](../../gitops/scenarios/gpu-health.yaml) activait `--enable-mfu-metrics` pour obtenir des estimations d’utilisation du calcul et de la mémoire.

En S2, en S5 et pour le décodage de S4, le banc envoyait ses requêtes directement à vLLM. Pour la lecture de textes longs en S4, il passait par **LiteLLM**, une passerelle intermédiaire. Les champs `target` de `meta.json` et `base_url` de `config.yaml` permettent de vérifier chaque chemin. Une [panne d’Istio](#11-ce-qui-a-mal-tourné-et-ce-quon-en-retient) a rendu une partie de la chaîne indisponible pendant la séance.

</details>

## 2. Les vraies limites du T4 (confirmées)

Le [rapport du pilote NVIDIA](../../results/gpu-2026-11-17-statique/nvidia-driver-daemonset-nssxp-nvidia-smi-q.txt) donne les limites de **cette carte**. Dans le fichier, cherchez les libellés de la première colonne.

| Libellé de `nvidia-smi -q` | Valeur | Comment l’utiliser |
|---|---|---|
| `GPU Max Operating Temp` | **85 °C** | Soustrayez la température mesurée pour calculer la marge de fonctionnement. |
| `GPU Slowdown Temp` et `GPU Shutdown Temp` | **93 °C** et **96 °C** | Ce sont les seuils de ralentissement matériel et d’arrêt. Il faut intervenir bien avant de les atteindre. |
| `Default Power Limit`, `Min Power Limit`, `Max Power Limit` | **70 W** par défaut, plage **60 à 70 W** | La carte ajuste sa fréquence pour respecter la limite. Un relevé ponctuel peut dépasser la consigne. |
| `Max Clocks` puis `SM` | **1 590 MHz** | L’horloge indique la fréquence des unités de calcul. Sa valeur maximale sert de repère. Elle varie avec le travail demandé. |

**Exemple.** À 68 °C, la marge vaut **85 − 68 = 17 °C**. Pour savoir si la carte continue de chauffer, il faut suivre la courbe au fil du temps.

<details>
<summary>Fréquences disponibles, mémoire et erreurs corrigées</summary>

Les [relevés détaillés](../../results/session-gpu-2026-11-17/nvidia-smi/) confirment les valeurs d’abord repérées sur un forum NVIDIA. Les [sources](SOURCES.md) distinguent ces observations de la fiche produit.

- **Horloges.** Le maximum annoncé pour le calcul correspond aussi à `Max Customer Boost`. Avec la mémoire à 5 001 MHz (environ 5 000 MHz en usage), la carte liste 87 fréquences de calcul de 1 590 à 300 MHz, par pas de 15 MHz. Les 900 et 750 MHz du §6 en font partie. Avec la mémoire à 405 MHz, elle liste 24 fréquences de 645 à 300 MHz. L’horloge graphique d’application est de 585 MHz.
- **Mémoire.** Kubernetes indique 15 360 Mio et le démarrage de vLLM a été relevé à 14,56 Gio libres. Un Gio vaut 1 024 Mio. Réserver un seizième de 16 384 Mio pour la correction d’erreurs donnerait 15 360 Mio. Cette égalité à elle seule n’explique pas toute la mémoire utilisée au démarrage.
- **Correction d’erreurs (ECC).** Elle était active. Les compteurs d’erreurs corrigées et non corrigées étaient à zéro, en mémoire SRAM comme en DRAM. Aucune page de mémoire n’était retirée ni en attente de retrait.
- **Autres champs.** La persistance était activée. La température mémoire, `T.Limit`, le remappage de lignes et le découpage matériel MIG étaient indisponibles. L’affinité indiquait les processeurs 0 à 3 et le domaine mémoire NUMA 0. Le GPU était seul.
- **Bridage.** Au relevé statique, aucune raison de ralentissement n’était active et les compteurs correspondants étaient à zéro.

</details>

## 3. Le GPU au repos

Même sans question à traiter, le modèle reste chargé et conserve de la mémoire sur la carte. Dans les [600 relevés du pilote](../../results/gpu-2026-11-17-repos/nvidia-driver-daemonset-nssxp-dmon.txt), **l’activité de calcul reste à 0 % et la puissance à 31 W**. La fréquence de calcul vaut 585 MHz, celle de la mémoire 5 000 MHz. La température varie de 46 à 47 °C.

Les **12 585 Mio** occupés incluent notamment le modèle et la mémoire réservée pour les requêtes. Les colonnes `pviol` et `tviol` restent à zéro. Les transferts sur le lien PCIe atteignent 10 Mo/s en réception et 11 Mo/s en émission. Le pilote visait un relevé par seconde. Entre le premier et le dernier point, il s’est écoulé 10 min 38 s.

**Que coûte le repos ?** Au tarif indicatif de la séance, un nœud GPU allumé coûtait 0,526 $ par heure, hors nœud système. Le [premier exercice du chapitre 05](05-simulations.md#1-ce-que-la-séance-doit-prouver) vous fait calculer l’énergie consommée sur dix minutes.

<details>
<summary>Pourquoi le signal de repos peut valoir zéro</summary>

Le **masque de bridage** est un nombre qui code les raisons pour lesquelles le GPU limite sa fréquence. Plusieurs raisons peuvent se cumuler. Voici les **460 valeurs disponibles sur l’ensemble de la séance** dans la colonne `throttle_mask` du [CSV Prometheus](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv). Le fichier a un pas de 15 s et une interruption entre deux périodes de fonctionnement.

| Masque | Relevés | Puissance moyenne | Fréquence moyenne | Interprétation |
|---|---|---|---|---|
| `0` | 263 | 33,1 W | 632 MHz | Aucune raison active. Observé au repos avec le modèle chargé, mais aussi en plein travail à fréquence fixe. |
| `1` (`GpuIdle`) | 18 | 16,4 W | 300 MHz | Fréquence très basse, typique du repos profond. |
| `4` (`0x4`) | 179 | 66,5 W | 1 037 MHz | La carte limite sa fréquence pour tenir son plafond de puissance. |

Pour 17 des 18 valeurs à 300 MHz, la mémoire utilisée vaut zéro. À 17 h 26 min 15 s UTC, `fb_used_mib` indique toutefois 13 190 Mio. Il faut donc vérifier la mémoire et les processus avant de déclarer la carte libre.

Aucun échantillon ne signale de ralentissement matériel (`0x8`), thermique (`0x20`, `0x40`) ou de frein de puissance (`0x80`). Décodez chaque relevé avant de faire une moyenne. Dans la [fenêtre à 1,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json), `throttle_mask_max` vaut 3,5. C’est une moyenne de maxima instantanés. Pour la part des observations avec plafond logiciel, lisez `sw_power_cap_part`, calculée à partir de la règle `lab:gpu_throttle_sw_power_cap`.

</details>

## 4. Decode pur contre prefill pur

Quand vous posez une question, le modèle doit d’abord traiter le texte d’entrée (**prefill**). Il génère ensuite la réponse, fragment par fragment (**décodage**). Un fragment de texte s’appelle un **token**. Pour accentuer chaque phase, nous avons testé deux profils.

| Profil | Taille de la question | Réponse demandée | Trafic demandé et chemin |
|---|---|---|---|
| [Décodage dominant](../../results/2026-11-17-gpu-health-decode-only-direct-s4/meta.json) | 16 à 64 tokens | 384 à 512 tokens | 0,3 requête par seconde, directement à vLLM |
| [Lecture dominante](../../results/2026-11-17-gpu-health-prefill-only-s4/meta.json) | 1 500 à 3 000 tokens | 1 à 4 tokens | 0,1 requête par seconde via LiteLLM |

**Regardez d’abord l’activité de la mémoire** (`DRAM_ACTIVE`). Sa valeur moyenne atteint 0,6165 lors du décodage et 0,0483 lors de la lecture, soit un rapport de 12,8. Dans le premier essai, la carte était aussi active 94 % du temps contre 33 % dans le second. Le trafic et le chemin ont changé. On ne peut donc pas attribuer toute la différence à la phase de calcul.

![Decode pur et prefill pur : SM_ACTIVE, TENSOR, DRAM_ACTIVE, puissance, horloge, plafond de puissance](img/prefill-contre-decode.svg)

<details>
<summary>Lire les valeurs du graphique et vérifier l’estimation de bande passante</summary>

Les valeurs GPU sont des moyennes sur **270 s**, creux compris. Le banc prévoyait 60 s d’échauffement puis 300 s d’envoi. Les délais et débits client couvrent l’essai complet. Une médiane partage les résultats en deux moitiés. Par exemple, pour une médiane de 2,9 s, la moitié des requêtes environ a reçu son premier token en 2,9 s ou moins.

| Signal | Décodage dominant | Lecture dominante |
|---|---|---|
| `GPU_UTIL` | 94 % | 33 % |
| Activité des unités de calcul (`SM_ACTIVE`) | **0,87** | 0,28 |
| Activité des unités spécialisées (`TENSOR_ACTIVE`) | 0,22 | 0,07 |
| `DRAM_ACTIVE` | **0,62** (0,77 une fois divisé par 0,8) | 0,05 |
| Puissance | 66,0 W | 42,2 W |
| Horloge SM | 1 024 MHz | 818 MHz |
| Température | 65 °C | 55 °C |
| Part des observations avec plafond logiciel actif | **100 %** | 33 % |
| Temps par token (médiane) | 25,9 ms | 387 ms |
| Premier token (médiane) | 0,11 s | 2,9 s |
| Débit de sortie | 119,7 tokens/s | 0,25 token/s |
| Énergie estimée par requête (`lab:gpu_energy_per_request_joules`) | 330 J | 618 J |

Les réponses d’un à quatre tokens donnent peu d’intervalles pour estimer le temps par token. 618 J et 330 J sont aussi à interpréter avec précaution. La [règle](../../gitops/observability/config/templates/rules.yaml) divise les watts du moment par le débit de succès lissé sur cinq minutes. Elle inclut les périodes entre les requêtes et dépend du trafic précédent.

Le **MBU** estime la part de la bande passante mémoire utilisée. Dans le [relevé du décodage](../../results/2026-11-17-gpu-health-decode-only-direct-s4/server_window.json), `mbu` vaut **0,1039**. Pour vérifier l’ordre de grandeur, supposons que le modèle lise 5,69 Go de poids toutes les 25,9 ms.

1. `5,69 ÷ 0,0259 ≈ 220 Go/s`.
2. Avec la [référence de 320 Go/s du lab](SOURCES.md), cela donne `220 ÷ 320 ≈ 0,69`. La fiche NVIDIA de 2019 indique 300 Go/s, ce qui donnerait environ 0,73.
3. Le rapport `0,6165 ÷ 0,8 ≈ 0,77` compare l’activité mémoire à un repère pratique de 0,8. Il compte des cycles actifs et ne mesure pas directement les octets lus.

Le calcul simplifié ignore le cache des requêtes et la réutilisation des poids entre plusieurs réponses. L’écart d’environ un facteur sept avec le MBU de vLLM reste inexpliqué. Vérifiez aussi l’activité de la mémoire, le temps par token et le nombre de requêtes en cours.

</details>

## 5. Escalier de charge

Imaginez que de plus en plus de personnes écrivent au même service. Le banc augmente le nombre de requêtes envoyées par seconde (**req/s**) en trois essais séparés. Le modèle, la carte et le profil [steady](../../gitops/bench/profiles/steady.yaml) restent les mêmes. Le banc s’adresse directement à vLLM.

**Quel débit reste utile pour un chat ?** Prenons les [deux délais du lab pour une conversation](../../gitops/observability/config/values.yaml). Comptez une réponse si elle réussit, si le premier token arrive en **5 s au plus** et si elle se termine en **30 s au plus**. Les deux chronomètres démarrent à l’envoi de la question.

Les chiffres du banc couvrent **l’essai complet**, échauffement inclus. La médiane décrit la requête du milieu une fois les délais triés. Le p95 indique le délai que respectent environ 95 % des requêtes.

| Débit demandé | 0,5 req/s | 1,5 req/s | 2,5 req/s |
|---|---|---|---|
| Réponses réussies | 90 / 90 | 270 / 270 | 450 / 450 |
| **Réponses dans les deux délais** | **90 / 90** | **212 / 270** | **33 / 450** |
| Réponses dans les délais par seconde | 0,44 | 0,97 | **0,10** |
| Délai médian avant le premier token | 0,56 s | 0,79 s | **8,65 s** |
| Délai avant le premier token au p95 | 0,88 s | 2,63 s | **81,96 s** |
| Requêtes ayant attendu plus d’une minute avant le premier token | 0 / 90 | 0 / 270 | **68 / 450** |
| Temps médian par token | 31 ms | 120 ms | **654 ms** |
| Débit de sortie total | 61,7 tokens/s | 177,7 tokens/s | **210,6 tokens/s** |
| Réponses terminées par seconde | 0,44 | 1,23 | 1,37 |

À **1,5 req/s**, toutes les réponses commencent à temps, mais 58 finissent trop tard. À **2,5 req/s**, le GPU produit davantage de texte par seconde. Pourtant, le débit de réponses dans les délais, appelé **débit utile**, tombe de 0,97 à 0,10 par seconde.

<details>
<summary>Vérifier le calcul dans un tableur, sans lancer le lab</summary>

Ouvrez le [CSV à 2,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/requests.csv) avec la virgule comme séparateur de colonnes et le point comme séparateur décimal. Les temps sont en secondes.

1. Ajoutez une colonne de durée totale avec `end − start` (formule `=B2-A2` à recopier vers le bas). Conservez les lignes avec `error = 0`. Il en reste 450.
2. Filtrez sur `ttft ≤ 5`, le temps avant le premier token. Il reste 145 lignes.
3. Gardez les durées totales de 30 s au plus. **33 lignes** passent les deux filtres de délai. En appliquant seulement le critère de durée totale, vous en auriez compté 35.
4. Divisez par la durée du [résumé du banc](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/summary_lifecycle_metrics.json). Vous obtenez `33 ÷ 328,54 ≈ 0,10` réponse dans les délais par seconde.

Refaites le calcul [à 1,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/requests.csv) puis [à 0,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r0.5/requests.csv). Les essais durent respectivement 219,20 s et 205,87 s.

</details>

**Que se passe-t-il dans le moteur ?** Les mesures serveur portent sur **120 s** par essai. La file regroupe les requêtes qui attendent leur tour. Le **cache KV** conserve les calculs intermédiaires nécessaires pour poursuivre les réponses en cours.

| Débit demandé | 0,5 req/s | 1,5 req/s | 2,5 req/s |
|---|---|---|---|
| Requêtes en attente en moyenne dans le résumé Prometheus | 0 | 0 | **38,1** |
| Requêtes en cours en moyenne | 2,25 | 30 | 143,25 |
| Pic d’occupation du cache KV | 3,6 % | 27,3 % | **99,6 %** |

À 1,5 req/s, la file est vide aux instants observés. Le moteur sert déjà 30 requêtes en moyenne et certaines réponses prennent plus de 30 s. À 2,5 req/s, la file et le pic d’occupation du cache suggèrent une saturation. Le pic ne dit pas combien de temps le cache est resté presque plein.

**Décision pour ce chat.** Si vous cherchez à servir davantage de questions dans les deux délais, retenez 1,5 req/s comme point de comparaison. Si vous visez 95 % de réponses terminées en 30 s, même ce palier échoue sur l’échantillon. Testez alors entre 0,5 et 1,5 req/s. Ces essais courts et directs servent à comparer les réglages. Les [objectifs du service](../sre/SLO.md) suivent séparément les deux délais sur 30 jours via LiteLLM.

![Escalier de charge : tokens par seconde, temps par token, puissance, horloge, activités, part du temps au plafond de puissance](img/escalier-gpu.svg)

<details>
<summary>Retrouver les 450 requêtes et les 1,37 req/s du dernier palier</summary>

Le [fichier de configuration](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/config.yaml) prévoit 30 s d’échauffement puis 150 s d’envoi à 2,5 req/s. Le banc compte [75 requêtes pendant l’échauffement](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/stage_0_lifecycle_metrics.json) puis [375 pendant la mesure](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/stage_1_lifecycle_metrics.json). Après le dernier envoi, il faut encore attendre les réponses.

- Dans le [résumé global du banc](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/summary_lifecycle_metrics.json), retrouvez `successes.count` et `benchmark_time_seconds`. Les 450 requêtes réussissent en 328,54 s. Le débit global vaut donc **450 ÷ 328,54 ≈ 1,37 req/s**.
- La différence `328,54 − 180` inclut aussi l’intervalle entre les deux phases. Pour mesurer le temps entre le dernier envoi et la dernière réponse, utilisez les maxima des deux colonnes du CSV, car les lignes ne sont pas triées par heure d’envoi. On trouve `max(end) − max(start) = 5 343,71 − 5 233,95 ≈ 109,76 s`.
- Pour les délais, cherchez `successes.latency.time_to_first_token.median` et `time_per_output_token.median`. Les valeurs sont en secondes. Multipliez par 1 000 pour lire des millisecondes.
- Dans la [fenêtre serveur](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/server_window.json), retrouvez `waiting`, `running` et `kv_usage`. Le [script](../../tests/run_window.py) prend 120 s et termine 15 s avant l’heure de `meta.json`, écrit après le travail du banc. Cette fenêtre couvre une partie de la fin de traitement. Elle ne reconstitue pas les seules 150 s d’envoi.

</details>

<details>
<summary>Activité, puissance et énergie aux trois paliers</summary>

| Débit demandé | 0,5 req/s | 1,5 req/s | 2,5 req/s |
|---|---|---|---|
| `GPU_UTIL` | 86 % | 88 % | 100 % |
| `SM_ACTIVE` | 0,70 | 0,84 | 0,97 |
| `TENSOR_ACTIVE` | 0,19 | 0,29 | 0,32 |
| `DRAM_ACTIVE` | 0,44 | 0,28 | 0,28 |
| Puissance | 59,9 W | 64,6 W | 68,8 W |
| Horloge SM | 1 012,5 MHz | 1 093 MHz | 1 181 MHz |
| Température | 63,25 °C | 64,5 °C | 67,25 °C |
| Part des observations avec plafond logiciel actif | 75 % | **100 %** | 100 % |
| Énergie estimée par requête (règle lissée) | 220 J | 106 J | 79 J |
| **Tokens de sortie par joule, indicatifs** | 1,03 | 2,75 | **3,06** |

La règle de plafond logiciel donne **75 %** au premier palier et **100 %** au deuxième, alors que la file moyenne est encore nulle. Ce seul indicateur ne permet pas de diagnostiquer une saturation. Les règles sont évaluées à leur propre rythme. Dans le [CSV Prometheus](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv), de 16 h 37 min 15 s à 16 h 39 UTC, `lab_sw_power_cap` vaut 1 sur les huit lignes, tandis que le masque brut `throttle_mask` vaut 4 sur sept lignes puis 0 sur la dernière.

En divisant le débit de sortie par la puissance moyenne, comme dans la [figure du §6](../../tests/gen_gpu_session_charts.py), on passe de 1,03 à 3,06 tokens par joule. Les 31 W consommés même au repos pourraient expliquer une partie de cet écart. **Le débit et les watts couvrent des périodes différentes.** Les rapports restent indicatifs pour cet escalier et pour le §6.

</details>

**Contre-épreuve pour l’entretien.** Le [rejeu des huit points de file](../../labs/06-inference/README.md) donne 31,875 demandes en moyenne sur la trace CSV du dernier palier. Le résumé Prometheus utilisé dans ce tableau affiche 38,125. Les relevés CSV montrent la file en train de se vider. Avant de conclure sur sa tendance, comparez la cadence, l’agrégation et la période de chaque source.

## 6. Limite de puissance et verrouillage d'horloge

Peut-on dépenser moins d’énergie sans trop faire attendre les utilisateurs ? La **puissance** indique à quel rythme la carte consomme de l’énergie. Une carte moins gourmande en watts peut avoir besoin de plus de temps pour finir le travail.

Chaque essai demande **1,5 req/s** et compte **270 réponses réussies**. Les trois premières lignes font varier la limite de puissance en watts (W) et la carte ajuste sa fréquence. Les deux dernières fixent la fréquence de calcul en mégahertz (MHz) avec une limite de 70 W. La dernière colonne reprend les deux délais du §5.

| Réglage | Débit de sortie | Puissance moyenne | Tokens/J indicatifs | Premier token, médiane | Dans les deux délais |
|---|---|---|---|---|---|
| [70 W, par défaut](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/requests.csv) | 177,7 tokens/s | 64,6 W | 2,75 | 0,8 s | **212 / 270** |
| [65 W](../../results/2026-11-17-gpu-health-steady-direct-s5-pl65/requests.csv) | 176,7 tokens/s | 68,2 W | 2,59 | 1,0 s | 182 / 270 |
| [60 W](../../results/2026-11-17-gpu-health-steady-direct-s5-pl60/requests.csv) | 166,2 tokens/s | 54,9 W | 3,03 | 1,4 s | 130 / 270 |
| [900 MHz fixes](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/requests.csv) | 163,4 tokens/s | 49,2 W | **3,32** | **2,4 s** | **79 / 270** |
| [750 MHz fixes](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc750/requests.csv) | 132,6 tokens/s | 47,1 W | 2,81 | 5,0 s | 48 / 270 |

**Pour le chat, gardez le réglage par défaut comme référence.** À 900 MHz, 256 réponses commencent en 5 s ou moins, mais seulement 79 respectent aussi la limite de 30 s. La durée médiane d’une réponse complète passe de **15,1 s à 54,6 s**. Pour un travail qui peut attendre, 900 MHz mérite un nouvel essai avec une mesure complète de l’énergie. Le [tarif horaire de la machine](../guide/06-cycle-de-vie-et-couts.md) reste le même.

![Limite de puissance et horloge verrouillée : débit, puissance, tokens par joule, premier token](img/puissance-horloge-s5.svg)

**Comment lire le gain annoncé de 21 % ?** Un watt vaut un joule par seconde. Diviser des tokens par seconde par des watts donne des tokens par joule. À 900 MHz, `163,4 ÷ 49,2 ≈ 3,32`. Avec la fréquence automatique, `177,7 ÷ 64,6 ≈ 2,75`. Le premier rapport dépasse le second d’environ 21 %.

**Ce calcul ne démontre pas une économie d’énergie de 21 %.** Chaque moyenne de puissance porte sur 120 s. Le débit couvre l’essai entier, échauffement inclus. Le banc compte 38 962 tokens de sortie en [219,20 s par défaut](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json) et 41 008 en [250,95 s à 900 MHz](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/summary_lifecycle_metrics.json). Le nombre de requêtes est identique, la quantité de texte varie.

<details>
<summary>Effets sur le moteur et vérification des réglages</summary>

| Réglage | Fréquence moyenne | Temps médian par token | Requêtes en cours / en attente, en moyenne | Cache KV maximal | Plafond logiciel actif |
|---|---|---|---|---|---|
| 70 W | 1 093 MHz | 120 ms | 30 / 0 | 27 % | 100 % |
| 65 W | 1 088 MHz | 164 ms | 39,9 / 0 | 33 % | 100 % |
| 60 W | 1 020 MHz | 234 ms | 59 / 0 | 42 % | 100 % |
| 900 MHz | 900 MHz | 372 ms | 85,5 / 0,25 | 66 % | 0 % |
| 750 MHz | 750 MHz | 549 ms | 102 / 1,75 | 84 % | 0 % |

Les requêtes en cours ont déjà été admises par le moteur. À 900 MHz, le ralentissement est donc perceptible même avec **seulement 0,25 requête en attente** en moyenne. La puissance mesurée baisse de 24 %. À 750 MHz, le débit baisse de 25 % par rapport à la référence. À 60 W, la baisse de débit est de 6,5 % pour une hausse indicative du rapport tokens/J de 10 %. Les effets à faible trafic restent à mesurer.

Le pilote de la machine Azure a accepté `nvidia-smi -pl 60`, `-pl 65`, `-lgc 900,900` et `-lgc 750,750`. La mémoire est restée à 5 000 MHz. La séance a rétabli les réglages d’origine avec `-pl 70` et `-rgc`. Sous horloge fixe, le plafond est resté configuré à 70 W et le bit `0x4` était absent sur les deux fenêtres. Pour contrôler le verrouillage, comparez la fréquence réelle `DCGM_FI_DEV_SM_CLOCK` à la consigne.

**Pourquoi lire 68,2 W avec une consigne de 65 W ?** La moyenne porte sur huit relevés ponctuels. Pour vérifier l’ordre de grandeur sur deux minutes, ouvrez le [CSV Prometheus](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) et lisez le compteur d’énergie `energy_mj_total` à 16 h 55 puis à 16 h 57 UTC. La consigne `power_limit_w` vaut 65 W. Le calcul donne `(139 927 737 − 132 154 240) ÷ 1 000 ÷ 120 ≈ 64,8 W`. Ces deux minutes sont légèrement décalées par rapport à la fenêtre du tableau. Les relevés ponctuels seuls ne permettent pas de conclure à un mauvais réglage.

À 60 W, le [relevé du pilote](../../results/gpu-2026-11-17-charge2/nvidia-driver-daemonset-6vwj6-dmon.txt) contient des points à 74 W. Le compteur `power_violation` passe de 0 à 60 355 136 à 16 h 48 UTC et à 81 011 616 à 17 h 26 min 30 s. L’[hypothèse des nanosecondes](SOURCES.md) donnerait environ 60 ms pour le premier incrément. Ce compteur peut rester stable pendant que le bit `0x4` est actif.

</details>

<details>
<summary>Comment confirmer une amélioration du rendement</summary>

Rejouez les mêmes demandes après échauffement, plusieurs fois, en variant l’ordre des réglages. Sur **les mêmes bornes de temps**, divisez l’augmentation du nombre de tokens générés par l’énergie consommée en joules. Le compteur d’énergie DCGM est en millijoules, il faut donc diviser sa variation par 1 000. Écartez une fenêtre où un compteur a redémarré.

La [règle `lab:tokens_per_joule`](../../gitops/observability/config/templates/rules.yaml) emploie deux taux sur cinq minutes. Choisissez un intervalle stable assez long pour exclure le réglage précédent. Contrôlez aussi les erreurs, les délais et le débit des requêtes qui respectent vos objectifs de service. Les économies allant jusqu’à 34 % rapportées par [GreenLLM](SOURCES.md) concernent d’autres conditions de test.

</details>

## 7. GPU alloué mais inactif

Un GPU peut rester réservé au modèle alors que personne ne l’utilise. Le lab signale ce risque de dépense avec l’alerte `LabGPUIdleCost`. Dans le scénario de la séance, **l’activité GPU moyenne des cinq dernières minutes doit rester sous 1 % pendant cinq minutes**. Par défaut, les deux durées sont de 30 minutes. La [règle](../../gitops/observability/config/templates/rules.yaml) lit l’activité directement, sans vérifier l’allocation au modèle.

Prometheus évalue la règle. Alertmanager regroupe et transmet les alertes, puis un récepteur du lab enregistre les messages. Voici les états relevés en direct le **17 novembre, en UTC**.

| Heure | Observation |
|---|---|
| 13:58:30 | Premier `pending` observé. La condition est détectée. |
| 14:11:30 | Premier `firing` observé. L’alerte se déclenche. |
| 14:16:30 | Résolution relevée en séance au retour du trafic. Dans le CSV, le nombre d’alertes GPU actives revient à zéro à 14:17:00. |
| 16:21:30 | Deuxième épisode après le redémarrage du cluster. |

**Les 13 minutes entre les deux premiers horaires ne mesurent pas la livraison du message.** Une série `pending` s’est interrompue à 14 h 03. Il faudrait suivre chaque série avec ses propres étiquettes pour expliquer la durée exacte. Le [CSV](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) regroupe les alertes actives sans détailler leur nom ni leur état `pending`.

Le journal local du récepteur confirme la réception du second épisode, avec `firing` (`startsAt 16:21:18Z`) puis `resolved` (`endsAt 16:22:48Z`). Ces champs décrivent l’alerte. L’heure de réception reste inconnue. Le fichier `cluster/alert-sink.log` est absent de Git et le journal du premier épisode a disparu à l’arrêt du cluster.

Les alertes de GPU absent (`LabGPUMissing`) et de faible activité avec une file (`LabGPULowUtilWithQueue`) sont brièvement passées en `pending`. Aucun déclenchement dû à une panne matérielle réelle n’a été relevé.

## 8. DCGM autonome et santé

**DCGM** est l’outil NVIDIA de surveillance du GPU. Sa commande `dcgmi health` signale des problèmes observés au fil du temps. La commande `dcgmi diag` exécute des tests à un instant donné. Cette différence est essentielle pour lire les rapports.

| État de la carte | Diagnostic de niveau 2 | Diagnostic de niveau 3 |
|---|---|---|
| Modèle chargé | [Mémoire ignorée](../../results/session-gpu-2026-11-17/dcgm/diag-r2.txt), 6,7 s relevées en séance | [Test de puissance en échec](../../results/session-gpu-2026-11-17/dcgm/diag-r3.txt), 223 s |
| Modèle arrêté | [Trois tests réussis](../../results/session-gpu-2026-11-17/dcgm/diag-r2-gpu-libre.txt), 10 s | [Sept tests réussis et un ignoré](../../results/session-gpu-2026-11-17/dcgm/diag-r3-gpu-libre.txt), 348 s |

**Pourquoi l’échec a-t-il disparu ?** Le test `targeted_power` devait réserver 256 Mio et manquait de mémoire. Après l’arrêt du modèle, il a réussi, tout comme le test `memory`. La mention `Skip` du test `nvbandwidth` signifie qu’il n’a pas été exécuté. Le [chapitre 05](05-simulations.md#1-ce-que-la-séance-doit-prouver) vous aide à retrouver ces messages.

**Attention à l’ordre des événements.** La surveillance indiquait [Healthy avant la simulation](../../results/session-gpu-2026-11-17/dcgm/health-check-1.txt). L’équipe a ensuite simulé l’erreur du §9, puis répété les diagnostics avec le GPU libre. Le [rapport de santé final](../../results/session-gpu-2026-11-17/dcgm/health-apres-diag-libre.txt) indique toujours `Failure`. La réussite des tests ponctuels n’efface pas l’historique.

<details>
<summary>Installation, commandes et activité du GPU pendant les diagnostics</summary>

L’exporteur publie les mesures pour Prometheus. Son image n’incluait ni interpréteur de commandes ni `dcgmi`. La [configuration du GPU Operator](../../gitops/platform/gpu-operator/values.yaml) active donc un moteur DCGM autonome dans le pod `nvidia-dcgm` (image `dcgm:4.6.1-1-ubuntu24.04`, port 5555). L’exporteur le rejoint via `DCGM_REMOTE_HOSTENGINE_INFO=nvidia-dcgm:5555`. Les composants ont été prêts en environ deux minutes après deux redémarrages de l’exporteur ([D-42](../DECISIONS.md)).

Les [rapports DCGM](../../results/session-gpu-2026-11-17/dcgm/) contiennent les contrôles suivants.

| Commande | Observation | Durée |
|---|---|---|
| `dcgmi --version` | 4.6.1 | 2 s |
| `dcgmi discovery -l` | Un Tesla T4 sur le bus PCI `00000001:00:00.0`. Aucun NvSwitch, ConnectX ou CPU listé. | 2 s |
| `dcgmi group -l` | Groupes 0 et 1, plus les groupes 8 et 9 créés par l’exporteur. | 2 s |
| `dcgmi health -s a` puis `-c` | Activation puis lecture de la surveillance. | 2 s chacune |
| `dcgmi policy --get` | Aucune condition de violation ou action configurée. | 2 s |
| `dcgmi diag -r 1` | Test logiciel réussi. | 2 s |
| `dcgmi dmon` | 20 champs. `XIDER` vaut `N/A` avant injection, `PVIOL` vaut 60 355 136. | 4 s |
| `dcgmi profile --list` | 12 champs de profilage disponibles. | 1 s |

Les champs couvrent les unités de calcul (`sm_active`, `sm_occupancy`, `tensor_active`, `fp32_active`, `fp64_active`, `fp16_active`), la mémoire (`dram_active`), les transferts PCIe et NVLink et le moteur graphique (`gr_engine_active`). L’exporteur n’en publie qu’une partie.

Le niveau 3 avec modèle chargé a donné cinq réussites, deux tests ignorés et un échec. Sur la carte libre, il a duré 5 min 48 s. Les [guides NVIDIA](SOURCES.md) citent des durées différentes selon le matériel et le contexte. Pour planifier, conservez vos propres relevés.

Entre 17 h 26 min 08 s et 17 h 31 min 56 s UTC, les 23 échantillons du [CSV](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) donnent les maxima suivants. L’activité des unités de calcul atteint 1, celle des unités spécialisées 0,63 et celle de la mémoire 0,47. La puissance atteint 71 W, la température 68 °C, la fréquence 1 590 MHz et la mémoire occupée 14 764 Mio. Le masque vaut 4 sur 21 points. Aucun ralentissement matériel ou thermique n’est visible dans ces relevés.

</details>

## 9. Injection d'un XID

Un **XID** est un code d’erreur NVIDIA. Le code 79 signale normalement que le GPU est devenu inaccessible sur le bus. Pour cet essai, DCGM a reçu une **valeur simulée**. La carte est restée connectée. Le test vérifie que l’alerte arrive au récepteur.

| Heure UTC | Ce qui a été observé |
|---|---|
| Avant | [Aucune valeur XID](../../results/session-gpu-2026-11-17/dcgm/s9-dmon-avant.txt) dans DCGM. La série correspondante est absente dans Prometheus. |
| 17:20:12 | [Injection de 79](../../results/session-gpu-2026-11-17/dcgm/s9-injection.txt) dans le champ 230. [DCGM affiche 79](../../results/session-gpu-2026-11-17/dcgm/s9-dmon-apres.txt) et la surveillance passe à `Failure`. |
| 17:20:17 | Première observation en direct de `DCGM_FI_DEV_XID_ERRORS = 79` dans Prometheus, 5 s après l’injection. |
| 17:20:33 | Alerte `LabGPUXidError` observée en `pending`. |
| 17:21:21 | Alerte observée en `firing`, **1 min 9 s après l’injection**. |
| Ensuite | Réception d’une alerte critique dans le journal local, avec `startsAt 17:21:18Z`. |

Le [rapport d’injection](../../results/session-gpu-2026-11-17/dcgm/s9-injection.txt) utilise l’heure de Paris, soit 18 h 20 min 12 s ce jour-là. Le [CSV](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) est en UTC et contient un point toutes les 15 secondes. La première valeur 79 de `xid_errors` y apparaît à 17 h 20 min 30 s. Les horaires plus précis proviennent des observations en direct.

**L’alerte disparaît-elle quand le défaut disparaît ?** À 17 h 26 UTC, le compteur d’alertes GPU actives revient temporairement à zéro alors que le XID reste à 79. [Menez l’enquête sur ces quatre relevés](ASTREINTE.md#enquête-sur-le-code-79) avant d’annoncer une reprise.

**Ce que le test a permis de corriger.** Dans le message reçu, les parenthèses prévues pour le nom du nœud étaient vides. L’exporteur fournissait `hostname` en minuscules et les règles cherchaient `Hostname`. Les règles et les tableaux ont été corrigés ([D-43](../DECISIONS.md), commit `e60815f`).

<details>
<summary>Comment réagir si la courbe reste vide ou si un diagnostic réussit</summary>

Avant la simulation, la [tuile du tableau 07](../../gitops/observability/config/dashboards/Lab/lab-gpu-health.json) affichait zéro grâce à `max(DCGM_FI_DEV_XID_ERRORS) or vector(0)`. La courbe brute pouvait rester vide. Contrôlez d’abord la collecte DCGM et la présence de `DCGM_FI_DEV_GPU_TEMP`. Un zéro ajouté pour l’affichage ne garantit pas que la collecte fonctionne.

Après l’injection, le [diagnostic de niveau 1](../../results/session-gpu-2026-11-17/dcgm/s9-diag-r1-apres.txt) réussit, tandis que le [rapport de santé](../../results/session-gpu-2026-11-17/dcgm/s9-health-apres.txt) signale toujours le XID 79. Cette expérience ne permet pas de prédire le comportement de vLLM face à une panne matérielle, ni le déclenchement de `LabGPUMissing` ou de `LabVLLMRestarting`. Pour une alerte réelle, suivez le [guide d’intervention XID](../runbooks/LabGPUXidError.md).

</details>

## 10. Ce que la séance corrige dans nos hypothèses

| Raccourci à éviter | Vérification utile |
|---|---|
| « Au repos, le masque vaut toujours 1. » | Avec le modèle en mémoire, il peut valoir zéro (§3). |
| « Une carte au plafond de puissance est saturée. » | Regardez la file et le délai des réponses (§5). Le compteur de violation peut aussi rester à zéro pendant que le bit `0x4` est actif. |
| « Une limite à 70 W interdit tout relevé supérieur. » | Le [pilote](../../results/gpu-2026-11-17-charge/nvidia-driver-daemonset-nssxp-dmon.txt) a relevé jusqu’à **103 W**. Avec un autre rythme de collecte, la marge `lab:gpu_power_headroom_watts` descend à **−17,36 W** dans Prometheus. |
| « Le MBU suffit à identifier ce qui ralentit le décodage. » | Comparez le calcul simplifié et l’activité de la mémoire, puis mesurez le délai par token (§4). |
| « Une valeur infinie indique forcément une consommation énorme. » | Sans trafic, une division par zéro donnait `+Inf` pour `lab:gpu_kwh_per_million_tokens`. La [règle corrigée](../../gitops/observability/config/templates/rules.yaml) filtre les débits nuls. |

## 11. Ce qui a mal tourné, et ce qu'on en retient

**Le service n’a pas redémarré normalement après une pause.** Une passerelle Istio ne pouvait plus télécharger les composants nécessaires. Une requête adressée directement à vLLM pouvait fonctionner même si le chemin complet était en panne. Vérifiez donc le parcours réellement suivi par les utilisateurs avant d’attribuer un incident au GPU.

**La séance a dépassé les trois heures prévues.** Une pause d’environ 100 minutes, la panne et la récupération des résultats ont pris du temps. L’équipe a retiré S3, S6 et les paliers à 1 et 2 req/s. Pour une prochaine séance, une marge de 50 % et une liste d’essais facultatifs aideraient à tenir le budget.

<details>
<summary>Détail technique de la panne Istio</summary>

Après l’arrêt puis le redémarrage d’AKS, les nouveaux nœuds devaient télécharger leurs images. `istiod` et le proxy restaient en `ImagePullBackOff`, état qui indique que Kubernetes attend avant de réessayer un téléchargement. Argo CD ne parvenait plus à récupérer le paquet Helm.

Le projet Istio avait programmé une coupure de test de ses anciennes sources le 17 novembre entre 15 h et 21 h UTC, avant leur arrêt annoncé le 16 décembre 2026. La [décision D-41](../DECISIONS.md) décrit le passage de `registry.istio.io` à `docker.io/istio` et de `istio-release.storage.googleapis.com` à `blob.istio.io`. Les neuf contrôles de démarrage ont ensuite réussi. Un cache interne des images critiques reste une piste à étudier.

</details>

## 12. Où sont les données

Ouvrez d’abord le dossier de l’essai. `meta.json` identifie le chemin de la requête, `config.yaml` le trafic demandé, `summary_lifecycle_metrics.json` les résultats du client et `server_window.json` les observations du serveur. Pour S2, S4 et S5, `requests.csv` permet de lire les requêtes une par une.

| Question | Fichiers du dépôt |
|---|---|
| Que rapporte le pilote ? | [Relevé initial](../../results/gpu-2026-11-17-statique/) · [Détail des limites et de la topologie](../../results/session-gpu-2026-11-17/nvidia-smi/) |
| Comment la carte évolue-t-elle ? | [Repos](../../results/gpu-2026-11-17-repos/) · [Première période de charge](../../results/gpu-2026-11-17-charge/) · [Seconde période](../../results/gpu-2026-11-17-charge2/) |
| Quel travail le modèle réalise-t-il ? | [Décodage](../../results/2026-11-17-gpu-health-decode-only-direct-s4/) · [Lecture de textes longs](../../results/2026-11-17-gpu-health-prefill-only-s4/) |
| Comment le trafic change-t-il les délais ? | [0,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r0.5/) · [1,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/) · [2,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/) |
| Quels réglages ont été testés ? | [60 W](../../results/2026-11-17-gpu-health-steady-direct-s5-pl60/) · [65 W](../../results/2026-11-17-gpu-health-steady-direct-s5-pl65/) · [900 MHz](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/) · [750 MHz](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc750/) |
| Comment vérifier un événement ? | [Séries Prometheus en UTC](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) · [Catalogue et règles](../../results/session-gpu-2026-11-17/prometheus/) · [État du cluster](../../results/session-gpu-2026-11-17/cluster/) · [Rapports DCGM](../../results/session-gpu-2026-11-17/dcgm/) |
| Comment les figures sont-elles construites ? | [Code des graphiques](../../tests/gen_gpu_session_charts.py) · [Calcul des fenêtres serveur](../../tests/run_window.py) |

Les journaux `.log` de vLLM et du récepteur d’alertes étaient locaux. Git ne les conserve pas. Les heures de réception et certains détails observés en séance ne peuvent donc pas être reconstitués à partir du dépôt seul.

## 13. Exercices (à faire vous-même)

### A. Faut-il acheter un second GPU ?

Dans le [relevé à 1,5 req/s](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/server_window.json), `sw_power_cap_part` vaut 1. Retrouvez `waiting` et `kv_usage`. Quels contrôles feriez-vous avant de recommander une dépense ?

<details>
<summary>Corrigé · Distinguer une limite de puissance et un manque de capacité</summary>

Le plafond logiciel est actif sur toutes les observations de la règle. Pourtant, la file moyenne est nulle et le cache atteint seulement 27,3 %. Ces valeurs ne suffisent pas à justifier un second GPU. Vérifiez les délais du client, les erreurs, le nombre de requêtes dans les objectifs et leur évolution sur une période plus longue.

</details>

### B. Le rendement a-t-il vraiment triplé ?

Entre le premier et le dernier palier du [§5](#5-escalier-de-charge), le rapport passe de 1,03 à 3,06 tokens/J. Calculez le facteur et nommez la mesure manquante pour conclure.

<details>
<summary>Corrigé · Retrouver la période de mesure</summary>

`3,06 ÷ 1,03 ≈ 2,97`. Le rapport indicatif a presque triplé. Il reste à compter l’énergie et les tokens sur les mêmes intervalles, à répéter les tests et à vérifier les délais. À 2,5 req/s, la médiane avant le début de la réponse atteint 8,65 s. Le rendement seul ne permet pas de choisir ce réglage.

</details>

### C. Deux signaux peuvent-ils se contredire ?

Dans le [CSV](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv), cherchez une ligne où `throttle_mask` vaut 4 et `power_violation` vaut 0. Quel indicateur utiliseriez-vous pour savoir si la limite logicielle est active ?

<details>
<summary>Corrigé · Choisir la règle adaptée</summary>

À 14 h 01 min 00 s UTC, le masque vaut 4 et le compteur vaut 0. Le masque décrit un état et le compteur cumule une durée de violation. Ils peuvent évoluer séparément. La règle `lab:gpu_throttle_sw_power_cap` teste le bit `0x4`. Pour connaître la part des observations où ce bit est actif, utilisez `sw_power_cap_part` dans le relevé serveur.

</details>

### D. Quel chiffre décrit la mémoire ?

Le [profil de décodage](../../results/2026-11-17-gpu-health-decode-only-direct-s4/server_window.json) donne `dram = 0,6165` et `mbu = 0,1039`. Calculez `dram ÷ 0,8`. Pouvez-vous en déduire le volume de données lu ?

<details>
<summary>Corrigé · Distinguer activité et débit de la mémoire</summary>

`0,6165 ÷ 0,8 ≈ 0,77`. Cette valeur compare une fraction de cycles actifs à un repère pratique. Elle ne donne pas les octets lus. Le [calcul du §4](#4-decode-pur-contre-prefill-pur) donne environ 69 % de la bande passante théorique sous des hypothèses simplificatrices. L’écart avec l’estimation de vLLM reste à expliquer.

</details>

[Retour à l’accueil GPU](README.md) · [Préparer une expérience](05-simulations.md) · [Consulter les sources](SOURCES.md)
