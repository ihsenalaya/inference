# LabGPUMemoryHigh · La mémoire du GPU est presque pleine

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** La part utilisée de la mémoire du GPU (VRAM) dépasse 95 % pendant 5 minutes par défaut. Le moteur vLLM réserve de la mémoire pour les poids du modèle et le cache KV, qui garde les données des textes en cours de traitement. Cette réservation peut rester haute au repos.

**Premier geste.** Comparez l’occupation à celle du même modèle juste après son chargement. Si les requêtes échouent ou si l’usage continue de monter, réduisez les nouvelles arrivées de votre essai.

## Vérifications

1. Le tableau 02 montre les deux mesures utilisées. Dans Prometheus, calculez `DCGM_FI_DEV_FB_USED / (DCGM_FI_DEV_FB_USED + DCGM_FI_DEV_FB_FREE)`. Par exemple, 14 400 Mio utilisés et 600 Mio libres donnent 96 %.
2. Dans le tableau 00, comparez l’occupation du cache du pod (`vllm:kv_cache_usage_perc`), sa file et les [préemptions](LabPreemptions.md), lorsque vLLM interrompt du travail pour libérer du cache.
3. Recherchez `CUDA out of memory` dans les journaux du modèle. Un arrêt Kubernetes `OOMKilled` oriente vers la [mémoire du nœud](LabVLLMOOMKilled.md). Vérifiez aussi l’arrivée d’un second processus sur le GPU.

## Comment vérifier la reprise

Vérifiez que les requêtes aboutissent sans nouvelle erreur CUDA, que la file se résorbe et que la mémoire se stabilise. Pour lever l’alerte avec le seuil par défaut, le rapport doit revenir à 95 % ou moins avec des mesures présentes.

## Quand passer le relais

En cas d’erreurs, de redémarrages ou de croissance continue, transmettez les courbes et le modèle à l’équipe d’inférence. Si la réservation explique seule l’alerte, faites examiner le réglage `gpu-memory-utilization` hors incident. Une réduction peut laisser trop peu de place au [cache KV](LabKVCacheSaturated.md).

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
