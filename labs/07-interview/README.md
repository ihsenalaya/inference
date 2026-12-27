# Lab 07 · Trois tours d’entretien SRE GPU

[Les 14 situations et leurs corrigés](CASES.md) · [Parcours](../README.md) · [Astreinte T4](../../docs/gpu/ASTREINTE.md)

## 1. Objectifs pédagogiques

En 90 secondes, décrire l’impact, demander une première mesure discriminante, expliquer une correction réversible et fixer la preuve de reprise. Les questions viennent de votre cahier des charges. Aucune prétention de reproduire un entretien officiel.

## 2. Concepts

En **astreinte**, vous rétablissez d’abord le service. L’**analyse de cause racine** (RCA) explique ensuite ce qui a cassé et pourquoi les protections n’ont pas suffi. Une corrélation désigne une piste. Une contre-épreuve change une variable et vérifie une prédiction. Avant un test de résilience, fixer le périmètre, un seuil d’arrêt et la façon de revenir à l’état initial.

Exemple. La file s’allonge et le GPU travaille peu. Deux explications possibles sont une attente de données et un trafic mal distribué. La progression des deux copies du modèle sépare ces hypothèses mieux qu’une moyenne globale. Réduire les arrivées peut soulager la file sans expliquer sa cause.

## 3. Architecture

```mermaid
flowchart LR
  Q[Question et observations] --> H[Deux hypothèses]
  H --> T[Test discriminant]
  T --> D[Correction limitée]
  D --> V{Résultat sous charge comparable}
  V -->|délai respecté| R[Relève et prévention]
  V -->|régression| B[Retour arrière]
  B --> H
```

## 4. Prérequis

Python 3.10+ et Make, sans compte Azure. Le test HTTP facultatif exige seulement l’ouverture de ports éphémères locaux. Les vérifications supplémentaires de chaque fiche indiquent leurs prérequis. Les commandes kubectl des corrigés ne font pas partie du rejeu.

## 5. Installation

1. Revenir à la racine du dépôt sous Linux ou WSL.
2. Exécuter `make preflight` puis `make interview Q=1`. Sans Make, utiliser le script ci-dessous.
3. Préparer une feuille avec cinq lignes. Écrire impact, test, décision, validation et retour arrière. Masquer les solutions avant la réponse.

## 6. Commandes commentées

```bash
make interview                     # Tire une question au hasard
make interview Q=8                 # Ne montre pas le corrigé
make answer Q=8                    # Deuxième état et grille technique
python3 labs/07-interview/drills.py 12 --answer
python3 labs/07-interview/failover.py  # HTTP sur 127.0.0.1 uniquement
```

## 7. Scripts

[entretien.html](entretien.html) fonctionne dans un navigateur local avec [scenarios.js](scenarios.js). Pour mettre à jour les questions, éditer les fiches et le modèle puis lancer `python3 -B labs/07-interview/export_cases.py`. Le contrôle `make validate-core` détecte une version obsolète. La page conserve les notes uniquement dans l’onglet et propose un export texte.

[drills.py](drills.py) fournit deux observations simulées par incident. Les hypothèses et constantes sont lisibles dans le code. L’état corrigé montre une prédiction sous hypothèses. Il ne valide aucun matériel. [failover.py](failover.py) effectue un vrai appel HTTP local sur une adresse stable, avec deux origines éphémères et des états de disponibilité en mémoire. Aucun proxy cloud ni DNS modifié.

## 8. Manifestes Kubernetes

[pdb.yaml](pdb.yaml) impose au moins une copie disponible pour les évictions volontaires d’une application d’exercice. Le namespace et le label sont volontairement distincts du lab AKS. Une copie disponible ne suffit pas si elle ne tient pas le pic. Le budget ne protège pas de toutes les interruptions. Pour Q3, confronter le [placement](../05-scheduling/README.md) à la configuration de la [T4 AKS](../../infra/terraform/main.tf).

## 9. Parcours des trois tours

| Tour | Questions à rejouer | Preuve complémentaire |
|---|---|---|
| 1. Plateforme et montée en charge | 1 autoscaling, 2 reprise OOM, 3 taints, 4 pilote, 5 préchauffage, 6 supervision | [Placement](../05-scheduling/README.md), [checkpoint](../03-distributed/README.md), [411 s avant la disponibilité](../../docs/formation/06-demarrage-a-froid.md) |
| 2. Diagnostic | 7 GPU réellement utilisé, 8 AllReduce, 9 lecture, 10 fragmentation, 11 fuite de coût | [Mesures](../01-observability/README.md), [transport](../04-rdma/README.md), [stockage](../10-storage/README.md), [mémoire](../02-cuda/README.md) |
| 3. Fiabilité et architecture | 12 objectifs du chat et des jobs, 13 bascule régionale, 14 coût de la chauffe | [SLO](../../docs/sre/SLO.md), test HTTP et [calculateur](../08-finops/README.md) |

Au premier passage, traiter une question à la fois avec les [fiches](CASES.md). Au second, choisir au hasard et demander à un collègue de contester une hypothèse. Au troisième, expliquer ce que l’on n’a pas encore testé.

## 10. Résultats attendus

Q5 donne zéro seconde de couverture du pic sans préparation, puis 240 secondes dans le scénario anticipé. Q13 vérifie la succession HTTP 200 par A, 200 par B, 503 en panne totale, puis 200 par A. Cette politique locale refuse de servir quand aucune origine ne convient. Un répartiteur cloud peut tenter toutes les origines si ses sondes échouent partout.

## 11. Mesure et interprétation

Pour chaque réponse, noter chacun de ces cinq critères de 0 à 2. Zéro s’il manque, un si le concept est cité, deux s’il est appliqué avec une preuve. Les critères sont l’impact mesurable, les hypothèses concurrentes, le test qui les départage, la correction réversible et la validation sous charge. Le total sur 10 est un outil d’entraînement personnel. Rejouer d’abord le critère le plus faible.

## 12. Dépannage

Si le port local est interdit, classer le test HTTP **BLOCKED BY ENVIRONMENT** et étudier Q13 avec le simulateur. Si une commande demande une authentification, arrêter et vérifier la cible. Un seuil d’alerte, un SLO et une limite matérielle répondent à trois questions différentes. Ne pas convertir l’un en l’autre.

## 13. Exercice avancé

Dessiner une entrée Azure Front Door déjà configurée devant deux origines indépendantes, une par région. Prévoir des sondes sur la disponibilité réelle du modèle, l’identité et le stockage. Examiner le cas de panne totale et la reprise de flux partiellement envoyés. Distinguer détection, décision, temps de redirection et première nouvelle réponse valide. Chiffrer la perte admissible de données séparément. Le locataire ne change pas ses enregistrements DNS pendant l’incident. Un déploiement initial de façade reste nécessaire.

## 14. Entretien

**On a redémarré et cela remarche. Quelle était la cause ?** Le redémarrage a rétabli une fonction. La cause reste ouverte. Je conserve l’horodatage, la configuration, les journaux antérieurs et une hypothèse réfutable. Je reproduis ensuite le problème sur une cible isolée, avec un test qui échoue avant la correction et passe après.

## 15. Nettoyage

Les états sont en mémoire et les ports ferment à la sortie du script. Aucun pod, pilote, fichier DNS ou VM à restaurer. Les commandes du corrigé restent des actions séparées. Toute injection réelle demande une autorisation, une cible isolée et un plan de retour.

## 16. Références officielles

[AKS, mécanismes de mise à l’échelle](https://learn.microsoft.com/en-us/azure/aks/concepts-scale) · [NVIDIA, mises à jour de pilote](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-driver-upgrades.html) · [Kubernetes, interruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) · [Azure Front Door, choix des origines](https://learn.microsoft.com/en-us/azure/frontdoor/front-door-routing-methods) · [Fiabilité de Front Door](https://learn.microsoft.com/en-us/azure/reliability/reliability-front-door) · [Google SRE, objectifs](https://sre.google/workbook/implementing-slos/)
