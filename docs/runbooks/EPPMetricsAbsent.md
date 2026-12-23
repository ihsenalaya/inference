# EPPMetricsAbsent

**Symptôme.** Aucune série `llm_d_epp_ready_endpoints` n'est collectée dans le cluster depuis 5 min.

<!-- mots: alerte, runbook -->
> **Mots à connaître**
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Vérifier le ServiceMonitor `lab-epp` et l'état de sa cible dans Prometheus.

## Leviers d'optimisation

- Vérifier l'authentification de `/metrics` avec le jeton du ServiceAccount Prometheus.
