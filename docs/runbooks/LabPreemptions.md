# LabPreemptions

**Symptôme.** Le taux de préemptions vLLM du modèle, calculé sur 5 min, reste supérieur à 0,1 par seconde pendant 5 min avec le seuil par défaut.

<!-- mots: cache kv -->
> **Mots à connaître**
> - **Cache KV** : Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- `vllm:num_preemptions_total`, usage du cache KV.

## Leviers d'optimisation

- Suivre [LabKVCacheSaturated](LabKVCacheSaturated.md).
- Tester une limite de débit par équipe dans LiteLLM. Les quotas de requêtes ou de tokens par minute régulent les arrivées sans plafonner directement la concurrence.
