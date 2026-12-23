# LabLiteLLMBudgetNearlyExhausted

**Symptôme.** La part de budget restante calculée par la règle est inférieure à 10 % pendant 5 min.

<!-- mots: alerte, runbook -->
> **Mots à connaître**
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Vérifier l'équipe, les séries `litellm_remaining_team_budget_metric` et `litellm_spend_metric_total` ainsi que la dépense réellement comptabilisée.

## Leviers d'optimisation

- Rechercher une hausse de trafic et revoir les quotas de l'équipe. Confirmer le budget prévu avant toute modification.
