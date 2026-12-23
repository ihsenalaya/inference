# EPPHighErrorRatio

**Symptôme.** Le taux global d'erreurs EPP sur 5 min dépasse 5 % pendant 10 min.

<!-- mots: epp, tls -->
> **Mots à connaître**
> - **llm-d / EPP** : *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête.
> - **TLS / mTLS** : Chiffrement d'un échange ; en *mTLS* les deux côtés prouvent aussi leur identité.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Identifier les pools concernés et consulter `kubectl -n inference logs deploy/<modèle>-kserve-router-scheduler`.

## Leviers d'optimisation

- Vérifier la liaison TLS Gateway → EPP et les pods vLLM prêts.
