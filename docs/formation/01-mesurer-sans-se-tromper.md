# Module 1 · Pourquoi refaire trois fois le même test du chat ?

[Formation](README.md) · [La collecte](#collecte) · [Les 11 fichiers expliqués](01-lire-les-fichiers.md) · [Le cas des 5,5 %](#debit) · [Exercice](CARNET.md#module-1)

> « On a changé un réglage. Le chat commence à répondre une demi-seconde plus tôt. Est-ce qu’on a vraiment gagné du temps ? »

Avant d’attribuer ce gain au réglage, on a besoin d’un point de comparaison. **De combien l’attente varie-t-elle déjà quand on refait le même test ?**

Le 17 novembre, sur notre cluster Kubernetes dans Azure (AKS), on a envoyé **une question par seconde** au modèle Qwen 7B. On a refait le test deux fois avec les mêmes réglages pour voir de combien le délai avant les premiers mots pouvait varier.

**Votre exercice dure environ 20 minutes.** Vous pouvez tout faire avec les fichiers du dépôt.

1. Suivre une question pour savoir quand lancer et arrêter le chronomètre.
2. Suivre les mesures depuis AKS jusqu’au fichier JSON et vérifier les 300 réponses.
3. Comparer les trois essais et répondre au collègue.

## 1. Que voit la personne devant le chat ?

Imaginez que vous envoyez « Explique-moi Kubernetes ». Voici un exemple fictif pour **une seule question**.

```text
0 s                    2 s                                12 s
J’envoie               « Kubernetes est… »                Fin du texte
│                       │                                 │
├── écran vide ─────────┤                                 │
├────────── durée totale, attente du début comprise ───────┤
```

- **2 s avant le début.** Le chat envoie le texte par morceaux. Le premier morceau s’appelle le *premier token*. Le temps pour le recevoir s’appelle **TTFT** (*Time To First Token*).
- **12 s jusqu’à la fin.** C’est la durée totale de la demande, appelée aussi **latence de la requête**.

La plainte concerne l’écran vide. On choisit donc le **TTFT**. Pour le mesurer sur des centaines de questions, un programme appelé **inference-perf** a joué le rôle des utilisateurs. Il envoyait des textes générés pour l’essai et chronométrait les réponses.

```mermaid
flowchart TD
    A["inference-perf démarre le chronomètre"] -->|Question| B["LiteLLM transmet la demande"]
    B --> C["vLLM exécute le modèle Qwen 7B sur le GPU NVIDIA T4"]
    C -->|Texte envoyé par morceaux via LiteLLM| D["inference-perf reçoit le premier token et note le TTFT"]
    D --> E["À la fin de la réponse, il note la durée totale"]
    E --> F["Il regroupe les mesures dans un rapport"]
```

Le chronomètre est côté client. Il inclut aussi le trajet et une éventuelle attente en file. Un TTFT élevé, à lui seul, ne prouve donc pas que le GPU est lent.

<details>
<summary>Exemple · Comment le programme passe-t-il des heures aux durées ?</summary>

Reprenons la question fictive du schéma. Supposons qu’elle parte à 14 h et que le deuxième morceau de texte arrive 70 millisecondes après le premier.

| Événement observé par le client | Heure dans cet exemple | Ce qu’on peut calculer |
|---|---|---|
| Envoi | 14:00:00,000 | Le chronomètre démarre. |
| Premier morceau reçu | 14:00:02,000 | TTFT = 2 − 0 = **2 s**. |
| Deuxième morceau reçu | 14:00:02,070 | Intervalle entre ces deux arrivées = 2,070 − 2 = **0,070 s**, soit **70 ms**. |
| Réponse terminée | 14:00:12,000 | Durée totale = 12 − 0 = **12 s**. |

Pour cette question, la suite du texte a pris **12 − 2 = 10 s** après le premier morceau. On peut faire cette soustraction parce que les deux temps concernent la même question.

</details>

## 2. Pourquoi y a-t-il deux étapes dans le premier essai ?

Ouvrez [le dossier du premier essai](../../results/2026-11-17-baseline-7b-steady-noise-r1/). Dans son nom, `steady` signifie que le rythme demandé reste constant. **`r1` signifie première répétition**. Le script du lab a inscrit le nom du modèle (`qwen-7b-awq`) et la destination (`litellm`) dans [`meta.json`](../../results/2026-11-17-baseline-7b-steady-noise-r1/meta.json), la fiche d’identité du test.

Le programme a conservé son plan dans [`config.yaml`, lignes 45 à 53](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L45-L53). Ce fichier permet de savoir ce qu’on lui a demandé. Voici l’extrait simplifié.

```yaml
stages:
  - rate: 1.0
    duration: 60
  - rate: 1.0
    duration: 300
```

Chaque tiret commence une étape (*stage*). `rate` indique combien de questions envoyer par seconde. `duration` indique pendant combien de secondes. Une nouvelle question part même si la précédente attend encore sa réponse.

```text
r1 · première répétition
│
├── stage_0 · échauffement    1 ×  60 secondes =  60 questions
│   On laisse le service commencer à travailler.
│
└── stage_1 · mesure          1 × 300 secondes = 300 questions
    On mesure l’attente quand le service travaille déjà.

    Total de l’essai                            360 questions
```

Le programme commence à compter à zéro. **`stage_1` est donc la deuxième étape de `r1`.** On retrouve les mêmes étapes dans `r2` et `r3`. Sur les 1 080 questions envoyées, on compare les 300 questions de mesure de chaque essai, soit 900 au total.

<a id="collecte"></a>
## 3. Comment a-t-on récupéré les mesures depuis AKS ?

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

[Voir la commande qui écrit le journal et refaire la vérification hors ligne](01-lire-les-fichiers.md#origine) · [Pourquoi 306,55 s pour 300 s d’envoi ?](01-lire-les-fichiers.md#client)

## 4. Que contient `stage_1_lifecycle_metrics.json` ?

**C’est le bilan des 300 questions de la phase de mesure.** Dans [les réglages du rapport](../../results/2026-11-17-baseline-7b-steady-noise-r1/config.yaml#L73-L78), `per_stage: true` demande un bilan par étape et `per_request: false` désactive le rapport par question.

| Partie du nom | Ce qu’elle vous dit |
|---|---|
| `stage_1` | On lit les cinq minutes de mesure. |
| `lifecycle` | On suit la vie d’une demande, de l’envoi à la fin de la réponse. |
| `metrics` | Le programme a calculé des nombres à partir de ces observations. |
| `.json` | Les accolades regroupent les informations. Les mots entre guillemets nomment les valeurs. |

[Ouvrez le vrai rapport](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json). Les noms se répètent. Pour trouver le bon chiffre, cherchez d’abord le nom du groupe avec **Ctrl+F**, puis le champ à l’intérieur.

### A. Le test a-t-il envoyé les 300 questions prévues ?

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

### B. Les 300 demandes ont-elles réussi ?

Dans [`successes`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L25-L28), `count` vaut **300**. Dans [`failures`](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L255-L258), il vaut **0**. Le taux de réussite technique est donc **300 ÷ 300 × 100 = 100 %**.

Une réponse peut réussir et arriver très tard. C’est pourquoi on vérifie maintenant les délais.

### C. Combien de temps avant les premiers mots ?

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

### D. Et pour recevoir la réponse complète ?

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

## 5. Pourquoi refaire le test ? D’où vient le « bruit » ?

On refait le même exercice deux fois. Dans chaque rapport, on prend **le même champ**, `time_to_first_token` puis `p95`, sur les **300 réponses réussies** de `stage_1`.

| Répétition | Attente du premier texte au milieu du groupe | Attente du premier texte au p95 |
|---|---:|---:|
| [`r1` · première mesure](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L76-L91) | 0,653 s | **1,652 s** |
| [`r2` · deuxième mesure](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L76-L91) | 0,666 s | **1,954 s** |
| [`r3` · troisième mesure](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L76-L91) | 0,786 s | **2,855 s** |

**De combien le p95 a-t-il bougé ?** On retire la plus petite valeur de la plus grande. Cette différence s’appelle l’**étendue**.

**2,855 − 1,652 = 1,203 s** d’écart entre les répétitions.

C’est cette variation qu’on appelle ici le **bruit de mesure**. On l’observe en répétant l’essai. On sait par exemple que les textes générés changent. La longueur moyenne des questions passe de [509 tokens au premier essai](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json#L197-L201) à [522 au troisième](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L197-L201). Ces fichiers ne disent pas quelle part de l’écart vient de la longueur des textes, de la file ou du réseau.

<a id="4-décider-si-un-changement-a-un-effet-doc-calcul"></a>
## 6. Que répondre au collègue ?

> Le délai avant les premiers mots a déjà varié de plus d’une seconde au p95 avec le même réglage. Une demi-seconde gagnée sur un seul passage ne suffit donc pas à attribuer le gain au changement.

Pour le vérifier, gardez la version actuelle **A** et préparez **B** avec un seul changement. Alternez plusieurs essais A et B avec les mêmes questions et le même rythme. Comparez les délais **et** les échecs. Si les requêtes lentes se mettent à échouer, le p95 des réussites peut baisser alors que le service se dégrade.

**À retenir** · Pour lire un nouveau rapport, vérifiez dans l’ordre le nombre d’envois, les réussites, les échecs, puis le délai qui correspond à la plainte.

<a id="3-enquêter-sur-les-55--annoncés"></a>
<a id="debit"></a>
## 7. Le chat produit 5,5 % de texte en plus par seconde. Répond-il plus vite ?

> « Le tableau de bord est passé de 140,9 à 148,7 tokens par seconde. Peut-on annoncer aux utilisateurs qu’ils attendent moins ? »

Pour le savoir, on va vérifier **combien de texte** le serveur produit, **combien de réponses** il termine et **combien de temps** les utilisateurs attendent. Ce sont trois questions différentes.

### A. Comment produire plus de texte avec autant de réponses ?

Imaginez deux séries de dix questions. Dans la première, on demande une définition courte. Dans la seconde, on demande aussi un exemple. Les chiffres ci-dessous sont fictifs. Chaque carré représente 100 tokens, des morceaux de texte.

```text
                          Texte produit en une minute
10 réponses courtes       ■■■■■■■■■■              1 000 tokens
10 réponses détaillées    ■■■■■■■■■■■■■■■■■■■■    2 000 tokens
```

Le **débit de texte** double, de 1 000 ÷ 60 ≈ **16,7 tokens/s** à 2 000 ÷ 60 ≈ **33,3 tokens/s**. Pourtant, dans les deux cas, on termine dix réponses en une minute. Pour savoir quand la première ligne apparaît, il nous manque encore le chronomètre.

### B. D’où viennent les 5,5 % du lab ?

Reprenons les **vrais essais 2 et 3** sur Qwen 7B et la T4. Le chiffre annoncé compare ces deux répétitions du même réglage. Dans les deux fichiers `stage_1_lifecycle_metrics.json` produits par inference-perf, ouvrez [le débit de l’essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L108-L115) et [celui de l’essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L108-L115). Sous `throughput` (« débit »), lisez `output_tokens_per_sec`.

1. **Combien de texte en plus chaque seconde ?** 148,7 − 140,9 = **7,8 tokens/s**.
2. **Que représente cet écart par rapport au départ ?** On divise par 140,9, le débit de l’essai 2. On multiplie par 100 pour exprimer le résultat en pourcentage. **7,8 ÷ 140,9 × 100 ≈ 5,5 %**.

Pour comprendre cet écart, lisez maintenant `output_len` puis `mean`. C’est le nombre moyen de tokens par réponse selon le client. Il passe de [144,24](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L216-L218) à [151,72](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L216-L218). Voici comment on retrouve les débits.

```mermaid
flowchart TD
    A["Même consigne · 1 question par seconde"] --> B["Essai 2 · 300 réponses"]
    A --> C["Essai 3 · 300 réponses"]
    B --> D["144,24 tokens par réponse en moyenne"]
    C --> E["151,72 tokens par réponse en moyenne"]
    D --> F["43 273 tokens en 307,14 s"]
    E --> G["45 515 tokens en 306,11 s"]
    F --> H["140,9 tokens par seconde"]
    G --> I["148,7 tokens par seconde"]
```

On utilise les moyennes avant arrondi pour calculer les totaux. La durée inclut la fin des réponses encore en cours après les cinq minutes d’envoi. [Refaire les calculs avec les champs du JSON](01-approfondir-mesures.md#debit).

**La longueur moyenne a augmenté de (151,72 − 144,24) ÷ 144,24 × 100 ≈ 5,2 %.** Le service a terminé 300 réponses en presque autant de temps. L’essentiel des 5,5 % vient donc du fait que les réponses contenaient davantage de texte. Ce test à une question par seconde ne mesure pas combien d’utilisateurs le service pourrait accepter au maximum.

### C. Que voit la personne devant son écran ?

Le **p95** est le délai dans lequel environ 95 % des réponses réussies commencent ou finissent, selon la colonne du rapport. Comparez les valeurs de [l’essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json#L25-L115) et de [l’essai 3](../../results/2026-11-17-baseline-7b-steady-noise-r3/stage_1_lifecycle_metrics.json#L25-L115).

| Mesure | Essai 2 | Essai 3 | Ce qu’on observe |
|---|---:|---:|---|
| Texte produit par seconde | 140,9 tokens | 148,7 tokens | +5,5 % de texte |
| Réponses terminées par seconde | 0,977 | 0,980 | +0,3 %, presque stable |
| Attente avant le premier texte au p95 (TTFT) | 1,954 s | 2,855 s | **0,901 s de plus** |
| Attente jusqu’à la fin au p95 | 22,71 s | 33,15 s | **10,44 s de plus** |
| Échecs | 0 sur 300 | 0 sur 300 | Toutes les demandes ont abouti |

Pour la plainte sur l’écran vide, on compare les deux TTFT. **2,855 − 1,954 = 0,901 s**. Rapportée à l’attente de départ, la hausse vaut **0,901 ÷ 1,954 × 100 ≈ 46,1 %**. Ce pourcentage décrit la hausse du délai au p95. Il ne donne pas la proportion d’utilisateurs touchés.

<details>
<summary>À vous · Retrouver la variation du nombre de réponses par seconde et du temps total</summary>

Pour chaque ligne, soustrayez la valeur de l’essai 2 à celle de l’essai 3. Divisez l’écart par la valeur de l’essai 2, puis multipliez par 100.

- **Réponses terminées par seconde** · (0,980 − 0,977) ÷ 0,977 × 100 ≈ **+0,3 %**. Les deux essais ont servi presque autant de demandes par seconde.
- **Temps total au p95** · (33,15 − 22,71) ÷ 22,71 × 100 ≈ **+46 %**. Le délai jusqu’à la fin a augmenté lui aussi.

</details>

**Verdict du lab.** À l’essai 3, le service a produit davantage de texte par seconde et les utilisateurs ont attendu plus longtemps au p95. Les réponses plus longues expliquent l’essentiel du gain de débit. La cause de l’attente supplémentaire reste inconnue. Les trois essais répètent la même configuration de référence. Aucune nouvelle version de vLLM n’a été évaluée ici.

### D. En production, faut-il poursuivre le déploiement ?

**Scénario fictif.** Vous testez une nouvelle version de vLLM sur une petite part du trafic. L’équipe a fixé comme objectif un p95 du premier token inférieur ou égal à **2 s**. Vous observez les mêmes valeurs que dans le tableau. La version actuelle tient l’objectif à 1,954 s. La nouvelle le dépasse à 2,855 s. Que faites-vous ?

```mermaid
flowchart TD
    A["La nouvelle version respecte-t-elle le délai de 2 s au p95 ?"] -->|Non| B["Suspendre l’extension du déploiement"]
    A -->|Oui| C["Vérifier la durée totale, les erreurs et les expirations"]
    C -->|Dégradation| B
    C -->|Objectifs tenus| D["Étendre progressivement et surveiller"]
    B --> E["Limiter l’impact puis comparer les deux versions à charge égale"]
```

1. **Protéger les utilisateurs.** Garder la version actuelle disponible. Si les retards persistent sur la nouvelle version, rediriger le trafic concerné vers l’ancienne après avoir vérifié sa capacité.
2. **Vérifier la comparaison.** Rejouer les mêmes questions sur chaque version, au même rythme, avec les mêmes limites de longueur. Contrôler les longueurs réellement obtenues et répéter les tests.
3. **Chercher où le temps se perd.** Si le premier texte tarde, vérifier la file d’attente et le temps de traitement de la question. Si le texte commence vite puis avance lentement, regarder [le temps entre les tokens](01-approfondir-mesures.md#entre-tokens). Vérifier aussi l’activité du GPU et la mémoire disponible sur la carte pendant la même période.

**À dire en entretien** · « Sur notre T4, le débit de texte a augmenté de 5,5 %. Les réponses étaient 5,2 % plus longues et le TTFT au p95 a augmenté de 0,901 seconde. Avant d’annoncer un gain pour les utilisateurs, je comparerais les deux versions à charge identique et je vérifierais les délais et les échecs. »

[Refaire la comparaison dans le carnet](CARNET.md#module-1) · [Essayer l’atelier](atelier.html#module-1) · [Module 2 · Combien de temps avant les premiers mots ?](02-classes-de-charge-et-sli.md)

### Si vous voulez vérifier un autre chiffre

- [Quel fichier ouvrir parmi les 11 du dossier ?](01-lire-les-fichiers.md) Retrouvez les réglages, les unités, les avertissements et les rapports du serveur.
- [Comment a-t-on obtenu 29,1 % de variation ?](01-approfondir-mesures.md#variation) Refaire le calcul sur les trois p95.
- [Pourquoi le gain de 5,5 % change-t-il si on part du premier essai ?](01-approfondir-mesures.md#reference) Changer la valeur de départ et refaire le calcul.
- [Puis-je recalculer le p95 moi-même ?](01-approfondir-mesures.md#recalculer) Utiliser un essai qui a conservé le détail de chaque question.
