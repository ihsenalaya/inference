# LabGPULowUtilWithQueue · Des requêtes attendent alors que la carte est peu active

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** Pendant 10 minutes, une carte reste sous 20 % d’activité par défaut et le même pod vLLM a des requêtes en attente. Un pod est l’unité Kubernetes qui héberge ici le serveur du modèle. La file peut se renouveler pendant ces 10 minutes.

**Premier geste.** Notez la carte et le pod concernés. Si les délais ou les erreurs augmentent, réduisez les nouvelles arrivées de votre essai et conservez les courbes avant de modifier le serveur.

## Vérifications

1. Dans Prometheus, comparez `DCGM_FI_DEV_GPU_UTIL{namespace="inference",pod!=""}` et `vllm:num_requests_waiting{namespace="inference",pod!=""}`. Retrouvez le même nom de pod sur les deux courbes. Si ce lien manque, l’alerte peut rester silencieuse même avec une file.
2. Sur les tableaux 00 et 01, comparez la longueur de file, le temps d’attente et les réponses terminées. Contrôlez aussi le [cache KV](LabKVCacheSaturated.md), la mémoire de travail du modèle, et les [préemptions](LabPreemptions.md).
3. Comparez l’activité du processeur du nœud (CPU), les redémarrages et les erreurs du pod. Vérifiez ses limites avant de suspecter un bridage. Le pod vLLM de référence ne fixe aucune limite CPU. Une carte peu active ne suffit pas à désigner le CPU ou le réseau.
4. Si le problème revient hors incident, comparez les [trois trajets du banc](../services/bench.md) avec le même profil, le même débit et la même durée. Notez le débit réellement envoyé et le temps jusqu’au premier token de réponse.

## Comment vérifier la reprise

Vérifiez sur le même pod que la file se résorbe, que les requêtes aboutissent dans les délais attendus et que les deux mesures restent présentes. Une activité remontée au-dessus de 20 % peut éteindre l’alerte avec une file toujours pleine.

## Quand passer le relais

Si le service reste lent à charge réduite, transmettez à l’équipe d’inférence le pod, le GPU et les courbes de file, de débit et de délai. Si le lien entre le pod et la carte manque, demandez à l’équipe de supervision de vérifier les étiquettes des séries.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
