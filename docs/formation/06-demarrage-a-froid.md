# Module 6 · Être prêt avant le pic

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Glossaire complet](../sre/GLOSSAIRE.md)

> **La question du module.** « Un pic de quatre minutes arrive. Peut-on ajouter une copie du modèle au dernier moment ? »

| Fiche du module | |
|---|---|
| Niveau | Intermédiaire, après le module 5 |
| Durée | Environ 45 min |
| Vous saurez | Mesurer un démarrage, trouver l’étape qui bloque, calculer l’heure à laquelle il faut agir, chiffrer une réserve |
| Vous y gagnez | Le renfort arrive avant les utilisateurs, et non après |

## 1. Pourquoi ce module existe

Pour un site web classique, on ajoute un serveur en quelques secondes. Beaucoup d’équipes pensent que c’est pareil avec un GPU. Elles découvrent le contraire le jour d’un lancement.

**Ce que le lab a observé.** Pendant un pic de quatre minutes, une deuxième copie du modèle a été demandée automatiquement. Aucune requête n’a échoué : 960 réussites sur 960. Un tableau de bord qui compte seulement les erreurs affiche donc 100 %.

> **Côté utilisateur.** Pendant ce même pic, le p95 de l’attente du premier mot a atteint **59 secondes**. Celui de la réponse complète a atteint **3 minutes et 16 secondes**. La deuxième copie est devenue prête une fois le pic terminé.

## 2. Les mots du module

| Mot | Définition simple | Exemple |
|---|---|---|
| **Démarrage à froid** | Temps nécessaire quand rien n’est prêt. | 12 minutes pour une machine GPU neuve. |
| **Nœud** | Une machine du cluster Kubernetes. | Une machine Azure avec une carte T4. |
| **Pilote (driver)** | Logiciel qui permet au système d’utiliser la carte. | Il faut 3 à 4 minutes pour l’installer. |
| **Image** | Paquet qui contient le logiciel à lancer. | L’image de vLLM pèse environ 9 Go. |
| **Poids du modèle** | Les fichiers que le modèle doit charger pour répondre. | 5,29 Gio pour le 7B compressé. |
| **Prêt (`Ready`)** | Kubernetes a vérifié que le pod répond. | On peut lui envoyer du trafic. |
| **Copie (réplica)** | Un exemplaire du modèle, sur sa propre carte. | Deux copies, deux cartes T4. |
| **Mise à l’échelle automatique** | Le cluster ajoute ou retire des copies selon la charge. | KEDA le fait dans le lab. |

## 3. Étape 1 · Choisir le départ et l’arrivée du chronomètre

« Le démarrage prend douze minutes. » Cette phrase n’a aucun sens tant qu’on ne sait pas de quoi à quoi. Selon la question, on obtient des durées très différentes.

| Ma question | Départ | Arrivée | Durée dans le lab |
|---|---|---|---:|
| Quand le lab sera-t-il utilisable, en partant de rien ? | Début de la création de l’infrastructure | Modèle prêt | 18 min 55 s |
| Combien de temps pour une nouvelle machine GPU ? | Machine créée | Modèle prêt | 12 min 01 s |
| Combien de temps pour une copie de plus, la machine étant là ? | Décision d’ajouter une copie | Copie prête | 6 min 51 s |
| Combien de temps pour relancer seulement vLLM, tout étant sur la machine ? | Lancement de vLLM | Modèle prêt | De 42 s à 3 min 12 s |

**La bonne habitude.** Une durée s’écrit toujours avec ses deux bornes : « 12 min 01 s, de la création de la machine au modèle prêt ».

**Une seule mesure ne suffit pas.** La dernière ligne vient de quatre relances du même modèle, sur la même machine, le 30 décembre : 192, 90, 64, puis 42 secondes. La première est quatre fois et demie plus longue que la dernière. L’explication la plus probable est que des fichiers déjà lus restent en mémoire, mais le lab ne l’a pas vérifiée. Pour préparer un événement, on retient la mesure la plus longue.

## 4. Étape 2 · Découper le temps

**Pourquoi cet essai ?** On voulait savoir où partent les minutes, pour agir au bon endroit.

**Ce qu’on a fait.** On a relevé les heures de deux installations complètes, à partir des événements de Kubernetes. Entre les deux, l’équipe a apporté deux améliorations. L’installation A sert le modèle 7B. L’installation B sert le modèle 1,5B.

**Ce qu’on a trouvé.**

| Étape | A | B | Écart |
|---|---:|---:|---:|
| 1. Attente avant l’installation du pilote | 590 s | 317 s | **−273 s** |
| 2. Installation du pilote | 191 s | 221 s | +30 s |
| 3. Attente avant la planification | 37 s | 43 s | +6 s |
| 4. Téléchargement du modèle | 41 s | 24 s | −17 s |
| 5. Téléchargement de l’image vLLM | 215 s | 1 s | **−214 s** |
| 6. Chargement du modèle par vLLM | 154 s | 115 s | −39 s |
| **Total** | **1 228 s** | **721 s** | **−507 s** |

![Deux barres découpées en six étapes. L’installation A dure 20 min 28 s, l’installation B 12 min 01 s. Les deux plus grandes économies sont l’attente avant le pilote et le téléchargement de l’image.](img/06-demarrage.png)

*Figure 6.1 · Une fois le temps découpé, on voit où agir.*

#### Équation 6.1 · La durée totale d’un démarrage

**À quoi elle sert.** Reconstituer un délai et vérifier qu’aucune étape n’a été oubliée.

```math
T_{\text{total}} = t_1 + t_2 + \dots + t_k
```

t<sub>1</sub>, t<sub>2</sub>… sont les durées des étapes, dans l’ordre.

**La condition.** On additionne seulement des étapes **qui se suivent**. Deux étapes qui se déroulent en même temps ne s’additionnent pas : on compte la plus longue.

**Avec les chiffres du lab.** 317 + 221 + 43 + 24 + 1 + 115 = **721 s**, soit 12 min 01 s.

**Ce qu’on y gagne.** Le modèle lui-même ne se charge qu’à la fin, en moins de deux minutes. Les trois quarts du temps passent à préparer la machine. Optimiser vLLM en premier serait une erreur.

## 5. Étape 3 · Mesurer un gain sans se raconter d’histoire

#### Équation 6.2 · Le gain relatif

**À quoi elle sert.** Dire ce que représente une économie de temps.

```math
\text{gain} = \frac{\text{avant} - \text{après}}{\text{avant}} \times 100
```

**Avec les chiffres du lab.** (1 228 − 721) ÷ 1 228 × 100 ≈ **41 %**.

**Ce qu’on y gagne.** « 507 secondes de moins » ne dit rien si l’on ignore la durée de départ. « 41 % de moins » se comprend tout de suite.

Deux changements expliquent l’essentiel de la baisse.

| Changement | Idée | Effet observé |
|---|---|---|
| Installer le pilote plus tôt | Ne plus attendre que tous les autres logiciels soient en place | 590 → 317 s |
| Télécharger l’image à l’avance | L’image arrive pendant que le pilote s’installe | 215 → 1 s |

**Pourquoi 1 seconde ?** L’image pèse toujours 9 Go. Elle n’est pas téléchargée plus vite. Elle est téléchargée **pendant une autre étape**. Faire deux choses en même temps est souvent plus efficace que d’accélérer chacune.

> **Piège.** Le modèle a aussi changé entre A et B. Il y a eu une seule mesure de chaque côté. On peut dire « le démarrage est plus court de 507 secondes ». On ne peut pas dire « nos deux améliorations font gagner 507 secondes ». Souvenez-vous de la règle du module 1, partie B : un seul changement à la fois.

## 6. Étape 4 · Le pic de quatre minutes

**L’essai.** Deux machines GPU sont déjà allumées, une seule sert le modèle. Le trafic passe de 1 à 4 questions par seconde pendant quatre minutes. Le système décide seul d’ajouter une copie.

| Heure | Événement | Temps depuis la décision |
|---|---|---:|
| 00:59:29 | Décision d’ajouter une copie | 0 s |
| 01:00:13 | Modèle téléchargé | 44 s |
| 01:03:44 | Image vLLM téléchargée | 255 s |
| 01:06:20 | **Deuxième copie prête** | **411 s** |

![Le pic dure 240 secondes. La deuxième copie, demandée dès la première seconde, est prête après 411 secondes, soit 171 secondes trop tard.](img/06-pic.png)

*Figure 6.2 · Même en décidant à la première seconde du pic, le renfort arrive trop tard.*

#### Équation 6.3 · Le renfort arrive-t-il à temps ?

**À quoi elle sert.** Décider si l’ajout automatique de copies protège vraiment le service.

```math
\text{retard} = T_{\text{préparation}} - T_{\text{pic}}
```

Si le résultat est positif, la copie arrive après le pic.

**Avec les chiffres du lab.** 411 − 240 = **171 secondes trop tard**. Dans l’essai réel, la situation était pire : il a fallu une à deux minutes au système pour remarquer le pic et décider.

**Ce qu’on y gagne.** Une vérité simple : l’ajout automatique ne protège pas d’un pic plus court que le temps de préparation. Il sert pour une hausse longue, comme le début d’une journée de travail.

## 7. Étape 5 · Décider plus tôt

#### Équation 6.4 · L’heure de la décision

**À quoi elle sert.** Savoir à quelle heure lancer la préparation d’un événement connu.

```math
\text{heure de décision} = \text{heure du pic} - T_{\text{préparation}} - \text{marge}
```

**Exemple.** Le pic est prévu à midi. La préparation prend 6 min 51 s. Sans marge, il faut décider à 11:53:09. Une seule mesure ne suffit pas pour jouer à la seconde près. Avec dix minutes de marge, on décide à **11 h 43**.

**Ce qu’on y gagne.** L’heure est inscrite à l’avance dans le calendrier de l’équipe. Personne ne décide dans l’urgence.

**Que vérifier à 11 h 55 ?** Les deux copies sont prêtes, elles reçoivent toutes les deux du trafic, et les délais côté client sont bons.

### Quatre façons de se préparer

| Stratégie | Avantage | Inconvénient |
|---|---|---|
| **Garder une copie de réserve** | Prête immédiatement | On paie même quand elle dort |
| **Démarrer à heure fixe** | Peu coûteux si les pics sont réguliers | Inutile contre une surprise |
| **Raccourcir le démarrage** : image et modèle déjà sur la machine | Profite à tous les redémarrages, y compris après une panne | Demande du travail et du stockage |
| **Limiter les entrées pendant le pic** | Protège ceux qui sont déjà servis | Certains utilisateurs sont refusés ou patientent |

On les combine presque toujours.

#### Équation 6.5 · Le prix d’une réserve

**À quoi elle sert.** Comparer le coût d’une carte qui attend au coût d’un service qui ralentit.

```math
\text{coût} = \text{nombre de cartes} \times \text{prix par heure} \times \text{heures allumées}
```

**Au tarif retenu par le lab**, 0,526 dollar par heure pour une machine T4 :

| Réserve d’une carte | Heures par mois | Coût par mois |
|---|---:|---:|
| Allumée en permanence | 730 | 384 $ |
| Deux heures par jour ouvré | 44 | 23 $ |

**Comment lire le résultat.** Si vos pics sont réguliers, démarrer à heure fixe coûte seize fois moins cher. Si vos pics sont imprévisibles et que le service est vital, 384 dollars par mois sont le prix de la tranquillité.

**Ce qu’on y gagne.** L’équipe choisit entre deux montants, au lieu de débattre sur des impressions. Votre rôle est d’apporter ces chiffres.

## 8. En production

> **En production.** Ajoutez une copie quand la **file d’attente** grandit, et non quand le GPU dépasse un certain taux d’utilisation. Vous l’avez vu au module 5 : une carte à 100 % peut très bien servir tout le monde.

Le lab demande une copie de plus quand il y a en moyenne plus de 2 requêtes en attente par copie.

```promql
sum(vllm:num_requests_waiting) / count(vllm:num_requests_waiting)
```

> **Référence.** Le projet vLLM propose le même signal, `vllm:num_requests_waiting`, dans son tutoriel [*Autoscaling with KEDA*](https://docs.vllm.ai/projects/production-stack/en/vllm-stack-0.1.8/use_cases/autoscaling-keda.html). Le seuil de 2 est un choix du lab.

**La liste de contrôle avant un événement.**

- [ ] J’ai mesuré le temps de préparation **plusieurs fois**, et noté le plus long.
- [ ] Une machine GPU est disponible : j’ai vérifié le quota, c’est-à-dire le nombre maximal de machines autorisé par le fournisseur.
- [ ] L’image et le modèle sont déjà sur la machine.
- [ ] J’ai testé que la nouvelle copie reçoit vraiment du trafic.
- [ ] Je sais ce que je fais si le renfort n’arrive pas.
- [ ] Je sais quand j’éteins la réserve, et je vérifie qu’elle est bien éteinte.

**Un arrêt demandé n’est pas un arrêt constaté.** Le 30 décembre, l’équipe a demandé l’arrêt du cluster à 13:27:50 UTC. À 13:30:40, un contrôle a confirmé qu’il ne restait aucune machine, ni GPU ni CPU. Sans ce contrôle, une carte oubliée coûte 0,526 dollar par heure, jour et nuit.

**Le lien avec le budget d’erreur.** Au module 3, une panne de 12 minutes consommait 27,8 % du budget mensuel à 99,9 %. Raccourcir le démarrage augmente donc directement la fiabilité que vous pouvez promettre.

## 9. S’entraîner

### Exercice 1 · Deux chronomètres pour une installation

Voici les heures de l’installation B.

| Heure | Événement |
|---|---|
| 07:38:02 | Début de la création de l’infrastructure |
| 07:44:56 | Machine GPU créée |
| 07:46:52 | Fin de la création de l’infrastructure |
| 07:56:57 | Modèle prêt |

Calculez la durée depuis le début, puis depuis la création de la machine. Un collègue additionne la création de l’infrastructure (530 s) et la préparation de la machine (721 s). Pourquoi se trompe-t-il ?

<details>
<summary>Corrigé de l’exercice 1</summary>

De 07:38:02 à 07:56:57 : **18 min 55 s**, soit 1 135 s. De 07:44:56 à 07:56:57 : **12 min 01 s**, soit 721 s.

Le collègue obtient 1 251 s, soit 116 s de trop. La machine a été créée 116 secondes **avant** la fin de la création de l’infrastructure. Ces 116 secondes appartiennent aux deux périodes. Il les a comptées deux fois.

</details>

### Exercice 2 · Choisir l’étape à raccourcir

Dans l’essai du pic, l’image prend 211 secondes sur 411. Supposons qu’elle soit déjà sur la machine et que rien d’autre ne change. Quand la copie serait-elle prête ? Est-ce suffisant pour un pic de 240 secondes ?

<details>
<summary>Corrigé de l’exercice 2</summary>

411 − 211 = **200 secondes**. La copie serait prête 40 secondes avant la fin du pic, si la décision était prise à la première seconde. Avec une à deux minutes de détection, elle arriverait encore trop tard. C’est un vrai progrès, mais il ne suffit pas pour un pic aussi court. Il faut aussi décider à l’avance ou garder une réserve. Et ce calcul reste une prévision : on la vérifie par un essai.

</details>

### Exercice 3 · Préparer un lancement

Un lancement est prévu mardi à 9 h. Vous avez mesuré trois préparations : 7, 9 et 14 minutes. À quelle heure demandez-vous la copie supplémentaire ? Que vérifiez-vous avant 9 h ?

<details>
<summary>Corrigé de l’exercice 3</summary>

On part de la plus longue, 14 minutes, et on ajoute une marge du même ordre. Demander la copie vers **8 h 30** laisse le temps de réagir si quelque chose échoue. Avant 9 h, on vérifie que la copie est prête, qu’elle reçoit du trafic et que les premiers mots arrivent vite. On fixe aussi l’heure d’extinction pour ne pas payer toute la semaine.

</details>

## 10. À retenir

- Une durée de démarrage s’écrit avec son point de départ et son point d’arrivée.
- On découpe le temps avant d’optimiser. L’étape la plus longue n’est pas toujours celle qu’on croit.
- Faire deux étapes en même temps vaut souvent mieux que les accélérer.
- L’ajout automatique ne protège pas d’un pic plus court que le temps de préparation.
- On ajoute des copies selon la file d’attente, pas selon l’utilisation du GPU.
- Zéro erreur pendant un pic ne veut pas dire que les utilisateurs ont été bien servis.

## 11. Où vérifier les chiffres

<!-- lignes:debut -->
**Les chiffres, ligne par ligne.** Cliquez sur la ligne : GitHub la surligne. Le fichier écrit toutes les décimales, avec un point au lieu d’une virgule.

| Chiffre du cours | Écrit dans le fichier | Où |
|---|---|---|
| Pic, questions envoyées : **960** | `960` | [ligne 4](../../results/2026-11-17-baseline-7b-keda-burst/stage_1_lifecycle_metrics.json#L4) |
| Pic, réponses réussies : **960** | `960` | [ligne 26](../../results/2026-11-17-baseline-7b-keda-burst/stage_1_lifecycle_metrics.json#L26) |
| Pic, p95 du premier mot : **59 s** | `58.99390668279957` | [ligne 88](../../results/2026-11-17-baseline-7b-keda-burst/stage_1_lifecycle_metrics.json#L88) |
| Pic, p95 de la réponse complète : **196 s** | `195.93993225904984` | [ligne 40](../../results/2026-11-17-baseline-7b-keda-burst/stage_1_lifecycle_metrics.json#L40) |
| Seuil d’ajout d’une copie : **2 en attente** | `2` | [ligne 15](../../gitops/scenarios/baseline-7b-keda.yaml#L15) |

**Calculés dans le cours, donc absents des fichiers :** les 3 minutes 16 secondes (196 s), les gains en pourcentage et les coûts. Les durées des étapes se trouvent dans les tableaux des mesures de référence, cités ci-dessous.

**Les fichiers complets :**
<!-- lignes:fin -->

- Démarrages A et B : [mesures de référence, section 3](../BASELINE.md) et [décision D-27](../DECISIONS.md).
- Essai du pic : [mesures de référence, section 7](../BASELINE.md) et [rapport du palier central](../../results/2026-11-17-baseline-7b-keda-burst/stage_1_lifecycle_metrics.json).
- Réglage de l’ajout automatique : [scénario KEDA](../../gitops/scenarios/baseline-7b-keda.yaml).
- Tarifs retenus : valeurs par défaut de [lab.sh](../../lab.sh), région `eastus`, hors disques et réseau.
- Les quatre relances de vLLM : `python3 tests/rejeu/lecture.py results/2026-12-30-aks-t4-rejeu-bc`, depuis la racine du dépôt.
- L’arrêt vérifié : [arret-azure.json](../../results/2026-12-30-aks-t4-rejeu-bc/arret-azure.json).
- Script qui mesure un démarrage : [tests/coldstart.py](../../tests/coldstart.py).

[Réviser dans l’atelier interactif](atelier.html#module-6) · [Suite : module 7](07-sante-et-efficacite-du-gpu.md)
