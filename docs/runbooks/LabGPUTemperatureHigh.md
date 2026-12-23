# LabGPUTemperatureHigh

**Symptôme.** La température du GPU dépasse 85 °C pendant 5 min avec le seuil par défaut.

<!-- mots: alerte, runbook -->
> **Mots à connaître**
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Dashboard 07, température, puissance et bridage.

## Leviers d'optimisation

- Réduire la charge continue.
- Un T4 passif dépend du refroidissement du châssis Azure : remplacer le nœud si persistant.
