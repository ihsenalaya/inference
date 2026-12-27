# S12 · Démonstration du chat ou engagement de service ?

[Retour au cours](../../README.md) · [Les cinq cas illustrés](../../cas-aks.html) · [14 questions](../../PARCOURS.md) · [Entretiens](../../entretiens/README.md) · [Vocabulaire](vocab.csv)

Ton client a lu deux phrases dans le rapport du 27 décembre. « Les deux cartes ont réussi le calcul. » « Le chat a répondu cinq fois. » Il en déduit que tout fonctionnait après la dernière intervention. **Peux-tu lui donner raison ?**

## 1. Remets les observations dans l’ordre

Une **preuve** est une observation qui permet de soutenir une affirmation précise. Son heure et son périmètre comptent autant que sa valeur. Le premier réflexe d’un architecte est de faire préciser ce que le client veut garantir.

```mermaid
flowchart TB
  M["27 décembre, matin · Qwen en service"] --> V["2 réponses sur A et 2 sur B"]
  V --> L["1 réponse par LiteLLM"]
  L --> STOP["Arrêt du cluster vérifié à 09 h 29"]
  STOP -. "autre séance" .-> S["Soir · Qwen suspendu pour les calculs"]
  S --> G["CUDA sur une carte puis NCCL sur deux"]
  G --> R["19 h 35 · configuration Qwen rétablie"]
  R --> H["19 h 37 · zéro instance confirmée"]
  R -. "preuve manquante" .-> X["Réponse du chat après restauration"]
```

Le matin, une question par LiteLLM a commencé à afficher du texte après 0,935 s et s’est terminée après 2,391 s. Le soir, le contrôleur Argo CD indiquait `Synced`. Cela veut dire qu’il constatait la concordance des objets gérés avec la configuration attendue. Il ne posait pas de question à Qwen.

**Déduction.** La configuration a été rétablie. La dernière observation d’une réponse client appartient à la séance du matin. En cas d’ouverture après une intervention, il faut une preuve postérieure à ce changement. Sinon on peut très bien avoir réinstallé la bonne configuration avec des serveurs encore en train de charger le modèle.

Sources à mettre côte à côte dans ton dossier client — [appels du matin](../../../results/2026-12-27-aks-t4/README.md) et [champs `restauration` et `arret` du soir](../../formateur/chronologie.json). L’arrêt était prévu dans ce lab. Aucune panne client après restauration n’a été observée.

## 2. Explique la même situation à deux publics

La **disponibilité** répond à « peut-on obtenir une réponse complète ? ». La **capacité** répond à « combien de demandes pouvons-nous servir en respectant les délais ? ». Cinq questions suffisent à illustrer la première sur ces chemins. Pour la seconde, il manque une charge représentative et des critères de succès convenus.

| À un ingénieur de la plateforme | À la direction |
|---|---|
| « Je vérifie d’abord la préparation des deux Pods, puis une réponse directe par copie et une réponse complète via l’alias client. Si seuls les appels directs passent, je remonte la route vers la passerelle. » | « Le chat a fonctionné le matin. Avant la prochaine ouverture, je veux vérifier le trajet client sur la configuration restaurée. Nous déciderons séparément combien d’utilisateurs nous pouvons accueillir. » |

**Pourquoi ce choix ?** Deux appels directs permettent d’isoler une copie en défaut. Le passage par la passerelle couvre aussi l’accès et le routage. Avec un seul appel à la passerelle, la copie saine pourrait masquer une autre copie en difficulté. À grande échelle, précise quels contrôles sont systématiques et lesquels s’effectuent sur un groupe représentatif de machines avant d’étendre un changement.

## 3. À toi de décider pour un autre client

**Jeu de rôle autour des résultats réels du 23 décembre.** Le client envisage de généraliser le routage llm-d. Il affirme en anglais :

> Our usual wait dropped from 233 to 126 milliseconds. Why wouldn’t we roll this out to every user?

1. Avant d’ouvrir les archives, donne deux raisons qui pourraient te faire accepter ou refuser la proposition. Précise le chiffre qui départagerait ces explications.
2. Choisis l’une des deux sources. Les [compteurs](../../../results/2026-12-23-tp-llmd-2t4/gateway.json) indiquent où les requêtes ont été servies. Les temps côté client figurent dans les CSV [passerelle](../../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/requests.csv) et [direct](../../../results/2026-12-23-baseline-7b-shared-prefix-direct-tp-llmd-154746/requests.csv).
3. Prépare deux phrases en anglais pour la direction, puis dessine le mécanisme pour l’ingénieur. Cite une observation, une limite et une condition qui te ferait revenir sur ta décision. Prévois aussi ce que tu ferais si une réponse était interrompue puis facturée deux fois.
4. Si le client passe de 2 à 100 puis 1 000 cartes, indique ce qui pourrait tomber en panne pour plusieurs équipes à la fois. Comment limiterais-tu l’impact d’un changement ?

## 4. Prépare tes trois entretiens

- **Architecture.** Choisis une question Q1 à Q6. Dessine le trajet, nomme l’équipe responsable de chaque étape et demande une observation avant chaque décision.
- **Incident et code.** Choisis Q7 à Q11. Fais révéler les preuves une par une. Après ta première réponse à Q11, complète le [programme Python](../../entretiens/exercice.py). Depuis `nvidia-devops-labs/`, `python entretiens/exercice.py` exécute ton exemple. Explique ce que tu comptes lorsqu’un travail échoue puis réussit.
- **Décision client.** Choisis Q12 à Q14. Utilise la [fiche de présentation](../../entretiens/client.md). Pour [RuntimeGuard](../../entretiens/RuntimeGuard.md), sépare ce que tu as vu chez un client de ce que tu as réalisé dans le lab.

[Commencer une simulation en anglais](../../entretiens/README.md) · [Noter ta tentative](../../PROGRESSION.md) · [Protocole local facultatif](plan.md)

**J+1.** Pourquoi deux chiffres exacts peuvent-ils conduire à des décisions différentes ? **J+7.** Comment traiter une objection sans changer de conclusion sans preuve ? **J+21.** Quelle limite du pilote présenter en premier à une direction ?

[Page générale du recrutement NVIDIA](https://www.nvidia.com/en-us/about-nvidia/careers/how-we-hire/) · [Fiche du poste](https://nvidia.wd5.myworkdayjobs.com/en-US/NVIDIAExternalCareerSite/job/Solutions-Architect--DevOps_JR2018680)
