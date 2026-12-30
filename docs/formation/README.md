# Formation · Devenir SRE sur l’inférence et les clusters GPU

> « Le chat est lent. » Que faites-vous ?

Cette formation vous apprend à répondre avec méthode. Vous partez de zéro en SRE. À la fin, vous savez mesurer un service d’inférence, fixer un objectif, déclencher une alerte utile, trouver la limite d’un GPU et décider pendant une astreinte.

**Tout se fait hors ligne.** Les chiffres viennent de vrais essais, réalisés en novembre et décembre 2026 sur un cluster Azure avec des cartes NVIDIA T4. Vous n’avez aucune machine à démarrer. Une calculatrice suffit.

## Le métier de SRE en une image

![Chaîne du SRE en six étapes : mesurer, choisir l’indicateur, fixer l’objectif, alerter, diagnostiquer, agir. Elle part de l’utilisateur et revient vers lui.](img/00-chaine-sre.png)

Le **SRE** (*Site Reliability Engineering*) relie en permanence deux mondes : ce que vit une personne devant son écran, et ce que montrent les machines. Chaque module couvre un maillon de cette chaîne.

## Le parcours

| Module | La question posée | Ce que vous saurez faire | Durée |
|---|---|---|---:|
| [0 · Comprendre le service et le métier](00-premiers-pas.md) | Quatre secondes d’attente, est-ce grave ? | Suivre une question jusqu’au GPU et calculer ses trois délais | 45 min |
| [1A · Résumer 300 attentes en un chiffre](01-mesurer-sans-se-tromper.md) | Quel chiffre donner à l’équipe ? | Choisir entre moyenne, médiane et p95 | 50 min |
| [1B · Savoir si un résultat est solide](01-approfondir-mesures.md) | Mon réglage a-t-il vraiment aidé ? | Mesurer le bruit et comparer deux réglages | 60 min |
| [1C · Mener une vraie comparaison](01-comparer-deux-reglages.md) | Limiter vLLM à 16 requêtes accélère-t-il le chat ? | Écrire une règle, comparer par paires, expliquer un résultat nul | 60 min |
| [2A · Choisir le bon indicateur](02-classes-de-charge-et-sli.md) | Zéro erreur, et pourtant des plaintes ? | Construire un indicateur qui suit l’utilisateur | 50 min |
| [2B · Où mesurer](02-approfondir-les-indicateurs.md) | Deux outils, deux chiffres : lequel croire ? | Lire un histogramme Prometheus | 45 min |
| [3 · Objectif et budget d’erreur](03-slo-et-budget-derreur.md) | 55 sur 60, est-ce suffisant ? | S’engager sur un chiffre et décider avec lui | 50 min |
| [4 · Alerter au bon moment](04-burn-rate-et-alertes.md) | Pourquoi l’alerte est-elle muette ? | Régler et vérifier une alerte | 60 min |
| [5 · Lire un GPU et trouver sa limite](05-lire-un-gpu.md) | GPU à 100 % : faut-il en acheter un autre ? | Trouver une limite et dimensionner | 80 min |
| [6 · Être prêt avant le pic](06-demarrage-a-froid.md) | Peut-on ajouter une copie au dernier moment ? | Mesurer un démarrage et l’anticiper | 45 min |
| [7 · Santé et rendement du GPU](07-sante-et-efficacite-du-gpu.md) | Carte en panne ? Réglage rentable ? | Lire un diagnostic et calculer un coût | 55 min |
| [8 · Prendre l’astreinte](08-mise-en-situation.md) | Que fait-on maintenant ? | Mener une enquête de bout en bout | 60 min |
| [Atelier A · Router entre deux GPU](tp-llmd-2t4.md) | Le routeur aide-t-il tout le monde ? | Comparer deux trajets | 30 min |
| [Atelier B · Partager les GPU](tp-kai-2t4.md) | Pourquoi mon calcul attend-il ? | Séparer attente et calcul | 30 min |

**Un bon rythme.** Un module par jour, dans l’ordre. Chaque module utilise les précédents. Les durées sont indicatives et comprennent les exercices.

**À garder ouvert à côté de vous.** Le [formulaire](FORMULAIRE.md) réunit toutes les équations et tous les mots. La [fiche de lecture des fichiers](01-lire-les-fichiers.md) montre où vérifier un chiffre. Le [carnet de progression](CARNET.md) vous aide à suivre ce que vous savez faire.

## Comment chaque module est construit

Tous les modules suivent le même plan. Vous savez toujours où vous êtes.

| Partie | Ce que vous y trouvez |
|---|---|
| **La question** | Un problème réel de production, en une phrase |
| **La fiche** | Le niveau, la durée, ce que vous saurez faire et ce que vous y gagnez |
| **Pourquoi ce module existe** | Ce qui arrive quand on ne maîtrise pas le sujet |
| **Les mots** | Chaque terme expliqué simplement, avec un exemple, avant d’être utilisé |
| **Les étapes** | Une idée à la fois, avec un schéma, une équation et les données du lab |
| **En production** | Ce qu’un SRE met en place concrètement |
| **S’entraîner** | Des exercices de difficulté croissante, avec corrigés |
| **À retenir** | L’essentiel en quelques lignes |
| **Où vérifier les chiffres** | Les chiffres du lab, avec leur valeur exacte et un lien vers la ligne du fichier |

Quatre encadrés reviennent partout.

> **Côté utilisateur.** Ce que vit la personne devant son écran.

> **En production.** Ce que fait le SRE sur un vrai service.

> **Piège.** L’erreur que presque tout le monde fait une fois.

> **Référence.** Le livre, l’article ou la documentation qui appuie l’idée que vous venez de lire. Quand le lab s’en écarte, c’est écrit.

## Comment lire une équation

Aucune équation n’arrive sans explication. Chacune suit le même chemin.

1. **À quoi elle sert.** La question à laquelle elle répond.
2. **La formule.** Chaque symbole est expliqué, avec son unité. Quand la formule est écrite avec des mots, elle se lit directement.
3. **Avec les chiffres du lab.** Le calcul complet, que vous pouvez refaire. Si le lab n’a pas la donnée, un exemple inventé la remplace, et c’est écrit.
4. **Comment lire le résultat.** Ce que le chiffre veut dire, et ce qu’il ne veut pas dire.
5. **Ce qu’on y gagne.** La décision qu’il permet de prendre en production.

Si une formule vous bloque, lisez d’abord les points 1 et 5. Vous comprendrez l’essentiel. Revenez au calcul ensuite.

## D’où viennent les chiffres

| Mention | Ce qu’elle signifie |
|---|---|
| « Chiffres du lab » | Mesuré pendant un essai réel. Le fichier est cité en fin de module. |
| « Exemple » ou « inventé » | Créé pour expliquer une idée |
| « Simulation » ou « calcul » | Obtenu par une formule, sans essai |

Les essais principaux utilisent deux modèles sur la même carte.

| Nom court | Modèle | Particularité |
|---|---|---|
| **7B** | Qwen 2.5 7B, compressé sur 4 bits | Plus grand, plus lent |
| **1,5B** | Qwen 2.5 1,5B, sur 16 bits | Plus petit, plus rapide |

### Les logiciels que vous allez croiser

| Nom | Rôle dans le lab |
|---|---|
| **AKS** | Le cluster Kubernetes géré par Azure |
| **vLLM** | Le moteur qui fait tourner le modèle sur le GPU |
| **LiteLLM** | La porte d’entrée : contrôle l’accès et reconnaît l’usage |
| **Istio et llm-d** | Choisissent la copie du modèle qui répond |
| **KServe et Argo CD** | Installent le modèle et le reste à partir de Git |
| **KEDA** | Ajoute ou retire des copies selon la charge |
| **Prometheus et Grafana** | Relèvent les mesures et les affichent |
| **Alertmanager** | Envoie les alertes |
| **DCGM** | Surveille les cartes NVIDIA |
| **inference-perf** | Le banc de charge, qui simule les utilisateurs |

## Ce que cette formation ne couvre pas

Elle s’appuie uniquement sur ce que le lab a mesuré : une ou deux cartes T4 dans le cloud. Quatre sujets d’un grand cluster GPU n’y figurent donc pas.

- **Le partage matériel d’une carte (MIG).** La T4 ne le propose pas.
- **Les modèles répartis sur plusieurs cartes**, avec les liaisons rapides NVLink et InfiniBand.
- **L’entraînement de modèles**, dont les contraintes diffèrent de celles de l’inférence.
- **La justesse des réponses.** Le lab a mesuré la rapidité et les échecs, pas encore la qualité du texte.

La méthode, elle, reste la même sur ces sujets : mesurer ce que vit l’utilisateur, fixer un objectif, trouver la limite, agir et vérifier.

## Les textes de référence

Chaque module cite ses sources à l’endroit où il s’en sert. Si vous ne deviez en lire que cinq, commencez par ceux-ci. Ils sont en anglais et en accès libre.

| Dans l’ordre | Texte | Pour quel module |
|---:|---|---|
| 1 | Google, [*SRE Book*, chapitre 4, « Service Level Objectives »](https://sre.google/sre-book/service-level-objectives/) | 0, 2 et 3 |
| 2 | Google, [*SRE Workbook*, chapitre 2, « Implementing SLOs »](https://sre.google/workbook/implementing-slos/) | 2 et 3 |
| 3 | Google, [*SRE Workbook*, chapitre 5, « Alerting on SLOs »](https://sre.google/workbook/alerting-on-slos/) | 4 |
| 4 | Google, [*SRE Book*, chapitre 12, « Effective Troubleshooting »](https://sre.google/sre-book/effective-troubleshooting/) | 8 |
| 5 | W. Kwon et al., [l’article qui a présenté vLLM](https://arxiv.org/abs/2309.06180), 2023 | 5 |

## Pour aller plus loin

- [Atelier interactif](atelier.html) : une décision par module, à ouvrir dans un navigateur depuis votre copie du dépôt.
- [Lecteur de résultats](resultats.html) : les 42 essais publiés, palier par palier.
- [Remise en service sur deux T4](aks-t4/README.md) : une matinée d’astreinte racontée étape par étape.
- [Simulateur d’incidents GPU](../gpu/astreinte.html) et [parcours d’entretien NVIDIA](../../nvidia-devops-labs/README.md).
- [Glossaire complet](../sre/GLOSSAIRE.md) et [objectifs de service du lab](../sre/SLO.md).

[Commencer par le module 0](00-premiers-pas.md)
