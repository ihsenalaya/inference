# S09 · Q12 · Comment 240 réponses réussies peuvent-elles cacher un retard ?

[Retour au cours](../../README.md) · [Comparer les deux routes](../../cas-aks.html#routage) · [Parcours](../../PARCOURS.md) · [Plan de mesure](plan.md) · [Sept notions anglais-français](vocab.csv)

Le 23 décembre 2026, sur AKS, les deux T4 ont servi **240 réponses sur 240** en passant par la passerelle. Pourtant, une personne a attendu plus de cinq secondes avant de voir la réponse commencer. Le tableau de bord des succès et cette personne ont tous les deux raison.

## 1. Rejoue une seule question du chat

Un **token** est un morceau de texte manipulé par le modèle. En mode *streaming*, le client reçoit la réponse progressivement. Il peut donc ressentir deux attentes différentes. Le **TTFT** (*time to first token*) mesure le délai avant le premier morceau de réponse. La **durée totale** va de l’envoi à la fin de la réponse. Elle contient déjà le TTFT.

Lis la **ligne 9** du [journal client de la passerelle](../../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/requests.csv), en comptant l’en-tête. Les valeurs sont en secondes. Les champs `start` et `end` sont deux lectures de la même horloge. C’est leur différence qui nous intéresse.

```mermaid
flowchart LR
    A["Envoi de la question"] -->|"5,499 s"| B["Premier texte visible"]
    B -->|"environ 9,488 s"| C["Fin du texte"]
    A -. "14,988 s au total" .-> C
```

| Critère du [chat dans ce lab](../../../gitops/observability/config/values.yaml) | Lecture de la ligne 9 | Verdict |
|---|---|---|
| La demande a réussi | `error = 0` | Oui |
| Le premier texte est arrivé en 5 s ou moins | `ttft ≈ 5,499 s` | Non, environ 499 ms de trop |
| La réponse s’est terminée en 30 s ou moins | `1059,939965 − 1044,952353 ≈ 14,988 s` | Oui |

**Déduction.** Si l’on exige les trois conditions sur la même demande, celle-ci est en retard. Une réponse complète en moins de 15 secondes peut encore donner l’impression que le chat est bloqué au début. Le lecteur du CSV ne peut pas répartir à lui seul ces 5,499 secondes entre réseau, file d’attente et traitement du texte d’entrée par le GPU.

## 2. Passe de la demande à l’engagement de service

Le **SLI** (*service level indicator*) est ce que tu mesures. Ici on choisit la part des demandes qui réussissent **et** respectent les deux délais. Le **SLO** (*service level objective*) est l’objectif fixé sur une population et une durée. Par exemple, « sur les 30 derniers jours, au moins 95 % des questions de chat vérifient ces trois conditions ». C’est une proposition pour l’exercice. La [configuration du lab](../../../docs/sre/SLO.md) distingue ses objectifs par indicateur.

Sur les deux minutes de cette campagne, **239 / 240 ≈ 99,58 %** des questions ont respecté les trois conditions. Le taux de succès technique seul était de **100 %**. L’écart vaut environ **0,42 point de pourcentage**. Deux minutes ne suffisent pas pour garantir un mois de service.

### La passerelle est-elle plus rapide ?

Le même jour, les deux copies de Qwen ont reçu deux séries de questions à préfixe commun. Dans un cas, la passerelle demande à **llm-d** de choisir une copie. Dans l’autre, le client contacte directement le service Kubernetes. La **médiane** partage les délais en deux moitiés. Le **p95** est un seuil que dépassent environ 5 % des délais.

| Pour 240 questions par trajet | [Accès direct](../../../results/2026-12-23-tp-llmd-2t4/direct.json) | [Passerelle avec llm-d](../../../results/2026-12-23-tp-llmd-2t4/gateway.json) | Écart via la passerelle |
|---|---:|---:|---:|
| Premier texte, médiane | 233 ms | 126 ms | 107 ms plus tôt |
| Premier texte, p95 | 816 ms | 1 929 ms | 1 113 ms plus tard |
| Trois conditions réunies | [240/240](../../../results/2026-12-23-baseline-7b-shared-prefix-direct-tp-llmd-154746/requests.csv) | [239/240](../../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/requests.csv) | Une demande de moins |

La médiane s’améliore tandis que les utilisateurs les plus lents attendent davantage. Le p95 reste inférieur à 5 s dans les deux essais. Il ne te dit pas combien de personnes ont franchi ce seuil. Pour le savoir, compte les lignes.

**Avant de changer le routage**, regarde quand les retards surviennent. Dans le [découpage du TP llm-d](../../../docs/formation/tp-llmd-2t4.md), 19 des 38 questions envoyées via la passerelle au cours des 20 premières secondes ont mis plus de 10 s à se terminer. Parmi les 202 suivantes, aucune. Ces 10 s servent à étudier le démarrage. La limite du chat reste 30 s.

La passerelle est passée en premier. La seconde série a pu profiter du cache, qui conserve des calculs déjà faits sur les textes communs. Les arrivées n’étaient pas non plus identiques. Je garderais les premières demandes dans le bilan client. Pour évaluer une règle de routage, je comparerais ensuite les mêmes arrivées dans les deux ordres, à cache initial comparable et en gardant la même passerelle.

## 3. Pour un traitement de nuit, la question change

Un **batch** traite un ensemble de demandes sans utilisateur devant l’écran. Si la promesse est un rapport livré avant l’ouverture, demande si le client accepte un rapport partiel. Le lab de novembre mesure chaque demande terminée en 300 s au plus. Même un très bon taux par demande peut laisser un rapport entier inutilisable si une seule tâche indispensable manque.

Dans le [bilan batch du 17 novembre](../../../results/2026-11-17-baseline-7b-batch-class/goodput.json), repère `requests`, `errors` et `good`. Un échec peut ne jamais avoir produit de premier texte. Conserve cet envoi dans le total et laisse sa latence inconnue. Le **débit utile** (*goodput*) divise le nombre de demandes conformes par la durée de la fenêtre en secondes.

## À toi · Faut-il réserver une carte au chat ?

Le client veut ses premières réponses à 9 h et le rapport de nuit avant l’ouverture. Donne deux hypothèses, une mesure qui les sépare et ta prédiction. Les campagnes du 17 novembre ont été exécutées séparément. La concurrence entre chat et batch est **simulée** dans cet exercice. Aucune de ces traces ne démontre à elle seule une contention entre les deux sur AKS.

Python 3.10+ et les archives suffisent. Le simulateur raccourcit le délai du batch à 18 s. Compare les deux politiques à arrivées identiques, en vérifiant les identifiants et les heures, puis défends un objectif par classe.

Travaille depuis `nvidia-devops-labs`. Deux jeux se côtoient, des demandes archivées ([chat](../../../results/2026-11-17-baseline-7b-interactive-class/requests.csv) et [batch](../../../results/2026-11-17-baseline-7b-batch-class/requests.csv)) et une simulation de files. Indique toujours lequel tu commentes.

| Étape | Manipulation | Lecture et décision |
|---|---|---|
| Définir | `python lab.py plan --lab S09`. Ouvre les CSV du plan et écris les seuils de chaque classe | `start` et `end` sont des repères en secondes, `ttft` un délai en secondes, `error` vaut 0 ou 1. Signale les données absentes. |
| Observer | `python lab.py run --lab S09`. Relis les observations d'origine archive | Pour chaque classe, donne fenêtre, effectif, échecs et réussites tardives. Quel serait l'effet d'un filtre sur les succès ? |
| Comparer | Reconstitue les deux premiers lots et le premier chat de la simulation avec un crayon | Horaires relatifs en secondes. Compare `attente_s`, `ttft_s`, `retard_s`, `bon`. Les mêmes identifiants doivent arriver aux mêmes instants. S'il en manque un, refuse la comparaison. |
| Décider | `python lab.py test --lab S09`, puis `python lab.py report --lab S09` après tes prédictions | Contrôle les paires et l'agrégat par classe. Distingue écart en points de pourcentage et variation relative. |

**Diagnostic inédit.** Sur 200 demandes, le client reçoit 190 réponses HTTP 200. Parmi ces réponses, 185 commencent à temps et 188 finissent à temps. La direction veut promettre 95 % de réponses respectant simultanément les deux délais. Détermine ce que tu peux garantir sans les identifiants individuels.

## Code

Complète [exercice.py](exercice.py) puis exécute `python labs/S09/exercice.py`. Le premier résultat est un ratio de 0 à 1, le second un retard positif en secondes. Ajoute des tests pour valeur négative, délai absent et échéance exacte. Ensuite, depuis le répertoire `labs/S09`, change uniquement la durée du lot dans les deux bras.

```bash
python -c "from experience import simuler; print([sum(r['bon'] for r in simuler(m,9)) for m in ['commun','dedie']])"
```

Ces deux nombres comptent les demandes conformes toutes classes confondues. Réécris la commande pour obtenir le détail par classe et explique la décision qu'il pourrait changer.

## Exploitation et oral

Rédige une fiche « impact, protection immédiate, correction durable, prévention, prochaine vérification ». En cas d'alerte, valider la couverture, séparer erreurs et retards, comparer les horaires de soumission et de première réponse, vérifier les deux objectifs après l'action proposée. Aucune ressource persistante. Garde les rapports et laisse les archives intactes.

Présente en anglais tes choix à un responsable batch et au propriétaire du chat. *Would a dedicated GPU protect both deadlines?* À 100 puis 1 000 GPU, traite les priorités entre équipes, la capacité perdue en cas d'incident et les dépendances communes.

**Nettoyage local facultatif.** Depuis `nvidia-devops-labs`, remplace `ID_COMPLET` par le nom exact du dossier de ta campagne sous `mesures/S09`, puis lance `python lab.py clean --lab S09 --run-id ID_COMPLET`. Vérifie que le répertoire de travail a disparu et que le rapport reste lisible.

## Rappels

1. Comment traiter une demande sans premier jeton ?
2. Pourquoi un débit brut élevé peut-il tromper ?
3. Que faut-il figer pour comparer deux files ?

J+1, dessine les durées. J+7, invente une série où la médiane s'améliore pendant que les utilisateurs souffrent. J+21, défends tes SLO avec un seul graphique et une limite explicite.

[Suite · S10, que faire si le texte s’interrompt en cours de réponse ?](../S10/README.md)

Sources · [Google SRE, mise en œuvre des SLO](https://sre.google/workbook/implementing-slos/) · [Convention historique](../../../tests/goodput.py) · [Configuration du dépôt](../../../gitops/observability/config/values.yaml).
