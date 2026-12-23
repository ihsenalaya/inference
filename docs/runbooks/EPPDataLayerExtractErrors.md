# EPPDataLayerExtractErrors

**Symptôme.** Le taux d'erreurs d'extraction des données EPP sur 5 min dépasse 0,05 par seconde pendant 10 min.

<!-- mots: epp -->
> **Mots à connaître**
> - **llm-d / EPP** : *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Vérifier `source_type`, `extractor_type` et les noms de métriques attendus.

## Leviers d'optimisation

- Contrôler la compatibilité des versions de vLLM et de l'EPP.
