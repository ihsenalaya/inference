# S08 · Q11 · Les Pods ont disparu. Est-ce que les T4 coûtent encore de l’argent ?

[Retour au cours](../../README.md) · [Voir les heures de restauration et d’arrêt](../../formateur/chronologie.json) · [Parcours](../../PARCOURS.md) · [Plan de mesure](plan.md) · [Cartes de vocabulaire](vocab.csv)

Le 27 décembre 2026 à **19 h 35 min 23 s UTC**, les onze Pods d’essai avaient été retirés de notre AKS. Quatre secondes plus tard, on demandait l’arrêt du cluster. Il a fallu attendre **19 h 37 min 29 s** pour vérifier que les deux groupes de machines étaient vides. Quelle heure donner à la personne qui suit les dépenses ?

## 1. Suis une carte depuis le programme jusqu’à la facture

Dans ce lab, une **T4** est une carte GPU attachée à une **VM** (machine virtuelle). Cette VM est un **nœud** pour Kubernetes. Quand Kubernetes attribue le GPU à un **Pod**, il lui réserve un accès à la carte. Le programme peut attendre des données sans exécuter de calcul. Quand le Pod se termine, la carte peut servir à un autre Pod sur la même machine.

```mermaid
flowchart TD
    P["Le Pod de mesure se termine"] --> G["Kubernetes libère sa réservation GPU"]
    G --> R["La VM peut héberger un autre Pod"]
    R --> V["Si la VM reste allouée, le calcul peut rester facturable"]
    R --> A["Dans le lab, on demande l’arrêt d’AKS"]
    A --> Z["Contrôle Azure • zéro instance CPU et GPU"]
    Z --> F["Vérifier ensuite les quantités facturées dans le relevé Azure"]
```

**Trois durées répondent à trois questions.**

| Question | Où regarder | Erreur à éviter |
|---|---|---|
| Combien de temps le GPU a-t-il travaillé ? | Dans le programme et les relevés d’activité de [S01](../S01/README.md) | Une lecture à 0 % ne décrit pas l’heure entière. |
| Combien de temps le GPU a-t-il été réservé ? | Dans les événements de chaque Pod auquel Kubernetes l’a attribué | Une nouvelle tentative réserve de nouveau la carte, même pour la même livraison. |
| Combien Azure compte-t-il ? | Dans les quantités de VM du relevé de coûts, par type et par période | Le compteur GPU ne connaît ni le prix de la VM ni sa durée facturée. |

Une **GPU-heure** représente la mise à disposition d’une carte pendant une heure. Deux cartes pendant 30 minutes représentent également une GPU-heure. Précise toujours si tu comptes la capacité du parc ou les réservations des Pods. Les additionner ferait compter deux fois une partie du même temps.

## 2. Reconstruis l’estimation de cette séance AKS

Ouvre la [chronologie enregistrée](../../formateur/chronologie.json). Les quatre repères ci-dessous appartiennent à la **séance du soir**, pendant laquelle le service Qwen a été suspendu pour les essais CUDA et NCCL.

| Heure UTC | Champ du fichier | Ce que tu peux affirmer |
|---|---|---|
| 19 h 17 min 47 s | `demande_utc` | L’opérateur demande le démarrage. |
| 19 h 35 min 23 s | `restauration.sondes_absentes` | Les Pods temporaires ont disparu. Les deux réplicas de Qwen sont de nouveau configurés. |
| 19 h 35 min 27 s | `stop_utc` | L’opérateur demande l’arrêt d’AKS. |
| 19 h 37 min 29 s | `arret.power` et `arret.vmss` | AKS est arrêté. Les deux groupes de VM indiquent zéro instance et zéro capacité. |

Les deux derniers relevés sont espacés de **122 secondes**. C’est le temps écoulé jusqu’au contrôle. Les VM ont pu être désallouées plus tôt pendant cet intervalle. Imputer exactement 122 secondes supplémentaires au client serait injustifié.

Pour donner un **ordre de grandeur**, supposons les trois VM actives pendant toute la fenêtre. Reprends `configuration` et `tarif_public_usd_h` dans le même fichier.

1. Une VM système à 0,182 USD/h et deux VM T4 à 0,526 USD/h donnent **1,234 USD/h**. Le tarif d’une VM T4 comprend déjà sa partie CPU.
2. Du démarrage demandé au contrôle final, il s’est écoulé **19 min 42 s**, soit `19 × 60 + 42 = 1 182 s`. Divise par 3 600 pour convertir en heures.
3. Le calcul donne `1,234 × 1 182 / 3 600 ≈ 0,4052 USD`, soit **environ 0,41 USD** hors disques et réseau.

**Décision à transmettre.** « J’ai vérifié qu’il ne restait aucune instance à 19 h 37 min 29 s. J’estime le calcul à 0,41 USD sous l’hypothèse indiquée. Il me manque le relevé de consommation pour confirmer le montant. » Les volumes conservés peuvent encore coûter de l’argent après l’arrêt.

## 3. Si la dépense double, quelle piste suivre ?

Décompose d’abord le montant par poste. Pour un même type de VM, multiplie **quantité d’heures × prix effectif par heure**. Si les heures augmentent à prix stable, cherche quelles machines sont restées allouées et quels Pods les ont réservées. Si les heures sont stables, vérifie le tarif, les remises et les autres postes avant de soupçonner le code GPU.

Un **Job** Kubernetes représente une tâche à terminer. Deux Pods successifs peuvent être deux tentatives d’un seul Job. Conserve dans les journaux l’identifiant métier de la livraison et celui de chaque tentative. Tu pourras expliquer le travail refait sans annoncer deux livraisons. Le stockage de ces traces a un coût. Utiliser chaque identifiant comme étiquette Prometheus créerait aussi de très nombreuses séries.

## À toi · Le coût a doublé en 24 heures

**Scénario fictif.** Nous n’avons pas observé ce doublement sur AKS. Le client dit « Nous livrons le même nombre de modèles par jour. Le montant annoncé a doublé. Quelle action puis-je autoriser ? » Écris deux explications, la première donnée à demander et le résultat que tu prévois. Il te faudra attribuer les heures et proposer une alerte sans arrêter un service utile.

Python 3.10+ suffit. Un tableur est facultatif. Le tarif de 10 USD par GPU-heure de cet exercice est inventé.

Depuis le dossier `nvidia-devops-labs` sur ton poste, lis le [jeu de segments](intervalles.csv). Dans A et B, chaque ligne concerne une seule carte. `debut_s` part de minuit UTC. `duree_s` couvre le créneau entier et `actif_s` mesure la partie avec calcul. `etat` distingue libre, succès ou échec. `pid_residuel` indique si un processus reste visible en dehors d'un job. Il vaut 0 ou 1. Le jeu ne contient aucun PID réel.

| Étape | Action locale | Ce qu'il faut décider |
|---|---|---|
| Délimiter | `python lab.py plan --lab S08` puis reconstitue la carte 0 à la main | Les durées se recouvrent-elles ? Si oui, suspends le total. |
| Attribuer | `python lab.py run --lab S08` puis examine les observations par jour | Distingue les durées des tentatives, du calcul et du parc. Inscris la quantité, l'unité et la source de chaque montant. |
| Alerter | Définis une alerte sur le rapport des durées de parc B/A et la proportion sans job. Vérifie le seuil exact et l'absence de référence. Lance `python lab.py test --lab S08` | Un test rouge signifie que la règle ou son contrat doit être revu. Une alerte seule n'autorise aucun arrêt. |
| Expliquer | Contrôle indépendant puis `python lab.py report --lab S08` | Compare les GPU-h, le montant fictif en USD et les livraisons avant et après. Qu'est-ce qui manque pour rapprocher une facture ? |

**Diagnostic inédit.** Dans un autre projet, les tentatives restent à 6 GPU-h pour 3 livraisons, et le parc à 8 GPU-h. L'export provisoire passe de 80 à 160 USD. Un PID subsiste sur une carte. Prépare deux demandes de preuves et un critère d'escalade. Le responsable demande de tuer le processus. Que réponds-tu ?

## Code et restitution

**Code.** Complète [exercice.py](exercice.py) puis lance `python labs/S08/exercice.py`. Les tuples contiennent un identifiant, un nombre de GPU, des secondes et un statut. Un contrat non satisfait lève une exception. Ajoute un test à deux jobs et une erreur de type. Explique comment tu traiterais un export partiel.

**Oral.** Prépare une chronologie d'incident, une action immédiate réversible, une correction durable, une mesure de prévention avec propriétaire et une preuve avant/après. Présente-la en cinq minutes à l'équipe, puis en 90 secondes au directeur. *What part of this increase can you actually explain?* Pour 100 puis 1 000 GPU, précise la granularité du rapprochement, le coût des données et la responsabilité des équipes.

**Exploitation.** Conserver les traces, vérifier que les fenêtres et unités concordent, identifier l'équipe du job, demander son accord avant toute intervention, rejouer à périmètre fixe. Le lab ne modifie aucun hôte. Aucun processus persistant à nettoyer. Garde le rapport pour la revue.

**Nettoyage local facultatif.** Depuis `nvidia-devops-labs`, remplace `ID_COMPLET` par le nom exact du dossier de ta campagne sous `mesures/S08`, puis lance `python lab.py clean --lab S08 --run-id ID_COMPLET`. Vérifie que le répertoire de travail a disparu et que le rapport reste lisible.

## Rappel sans notes

1. Comment compter deux succès du même job ?
2. Un GPU silencieux est-il forcément gratuit ?
3. Qu'est-ce qui établit qu'un processus peut être interrompu ?

J+1, dessine les trois durées. J+7, refais le calcul avec deux GPU par tentative. J+21, défends en anglais le maintien d'une réserve volontaire.

[Suite · S09, combien de demandes finissent vraiment à temps ?](../S09/README.md)

Sources à consulter après ta prédiction · [Jobs Kubernetes 1.34](https://v1-34.docs.kubernetes.io/docs/concepts/workloads/controllers/job/) · [États des VM et facturation](https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing) · [Azure Cost Details](https://learn.microsoft.com/en-us/azure/cost-management-billing/automate/automation-ingest-usage-details-overview).
