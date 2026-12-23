# EPPCriticalErrorRatio

**Symptôme.** Le taux global d'erreurs EPP sur 5 min dépasse 20 % pendant 5 min.

<!-- mots: epp -->
> **Mots à connaître**
> - **llm-d / EPP** : *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Suivre [EPPHighErrorRatio](EPPHighErrorRatio.md).

## Leviers d'optimisation

- Vérifier la chronologie du dernier changement de scénario avant d'envisager un retour en arrière.
