# Premier diagnostic · Le chat répond, mais il est lent

[Accueil SRE](README.md) · [Glossaire](GLOSSAIRE.md) · 10 minutes · hors ligne

**Votre mission** est de dire à quel moment l’utilisateur attend et de proposer la prochaine vérification. Travaillez d’abord avec les trois lignes ci-dessous. Elles proviennent du [fichier de requêtes du 17 novembre 2026](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv).

## 1. Que demandait-on au service ?

Le **client** est le programme qui envoie les questions et chronomètre les réponses. Dans cet essai, il imite une personne qui pose une question avec beaucoup de texte à lire.

Cet usage s’appelle ici **RAG**. Dans une application RAG, on cherche des documents utiles et on les joint à la question. Le lab simule le long texte envoyé au modèle. Il ne chronomètre aucune recherche documentaire.

Le modèle testé est Qwen 7B. Le « 7B » indique environ sept milliards de paramètres, les nombres appris par le modèle lors de son entraînement.

Pour compter une réponse comme **utile** dans cet exercice, vérifiez trois conditions.

- Le client a reçu une réponse sans erreur (`error = 0`).
- Le premier morceau de texte est arrivé **en 10 secondes ou moins** (`ttft`).
- La réponse s’est terminée **en 30 secondes ou moins** (`end − start`).

Ces limites viennent des [réglages de la classe `rag`](../../gitops/observability/config/values.yaml). Elles mesurent la rapidité du service. Il faudrait lire les réponses pour évaluer leur qualité.

## 2. À vous de classer trois réponses

Pour chaque ligne, décidez si la réponse est utile, si elle commence trop tard ou si elle finit trop tard. Le numéro de ligne inclut l’en-tête du fichier. Les durées sont arrondies.

| Ligne du fichier | Erreur | Premier token (TTFT) | Durée totale (E2E) |
|---:|---:|---:|---:|
| 9 | 0 | 3,12 s | 4,76 s |
| 15 | 0 | 4,92 s | 30,50 s |
| 23 | 0 | 13,62 s | 21,58 s |

<details>
<summary>Voir le corrigé des trois lignes</summary>

- **Ligne 9.** Les deux délais sont respectés.
- **Ligne 15.** La réponse commence à temps, puis finit une demi-seconde trop tard. L’utilisateur a attendu environ 25,58 s entre le premier morceau et la fin.
- **Ligne 23.** La réponse commence 3,62 s trop tard. Elle se termine pourtant bien avant 30 s.

Les trois requêtes ont réussi. **Une seule sur trois** respecte les deux délais. Ces exemples ont été choisis pour illustrer les trois cas. Pour mesurer la fréquence du problème, prenez toutes les requêtes de la période.

</details>

## 3. Passer des exemples à l’essai complet

Ouvrez le [résumé du client, `goodput.json`](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json). Le format JSON associe un nom à une valeur. Par exemple, `"requests": 60` signifie que le calcul retient 60 envois.

| Champ | Ce qu’il faut lire | Valeur |
|---|---|---:|
| `window_s` | Durée pendant laquelle on sélectionne les envois | 600 s |
| `requests` | Requêtes envoyées dans cette période | 60 |
| `errors` | Requêtes en erreur | 0 |
| `bad_ttft` | Réponses dont le début est trop tardif | 5 |
| `bad_e2e` | Réponses dont la fin est trop tardive | 2 |
| `good` | Réponses réussies qui respectent les deux délais | 53 |

**Pourquoi le fichier contient-il 66 requêtes ?** Le [plan de charge](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/config.yaml) prévoit d’abord 60 s d’échauffement pour laisser le service se stabiliser, puis 600 s de mesure. Le [calcul du client](../../tests/goodput.py) retient les envois des 600 dernières secondes. Les six premiers sont donc écartés ici.

**À vous.** Quelle part des envois respecte les deux délais ? Combien de réponses utiles cela représente-t-il par seconde ? Quel délai mérite votre attention en premier ?

<details>
<summary>Vérifier le calcul et lire un exemple de diagnostic</summary>

- **Part conforme** = 53 ÷ 60 = **88,3 %** des envois.
- **Débit utile**, ou *goodput* = 53 ÷ 600 = **0,088 requête utile par seconde**, soit **5,3 par minute** en moyenne.
- **Délai à examiner** = celui du premier token. Il a été dépassé cinq fois, contre deux pour la durée totale.

Utilisez le champ `good`. Soustraire systématiquement les deux compteurs de retards serait risqué. Une même réponse peut commencer **et** finir trop tard. Ici, le fichier montre que les sept retards concernent sept requêtes distinctes.

Voici ce que vous pourriez transmettre à un collègue.

> Sur le test RAG du 7B, 60 requêtes ont été envoyées en 10 minutes. Aucune n’a échoué, mais 53 seulement ont respecté les deux délais. Cinq ont attendu plus de 10 s avant le premier token. Je vérifierais d’abord si ces cinq envois ont coïncidé avec une file d’attente.

</details>

## 4. Chercher une cause sans la deviner

Le [résumé du serveur](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/server_window.json) indique `waiting = 0.0526`, soit environ **0,05 requête en attente en moyenne**, sur **570 secondes**. C’est une moyenne dans le temps. Une file peut être vide presque tout le temps et s’allonger brièvement.

Cette moyenne ne dit pas si la file était longue au moment des cinq retards. Pour le vérifier, il faudrait suivre son évolution pendant un nouvel essai et aligner les heures avec celles du client. Si la file reste vide pendant les retards, une autre piste est le temps que le modèle passe à lire le texte d’entrée, appelé **prefill**.

<details>
<summary>Facultatif · Refaire le calcul à partir du fichier CSV avec Python 3</summary>

Ouvrez Python 3 depuis la racine du dépôt, puis collez le bloc suivant. Il utilise uniquement la bibliothèque standard, lit le fichier local et affiche les résultats. Les seuils de 10 s et 30 s sont propres au RAG du lab.

```python
import csv
from pathlib import Path

dossier = Path("results/2026-11-17-baseline-7b-long-prompt-class-nominal")
lignes = list(csv.DictReader((dossier / "requests.csv").read_text().splitlines()))
fin = max(float(r["start"]) for r in lignes) + 0.000001
envois = [r for r in lignes if fin - 600 <= float(r["start"]) < fin]
succes = [r for r in envois if r["error"] == "0"]
debut_a_temps = [r for r in succes if r["ttft"] and float(r["ttft"]) <= 10]
fin_a_temps = [r for r in succes if float(r["end"]) - float(r["start"]) <= 30]
utiles = len([r for r in debut_a_temps if float(r["end"]) - float(r["start"]) <= 30])

print(len(lignes), len(envois), len(succes), len(debut_a_temps), len(fin_a_temps), utiles)
print(f"{utiles / len(envois):.1%} des envois, {utiles / 600:.3f} requête utile/s")
```

Vous devriez retrouver 55 débuts à temps, 58 fins à temps et 53 réponses qui respectent les deux délais.

```text
66 60 60 55 58 53
88.3% des envois, 0.088 requête utile/s
```

Pour compter les réponses utiles, on part des réponses qui ont commencé à temps et on vérifie leur durée totale. La microseconde ajoutée à `fin` permet d’inclure le dernier départ dans le calcul, comme dans `tests/goodput.py`.

</details>

**Étape suivante** · [Décider si un objectif est atteint et comprendre les alertes](SLO.md).
