# Débuter en SRE pour l’inférence

Un utilisateur écrit « Le chat fonctionne, mais j’attends longtemps avant de voir la réponse. » Le service a pourtant enregistré zéro erreur. **Comment vérifier ce que vit l’utilisateur ?**

Le **SRE** (*Site Reliability Engineering*) consiste à définir ce que les utilisateurs attendent d’un service, à vérifier qu’il le fait et à intervenir quand il se dégrade. Ici, le service fait de l’**inférence**. Il utilise un modèle déjà entraîné pour générer une réponse.

Le parcours ci-dessous se fait **hors ligne**, avec les fichiers du dépôt. Vous n’avez besoin ni d’un compte Azure ni de connaissances en administration de serveurs.

**Pour prendre l’astreinte sur un service GPU**, suivez le [guide de diagnostic sur une ou deux T4](../gpu/ASTREINTE.md). Le [simulateur local](../gpu/astreinte.html) permet de vous entraîner à décider sous quelles conditions un incident peut être clos.

**[Prendre l’astreinte pendant un démarrage AKS](../formation/aks-t4/04-incidents.md)**. Cinq fiches pour examiner les images en attente, les cartes indisponibles, les mesures absentes, la préparation du modèle et la réouverture du service. [Retrouver la chronologie de la séance](../formation/aks-t4/atelier.html).

## Suivre une réponse

Le modèle produit le texte par petits morceaux appelés **tokens**. Imaginez que vous envoyez une question au chat.

| Ce que vous voyez | Temps écoulé | Ce que vous mesurez |
|---|---:|---|
| Vous envoyez la question | 0 s | Départ de la requête |
| Les premiers mots apparaissent | 8 s | Attente du premier token, ou **TTFT** |
| La réponse est complète | 12 s | Durée totale, ou **E2E** |

La réponse a mis **12 secondes** au total. Les 8 secondes d’attente sont déjà comprises dedans. Si l’utilisateur se plaint du silence initial, commencez par examiner le TTFT.

## Votre premier parcours

1. **[Examiner trois requêtes réelles](PREMIER-DIAGNOSTIC.md)** · 10 min. Repérez une réponse qui commence tard et une autre qui finit tard. Comparez votre diagnostic au corrigé.
2. **[Fixer un objectif et comprendre une alerte](SLO.md)** · 15 min. Passez d’une requête à un ensemble de requêtes. Découvrez comment mesurer la part qui respecte un délai et quand alerter.
3. **[Vérifier si une amélioration est réelle](ETAT-DES-LIEUX.md#3-bruit-de-mesure)** · 10 min. Comparez trois essais avec les mêmes réglages. Vous verrez pourquoi un essai plus rapide peut être trompeur.

Après ces trois étapes, essayez de résumer un essai en une phrase en donnant **l’usage, le nombre de requêtes, le délai mesuré et la période**. Ce sont les éléments dont un collègue aura besoin pour vérifier votre conclusion.

## Retrouver une information

| Votre question | Où chercher |
|---|---|
| Que signifie ce terme ? | [Glossaire](GLOSSAIRE.md) · utilisez la recherche dans la page |
| Quels essais ont déjà eu lieu ? | [Journal des séances](SEANCES.md) · résultats, limites et pistes ouvertes |
| Une alerte vient de se déclencher. Que vérifier ? | [Lecture d’une alerte](SLO.md#6-comprendre-une-alerte-réelle) puis [fiches de diagnostic](../runbooks/) |
| Comment comparer deux versions du moteur ? | [Expérience V1](EXPERIENCE-V1.md) · protocole préparé, essai à réaliser. L’exécution sur Azure est payante et modifie la configuration dans Git. |
| Comment fonctionne le modèle ? | [L’inférence expliquée](../guide/01-inference-expliquee.md) puis [modules de formation](../formation/README.md) |

## À quoi se fier

Les [résultats archivés](../../results/) décrivent des essais datés. Les [objectifs configurés](../../gitops/observability/config/values.yaml) décrivent ce que le lab cherche à atteindre. Quand une cause reste incertaine, les pages indiquent ce qu’il faudrait mesurer pour la vérifier.

**Commencez par [le premier diagnostic](PREMIER-DIAGNOSTIC.md).** La partie calcul se fait à la main. Le code est facultatif.
