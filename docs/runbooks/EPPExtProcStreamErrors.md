# EPPExtProcStreamErrors

**Symptôme.** Pour un code autre que `OK` ou `Canceled`, le taux de flux ext_proc en erreur sur 5 min dépasse 0,05 par seconde pendant 10 min.

<!-- mots: epp, tls -->
> **Mots à connaître**
> - **llm-d / EPP** : *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête.
> - **TLS / mTLS** : Chiffrement d'un échange ; en *mTLS* les deux côtés prouvent aussi leur identité.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Consulter les journaux d'`istio-proxy` sur le dashboard 05 de Loki.

## Leviers d'optimisation

- Vérifier la `DestinationRule` TLS vers le service EPP.
