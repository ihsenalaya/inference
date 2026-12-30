# Module 1 · À quoi servent les 11 fichiers du premier essai ?

[Retour au cours](01-mesurer-sans-se-tromper.md) · [Ouvrir le dossier sur GitHub](../../results/2026-11-17-baseline-7b-steady-noise-r1/) · [Faire l’exercice](CARNET.md#module-1)

**Vous voulez savoir combien de temps on a attendu avant les premiers mots ?** Ouvrez [le rapport des 300 questions, ligne 88](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L88). Vous pouvez déjà lire le p95, **1,652 s**. Les autres fichiers servent à vérifier dans quelles conditions on a obtenu ce chiffre et ce qu’on peut en déduire.

```text
results/2026-11-17-baseline-7b-steady-noise-r1/
        │          │           │      │     └─ r1 = première répétition
        │          │           │      └─ noise = on étudie les variations
        │          │           └─ steady = rythme d’envoi constant
        │          └─ baseline-7b = modèle de référence, Qwen 7B
        └─ date de l’essai
```

| Votre question | Fichiers à ouvrir |
|---|---|
| [Sur quel modèle et à quel rythme ?](#plan) | `meta.json` et `config.yaml` |
| [Pourquoi 60, 300 ou 360 questions ?](#client) | Les trois rapports `lifecycle_metrics.json` |
| [Le délai est-il en secondes ou en millisecondes ?](#unite) | Les deux rapports `inference-perf.partial` |
| [Pourquoi le serveur indique-t-il zéro ?](#serveur) | Les trois rapports `prometheus_metrics.json` |
| [Un avertissement veut-il dire qu’une question a échoué ?](#controle) | `validation.json` |
| [Qui a créé les fichiers et comment sont-ils arrivés ici ?](#origine) | Le programme du test et le script du lab |

<a id="plan"></a>
## 1. Avant de comparer, vérifier ce qu’on a testé

### `meta.json` · Suis-je dans le bon dossier ?

[Ouvrir la fiche de l’essai](../../results/2026-11-17-baseline-7b-steady-noise-r1/meta.json). Le script du lab, [`lab.sh` à la date du test](https://github.com/ihsenalaya/inference/blob/477927a17653ca1f21986cd57c9c7def9e9c110b/lab.sh#L375-L379), y a noté l’identité de l’essai au moment de ranger les résultats. Voici les champs utiles, remis sur plusieurs lignes pour la lecture.

```json
{
  "profile": "steady",
  "scenario": "baseline-7b",
  "git": "477927a",
  "target": "litellm",
  "model": "qwen-7b-awq"
}
```

- **Qu’a-t-on interrogé ?** `model` donne le nom du modèle servi. `target` indique que les demandes passaient par LiteLLM, le relais qui transmet les questions.
- **Quel test ?** `scenario` désigne la configuration du service. `profile` désigne la façon d’envoyer les questions.
- **Quelle version du lab ?** `git` permet de retrouver le code qui existait ce jour-là. Le champ `date` correspond à la collecte des résultats. Pour voir le début d’une étape, utilisez plutôt [`run.time.start`](../../results/2026-11-17-baseline-7b-steady-noise-r1/inference-perf.partial.stage_1.yaml#L2-L8).

**À vous.** Ouvrez [la fiche du deuxième essai](../../results/2026-11-17-baseline-7b-steady-noise-r2/meta.json). Le modèle et la destination sont les mêmes. La version Git change. Avant d’accuser ce changement, [vérifiez les réglages réellement utilisés](01-approfondir-mesures.md#comparabilite).

### `config.yaml` · Qu’avait-on demandé au programme ?

L’équipe a écrit un modèle de fichier, [`steady.yaml`](../../gitops/bench/profiles/steady.yaml#L1-L15). Les expressions entre doubles accolades y réservent des places pour les valeurs choisies au lancement. L’outil Helm remplit ces places pour créer les consignes que lit inference-perf. Ce dernier conserve ses réglages dans [`config.yaml`](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L42-L54).

```text
steady.yaml             /cfg/config.yml             config.yaml
Recette du lab    →     Consignes du test     →    Réglages conservés
Cadence à remplir       1 question/s                1 question/s
```

Le fichier d’archive permet de relire une expérience passée. Pour préparer un nouvel essai, on change les paramètres de lancement. Modifier l’archive ferait perdre la trace du test.

| Repère à chercher avec Ctrl+F | Exemple réel | Conclusion |
|---|---|---|
| [`streaming`](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L1-L4) | `true` | Le texte arrive par morceaux. On peut chronométrer le premier. |
| [`data`](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L10-L29) | `type: synthetic` | Le programme fabrique des demandes de différentes longueurs. |
| [`stages`](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L45-L53) | `rate: 1.0`, puis `duration: 60` et `300` | À un envoi par seconde, on prévoit 60 questions pour préparer le service, puis 300 pour le mesurer. |
| [`request_lifecycle`](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L73-L78) | `per_stage: true`, `per_request: false` | Un bilan par étape. Le détail de chaque envoi n’a pas été conservé. |

**Pourquoi n’y a-t-il pas de `requests.csv` ici ?** Ce tableau exige le détail des demandes. On peut relire le p95 enregistré, mais on ne peut pas retrouver la question la plus lente dans ce dossier. [Voici un autre test où chaque ligne a été conservée](01-approfondir-mesures.md#recalculer).

<a id="client"></a>
## 2. Une fois les questions envoyées, choisir le bon rapport

inference-perf a chronométré les demandes du point de vue du client. Il a produit trois bilans à partir des mêmes envois. Dans chacun, cherchez `load_summary` puis `count` pour savoir combien de questions il couvre.

```text
1re minute                       5 minutes suivantes
[ 60 questions ] [                300 questions                ]
    stage_0                         stage_1
└─────────────────── 360 questions ensemble ───────────────────┘
                          summary
```

| Rapport client | Pourquoi l’ouvrir ? | p95 du premier token |
|---|---|---:|
| [`stage_0_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_0_lifecycle_metrics.json#L76-L91) | Vérifier les 60 réponses pendant l’échauffement. | 1,703 s |
| [`stage_1_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L91) | Comparer les 300 réponses après l’échauffement. | **1,652 s** |
| [`summary_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/summary_lifecycle_metrics.json#L73-L88) | Décrire toute l’expérience, échauffement inclus. | 1,656 s |

**Pourquoi ne pas additionner 60 + 300 + 360 ?** `summary` reprend les deux premières lignes. Il y a eu 360 demandes au total. Son p95 tient compte de l’ensemble des attentes. Faire la moyenne des deux p95 donnerait environ 1,677 s, une valeur différente du p95 des 360 questions.

**Pourquoi 306,55 secondes alors que le plan en prévoyait 300 ?** Le plan fixe la période pendant laquelle les questions partent. À la fin des envois, certaines réponses sont encore en cours.

```text
Première question                            Dernière question    Dernière fin
│                                            │                    │
├── 299,02 s entre premier et dernier envoi ──┤                    │
├────────────── 306,55 s au total, dernières réponses comprises ───┤
```

Dans [les lignes 1 à 26 du rapport de mesure](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L1-L26), on trouve `send_duration` et `benchmark_time_seconds`. Divisez les 300 envois par 299,02 s pour retrouver **1,003 envoi/s**. Divisez les 300 réussites par 306,55 s pour retrouver [**0,979 réponse terminée/s**](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L108-L115). Ces deux rythmes peuvent coexister sans qu’aucune question ait échoué.

<a id="lecture-json"></a>
<details>
<summary>Lire le rapport des 300 questions ligne par ligne · Envois, échecs et délais</summary>

**C’est le bilan des 300 questions de la phase de mesure.** Dans [les réglages du rapport](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L73-L78), `per_stage: true` demande un bilan par étape et `per_request: false` désactive le rapport par question.

| Partie du nom | Ce qu’elle vous dit |
|---|---|
| `stage_1` | On lit les cinq minutes de mesure. |
| `lifecycle` | On suit la vie d’une demande, de l’envoi à la fin de la réponse. |
| `metrics` | Le programme a calculé des nombres à partir de ces observations. |
| `.json` | Les accolades regroupent les informations. Les mots entre guillemets nomment les valeurs. |

[Ouvrez le vrai rapport](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json). Les noms se répètent. Pour trouver le bon chiffre, cherchez d’abord le nom du groupe avec **Ctrl+F**, puis le champ à l’intérieur.

#### Le test a-t-il envoyé les 300 questions prévues ?

Dans [`load_summary`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L3-L24), le programme résume les envois. Voici les champs utiles, arrondis.

```json
{
  "load_summary": {
    "count": 300,
    "requested_rate": 1.0,
    "achieved_rate": 1.003
  }
}
```

On demandait **1 envoi/s** (`requested_rate`). On a obtenu **1,003 envoi/s** (`achieved_rate`) et **300 envois** (`count`). Le programme a tenu la cadence. Si le test avait envoyé deux fois moins de questions, un meilleur délai aurait pu s’expliquer par une charge plus faible.

#### Les 300 demandes ont-elles réussi ?

Dans [`successes`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L25-L28), `count` vaut **300**. Dans [`failures`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L255-L258), il vaut **0**. Le taux de réussite technique est donc **300 ÷ 300 × 100 = 100 %**.

Une réponse peut réussir et arriver très tard. C’est pourquoi on vérifie maintenant les délais.

#### Combien de temps avant les premiers mots ?

Ouvrez [les lignes 76 à 91](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L91). Voici le chemin jusqu’au chiffre qui nous intéresse. On a masqué les champs voisins pour que vous voyiez comment les accolades s’emboîtent.

```json
{
  "successes": {
    "latency": {
      "time_to_first_token": {
        "p95": 1.651653312549479
      }
    }
  }
}
```

Lisez de haut en bas. Parmi les **réussites** (`successes`), on examine les **délais** (`latency`), puis le **temps avant le premier token** (`time_to_first_token`). Le point correspond à notre virgule décimale. Le [relevé complémentaire](../../results/2026-11-17-baseline-7b-steady-noise-r1/inference-perf.partial.stage_1.yaml#L50-L63) précise l’unité avec `units: s`, pour secondes.

| Champ | Valeur arrondie | Comment la lire |
|---|---:|---|
| `min` | 0,193 s | La réponse la plus rapide a commencé après 193 millisecondes. |
| `mean` | 0,776 s | C’est la somme des 300 attentes divisée par 300. |
| `median` | 0,653 s | La moitié des réponses ont commencé dans ce délai. |
| **`p95`** | **1,652 s** | Environ 95 % ont commencé dans ce délai. |
| `p99` | 1,940 s | Environ 99 % ont commencé dans ce délai. |
| `max` | 2,523 s | C’est l’attente la plus longue avant le premier texte. |

**Pourquoi suivre le p95 ?** La moyenne est inférieure à une seconde. Pourtant, certaines personnes attendraient plus de deux secondes. On veut suivre les attentes longues sans fonder notre avis sur la seule réponse la plus lente.

Imaginez qu’on range les 300 attentes de la plus courte à la plus longue.

```text
Début rapide                                     Début lent
│                                                    │
├──────── environ 285 réponses ─────────────────┬─ 15 ┤
                                              ↑
                                  p95 ≈ 1,652 s
```

Le **95ᵉ percentile**, abrégé **p95**, se situe vers la 285ᵉ place car **300 × 0,95 = 285**. Il reste environ **300 − 285 = 15** attentes plus longues. Le programme peut calculer le seuil entre deux observations proches.

#### Et pour recevoir la réponse complète ?

Cherchez maintenant [`request_latency`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L28-L43). Le chronomètre part du même instant, mais on le lit à la fin.

| Quel délai mesure-t-on ? | Moyenne | Médiane | p95 | Maximum |
|---|---:|---:|---:|---:|
| Avant le premier texte | 0,776 s | 0,653 s | **1,652 s** | 2,523 s |
| Jusqu’à la réponse complète | 11,10 s | 9,88 s | **23,48 s** | 32,94 s |

**À vous.** Un collègue lit « p95 = 23,48 s » et dit que l’écran est resté vide aussi longtemps. Quel champ lui montreriez-vous ?

<details>
<summary>Vérifier ma réponse</summary>

Je lui montre [la ligne 88](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L88) sous `time_to_first_token`. Environ 95 % des réponses commencent en 1,652 s ou moins. Les 23,48 s de [la ligne 40](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L28-L40) concernent la fin. Les deux p95 peuvent correspondre à des questions différentes. Les soustraire ne donne donc pas la durée d’écriture d’une réponse particulière.

</details>

</details>

<a id="unite"></a>
## 3. Vérifier l’unité grâce aux deux fichiers YAML

Vous lisez `1.651653312549479` dans le JSON. **Est-ce une seconde ou une milliseconde ?** Une confusion ici diviserait l’attente par mille.

inference-perf a écrit aussi un rapport YAML pour chaque étape. Le mot `partial` figure dans le nom des deux fichiers. Chacun couvre une partie de l’essai. Ce mot ne signale pas un échec.

| Rapport | Où vérifier le nombre de demandes ? | Où vérifier l’unité et le p95 ? |
|---|---|---|
| [`inference-perf.partial.stage_0.yaml`](../../results/2026-11-17-baseline-7b-steady-noise-r1/inference-perf.partial.stage_0.yaml#L9-L14) | `requests` → `total: 60` | [`time_to_first_token` → 1,703 s](../../results/2026-11-17-baseline-7b-steady-noise-r1/inference-perf.partial.stage_0.yaml#L50-L66) |
| [`inference-perf.partial.stage_1.yaml`](../../results/2026-11-17-baseline-7b-steady-noise-r1/inference-perf.partial.stage_1.yaml#L9-L14) | `requests` → `total: 300` | [`time_to_first_token` → 1,652 s](../../results/2026-11-17-baseline-7b-steady-noise-r1/inference-perf.partial.stage_1.yaml#L50-L66) |

Dans le deuxième fichier, recherchez `time_to_first_token`. Les décalages vers la droite indiquent à quel groupe appartient chaque valeur. Voici trois lignes de ce groupe.

```yaml
time_to_first_token:
  units: s
  p95: 1.651653312549479
```

Le `s` signifie secondes. On retrouve exactement le nombre de [la ligne 88 du JSON](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L88). La même attente vaut environ **1,652 s**, soit **1 652 ms**. Les deux fichiers décrivent les mêmes mesures.

<a id="serveur"></a>
## 4. Le serveur indique zéro. Le test a-t-il vraiment eu lieu ?

**Prometheus** est le service qui recueille les mesures exposées par les programmes du cluster. Le [plan du test](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L66-L71) prévoyait qu’inference-perf l’interroge toutes les 15 secondes pour compléter ce qu’il observait côté client.

```mermaid
flowchart TD
    A["Une même période de mesure"] --> B["Le client chronomètre ses propres demandes"]
    A --> C["Le serveur expose des compteurs que Prometheus recueille"]
    B --> D["Rapport client · 300 réussites"]
    C --> E["Rapport issu de Prometheus · 0 réussite et durée nulle"]
    D --> F["Les 300 réponses sont attestées côté client"]
    E --> G["La vue serveur demande une vérification"]
```

Dans les trois rapports produits par inference-perf à partir de cette collecte, lisez les six premières lignes.

| Rapport | Période | `benchmark_time_seconds` | `successes.count` |
|---|---|---:|---:|
| [`stage_0_prometheus_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_0_prometheus_metrics.json#L1-L6) | Échauffement | 0 s | 0 |
| [`stage_1_prometheus_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_prometheus_metrics.json#L1-L6) | Mesure | 0 s | 0 |
| [`summary_prometheus_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/summary_prometheus_metrics.json#L1-L6) | Essai entier | 0 s | 0 |

**Décision SRE.** Les [300 réussites du client](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L25-L28) confirment que les demandes ont abouti. Avec une durée nulle, la vue serveur de cette archive ne permet pas de décrire son activité. La cause reste inconnue.

Si cela se reproduit en production, vérifiez dans Prometheus si le serveur visé fournit des mesures sur la même période. Si elles existent, contrôlez les filtres et les heures utilisés par le rapport. Si elles manquent, vérifiez que Prometheus parvient à lire les compteurs du serveur.

<a id="controle"></a>
## 5. Comment lire les avertissements de `validation.json` ?

À la fin de l’essai, inference-perf a vérifié la cohérence de ses rapports et écrit [`validation.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/validation.json). Une **alerte de vérification** invite à examiner une mesure. Une **requête en échec** est une demande qui n’a pas abouti. Les deux se comptent séparément.

En haut, `global` contient des listes vides, écrites `[]`. Descendez dans [`reports` puis `stage_1_lifecycle_metrics.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/validation.json#L35-L51). Sous `warnings`, vous trouverez deux avertissements pour cette étape.

| Texte à chercher | Traduction et vérification |
|---|---|
| `negative minimum` | Le plus petit écart entre départ réel et départ prévu est de −0,001111 s. Un départ a été enregistré environ **1,11 ms en avance**. Comparez au [minimum de `schedule_delay`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L5-L9). |
| `token_mismatches` | Pour **une demande**, client et serveur ont compté différemment les morceaux de texte produits. [Le compteur vaut 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L249-L253). Pour comparer des débits de texte, gardez la même méthode de comptage. |

**Faut-il retirer deux réponses des 300 réussites ?** Non. Le [compteur d’échecs](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L255-L257) vaut zéro. Une partie des avertissements apparaît aussi dans le bilan global de l’essai. Additionner les avertissements des rapports compterait certains événements plusieurs fois.

<a id="origine"></a>
## 6. Comment ces fichiers sont-ils arrivés dans le dépôt ?

**Qui tenait le chronomètre sur Azure ?** Kubernetes a lancé une tâche temporaire appelée *Job*. Elle a démarré un *Pod*, l’environnement où tournait inference-perf, [sur une machine du groupe CPU](https://github.com/ihsenalaya/inference/blob/477927a17653ca1f21986cd57c9c7def9e9c110b/gitops/bench/templates/job.yaml#L25-L37). La T4 servait au calcul des réponses.

Voici la commande exécutée **dans ce Pod** le jour du test. Vous pouvez suivre toute la collecte sans relancer le lab.

```bash
inference-perf --config_file /cfg/config.yml
```

`--config_file` indique où lire les consignes. Le programme chronomètre chaque demande. Pour cette étape, il regroupe les **300 délais avant le premier token** d’un côté et les **300 durées totales** de l’autre. Il calcule la moyenne et les autres statistiques de chaque groupe, puis écrit le rapport.

**Comment le fichier sort-il du Pod ?** Le dossier `/results` du Pod est [temporaire](https://github.com/ihsenalaya/inference/blob/477927a17653ca1f21986cd57c9c7def9e9c110b/gitops/bench/templates/job.yaml#L48-L56). Pour pouvoir relire les résultats après sa suppression, le lab en a gardé une copie sur le poste qui a lancé le test.

```mermaid
flowchart TD
    subgraph AKS["Dans le cluster AKS"]
        A["inference-perf écrit le rapport dans /results"] --> B["La tâche écrit le nom puis le contenu du fichier dans son journal"]
    end
    subgraph LOCAL["Sur le poste du lab"]
        C["Le script enregistre le journal dans run.log"] --> D["Python repère le nom du fichier et recopie le JSON"]
        D --> E["Le rapport se trouve dans results/…-noise-r1/"]
    end
    B -->|kubectl logs| C
    E --> F["Le rapport est publié dans le dépôt GitHub"]
```

Le même mécanisme sert pour les autres rapports du premier essai.

```text
inference-perf produit 10 fichiers
  1 configuration + 3 bilans client + 2 relevés YAML
  + 3 bilans Prometheus + 1 rapport de validation
                       ↓
La tâche recopie leur contenu dans son journal
                       ↓
lab.sh récupère le journal, extrait les 10 fichiers
et ajoute meta.json, la fiche d’identité
                       ↓
11 fichiers dans le dossier r1 sur GitHub
```

### Dans le Pod, comment le contenu du JSON passe-t-il dans le journal ?

Le 17 novembre, [la tâche Kubernetes du lab](https://github.com/ihsenalaya/inference/blob/477927a17653ca1f21986cd57c9c7def9e9c110b/gitops/bench/templates/job.yaml#L37-L41) exécutait ces commandes après le test. On a remis la boucle sur plusieurs lignes pour la lire plus facilement.

```bash
echo "===LAB-RESULTS-BEGIN==="
find /results -name '*.json' -o -name '*.yaml' | sort |
while read -r f
do
    echo "=== FILE ${f#/results/}"
    cat "$f"
    echo
done
echo "===LAB-RESULTS-END==="
```

1. `find` cherche les fichiers JSON et YAML dans le dossier temporaire. `sort` classe les noms.
2. À chaque tour, `f` contient le chemin d’un fichier. Par exemple, `/results/stage_1_lifecycle_metrics.json`.
3. `${f#/results/}` retire le début `/results/`. Le premier `echo` de la boucle écrit le nom après le repère `=== FILE`.
4. `cat` écrit le contenu du fichier à la suite. Kubernetes conserve ce texte dans le journal du conteneur.

Les repères `BEGIN` et `END` délimitent les résultats au milieu des autres messages. Sans le nom devant chaque bloc, comment saurait-on où finit le rapport d’échauffement et où commence le suivant ?

### Sur le poste, comment le script reconstitue-t-il un fichier ?

Le [script du lab à la date du test](https://github.com/ihsenalaya/inference/blob/477927a17653ca1f21986cd57c9c7def9e9c110b/lab.sh#L359-L374) a attendu la fin du Job, puis a récupéré son journal avec cette commande.

```bash
kubectl -n inference logs "job/$name" >"$out/run.log" 2>&1 || true
```

`kubectl` interroge Kubernetes. `-n inference` désigne l’espace du lab. `logs` lit le journal de la tâche dont le script connaît le nom (`$name`). Le signe `>` enregistre le texte dans le dossier de l’essai (`$out`).

**La preuve dans notre essai.** À 03 h 23 min 44 s, le journal local annonce la création du rapport. Plus loin, on retrouve le nom du fichier, puis ses premières lignes. Voici deux extraits raccourcis.

```text
Report saved to: /results/stage_1_lifecycle_metrics.json

=== FILE stage_1_lifecycle_metrics.json
{
  "benchmark_time_seconds": 306.5495499480003,
  "load_summary": {
    "count": 300,
```

[Comparez avec le début du JSON publié](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L1-L5). On retrouve la durée et les 300 envois. **inference-perf a calculé les résultats dans AKS. Python a recopié le rapport sur le poste.** Le détail de chaque question n’a pas été conservé dans cet essai.

Les journaux comme `run.log` sont [exclus du dépôt](../../.gitignore#L11). Les extraits ci-dessus proviennent de la copie locale. Le JSON reconstitué correspond à celui du dépôt, à la présentation des fins de ligne près.

**Pourquoi vérifier le fichier après la collecte ?** Dans la [commande historique](https://github.com/ihsenalaya/inference/blob/477927a17653ca1f21986cd57c9c7def9e9c110b/lab.sh#L362), `2>&1` enregistre aussi les messages d’erreur et `|| true` laisse le script continuer même si la lecture du journal échoue. La simple présence de `run.log` ne garantit donc pas que le rapport est complet.

Aujourd’hui, [`lab.sh`](../../lab.sh#L413-L430) transmet le journal au [programme d’extraction `scripts/bench_results.py`](../../scripts/bench_results.py#L9-L40). Celui-ci vérifie notamment que le début et la fin du bloc de résultats sont présents.

### Exercice hors ligne · Lire le rapport récupéré avec PowerShell

Depuis la racine du dépôt, copiez ces lignes dans PowerShell. Elles lisent uniquement le fichier du premier essai. Vous n’avez besoin ni du journal local ni d’une connexion à Azure.

```powershell
$dossier = 'results/2026-11-17-baseline-7b-steady-noise-r1'
$fichier = Join-Path $dossier 'stage_1_lifecycle_metrics.json'
$rapport = Get-Content -LiteralPath $fichier -Raw | ConvertFrom-Json

$rapport.load_summary.count
$rapport.successes.count
$rapport.failures.count
[Math]::Round($rapport.successes.latency.time_to_first_token.p95, 3)
```

`Join-Path` assemble le dossier et le nom du fichier. `Get-Content` en lit le texte. `ConvertFrom-Json` permet ensuite de suivre les rubriques avec des points. La dernière ligne arrondit le délai à trois décimales.

| Résultat attendu | Interprétation |
|---|---|
| `300` | 300 envois pendant la mesure. |
| `300` | Les 300 demandes ont réussi. |
| `0` | Aucune demande en échec. |
| `1,652` ou `1.652` | Environ 95 % des réponses ont commencé dans ce délai, en secondes. |

Vous venez de **lire le p95 que le programme avait déjà calculé**. Pour le recalculer, il faudrait les observations individuelles. [L’exercice sur un autre essai](01-approfondir-mesures.md#recalculer) montre comment faire avec les lignes de `requests.csv`.

---

**À vous.** On vous envoie un p95 de **1,656 s** pour la première répétition. Est-ce le chiffre à comparer aux cinq minutes de mesure du deuxième essai ?

<details>
<summary>Vérifier avec les deux rapports</summary>

Le [résumé](../../results/2026-11-17-baseline-7b-steady-noise-r1/summary_lifecycle_metrics.json#L1-L5) compte 360 envois. Il inclut l’échauffement. Le [rapport de mesure](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L1-L5) en compte 300. Pour comparer les deux périodes de cinq minutes, je retiens [son p95 de 1,652 s](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L88).

</details>

[Retour au module 1](01-mesurer-sans-se-tromper.md) · [Comparer les trois essais](atelier.html#module-1) · [Passer au module 2](02-classes-de-charge-et-sli.md)
