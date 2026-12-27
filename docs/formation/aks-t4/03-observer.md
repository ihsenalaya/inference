# 03 · Comment prouver que les deux T4 servent le modèle ?

[Parcours AKS et T4](README.md) · [Implémentation](02-implementation.md) · [Incidents](04-incidents.md)

**Atelier de 35 minutes.** Vous devez décider si le chat peut rouvrir. Une collègue vous montre deux nœuds prêts. Une autre voit 0 % d’activité GPU. Que manque-t-il pour prendre une décision ?

## Que voit réellement une personne devant le chat ?

Le [premier appel direct sur A](../../../results/2026-12-27-aks-t4/README.md) a duré 2,630 s. Le texte a commencé au bout de 1,366 s. Pour comparer ce délai au suivant, séparons ce qui se passe **avant le premier texte** et **pendant la suite de la réponse**.

```mermaid
flowchart LR
   A["Envoi 1"] -->|"1,366 s"| B["Premier texte"] -->|"1,264 s"| C["Fin à 2,630 s"]
   D["Envoi 2"] -->|"0,482 s"| E["Premier texte"] -->|"1,332 s"| F["Fin à 1,814 s"]
```

Pour le premier appel, 2,630 − 1,366 donne **1,264 s** après le début du texte. Faites de même pour le second. Le début a avancé de **884 ms** mais la suite a pris **68 ms de plus**. Le gain total est donc de **816 ms**. Les deux réponses déclarent chacune 63 tokens.

Cette différence oriente l’enquête vers la période qui précède le premier texte. Elle comprend le transport, l’attente éventuelle et le traitement de la question par le modèle, appelé *prefill*. Le modèle génère ensuite la réponse progressivement, c’est le *decode*. On ne connaît pas la durée de chaque opération du GPU à partir de ces deux chronomètres client. Pour départager les causes, il manque notamment la file du moteur et les réutilisations de données entre les deux questions.

## 1. Partir de la requête

Commencez hors ligne avec le [compte rendu du 27 décembre 2026](../../../results/2026-12-27-aks-t4/README.md) et les [mesures de la séance](../../../results/2026-12-27-aks-t4/mesures.json). Depuis la racine du dépôt sous Linux ou WSL, lancez le rejeu.

```bash
make replay-t4
```

Dans un carnet, tracez une ligne par copie du modèle. Chaque copie, ou **réplica**, tourne dans un **pod**, l’unité que Kubernetes place sur une machine du cluster. Cette machine est le **nœud**. Un **namespace** regroupe des objets Kubernetes, par exemple `inference` pour les pods qui génèrent les réponses.

Pour retrouver une mesure dans `mesures.json`, recherchez `cluster` pour les nœuds et les pods, `timing` pour les heures, `smi` pour le pilote, `prom` pour Prometheus, `direct` et `gateway` pour les réponses. Les valeurs sont enregistrées avec un point décimal. Les heures terminées par `Z` et `+00:00` sont toutes en UTC.

| Question | Où regarder | Preuve recherchée |
|---|---|---|
| Le client a-t-il reçu du texte ? | Client du chat | Premier fragment, réponse non vide, fin du flux |
| Quel serveur a travaillé ? | Compteur de vLLM, le moteur d’inférence | Succès supplémentaires sur le pod visé |
| Où est-il placé ? | Kubernetes | Pod, nœud, limite GPU et état de préparation |
| Quelle carte est associée à ce pod ? | Pilote et DCGM, l’outil de suivi des GPU NVIDIA | Même nœud, identifiant de carte et nom du pod sur la même période |

Pour comprendre le démarrage, on va maintenant remonter de la machine jusqu’au client. **Tous les exercices restent faisables avec les tableaux de cette page.** Les commandes Kubernetes sont facultatives et réservées au lab déjà actif et autorisé. Les heures sont en UTC.

## 2. Vérifier ce que Kubernetes peut placer

Dans Bash, gardez la même session pour les étapes suivantes. `CTX` désigne le contexte du lab dans votre configuration locale. Contrôlez son nom avant d’interroger le cluster. La fonction utilise ce contexte à chaque appel sans changer votre contexte par défaut.

```bash
kubectl config get-contexts -o name
CTX=inflab-aks
lecture_t4() { kubectl --context="${CTX:?}" --request-timeout=15s "$@"; }

lecture_t4 get nodes -L nvidia.com/gpu.product,nvidia.com/gpu.sharing-strategy
lecture_t4 get nodes -o 'custom-columns=NOEUD:.metadata.name,CAPACITE:.status.capacity.nvidia\.com/gpu,ALLOUABLE:.status.allocatable.nvidia\.com/gpu'
lecture_t4 -n inference get pods -o wide
lecture_t4 -n inference get pods -o 'custom-columns=POD:.metadata.name,NOEUD:.spec.nodeName,LIMITE_GPU:.spec.containers[*].resources.limits.nvidia\.com/gpu'
```

- **Nœud Ready** signifie que Kubernetes le considère prêt. La publication des GPU dépend aussi du pilote et du *device plugin*. Ce composant indique au *kubelet*, l’agent Kubernetes du nœud, quels périphériques sont utilisables.
- **Capacité** indique combien d’unités le nœud déclare. **Allocatable** indique combien peuvent être attribuées au total. Une carte déjà attribuée peut toujours figurer dans cette colonne. Vérifiez les demandes des pods placés pour connaître la capacité restante.
- **Limite GPU** décrit la ressource déclarée dans le pod. Avec un nom de nœud vide, le pod attend encore son placement. Dans cet essai, le partage était désactivé et chaque pod Qwen demandait une unité.

| Observation | T4 A | T4 B |
|---|---|---|
| Fin du nom du nœud | `000004` | `000005` |
| Nœud prêt | 09 h 17 min 02 s | 09 h 17 min 06 s |
| Device plugin prêt | 09 h 23 min 27 s | 09 h 23 min 32 s |
| Pod Qwen placé | `…65rmb` à 09 h 23 min 28 s | `…mh7v7` à 09 h 23 min 35 s |
| Pod Qwen prêt à servir | 09 h 26 min 38 s | 09 h 26 min 45 s |

Les suffixes facilitent la lecture. Sur une plateforme active, utilisez les noms complets de la séance en cours. Les noms peuvent changer après un redémarrage.

<details>
<summary>Exercice 1 · À 09 h 20, les nœuds étaient prêts depuis presque trois minutes. Fallait-il ajouter une carte ?</summary>

À cette heure, aucun des deux plugins n’était prêt. Inspectez d’abord la progression des pilotes. Sur A, il s’est écoulé 6 min 26 s entre la préparation du nœud et le placement de Qwen, puis 3 min 10 s entre le placement et la préparation du pod. La durée totale a été de 9 min 36 s à partir du nœud prêt. Ces durées décrivent un démarrage particulier. Elles ne constituent pas une garantie pour le suivant.

</details>

## 3. Distinguer détection, calcul et service rendu

**GPU Operator** déploie les composants NVIDIA. Cherchez le pilote qui permet au système de dialoguer avec la carte, le *toolkit* qui rend le GPU accessible aux conteneurs, le *device plugin* et le validateur CUDA. CUDA est la plateforme de calcul de NVIDIA.

```bash
lecture_t4 -n gpu-operator get pods -o wide
read -r -p "Nom du pod nvidia-cuda-validator du nœud étudié ? " VALIDATEUR
lecture_t4 -n gpu-operator logs "${VALIDATEUR:?}" -c cuda-validation --tail=10
```

Sur chaque T4, le validateur a copié des données vers la carte, additionné deux vecteurs de 50 000 éléments puis vérifié le résultat. `Test PASSED` confirme ce petit calcul. Pour un validateur ponctuel arrivé à son terme, `Completed` est attendu. Il reste à démontrer qu’un modèle peut charger ses poids et répondre.

Sur un nœud dont la console est autorisée, la commande suivante interroge le pilote. Sur votre propre ordinateur, elle mesurerait la carte locale. Si vous avez uniquement un accès Kubernetes en lecture, utilisez les relevés ci-dessous.

```bash
nvidia-smi --query-gpu=name,uuid,driver_version,memory.total,memory.used,utilization.gpu,temperature.gpu,power.draw --format=csv
```

| Lecture du pilote | Signification | Exemple du test |
|---|---|---|
| `name`, `uuid` | Modèle et identifiant de la carte physique | Deux Tesla T4. Le numéro local 0 peut exister sur les deux nœuds |
| `driver_version` | Version du pilote chargé | 580.95.05 sur les deux machines |
| `memory.total`, `memory.used` | Mémoire vidéo ou VRAM, en Mio. 1 024 Mio font 1 Gio | À 09 h 26 min 59 s, 13 501 Mio occupés sur 16 384 par carte |
| `utilization.gpu` | Part de la période échantillonnée où au moins un calcul était actif | 0 % sur les deux cartes au même relevé |
| `temperature.gpu`, `power.draw` | Température en °C et puissance en watts | A à 50 °C et 29,69 W. B à 49 °C et 31,15 W |

La mémoire conserve les poids, le cache et des espaces de travail entre deux calculs. Une carte peut donc rester chargée pendant une pause. Pour connaître le sens précis du pourcentage, voir la [référence NVIDIA de nvidia-smi](https://docs.nvidia.com/deploy/nvidia-smi/index.html). Le [fonctionnement des plugins Kubernetes](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/) explique la différence entre détection matérielle et annonce des ressources.

## 4. Lire Prometheus sans mélanger les cartes

L’exporteur DCGM publie les mesures. Prometheus les relève régulièrement et conserve leur historique. **PromQL** est le langage qui permet de l’interroger. Dans Grafana, ouvrez *Explore*, choisissez Prometheus et collez chaque requête séparément. Pour les anciennes séances, utilisez les résultats enregistrés si l’historique n’est plus disponible.

**Identifier la carte et son pod.** Commencez par une seule série de mesures. Les accolades filtrent les étiquettes. `hostname` est ici le nœud, `UUID` la carte et `pod` le consommateur. Les [valeurs de GPU Operator](../../../gitops/platform/gpu-operator/values.yaml) conservent les étiquettes publiées avec `honorLabels: true`.

```promql
DCGM_FI_DEV_FB_USED{namespace="inference"}
```

Relevez le nom du pod et la mémoire utilisée. Dans cette séance, les deux lignes indiquaient 13 500 Mio chacune après chargement. Le relevé du pilote indiquait 13 501 Mio. Conservez l’outil, l’heure et l’unité à côté de la valeur. L’écart d’un Mio ne permet pas de diagnostiquer une fuite.

**Vérifier l’activité passée.** `[2m]` sélectionne les deux dernières minutes. `max_over_time` retient le plus grand échantillon de chaque série.

```promql
max_over_time(DCGM_FI_DEV_GPU_UTIL{namespace="inference"}[2m])
```

À 09 h 27 min 17 s, Prometheus donnait un pic de 87 % sur A et de 100 % sur B. La fenêtre inclut le préchauffage du modèle. On ne peut donc pas attribuer tout le pic aux cinq questions du test.

**Vérifier le travail du serveur.** Un compteur cumule des événements depuis son initialisation. `sum by` regroupe ici les séries d’un même pod, notamment les différents motifs de fin de génération.

```promql
sum by (namespace, pod) (vllm:request_success_total{namespace="inference"})
```

Pour suivre une tendance sur cinq minutes, utilisez la variation de chaque compteur avant de regrouper les résultats.

```promql
sum by (namespace, pod) (increase(vllm:request_success_total{namespace="inference"}[5m]))
```

[Prometheus extrapole cette variation](https://prometheus.io/docs/prometheus/latest/querying/functions/#increase) aux bords de la fenêtre. Elle peut être décimale. Dans un essai court et isolé, lisez aussi le compteur brut avant et après sur le même processus, vérifiez l’absence de redémarrage et gardez les réponses côté client.

## 5. Confronter les compteurs aux réponses

Le **TTFT** est le délai avant le premier fragment de texte reçu. La **durée totale** va jusqu’à la fin du flux. Les mesures suivantes ont été prises depuis le poste de test via des tunnels locaux vers les pods, puis vers le service LiteLLM.

| Cible | TTFT du premier appel | TTFT du deuxième | Durées totales | Succès constatés |
|---|---:|---:|---|---|
| Pod A en direct | 1,366 s | 0,482 s | 2,630 s et 1,814 s | Compteur de 0 à 2 |
| Pod B en direct | 1,369 s | 0,467 s | 2,648 s et 1,811 s | Compteur de 0 à 2 |
| Passerelle via LiteLLM | 0,935 s | Aucun second appel | 2,391 s | Une réponse complète |

Les cinq flux contenaient du texte et se sont terminés correctement. Le relevé Prometheus suivant donne **3 succès sur A et 2 sur B**. Ces chiffres concordent avec un passage de la cinquième requête par A. Une trace de routage portant l’identifiant de la requête permettrait de le confirmer individuellement.

<details>
<summary>Exercice 2 · Le GPU B affichait 0 %. Peut-on conclure que le routeur l’a ignoré ?</summary>

Les appels directs ont ciblé B sans passer par le routeur et son compteur a augmenté de deux. Le relevé à 0 % est postérieur à ces appels. Une seule question envoyée à la passerelle ne mesure pas l’équilibre de répartition. Pour étudier le routage, comparez les compteurs par pod pendant une série distincte d’appels via la passerelle et rapprochez-les des traces du routeur. Le [TP llm-d](../tp-llmd-2t4.md) approfondit cette expérience.

</details>

<details>
<summary>Exercice 3 · Les deuxièmes appels ont été plus rapides. Le cache explique-t-il le gain ?</summary>

Le gain mesuré sur A est de 0,884 s avant le premier fragment. Le même texte a été envoyé deux fois. Un cache de préfixes, le préchauffage du moteur et les variations du transport restent des explications possibles. Pour les départager, répétez des essais après échauffement avec des textes de même longueur, tantôt communs, tantôt distincts. Relevez les réutilisations du cache et la file d’attente. Deux observations par copie ne permettent pas de promettre une latence au 95ᵉ percentile.

</details>

**À dire en entretien.** « Les deux cartes ont exécuté le test CUDA. Chaque copie Qwen a ensuite traité deux demandes contrôlées. Une cinquième demande a traversé la passerelle. Je peux confirmer le fonctionnement de ces chemins au moment du test. Pour m’engager sur la capacité, je mesurerais le délai et les erreurs sous une charge représentative. »

Passez à la [fiche d’astreinte](04-incidents.md) pour diagnostiquer les moments où ces preuves manquent.
