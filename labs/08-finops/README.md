# Lab 08 · Combien coûte une réponse utile ?

[Parcours](../README.md) · [Questions 11 et 14](../07-interview/CASES.md) · [Coûts du lab existant](../../docs/guide/06-cycle-de-vie-et-couts.md)

## 1. Objectifs pédagogiques

Expliquer un écart entre réservation et activité, affecter des coûts aux équipes, dimensionner le parc pour le débit utile et défendre ou refuser un préchauffage. Les exemples sont synthétiques. Le calculateur n’intègre aucun tarif.

## 2. Concepts

Une **GPU-heure** désigne une carte physique pendant une heure. Deux VM d’une carte pendant deux heures offrent quatre GPU-heures. Une équipe peut avoir réservé deux GPU-heures et n’avoir calculé que pendant une heure et demie. L’autre demi-heure est inactive, ce qui ne signifie pas automatiquement inutile.

Le **showback** donne aux équipes une vue de leurs coûts. Le **chargeback** utilise une clé de répartition convenue pour leur affecter des charges. Ici chaque namespace reçoit une quote-part de la VM à la demande au prorata des GPU-heures réservées. Les cartes non attribuées restent dans le coût plateforme. Un abonnement de réservation procure une remise sous conditions. Une réservation de capacité concerne la disponibilité d’un SKU. Vérifier séparément les deux.

## 3. Architecture

```mermaid
flowchart LR
  V[Heures de VM et tarif] --> C[Calculateur]
  K[Réservations Kubernetes] --> C
  D[Activité DCGM] --> C
  A[Jobs terminés et réponses à temps] --> C
  C --> N[Coûts par namespace]
  C --> B[Capacité et seuil de rentabilité]
```

## 4. Prérequis

Python 3.10+, pas de compte pour la simulation. Pour un arbitrage financier, obtenir prix contractuels, devise, région, date, SKU, durée facturée, remises et coûts indirects. Utiliser uniquement des mesures couvrant la même période. Le modèle prend un parc homogène, des cartes entières et une classe de travail par namespace.

## 5. Installation

1. Ouvrir [example.json](example.json). Distinguer les hypothèses de charge des champs de prix à `null`.
2. Exécuter `make lab-finops` et relever les heures sans coût.
3. Pour travailler avec vos prix, copier la configuration dans un nouveau dossier privé, en dehors de Git. Renseigner les champs connus. Laisser les autres inconnus.

## 6. Commandes commentées

```bash
make lab-finops                      # Aucun tarif requis
# Après avoir défini le tarif de la VM en USD/h dans le terminal
python3 labs/08-finops/finops.py --vm-usd-hour "${VM_USD_H:?tarif VM requis}"
# Variante privée multi-tarifs, quand cette copie existe
python3 labs/08-finops/finops.py --config "$HOME/interview-finops.json"
```

## 7. Calculateur

[finops.py](finops.py) utilise le **prix de la VM entière**. Une seule heure de VM à huit cartes compte huit GPU-heures. Variables et périmètre doivent être traçables.

| Entrée | Calcul |
|---|---|
| `on_demand_usd_h` | Heures de VM multipliées par le tarif. L’allocation interne utilise ce scénario. |
| `spot_usd_h` et `lost_vm_hours` | Tarif Spot sur le temps normal plus les heures de VM perdues en reprise. Les interruptions et les indisponibilités doivent être mesurées. |
| `reservation_usd_for_period` | Montant amorti pour **tout** le parc sur la même période, engagement inutilisé inclus. |
| `managed_usd_million_input` et `managed_usd_million_output` | Coût du service géré selon les volumes entrant et sortant. Comparer à qualité et contraintes équivalentes. |
| `successes`, `good`, `output_tokens`, `completed_jobs` | Affectation du coût par succès, réponse à temps, million de tokens produits ou job terminé. Les échecs consomment aussi des heures. |

## 8. Manifeste Kubernetes

[showback.yaml](showback.yaml) donne des règles Prometheus optionnelles par namespace et un signal après 30 min d’activité mesurée sous 1 %. Pour un exercice en cartes exclusives, intégrer la réservation à pas d’une minute sur les seules périodes de couverture complète. Par exemple `sum_over_time(interview:gpu_reserved_by_namespace[2h])/60`. Vérifier le nombre de points et les doublons avant toute facture. Cette règle exclut les pods hors phase Running et nécessite une réconciliation avec le coût VM. Ne jamais facturer deux fois une carte en time-slicing.

## 9. Expériences

- Changer `avoided_late_responses` de 16 à 0. Le prix par retard évité devient inconnu.
- Faire varier `headroom_fraction` entre 0 et 0,4 puis comparer le nombre de machines requis. La marge consomme une part de la capacité disponible.
- Renseigner des coûts vérifiés de Spot et de reprise. Trouver combien de GPU-heures perdues annuleraient l’avantage. Vérifier aussi l’échéance du job.
- Comparer deux tailles de VM. Le placement *First Fit Decreasing* trie les groupes par taille et les place dans la première VM ayant assez de cartes libres. Il ne fractionne pas les groupes et n’optimise ni la topologie ni le réseau.

## 10. Résultats attendus

Avec le fichier fourni, 3 GPU-heures réservées sur 4, 2,25 actives et 1 sans attribution. La part active du parc est 56,25 %. Pour 3 réponses utiles/s avec 2 par GPU et une marge de 20 %, deux GPU suffisent selon l’hypothèse linéaire. Les trois groupes simultanés d’un GPU requièrent trois VM mono-GPU. La demande du chat et le placement de l’ensemble des équipes répondent à deux questions différentes. Aucun montant ne sort sans prix.

## 11. Métriques et interprétation

À tarif P par VM-heure, la part chat vaut 2P. Le coût par réponse utile est 2P/540, supérieur à 2P/600 par succès. Le coût par million de tokens de sortie vaut 2P × 10⁶ / 48 000. Les deux jobs terminés partagent P. La plateforme conserve P. Vérifier que la somme revient à 4P. Le temps de chauffe est une option marginale séparée du scénario de référence.

## 12. Dépannage

Une valeur `null` indique un dénominateur nul ou un prix absent. Si la somme des allocations dépasse la capacité, contrôler fenêtres, partage et unités. Si le nombre de machines double sans gain, observer le débit utile, le modèle et la répartition des demandes avant d’acheter davantage.

## 13. Exercice avancé

Intégrer stockage, réseau, nœuds système, observabilité, support et coût d’exploitation dans les deux options comparées. Tester la perte d’une VM et vérifier que le débit utile tient encore. Reprendre [les trois paliers](../06-inference/README.md) et expliquer pourquoi extrapoler depuis le débit brut conduit à un sous-dimensionnement.

## 14. Entretien

**Faut-il préparer une VM huit minutes avant le pic ?** Si 16 retards sont réellement évités et que ces minutes sont facturées en plus, le coût marginal vaut P/120 par retard évité. Je compare à l’impact métier. Je tiens aussi compte des pointes prévues qui n’ont pas lieu.

## 15. Nettoyage

Le calculateur lit le fichier et écrit uniquement dans le terminal. Retirer les copies tarifaires selon la politique de votre équipe. Ne pas confondre arrêt de pod et fin de facturation de la VM.

## 16. Références officielles

[Azure Reservations](https://learn.microsoft.com/en-us/azure/billing/billing-save-compute-costs-reservations) · [Machines Spot](https://learn.microsoft.com/en-us/azure/virtual-machines/spot-vms/) · [Réservation de capacité](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-overview) · [API de prix de détail](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) · [Fonctions PromQL](https://prometheus.io/docs/prometheus/latest/querying/functions/)
