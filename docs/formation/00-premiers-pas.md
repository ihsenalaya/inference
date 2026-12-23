# Module 0 · Suivre une réponse du clic au dernier mot

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-0) · [Glossaire](../sre/GLOSSAIRE.md)

**15 min · Un fichier texte et une calculatrice suffisent.**

À la fin, vous saurez expliquer à quelqu’un ce que signifie « le chat a mis quatre secondes à répondre ».

## 1. Deux personnes attendent quatre secondes

Vous exploitez un chat. Il affiche la réponse au fur et à mesure. Ce mode s’appelle le *streaming*. Voici deux échanges **inventés** pour apprendre à lire les délais.

| Événement | Alice | Samir |
|---|---:|---:|
| Envoi de la question | 0 s | 0 s |
| Apparition du premier morceau de texte | 0,2 s | 3,8 s |
| Fin de la réponse | 4 s | 4 s |

Qui risque de croire que le chat a cessé de fonctionner ? Quelle mesure permettrait de distinguer les deux expériences ?

<details>
<summary>Vérifier mon intuition</summary>

Samir regarde un écran vide pendant 3,8 s. Alice voit une réponse commencer après 0,2 s. Les deux durées totales sont identiques. Pour cette plainte, on chronomètre d’abord le temps jusqu’au premier morceau de réponse.

</details>

## 2. Que se passe-t-il pendant cette attente ?

Un **modèle de langage** (LLM) génère une suite de petits morceaux de texte, les **tokens**. Un token peut représenter une partie de mot. Utiliser un modèle déjà entraîné pour produire la réponse s’appelle faire de **l’inférence**. Le texte donné au modèle, y compris les échanges précédents, forme son entrée ou *prompt*.

Dans le lab, un programme remplace les utilisateurs. Ce **client de test**, aussi appelé banc de charge, envoie des questions et chronomètre les réponses. Voici le [trajet habituel](../guide/02-architecture.md).

1. Le client envoie la question à **LiteLLM**, qui contrôle l’accès et reconnaît le modèle demandé.
2. La passerelle **Istio** demande au sélecteur **EPP** de llm-d quelle copie du moteur peut traiter la question. Elle lui transmet la requête.
3. Le moteur **vLLM** gère les requêtes en cours et l’attente. Il tourne dans un **pod**, une unité d’exécution gérée par Kubernetes sur une machine du cluster.
4. Le moteur utilise le **GPU**, une puce spécialisée dans les calculs en parallèle. Ici, c’est un NVIDIA T4. Le modèle traite d’abord le texte d’entrée (*prefill*), puis génère la suite token après token (*decode*).
5. Les morceaux de réponse reviennent au client par les passerelles. Le client enregistre ses propres temps.

Une longue attente initiale peut venir du trajet, de la file ou du traitement de l’entrée. Le chronomètre du client mesure leur effet cumulé. Pour localiser la cause, il faudra aussi des mesures côté serveur.

## 3. Dessiner les trois délais

Exemple fictif avec six tokens en sortie. Pour simplifier, chacun arrive séparément et la réponse se termine dès le sixième.

```text
Envoi                  1er     2e     3e     4e     5e     6e
0 s                    2 s    2,2 s  2,4 s  2,6 s  2,8 s  3 s
|----- attente ---------|------|------|------|------|------|
                         <------ cinq intervalles --------->
```

| Mesure | Question | Calcul dans cet exemple |
|---|---|---|
| **TTFT** (*time to first token*) | Combien de temps avant le début de la réponse ? | 2 − 0 = **2 s** |
| **E2E** (*end to end*) | Combien de temps jusqu’à la fin ? | 3 − 0 = **3 s** |
| **TPOT** (*time per output token*) | Après le premier token, combien de temps par token supplémentaire en moyenne ? | (3 − 2) / (6 − 1) = **0,2 s**, soit **200 ms** |

Un seul token en sortie ne donne aucun intervalle entre tokens. Avec plusieurs tokens, cette moyenne peut cacher une pause au milieu de la réponse. Le banc observe le flux reçu, qui peut livrer plusieurs tokens ensemble.

**À vous.** Une autre réponse commence après 1 s et se termine après 5 s. Elle contient 21 tokens. Quel délai a changé par rapport au dessin ? Les tokens suivants arrivent-ils en moyenne moins vite ?

<details>
<summary>Comparer mes calculs</summary>

Le début arrive plus tôt (TTFT de 1 s), la fin plus tard (E2E de 5 s). Les 20 intervalles durent 4 s en tout. Le TPOT reste de 200 ms. La réponse est plus longue.

</details>

## 4. Lire votre première vraie requête

Ouvrez le [fichier des envois du chat 1,5B](../../results/2026-11-17-small-fp16-interactive-class/requests.csv) dans un éditeur de texte. **1,5B** désigne un modèle d’environ 1,5 milliard de paramètres. Un fichier CSV est un tableau où chaque virgule sépare deux colonnes. Le point sert de virgule décimale.

Recherchez `18374.163805445`. Voici l’en-tête et la ligne correspondante.

```csv
start,end,input_tokens,output_tokens,ttft,tpot,error
18374.163805445,18376.890178425,512,146,0.21595455699934973,0.01719438781377715,0
```

1. Repérez `start` et `end`. Ces deux nombres sont des repères sur la même horloge, en secondes. Soustrayez-les pour obtenir une durée.
2. Comptez séparément les tokens reçus par le modèle et ceux qu’il a produits.
3. Lisez `ttft` et `tpot`. Multipliez par 1 000 pour passer des secondes aux millisecondes.
4. La colonne `error` vaut 1 en cas d’échec et 0 en cas de réussite. Ici, le chat demande un premier token en 5 s au plus et une fin en 30 s au plus. Les deux délais sont-ils respectés ?

<details>
<summary>Corrigé de la ligne CSV</summary>

Le modèle reçoit **512** tokens et en produit **146**. Le client reçoit le début après **216 ms** environ. Les tokens suivants prennent en moyenne **17,2 ms** chacun. La durée totale vaut 18 376,890 − 18 374,164 ≈ **2,73 s**.

La requête a réussi et respecte les deux délais. Vous pouvez vérifier l’ordre de grandeur avec 0,216 + 145 × 0,0172 ≈ 2,71 s. Utilisez toujours `end − start` pour la durée totale. La fin du flux peut arriver après le dernier token mesuré.

</details>

## 5. Passer d’une ligne à un essai

Ouvrez le [dossier du test](../../results/2026-11-17-small-fp16-interactive-class/). Gardez ces quatre questions à côté de vous.

| Question | Fichier à ouvrir | Ce que vous y trouvez ici |
|---|---|---|
| Qu’a-t-on demandé ? | [config.yaml](../../results/2026-11-17-small-fp16-interactive-class/config.yaml) | `rate` de 2 requêtes par seconde, 60 s d’échauffement pour préparer le système, puis 300 s de mesure |
| Que s’est-il passé pour chaque envoi ? | [requests.csv](../../results/2026-11-17-small-fp16-interactive-class/requests.csv) | Les requêtes des deux périodes, y compris l’échauffement |
| Combien de réponses ont réussi dans les délais ? | [goodput.json](../../results/2026-11-17-small-fp16-interactive-class/goodput.json) | `good` = 600 pour `requests` = 600 sur les 300 dernières secondes d’envoi |
| Que faisait la machine ? | [server_window.json](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) | Des mesures du serveur sur 270 s. Vérifiez `window_s` avant de comparer |

Le fichier `goodput.json` donne aussi un **p95** du TTFT d’environ 0,205 s. Cela signifie qu’environ 95 % des temps observés parmi les réponses réussies sont inférieurs ou égaux à cette valeur. Le **p50**, ou médiane, coupe la série triée en deux. Ni l’un ni l’autre n’indique le temps du pire cas.

**Dernière vérification.** La ligne que vous avez lue indique 216 ms. Est-ce possible alors que le p95 vaut 205 ms et que 600 réponses sur 600 sont dans les délais ?

<details>
<summary>Expliquer les trois chiffres ensemble</summary>

Oui. Cette réponse fait partie des plus lentes à commencer. Son TTFT dépasse le p95 de l’essai et reste très inférieur au seuil fixé de 5 000 ms. Le p95 décrit la série observée. Le seuil exprime une attente.

</details>

## Dans votre carnet

Écrivez deux phrases pour l’équipe du chat dans la [fiche du module 0](CARNET.md#module-0). Donnez le temps jusqu’au premier token de cette requête et sa durée totale, avec leurs unités. Expliquez pourquoi cette seule ligne ne permet pas de juger les 600 envois.

[Réviser ce module dans l’atelier](atelier.html#module-0) · [Suivant · Mesurer sans se tromper](01-mesurer-sans-se-tromper.md)
