# LabLiteLLMDown

**Symptôme.** Le déploiement LiteLLM reste sans réplica disponible pendant 5 min.

<!-- mots: alerte, runbook -->
> **Mots à connaître**
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Lire `kubectl -n gateway describe deploy/litellm`, les événements des pods et les journaux. Contrôler PostgreSQL.

## Leviers d'optimisation

- Vérifier la présence de `litellm-secrets` et l'accès à la base.
- Si le pod a subi un `OOMKilled`, comparer sa consommation à la limite actuelle de 2 Gio. La limite de 1,25 Gio correspond à l'incident historique.
