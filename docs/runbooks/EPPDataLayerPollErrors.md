# EPPDataLayerPollErrors

**Symptôme.** Le taux d'erreurs d'interrogation d'une source EPP sur 5 min dépasse 0,05 par seconde pendant 10 min.

<!-- mots: epp -->
> **Mots à connaître**
> - **llm-d / EPP** : *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Identifier `source_type` et lire les journaux de l'EPP.

## Leviers d'optimisation

- Vérifier la liaison entre l'EPP et les pods vLLM sur le port 8000.
