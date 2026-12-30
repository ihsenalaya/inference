# Fiche pratique · Retrouver un chiffre dans les fichiers du lab

[Sommaire](README.md) · [Module 1, partie A](01-mesurer-sans-se-tromper.md) · [Module 1, partie B](01-approfondir-mesures.md)

> **La question de la fiche.** « On me donne un chiffre. Dans quel fichier puis-je le vérifier ? »

**Pourquoi cette fiche.** Un SRE ne répète pas un chiffre qu’il ne sait pas retrouver. Cette page vous montre où chercher. Lisez-la une fois, puis revenez-y au besoin. Aucune machine n’est nécessaire.

## 1. Lire le nom d’un dossier

Chaque essai possède un dossier dans `results/`. Son nom raconte déjà l’essentiel.

```text
2026-11-17 - baseline-7b - steady - noise - r1
   date         modèle       rythme   objectif  répétition
              Qwen 7B        régulier  étudier   numéro 1
                                       le bruit
```

## 2. Quelle question, quel fichier ?

| Ma question | Fichier à ouvrir | Ce que je cherche |
|---|---|---|
| Quel modèle, par quel chemin ? | `meta.json` | `model`, `target` |
| Quel rythme, combien de temps ? | `config.yaml` | `rate`, `duration` |
| Combien de réponses, quels délais ? | `stage_1_lifecycle_metrics.json` | `count`, `p95` |
| Et pour chaque requête ? | `requests.csv`, quand il existe | une ligne par question |
| Combien de réponses dans les délais ? | `goodput.json` | `good`, `requests` |
| Que faisait le serveur ? | `server_window.json` | `running`, `waiting`, `gpu_util` |
| Y a-t-il eu des avertissements ? | `validation.json` | `warnings` |

<a id="client"></a>
## 3. Trois bilans pour un même essai

Le banc écrit trois bilans. Ils décrivent les mêmes envois, découpés autrement.

```text
[ 60 questions ][            300 questions            ]
    stage_0                     stage_1
   échauffement                  mesure
[                   360 questions                     ]
                       summary
```

| Bilan | Contenu | p95 du premier mot | Quand l’utiliser |
|---|---|---:|---|
| `stage_0` | Échauffement | 1,703 s | Presque jamais |
| **`stage_1`** | Mesure | **1,652 s** | Pour comparer des essais |
| `summary` | Tout l’essai | 1,656 s | Pour vérifier le total |

**Le piège.** Ces trois nombres ne s’additionnent pas et ne se moyennent pas. `summary` contient déjà les deux autres.

<a id="lecture-json"></a>
## 4. Lire un fichier JSON sans se perdre

Un fichier JSON range les valeurs dans des boîtes qui s’emboîtent. On lit le chemin de haut en bas.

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

**Traduction.** Parmi les réussites (`successes`), dans les délais (`latency`), pour l’attente du premier token (`time_to_first_token`), le p95 vaut 1,652. Le point remplace notre virgule.

**La méthode en trois temps.**

1. Ouvrez [le rapport de mesure de l’essai 1](../../results/2026-11-17-baseline-7b-steady-noise-r1/stage_1_lifecycle_metrics.json).
2. Avec Ctrl+F, cherchez d’abord la boîte : `time_to_first_token`.
3. Cherchez ensuite la valeur à l’intérieur : `p95`.

| Champ | Ce qu’il mesure |
|---|---|
| `time_to_first_token` | Attente du premier mot (TTFT) |
| `time_per_output_token` | Temps entre deux tokens (TPOT) |
| `request_latency` | Durée totale (E2E) |
| `output_tokens_per_sec` | Débit de texte |
| `requests_per_sec` | Réponses terminées par seconde |
| `failures` puis `count` | Nombre d’échecs |

<a id="unite"></a>
## 5. Vérifier l’unité

`1.651653` : secondes ou millisecondes ? Se tromper change le résultat par mille. Le fichier `inference-perf.partial.stage_1.yaml` répond.

```yaml
time_to_first_token:
  units: s
  p95: 1.651653312549479
```

`units: s` signifie secondes. L’attente vaut donc 1,652 seconde, soit 1 652 millisecondes.

<a id="serveur"></a>
## 6. Quand un rapport affiche zéro

Dans ce dossier, les fichiers `..._prometheus_metrics.json` indiquent 0 requête et 0 seconde. Le test a-t-il eu lieu ? Oui : le client a reçu 300 réponses. C’est la collecte côté serveur qui n’a rien enregistré.

> **En production.** Un zéro peut signifier « rien ne s’est passé » ou « rien n’a été mesuré ». Avant de conclure, cherchez une deuxième source. Ici, le client prouve que les requêtes ont abouti. Une absence de mesure est elle-même un incident à traiter, car elle rend l’équipe aveugle.

<a id="controle"></a>
## 7. Avertissement ou échec ?

`validation.json` signale deux avertissements sur cet essai : un départ enregistré 1,1 milliseconde en avance, et une réponse dont le client et le serveur ne comptent pas le même nombre de tokens. Aucun des deux n’est un échec : `failures` vaut 0. On garde les 300 réponses.

<a id="origine"></a>
## 8. D’où viennent ces fichiers ?

1. Kubernetes lance une tâche temporaire sur une machine sans GPU. Le banc y tourne et chronomètre les réponses.
2. À la fin, la tâche écrit ses rapports dans son journal.
3. Le script `lab.sh` lit ce journal avec `kubectl logs`, en extrait les fichiers et ajoute `meta.json`.
4. Le dossier est enregistré dans Git.

**Pourquoi c’est utile à savoir.** Chaque étape peut casser. Si un fichier manque ou semble tronqué, vous savez où chercher : la tâche, son journal ou l’extraction.

## 9. S’entraîner

Ouvrez le [rapport de mesure de l’essai 2](../../results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json). Trouvez le nombre de questions, le nombre d’échecs, le p95 du premier mot et le débit de texte.

Vous pouvez aussi laisser Python lire le fichier, depuis la racine du dépôt.

```bash
python3 - <<'PY'
import json
r = json.load(open("results/2026-11-17-baseline-7b-steady-noise-r2/stage_1_lifecycle_metrics.json"))
print("questions :", r["load_summary"]["count"])
print("échecs    :", r["failures"]["count"])
print("p95 TTFT  :", round(r["successes"]["latency"]["time_to_first_token"]["p95"], 3), "s")
print("débit     :", round(r["successes"]["throughput"]["output_tokens_per_sec"], 1), "tokens/s")
PY
```

<details>
<summary>Corrigé de l’exercice</summary>

300 questions, 0 échec, un p95 de **1,954 s** et un débit de **140,9 tokens/s**. Ce sont les chiffres utilisés dans la partie B du module 1.

</details>

[Retour au module 1, partie A](01-mesurer-sans-se-tromper.md) · [Suite : module 1, partie B](01-approfondir-mesures.md)
