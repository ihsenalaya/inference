# LabRequestsWaiting

**Symptôme.** Par défaut, plus de 4 requêtes attendent pour un même modèle à chaque évaluation pendant 5 min. La file peut se renouveler pendant tout ce temps.

<!-- mots: cache kv, keda -->
> **Mots à connaître**
> - **Cache KV** : Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU.
> - **KEDA** : Ajoute ou retire des pods selon la file d'attente de vLLM.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Comparer `lab:requests_waiting` (somme des réplicas) et `lab:queue_seconds:p95` (durée d'attente). Regarder la file par pod, le cache KV et les GPU disponibles.

## Leviers d'optimisation

- Réduire le débit entrant si la file continue de croître.
- Pour `baseline-7b`, un deuxième nœud T4 permet un deuxième réplica. Dans `baseline-7b-keda`, le HPA peut demander ce réplica, mais le nœud doit déjà exister.
- Vérifier quand le nouveau pod est prêt. Lors de l'essai [KEDA](../services/keda.md), le démarrage a pris 6 min 51 s après la décision.
