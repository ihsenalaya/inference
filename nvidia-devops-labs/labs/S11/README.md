# S11 · Q14 · À quelle heure démarrer les T4 pour ouvrir le chat à 9 h ?

[Retour au cours](../../README.md) · [Revoir la remise en service](../../cas-aks.html#demarrage) · [Parcours](../../PARCOURS.md) · [Plan budgétaire](plan.md) · [Vocabulaire](vocab.csv)

Le 27 décembre 2026 au matin, il a fallu **13 min 22 s** entre la demande de démarrage de notre AKS et l’état prêt des deux copies de Qwen. Si l’équipe ouvre le chat à 9 h, cliquer sur « Démarrer » à 9 h aurait déjà été trop tard ce jour-là. Faut-il pour autant payer toute la nuit ?

## 1. Retrouve les 13 minutes dans les événements AKS

Un **démarrage à froid** (*cold start*) désigne ici le retour d’un cluster arrêté jusqu’au moment où le service peut répondre. Une **capacité préchauffée** (*warm capacity*) signifie qu’on a préparé des ressources avant l’arrivée de la demande. Pour un chat, la cible utile est un modèle chargé qui a déjà répondu à une question de contrôle.

Les deux nœuds ont démarré en parallèle. A était prêt à servir selon Kubernetes à 09 h 26 min 38 s UTC. B a suivi sept secondes plus tard. Pour savoir quand **les deux** étaient prêts, suis le plus tardif, B. Additionner les durées des deux nœuds compterait deux fois le temps commun.

```mermaid
flowchart TD
    S["09 h 13 min 23 s • démarrage demandé"] -->|"223 s"| N["09 h 17 min 06 s • nœud B prêt"]
    N -->|"389 s"| P["09 h 23 min 35 s • Pod Qwen placé sur B"]
    P -->|"48 s"| C["09 h 24 min 23 s • serveur principal démarré"]
    C -->|"142 s"| R["09 h 26 min 45 s • Pod B prêt"]
    R --> V["Étape suivante • confirmer une réponse via le chemin client"]
```

Ouvre les [mesures du matin](../../../results/2026-12-27-aks-t4/mesures.json) et le [tableau des événements](../../../results/2026-12-27-aks-t4/README.md). Pour B, `223 + 389 + 48 + 142 = 802 s`, soit **13 min 22 s**. Le seul intervalle entre placement et Pod prêt vaut `48 + 142 = 190 s`, soit **3 min 10 s**.

**Où gagner du temps ?** Le plus long intervalle, 389 s entre nœud prêt et placement, représente environ 49 % de l’attente de ce démarrage. Le pilote, la préparation des images et le composant qui annonce le GPU à Kubernetes interviennent dans cette période. Certaines tâches se chevauchent. Pour savoir laquelle retarde le placement, aligne leurs événements avec le dernier motif d’attente du Pod dans [S03](../S03/README.md). N’attribue pas les 389 s au seul téléchargement du modèle.

**Que sait-on du premier vrai client ?** Les [cinq appels de S10](../S10/README.md) ont ensuite produit du texte. L’appel LiteLLM n’a pas d’heure absolue propre dans l’archive. Les 802 s s’arrêtent donc à l’état prêt des Pods. On ne peut pas annoncer à la direction que la première réponse complète était disponible exactement à cet instant.

## 2. Convertis l’observation en décision d’ouverture

Si un prochain démarrage reproduisait exactement ces étapes, il faudrait lancer AKS à **8 h 46 min 38 s** pour que les deux Pods soient prêts à 9 h. En lançant à 8 h 45, on aurait **1 min 38 s** de marge dans ce scénario. Une seule mesure ne suffit pas pour garantir cet horaire chaque matin.

| Si le client dit… | Proposition de départ | Ce qui ferait réviser le choix |
|---|---|---|
| « Tout le monde arrive à 9 h. » | Planifier l’ouverture en avance. Avant 9 h, vérifier une réponse complète via la passerelle. | Les retards observés dépassent régulièrement la marge ou les demandes arrivent plus tôt. |
| « Un appel urgent est possible toute la nuit. » | Chiffrer une capacité déjà prête et la part de la demande qu’elle pourrait absorber. | Les appels de nuit sont rares et tolèrent l’attente, ou l’incident vient d’un service commun aux deux options. |

Pour choisir, demande les horaires des arrivées et la **perte évitable** par une réponse plus rapide. Une carte déjà chaude réduit le délai de démarrage. Elle ne répare pas une panne du service d’identité. Compter la totalité des incidents dans le bénéfice attendu gonflerait ce bénéfice.

## 3. Distingue quatre heures payées et quatre heures de service

**Exemple budgétaire fictif.** Supposons deux cartes, une période de 30 jours et un seul démarrage quotidien. Choisissons 15 minutes de préparation pour étudier une variante. C’est une hypothèse ronde, indépendante des 13 min 22 s mesurées sur AKS.

| Engagement | Calcul | Quantité mensuelle |
|---|---|---:|
| Allumer les cartes pendant 4 h, préparation incluse | 2 × 4 × 30 | 240 GPU-h |
| Assurer 4 h utiles après 15 min de préparation | 2 × 4,25 × 30 | 255 GPU-h |
| Garder les deux cartes allumées en permanence | 2 × 24 × 30 | 1 440 GPU-h |

La préparation supplémentaire représente **15 GPU-h par mois**. Pour comparer une ouverture planifiée à la garde permanente, fais choisir au client ce qu’il entend par « quatre heures ». Multiplie ensuite l’écart de GPU-heures par le prix d’une GPU-heure.

Le **seuil de rentabilité** est atteint lorsque la perte évitée couvre le surcoût. À égalité, les deux budgets se valent. Si une obligation contractuelle impose une réponse de nuit, chiffre également le risque de la violer. Une capacité allumée doit encore démontrer qu’elle peut tenir le débit prévu.

## À toi · Défends un budget devant la direction

« Je paie deux GPU pour quatre heures par jour. Mon directeur veut une réponse immédiate toute la nuit. Quel budget puis-je défendre ? » Propose deux profils de demande et la première mesure à recueillir pour les départager. Les tarifs de **30 à 40 USD par GPU-heure** et les pertes de **2 000 USD par incident** de l’exercice sont fictifs. Pour l’estimation de la séance réelle du soir, retourne à [S08](../S08/README.md).

Python 3.10+ et une feuille de papier suffisent.

À la racine de `nvidia-devops-labs`, tout s'exécute localement.

| Étape | Action | Ce qu'il faut vérifier |
|---|---|---|
| Préparer | `python lab.py plan --lab S11`. Trace un calendrier de 30 jours. | Deux cartes. 4 ou 24 h par jour. Quelle partie sert réellement ? |
| Calculer | Calcule les deux options à la main avec 30 et 40 USD par GPU-heure. Lance `python lab.py run --lab S11`. | Les observations sont des hypothèses. `minutes_base` est une durée quotidienne, `supplement_minutes` s'ajoute à cette plage, `tarif_usd_gpu_h` est fictif. |
| Comparer | Compare le scénario central à 35 USD avec et sans 15 min de préparation. `python lab.py test --lab S11`. | Retrouve les GPU-h, le montant en USD, puis le seuil entier d'événements. Vérifie le seuil et l'entier précédent par multiplication. |
| Expliquer | `python lab.py report --lab S11` après tes prédictions | Identifie le coût supplémentaire sur 30 jours et le pourcentage relatif à la plage planifiée. À quel montant de perte évitable changes-tu de recommandation ? |

**Diagnostic inédit.** Le client indique 24 interruptions mensuelles à 2 000 USD chacune. Lors d'un entretien, tu apprends que la moitié vient d'un service d'identité commun. Le client exige encore la garde permanente. Choisis au prix central, puis indique le changement qui pourrait invalider ton choix. Que faudrait-il mesurer avant le prochain comité ?

## Code et revue client

**Code.** Complète [exercice.py](exercice.py) puis lance `python labs/S11/exercice.py`. Les montants sont en centimes entiers. Inclure les pertes évitables partielles, l'égalité, le cas impossible et les données invalides. Ajoute une vérification qui ne dépend pas d'un arrondi bancaire.

**Présentation.** Rédige une note « option immédiate, correction durable, prévention, seuil de réexamen ». Présente en 90 secondes au directeur, puis en cinq minutes à la plateforme. *Why should I pay for idle GPUs? What would change your recommendation?* À 100 puis 1 000 GPU, parle de tailles de pools, calendriers, variabilité de la demande, coût de défaillances corrélées et capacité régionale.

**Exploitation.** Vérifier les unités, réconcilier coûts et demande, faire valider les conséquences contractuelles, tester la disponibilité du modèle avant de promettre une plage. Aucune ressource à arrêter et aucun achat. Conserve les hypothèses avec les résultats.

**Nettoyage local facultatif.** Depuis `nvidia-devops-labs`, remplace `ID_COMPLET` par le nom exact du dossier de ta campagne sous `mesures/S11`, puis lance `python lab.py clean --lab S11 --run-id ID_COMPLET`. Vérifie que le répertoire de travail a disparu et que le rapport reste lisible.

## Rappels

1. Quel événement marque le début de la disponibilité utile ?
2. Quelle perte peut entrer dans le calcul d'équilibre ?
3. Qu'advient-il du nombre d'événements au seuil si la perte évitable est nulle ?

J+1, reconstruis les unités. J+7, refais le calcul avec cinq jours par semaine. J+21, défends l'autre option et explique quelle preuve motive le changement.

[Suite · S12, défendre tes déductions en entretien](../S12/README.md)

Sources · [Temps facturé des VM](https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing) · [Autoscaling du parc AKS](https://learn.microsoft.com/en-us/azure/aks/cluster-autoscaler-overview) · [Données de coût Azure](https://learn.microsoft.com/en-us/azure/cost-management-billing/automate/automation-ingest-usage-details-overview).
