# LabQueueTimeHigh

**Symptôme.** Le p95 du temps passé en file avant le prefill, calculé sur 5 min par modèle, reste supérieur à 5 s pendant 5 min avec les seuils par défaut.

<!-- mots: cache kv, keda -->
> **Mots à connaître**
> - **Cache KV** : Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU.
> - **KEDA** : Ajoute ou retire des pods selon la file d'attente de vLLM.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Dashboard 00 ligne 2 : requêtes en attente, usage du cache KV.

## Leviers d'optimisation

- Comparer la charge par pod sur le dashboard 00. Vérifier si un GPU libre permet un réplica supplémentaire avant de modifier le scénario ou le seuil KEDA.
- Tester un `max-num-seqs` plus grand si le cache KV le permet.
