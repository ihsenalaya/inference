# Lire les résultats du lab

**Une T4 et les mêmes 300 demandes.** [Comparer deux réglages du moteur](2026-12-30-aks-t4-rejeu-bc/README.md) et [comprendre la décision SRE dans le module 1, partie C](../docs/formation/01-comparer-deux-reglages.md).

**Le test affiche zéro erreur. Peut-on dire que le chat fonctionne bien ?** Sur un essai à deux requêtes par seconde, les 180 demandes ont abouti. Pourtant, pour certaines personnes, la réponse a pris plus d’une minute et demie. Voici comment retrouver ce que la ligne « succès » laisse de côté.

**Avec le dépôt sur votre ordinateur**, ouvrez [`docs/formation/resultats.html`](../docs/formation/resultats.html) dans votre navigateur. Gardez [`archives.js`](../docs/formation/archives.js) à côté du fichier. Vous pouvez explorer 42 essais et 80 paliers sans service externe. **Sur GitHub**, suivez les exemples et les liens vers les mesures ci-dessous.

**[Démarrage à froid sur deux T4 · 27 décembre 2026](2026-12-27-aks-t4/README.md)**. Cinq requêtes après remise en service d’AKS. Cette séance dispose de son propre [lecteur interactif](../docs/formation/aks-t4/atelier.html) et reste séparée des 42 essais de charge.

## 1. Quel délai voit l’utilisateur ?

Le **7B** est un modèle de langage d’environ sept milliards de paramètres. Le banc lui envoie des questions à une cadence donnée. Une période à cadence fixée s’appelle un **palier**.

Ouvrez le [palier à 2 requêtes par seconde](2026-11-17-baseline-7b-sweep/stage_3_lifecycle_metrics.json). Cherchez les champs suivants avec `Ctrl+F`.

| Question | Où lire le chiffre | Interprétation |
|---|---|---|
| Combien de questions ont été envoyées ? | `load_summary.count` | 180 envois. |
| Combien ont abouti ? | `successes.count` et `failures.count` | 180 succès, aucune erreur. La qualité du texte reste à évaluer. |
| Quand le texte commence-t-il à apparaître ? | `successes.latency.time_to_first_token.p95` | Pour environ 95 % des succès, le premier morceau de texte arrive en 4,21 s ou moins. |
| Quand la réponse est-elle terminée ? | `successes.latency.request_latency.p95` | Il faut aller jusqu’à 94,54 s pour couvrir environ 95 % des réponses complètes. |
| Combien de succès par seconde ? | `benchmark_time_seconds` et `successes.throughput.requests_per_sec` | 180 succès en 122,20 s, soit 1,47 par seconde, jusqu’à la fin des réponses. |

Le **p95** se lit sur une série de durées triées. La réponse située au p95 pour le premier token peut être différente de celle située au p95 pour la fin. Soustraire les deux chiffres ne donne donc pas le p95 du temps de génération.

**Décision.** Pour un chat, le lab vise un début en 5 s et une fin en 30 s. À [1 req/s](2026-11-17-baseline-7b-sweep/stage_1_lifecycle_metrics.json), le p95 total vaut 16,63 s. À [1,5 req/s](2026-11-17-baseline-7b-sweep/stage_2_lifecycle_metrics.json), il atteint déjà 44,30 s. C’est entre ces deux cadences que je resserrerais les essais, avec de vraies questions de chat. Cette première exploration utilise des textes synthétiques.

### À vous · Le service a-t-il récupéré ?

Dans le lecteur, passez de **3 à 4 req/s**. Le p95 du premier token chute de **39,19 à 6,55 s**. Quel chiffre vérifier avant de conclure ?

<details>
<summary>Vérifier mon raisonnement</summary>

À [3 req/s](2026-11-17-baseline-7b-sweep/stage_4_lifecycle_metrics.json), le p95 porte sur 270 succès pour 270 envois. À [4 req/s](2026-11-17-baseline-7b-sweep/stage_5_lifecycle_metrics.json), il ne reste que 15 succès pour 360 envois. **95,8 % des envois ont échoué.** Le p95 décrit ici les rares réponses qui ont abouti. Pour vérifier une récupération, réduisez la charge et observez ensemble la part de succès, la file et les délais.

</details>

## 2. Quels utilisateurs sont touchés ?

Une moyenne sur tout l’essai peut cacher le moment où le service se dégrade. Les exemples ci-dessous utilisent les **instants d’envoi** du fichier `requests.csv`. On reprend la période du [bilan client](../tests/goodput.py), puis on la divise en trois intervalles de même durée. Une réponse est conforme si elle réussit et respecte tous les délais de son usage.

| Usage et période analysée | Premier tiers | Milieu | Dernier tiers | Lecture et vérification à faire |
|---|---:|---:|---:|---|
| [Questions sur documents, 7B](2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv) · 600 s | 15/21 | 16/16 | 22/23 | Les cinq attentes initiales supérieures à 10 s surviennent au premier tiers. Rechercher un regroupement des envois et vérifier la file à ces instants. |
| [Conversation, 7B](2026-11-17-baseline-7b-multi-turn-class/requests.csv) · 300 s | 51/51 | 46/46 | 31/53 | Les 22 problèmes se concentrent à la fin. Distinguer les six refus pour contexte trop long des seize réponses tardives. |
| [Lot, 7B](2026-11-17-baseline-7b-batch-class/requests.csv) · 300 s | 39/207 | 31/103 | 121/121 | Les derniers envois ont tous abouti à temps. Ils ont pu finir bien après le dernier envoi. Vérifier les heures de fin avant de dater la récupération. |

Les fractions se lisent **réponses conformes / envois**. Pour le lot, les 238 erreurs durent toutes entre 300 et 301 s. Le [rapport du palier](2026-11-17-baseline-7b-batch-class/stage_1_lifecycle_metrics.json) classe ses erreurs comme expirations. Le [relevé serveur](2026-11-17-baseline-7b-batch-class/server_window.json) montre une file moyenne de 92,8 requêtes et un cache proche de sa limite. Ces indices justifient un essai à cadence réduite. La période serveur de 270 s ne permet pas de relier chaque expiration à un pic précis du cache.

## 3. Pourquoi deux fichiers donnent-ils des chiffres différents ?

| Écart observé | Comment le résoudre |
|---|---|
| **282 ou 238 erreurs** sur le lot 7B ? | Le [palier entier](2026-11-17-baseline-7b-batch-class/stage_1_lifecycle_metrics.json) compte 282 erreurs sur 750 envois étalés sur 426,76 s. Le [bilan client](2026-11-17-baseline-7b-batch-class/goodput.json) retient les 300 dernières secondes d’envoi, soit 238 erreurs sur 431. Commencez par aligner les périodes. |
| **29,9985 ou 30,0367 s** au p95 pour les documents du 1,5B ? | Même population, deux conventions de calcul. Pour savoir si 95 % terminent en 30 s, comptez les lignes du CSV. Il y en a 142 sur 150, il en fallait 143. [Refaire le calcul](../docs/sre/SLO.md#le-cas-limite-du-p95). |
| **7 ou 3,63 req/s** sur le lot 1,5B ? | Le banc visait 7, a envoyé 4,16 et a obtenu 3,63 succès par seconde sur le palier. Le temps d’envoi dépasse la durée prévue. [Retrouver les quatre débits](../docs/sre/SLO.md#quatre-débits-pour-un-même-lot). |

## 4. Quelle archive ouvrir ensuite ?

| Question | Point de départ |
|---|---|
| Quelle variation est normale entre deux essais ? | [Les trois répétitions de chaque modèle](../docs/sre/ETAT-DES-LIEUX.md) |
| Le deuxième réplica est-il arrivé à temps pour le pic ? | [La chronologie KEDA et les 960 succès du pic](../docs/BASELINE.md#7-keda-baseline-7b-keda-1-à-2-réplicas-2-nœuds-t4) |
| Plus de tokens par seconde améliorent-ils le chat ? | [Les mesures de la T4, y compris l’échauffement](../docs/gpu/07-resultats-seance.md#5-escalier-de-charge) |
| Le routage améliore-t-il les temps d’attente ? | [Le TP llm-d et les 480 requêtes](../docs/formation/tp-llmd-2t4.md) |
| Pourquoi le second calcul a-t-il attendu 49 s ? | [Le TP KAI Scheduler et les événements de la file](../docs/formation/tp-kai-2t4.md) |

Le lecteur regroupe les **42 essais de charge publiés** avec un résumé et des paliers. Il montre la répartition temporelle pour les **14 essais avec bilan client**. Les événements Kubernetes, les captures GPU et les règles d’alerte ont leurs propres guides. Un dossier sans rapport exploitable ne représente jamais zéro erreur.

<details>
<summary>Vérifier les calculs avec Python, sans contacter Azure</summary>

Depuis la racine du dépôt, ces commandes relisent les archives sans les modifier.

```bash
python3 -B tests/gen_resultats.py --check
python3 -B tests/test_resultats.py
```

La première compare les données affichées aux rapports et recalcule les fenêtres client. La seconde contrôle cinq exemples, dont les deux calculs du p95 et l’inversion des délais après 20 s dans le TP llm-d. La sélection des essais est explicite dans [le script de préparation](../tests/gen_resultats.py). Un nouvel essai local reste en dehors de cette sélection.

</details>

**Exemple de note de relève** — « Sur le test de conversation 7B, 128 des 150 envois ont réussi dans les délais. Les 22 incidents touchent le dernier tiers. Je vérifierais la longueur des historiques rejetés, puis la file pendant les 16 réponses tardives. Pour valider le changement, je rejouerais les mêmes conversations et comparerais les refus et les retards séparément. »

[Revenir au lab](../README.md) · [Voir la formation](../docs/formation/README.md) · [Consulter les mesures de référence](../docs/BASELINE.md)
