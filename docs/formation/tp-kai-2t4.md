# TP · Pourquoi le deuxième calcul attend-il une T4 ?

[Formation](README.md) · [Exercice interactif](atelier.html#tp-kai) · [Carnet](CARNET.md#tp-kai) · [TP llm-d](tp-llmd-2t4.md) · [Relevés du 23 décembre 2026](../../results/2026-12-23-tp-kai-2t4/)

**10 minutes, hors ligne.** Vous voyez un calcul en attente sur un cluster qui possède deux GPU. Avant de demander une troisième carte, quelle preuve cherchez-vous ?

## 1. Retrouver la carte disponible

Un **ordonnanceur** choisit sur quelle machine un pod Kubernetes peut démarrer. Dans ce TP, deux ordonnanceurs travaillent sur le même cluster AKS. Une T4 est installée sur chaque machine GPU.

| Machine | Qui choisit la machine ? | Travail confié à cette machine |
|---|---|---|
| Nœud finissant par `000002` | `default-scheduler`, l’ordonnanceur Kubernetes | Une copie du modèle Qwen 7B réserve une T4. |
| Nœud finissant par `000003` | `kai-scheduler`, l’ordonnanceur testé | Les calculs A et B demandent chacun une T4 entière. |

Le [relevé de configuration](../../results/2026-12-23-tp-kai-2t4/configuration.json) montre que Qwen a déjà un nœud et demande un GPU, bien que `ready` soit encore faux. Un modèle peut réserver sa carte pendant qu’il charge ses données. On n’a pas mesuré les performances du chat pendant ce test.

KAI Scheduler 0.19.3 a été installé temporairement sur le cluster existant. Les pods du TP portent le nom de la file `inflab-batch` et demandent explicitement KAI. Le partage fractionné est désactivé. Les [paramètres du TP](../../tests/kai/values.yaml) fixent un **plafond** de 1 GPU pour la file. Une **file** regroupe les travaux soumis aux mêmes règles de ressources. L’ordre d’arrivée seul ne garantit pas l’ordre d’exécution.

## 2. Diagnostiquer un pod en attente

Ouvrez [le relevé de la file](../../results/2026-12-23-tp-kai-2t4/file.json), à la section `observation`. À 16 h 20 min 33 s UTC, A est `Running` et B est `Pending`. Le champ `noeud` de B vaut `null`.

**À vous.** Combien de GPU la file demande-t-elle dans `requested` ? Combien a-t-elle obtenus dans `allocated` ? Dans [les événements du cluster](../../results/2026-12-23-tp-kai-2t4/evenements.json), cherchez `Unschedulable`. Quelle raison donne KAI ?

<details>
<summary>Corrigé · Distinguer une file pleine d’un téléchargement lent</summary>

La file demande **2 GPU** au total, un pour A et un pour B. Elle en a obtenu **1** pour A. À 16 h 20 min 49 s, le message `OverLimit` confirme que KAI refuse d’affecter B, car cela dépasserait le plafond de 1 GPU. B n’a encore aucun nœud sur lequel télécharger son image.

**Passer le plafond à 2 suffirait-il ?** Qwen réserve déjà l’autre T4. Tant que Qwen et A gardent leurs cartes, aucun GPU entier n’est disponible pour B. Inversement, même avec une carte libre, le plafond de 1 empêcherait B de rejoindre A. Pour mesurer l’effet du plafond seul, il faudrait comparer les limites 1 et 2 avec deux cartes disponibles pour ces mêmes calculs.

</details>

## 3. Mesurer l’attente et le calcul séparément

Les heures sont en UTC, à la seconde près. Relevez les champs `cree`, `place`, `debut` et `fin` dans les deux blocs de fin de [file.json](../../results/2026-12-23-tp-kai-2t4/file.json).

| Calcul | Création | Affectation au nœud | Début du conteneur | Fin |
|---|---|---|---|---|
| A | 16:20:17 | 16:20:19 | 16:20:19 | 16:21:10 |
| B | 16:20:24 | 16:21:13 | 16:21:13 | 16:21:20 |

**À vous.** Sur les 56 secondes qui séparent la création de B de sa fin, combien a-t-il passé à attendre un nœud ? Combien de temps s’est écoulé entre la fin de A et le démarrage de B ?

<details>
<summary>Corrigé · Retrouver les 49 secondes</summary>

[![Chronologie du calcul A de la seconde 2 à 53 et du calcul B de la seconde 56 à 63, après 49 secondes d’attente](kai-chronologie.svg)](kai-chronologie.svg)

B a passé **49 s sur 56** à attendre un nœud, soit **87,5 %** de son délai total. Pendant les **46 premières secondes** de cette attente, A tournait encore. Les **3 s** suivantes séparent la fin de A du démarrage de B. Les relevés ne disent pas quelle part de ces 3 s revient à KAI.

Le conteneur de B a tourné **7 s**. Même en divisant cette durée par deux, à attente égale, B finirait en 52,5 s au lieu de 56 s. Si ce délai pose problème, examinez d’abord quand une carte se libère et combien de GPU la file peut obtenir.

Les deux pods ont terminé avec le code 0 sur le même nœud. Le [programme de test](../../tests/kai/essai.py) a multiplié deux matrices de taille 1 024 × 1 024 remplies de 1 avec PyTorch sur CUDA. Le résultat attendu pour chaque case est 1 024. La case contrôlée était correcte sur chaque tâche. Le programme fait des pauses entre les produits pour maintenir la réservation. Le nombre de produits ne sert pas à comparer les performances des cartes.

</details>

## 4. Rédiger la relève

> KAI a signalé que la file `inflab-batch` avait atteint son plafond de 1 GPU. B a démarré sur la même carte 3 s après la fin de A et s’est terminé sans intervention. Pour ce travail différable, je conserve le plafond actuel.

A tournait déjà quand B a été créé. Cet essai montre que B a pu démarrer à son tour. Pour savoir comment KAI départage deux travaux en attente, il faudrait les observer tous deux en file au moment où une carte se libère.

**À retenir.** KAI décide quand et où un travail peut obtenir un GPU. Dans le [TP llm-d](tp-llmd-2t4.md), le routeur choisit quelle copie déjà disponible va traiter une question. Les deux délais se mesurent à des endroits différents.

L’expérience concernait uniquement [KAI Scheduler autonome](https://github.com/kai-scheduler/KAI-Scheduler/tree/v0.19.3). Après le test, les [sept inventaires de ressources contrôlés](../../results/2026-12-23-tp-kai-2t4/nettoyage.json) ont retrouvé les mêmes noms qu’avant l’installation. Les [deux réplicas et les tests de chat](../../results/2026-12-23-tp-kai-2t4/restauration.json) ont été vérifiés avant [l’arrêt Azure](../../results/2026-12-23-tp-kai-2t4/arret-azure.json).
