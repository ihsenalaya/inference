# EPPNoReadyEndpoints

**Symptôme.** Le pool signale zéro pod prêt pendant 2 min.

<!-- mots: alerte, runbook -->
> **Mots à connaître**
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Contrôler les pods avec `kubectl -n inference get pods`. Vérifier le scénario actif. Le scénario `gpu-health-diag` demande zéro réplica.

## Leviers d'optimisation

- Pendant un démarrage à froid, vérifier la progression du chargement du modèle. En l'absence de progression, consulter les événements du pod.
