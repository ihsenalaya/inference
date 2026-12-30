# Module 2 · Vérifier un chiffre ou changer d’usage

[Retour au cours](02-classes-de-charge-et-sli.md) · [Passer au module 3](03-slo-et-budget-derreur.md)

Cette fiche est facultative. Ouvrez la question qui vous intéresse. Les premières réponses reprennent le test sur documents de Qwen 7B.

## Refaire les calculs du test sur documents

<details>
<summary>Comment retrouver les 60 questions et calculer les 30,92 s de la ligne 55 ?</summary>

Dans [`requests.csv`](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv#L55), la ligne 1 contient les noms des colonnes. La tâche de test crée ce tableau à partir des mesures d’inference-perf. Dans [le fichier qui décrit la tâche](../../gitops/bench/templates/job.yaml), cherchez `requests.csv` pour retrouver la conversion.

Le fichier contient 66 envois. Le [plan de charge](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/config.yaml) prévoit 60 s d’échauffement pour préparer le service, puis 600 s de mesure à 0,1 requête par seconde, soit en moyenne une toutes les dix secondes.

Le [calcul du client](../../tests/goodput.py) retient les requêtes **envoyées pendant les 600 dernières secondes d’envoi**. Il attend leur résultat, même s’il arrive après la fin des envois. Ici, les lignes 8 à 67 correspondent aux 60 requêtes retenues.

La colonne `start` utilise le chronomètre du banc. Le dernier départ vaut environ 24 278,913 s. En remontant de 600 s, on obtient 23 678,913 s. Le départ de la ligne 7 vaut environ 23 656,583 s, avant cette limite. Celui de la ligne 8 vaut 23 687,647 s, après la limite.

À la **ligne 55**, vous trouverez les valeurs suivantes, arrondies ici à quatre décimales.

| Colonne | Valeur | Sens |
|---|---:|---|
| `start` | 24 161,5618 | Instant de l’envoi, en secondes sur le chronomètre du banc |
| `end` | 24 192,4787 | Instant de fin sur le même chronomètre |
| `ttft` | 5,1194 | Secondes écoulées avant le premier token |
| `error` | 0 | Aucune erreur signalée par le client |

1. La requête a réussi puisque `error = 0`.
2. Le premier token est arrivé en **5,1194 s**, sous la limite de 10 s.
3. La réponse s’est terminée après `24 192,4787 − 24 161,5618 = 30,9169 s`. Elle dépasse la limite de 30 s d’environ **0,92 s**.

La ligne 55 compte donc parmi les réponses qui commencent à temps. Elle sort du groupe de celles qui respectent **les deux** délais. Si vous lui ajoutiez encore son TTFT, vous compteriez deux fois l’attente initiale.

</details>

<details>
<summary>Comment vérifier les cinq débuts tardifs et les deux fins tardives ?</summary>

Ouvrez le [résumé du client](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json). Le champ `requests` vaut 60 et `errors` vaut zéro. Vous pouvez donc examiner les 60 réponses réussies. Les valeurs `bad_ttft = 5` et `bad_e2e = 2` donnent les retards de début et de fin.

Voici le classement obtenu en relisant les lignes du CSV. Pour vérifier le résultat, cherchez les lignes 23 à 27, puis 15 et 55.

| Sur 60 réponses réussies | Fin à temps | Fin tardive | Total |
|---|---:|---:|---:|
| Début à temps | **53** | 2 | **55** |
| Début tardif | 5 | 0 | 5 |
| Total | **58** | 2 | **60** |

Pour vérifier le calcul, faites deux tests sur chaque ligne. `ttft` dépasse-t-il 10 secondes ? La différence `end − start` dépasse-t-elle 30 secondes ? Les lignes 23 à 27 échouent au premier test. Les lignes 15 et 55 échouent au second. Ici, aucune ligne ne figure dans les deux groupes.

Si une même réponse avait commencé **et** fini en retard, la retirer deux fois aurait faussé le résultat. C’est pourquoi [`goodput.py`](../../tests/goodput.py) vérifie les deux conditions sur la même ligne.

</details>

<details>
<summary>Les cinq retards se sont-ils produits au même moment ?</summary>

Vous savez maintenant que cinq réponses ont mis plus de 10 s à commencer. Avant d’accuser le modèle, vérifiez **quand les cinq demandes ont été envoyées**. Voici les lignes concernées du [CSV du 7B](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/requests.csv), rangées cette fois dans l’ordre des départs. Les temps sont exprimés en secondes.

| Ligne | Départ `start` | Fin `end` | TTFT |
|---:|---:|---:|---:|
| 25 | 23 839,326 | 23 868,035 | 10,64 |
| 26 | 23 839,970 | 23 868,065 | 13,21 |
| 23 | 23 844,878 | 23 866,456 | 13,62 |
| 27 | 23 848,519 | 23 868,143 | 13,27 |
| 24 | 23 852,489 | 23 866,572 | 13,40 |

1. Du premier au dernier départ, il s’est écoulé `23 852,489 − 23 839,326 = 13,163 s`. Les cinq départs se concentrent donc sur **environ 13 s** au cours d’un essai de 600 s.
2. À l’instant du dernier départ, aucune des quatre demandes précédentes n’est terminée. Les lignes 21 et 22 du CSV montrent deux autres requêtes encore en cours à ce moment-là.
3. Le client a donc **sept requêtes simultanément en cours** à cet instant. Certaines peuvent être en calcul, d’autres en attente ou encore en transit.

Le [résumé serveur](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/server_window.json) donne une file moyenne d’environ 0,05 requête sur 570 s. Cette moyenne peut masquer un épisode bref. Elle ne permet pas de savoir combien des sept demandes attendaient précisément à cet instant.

**Votre prochaine vérification** serait de rapprocher les départs du client de l’évolution de la file et du nombre de requêtes déjà prises en charge par le moteur. Il faut d’abord relier le chronomètre du client à l’heure des mesures serveur. Pour tester l’effet des arrivées groupées, vous pourriez ensuite comparer les mêmes textes envoyés régulièrement puis par groupes, au même débit moyen. Les archives montrent un regroupement des retards. Leur cause reste à établir.

</details>

<a id="debit"></a>
## Faut-il diviser par des demandes ou par des secondes ?

Le **débit utile**, ou *goodput*, mesure combien de requêtes par seconde ont réussi dans tous les délais de leur classe. Dans le [bilan de l’essai sur documents](../../results/2026-11-17-baseline-7b-long-prompt-class-nominal/goodput.json), le champ `good` indique ce nombre de requêtes. La durée de la période d’envoi figure dans `window_s`.

- Pour connaître la part des envois conformes, divisez **53 par 60 envois**, soit 88,3 %.
- Pour connaître le débit utile, divisez **53 par 600 secondes**, soit environ **0,088 requête/s** ou **5,3 par minute**.

Le premier calcul donne une proportion. Le second donne un rythme. Ici, « utile » signifie que la requête a réussi dans les délais fixés. Il faudrait une autre évaluation pour vérifier la justesse du texte.

**Et si certaines demandes échouent ?** Dans [le cas du module 8](08-mise-en-situation.md), 150 questions ont été envoyées et 144 ont reçu une réponse sans erreur. Pour connaître la part des envois servis à temps, gardez les **150 envois**. Pour étudier seulement la lenteur des réponses réussies, indiquez clairement que vous examinez **144 réussites**. Un échec ne doit pas disparaître du bilan de l’utilisateur.

<details>
<summary>Exemple avec un lot de 2 100 demandes</summary>

Le [rapport du lot 1,5B](../../results/2026-11-17-small-fp16-batch-class/stage_1_lifecycle_metrics.json) compte 2 100 demandes prévues en 300 s. Leur envoi a pris 504,62 s et les 2 100 réponses ont été obtenues en 578,63 s. Le [résumé du client](../../results/2026-11-17-small-fp16-batch-class/goodput.json) compte 1 112 réponses conformes sur les 300 dernières secondes d’envoi.

Calculez le débit demandé, le rythme réel des envois, le débit de réussites du palier complet et le débit utile du client. Peut-on dire que le lot tient 7 req/s puisque tous les envois retenus sont conformes ?

| Ce qu’on mesure | Calcul | Résultat |
|---|---|---:|
| Débit demandé | 2 100 ÷ 300 s | 7 req/s |
| Rythme d’envoi réel | 2 100 ÷ 504,62 s | 4,16 req/s |
| Débit de réussites du palier complet | 2 100 ÷ 578,63 s | 3,63 req/s |
| Débit utile du client | 1 112 ÷ 300 s | 3,707 req/s |

Le banc n’a pas tenu la cadence demandée. Tous les envois retenus ont reçu une réponse en moins de 300 s, mais cet essai ne démontre pas une capacité de 7 req/s. Le débit utile dépasse légèrement celui du palier complet parce que la période et les requêtes retenues diffèrent. [Revoir les quatre calculs dans le dossier SRE](../sre/SLO.md#quatre-débits-pour-un-même-lot).


</details>

## Pourquoi changer de délai selon l’usage ?

Le lab regroupe les questions qui répondent au même besoin dans une **classe de charge**. Le [script des essais](../../tests/classes.sh) choisit le type de texte à envoyer, appelé **profil**. L’équipe a défini les délais de chaque classe dans [`values.yaml`](../../gitops/observability/config/values.yaml), sous `slo` puis `classes`.

Quand vous joignez des documents, le modèle lit une entrée plus longue avant de répondre. Dans une application **RAG** (*Retrieval-Augmented Generation*), un programme recherche d’abord les documents pertinents et les ajoute à la question. Le **banc de charge**, le programme qui simule les utilisateurs du lab, envoie directement un long texte au service. Le temps de recherche des documents reste hors de l’essai.

| Classe | Ce que le banc de charge simule | Premier token attendu | Réponse terminée |
|---|---|---:|---:|
| [Chat](../../gitops/bench/profiles/interactive.yaml) (`interactive`) | Question courte, réponse affichée au fil de l’eau | ≤ 5 s | ≤ 30 s |
| [Documents](../../gitops/bench/profiles/long-prompt.yaml) (`rag`) | Texte long à lire, réponse courte | ≤ 10 s | ≤ 30 s |
| [Conversation](../../gitops/bench/profiles/multi-turn.yaml) (`multiturn`) | Échanges successifs avec un historique qui s’allonge | ≤ 5 s | ≤ 30 s |
| [Lot](../../gitops/bench/profiles/batch.yaml) (`batch`) | Beaucoup de demandes à traiter en arrière-plan | Aucun seuil | ≤ 300 s |

Le signe **≤** inclut la limite. Un premier token reçu à 10,000 s respecte le délai de la classe documents. À 10,001 s, il le dépasse. Utilisez les durées avant arrondi pour classer les réponses.

Imaginez maintenant une réponse qui commence en 7 s et se termine en 24 s, sans erreur. Elle respecte les deux délais pour les documents. Son début est trop tardif pour le chat. Si vous mélangez ces deux usages avant de compter, vous perdez l’information dont vous avez besoin pour choisir une action.

<details>
<summary>Approfondir · Du type de requête à son nom dans les mesures</summary>

Le **profil** indique au banc quelles requêtes envoyer. La **classe** indique comment les juger. La **passerelle** LiteLLM, qui transmet les demandes au modèle, distingue les clients grâce à des clés d’accès. Le lab affecte une clé à chaque classe et utilise son nom public, l’alias, pour regrouper les mesures.

| Profil du banc | Forme des requêtes prévue par le profil | Alias utilisé dans le lab |
|---|---|---|
| `interactive` | 64 à 512 tokens en entrée, 32 à 256 en sortie | `lab-interactive` |
| `long-prompt` | 2 000 à 3 500 tokens en entrée, 16 à 64 en sortie | `lab-rag` |
| `multi-turn` | 2 consignes initiales de 256 tokens, chacune partagée par 8 utilisateurs, soit 16 conversations | `lab-multiturn` |
| `batch` | 256 à 1 024 tokens en entrée, 128 à 384 en sortie | `lab-batch` |

Le [script des classes](../../tests/classes.sh) fait cette correspondance. Les [règles de suivi](../../gitops/observability/config/templates/slo.yaml) sélectionnent l’étiquette `api_key_alias`. Si deux usages passent par la même clé, le regroupement par alias ne permet plus de les distinguer. Le moteur vLLM voit le calcul à réaliser et publie ici des mesures sans cette distinction par classe.

</details>

<details>
<summary>Que montrent les quatre essais sur un modèle plus petit ?</summary>

Le lab a également testé un modèle plus petit, de 1,5 milliard de paramètres. Dans le tableau, « TTFT » indique le délai avant le premier texte et « req/s » le nombre de requêtes par seconde. Voici ses quatre essais sur une carte NVIDIA T4. Le client a retenu les envois des 300 dernières secondes pour chacun. Les liens ouvrent les résumés.

| Classe | Débit demandé | Conformes / envois | Débit utile | TTFT médian | Durée totale p95 |
|---|---:|---:|---:|---:|---:|
| [Chat](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) | 2 req/s | 600 / 600 | 2,000 req/s | 0,12 s | 5,66 s |
| [Documents](../../results/2026-11-17-small-fp16-long-prompt-class/goodput.json) | 0,5 req/s | 137 / 150 | 0,457 req/s | 3,13 s | 30,04 s |
| [Conversation](../../results/2026-11-17-small-fp16-multi-turn-class/goodput.json) | 0,5 req/s | 144 / 150 | 0,480 req/s | 0,44 s | 6,41 s |
| [Lot](../../results/2026-11-17-small-fp16-batch-class/goodput.json) | 7 req/s | 1 112 / 1 112 | 3,707 req/s | 39,2 s | 146,4 s |

La médiane partage les attentes en deux moitiés. Le p95 est la durée sous laquelle se situent environ 95 % des durées observées parmi les réussites. Dans le lot, les réponses mettent souvent des dizaines de secondes à démarrer. Les 1 112 envois retenus respectent tous la seule limite de cette classe, finir en 300 s.

**Essayez sur les documents.** Le [lecteur de résultats](resultats.html#rag) montre un p95 de durée totale tout juste inférieur à 30 s au palier de mesure. Le tableau ci-dessus donne 30,04 s. Combien des 150 réponses ont vraiment fini en 30 s ou moins ? [Vérifier le calcul et comprendre l’écart](../sre/SLO.md#le-cas-limite-du-p95).

Pour la conversation, le p95 paraît court et pourtant six demandes manquent parmi les réponses conformes. Ouvrez le [rapport détaillé](../../results/2026-11-17-small-fp16-multi-turn-class/stage_1_lifecycle_metrics.json) et cherchez `400 - Context Window`. Le modèle accepte au plus 4 096 tokens de contexte, c’est-à-dire la place disponible pour l’historique, la nouvelle question et la réponse. Certaines conversations dépassaient déjà la limite avant même la génération.

Pour comparer les deux modèles, gardez en tête que les essais sur documents visaient 0,5 req/s pour le 1,5B et 0,1 req/s pour le 7B. Le [tableau des huit essais](../sre/SLO.md#2-mesures-par-classe) sert à décrire chaque situation. Pour isoler l’effet du modèle, il faudrait faire varier un seul facteur, comme au [module 1](01-mesurer-sans-se-tromper.md#4-décider-si-un-changement-a-un-effet-doc-calcul).

</details>

<details>
<summary>Approfondir · Que change une baisse du débit pour une conversation ?</summary>

À 2 req/s, le [premier essai du 1,5B](../../results/2026-11-17-small-fp16-multi-turn-class-2rps-context-overflow/goodput.json) comptait **456 erreurs sur 600 envois**, soit 76 %. À 0,5 req/s, le suivant affiche **6 erreurs sur 150**, soit 4 %.

Avec les mêmes 16 conversations et la même durée, envoyer moins de questions réduit le nombre de tours et la croissance des historiques. Les deux essais obtiennent chacun **144 réponses conformes en 300 s**, soit **0,48 réponse utile/s**. La proportion conforme s’améliore fortement, le nombre de réponses utiles reste le même.

Pour éviter de dépasser le contexte, il faut aussi surveiller sa longueur et décider quand résumer ou raccourcir l’historique. Une baisse du débit n’empêche pas une conversation assez longue de dépasser la limite.

</details>

<a id="client-serveur"></a>
## Que mesure-t-on à chaque endroit ?

| Où mesure-t-on ? | Question à laquelle on peut répondre | Limite de la mesure |
|---|---|---|
| Client, le banc qui envoie les requêtes | Cette demande particulière a-t-elle réussi dans les deux délais ? | Il voit le chemin testé. Il ne voit pas le détail du travail interne du modèle. |
| Passerelle LiteLLM | Quelle part des débuts de réponse est à temps pour la classe `rag` ? | Les indicateurs de début, de fin et d’erreur sont séparés. |
| Moteur vLLM | Combien de demandes sont en cours ou en attente ? | Ces mesures regroupent les classes qui passent par le moteur. |

**Commencez du côté où le problème est ressenti.** Ensuite, cherchez une explication dans les autres mesures sur la même période. Un écart entre deux tableaux peut provenir de la sélection des requêtes ou du mode de calcul.

<details>
<summary>Approfondir · Pourquoi le client voit-il 5,66 s et la passerelle 8,96 s ?</summary>

Le [client du chat 1,5B](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) mesure un p95 de durée totale de 5,664 s sur les envois retenus pendant 300 s. Le [relevé serveur](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) donne 8,9598 s pour LiteLLM et 8,9198 s pour vLLM sur 270 s.

Un **histogramme** conserve ici des compteurs cumulés par borne, par exemple le nombre de durées inférieures ou égales à 5 s, puis à 10 s. Si le p95 tombe entre ces bornes, le calcul estime sa position à l’intérieur de la tranche. Les valeurs individuelles de cette tranche sont perdues.

Le client classe les requêtes selon leur **instant d’envoi**. La passerelle enregistre les mesures quand les événements correspondants se produisent. Une réponse envoyée à la fin de la fenêtre peut être comptée par le client et se terminer après la fenêtre du serveur. L’écart `8,96 − 5,66` ne mesure donc pas le temps ajouté par la passerelle.

Pour évaluer un délai de 10 s, utilisez directement la borne de 10 s quand elle est disponible. La [configuration du lab](../../gitops/observability/config/values.yaml) choisit des limites correspondant aux bornes de LiteLLM.

</details>

<details>
<summary>Approfondir · Retrouver les indicateurs dans les fichiers techniques</summary>

| Mesure | Client, dans `requests.csv` | LiteLLM, par alias | vLLM, pour le moteur |
|---|---|---|---|
| Premier token | `ttft` | `litellm_llm_api_time_to_first_token_metric` | `vllm:time_to_first_token_seconds` |
| Suite de la réponse | `tpot`, moyenne par requête | `litellm_deployment_latency_per_output_token` | `vllm:inter_token_latency_seconds`, intervalles |
| Durée totale | `end − start` | `litellm_request_total_latency_metric` | `vllm:e2e_request_latency_seconds` |
| Résultat | `error` | `litellm_proxy_failed_requests_metric_total` et `litellm_proxy_total_requests_metric_total` | `vllm:request_success_total`, succès uniquement |

Le client conserve les échecs parmi les envois. La [règle de disponibilité](../../gitops/observability/config/templates/slo.yaml) filtre les codes HTTP qui décrivent le résultat de la demande. Elle exclut les erreurs de requête `400` de contexte trop long. Elle compte les codes `5xx` et `408` parmi les échecs, mais retire aussi tous les `4xx`, dont `408`, du total utilisé pour le ratio. Cette incohérence peut fausser le résultat en présence de délais dépassés signalés par `408`.

Les [règles de délai](../../gitops/observability/config/templates/slo.yaml) utilisent les compteurs d’histogramme de chaque classe séparément. Le [tableau 06](../../gitops/observability/config/dashboards/Lab/lab-slo.json) permet de retrouver ces mesures. Le [calcul du débit utile](../../tests/goodput.py) vérifie, lui, les conditions sur chaque ligne côté client.

</details>

[Retour au cours](02-classes-de-charge-et-sli.md) · [Passer au module 3](03-slo-et-budget-derreur.md)
