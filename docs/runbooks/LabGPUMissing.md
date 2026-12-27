# LabGPUMissing · Kubernetes et NVIDIA ne comptent pas le même nombre de GPU

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** Pendant 10 minutes, le nombre de GPU que Kubernetes déclare allouables diffère du nombre de cartes dont DCGM, l’outil NVIDIA, publie la température. La valeur de l’alerte est l’écart absolu. Une valeur de 1 peut signifier 2 contre 1 ou 1 contre 2.

**Premier geste.** Ouvrez le tableau 07 et relevez les deux totaux avant toute intervention. Une collecte interrompue peut suffire à créer l’écart. Cette règle est active sur Azure si `gpuNodes` est positif, hors scénario de partage `gpu-sharing`.

## Vérifications

1. Dans Prometheus, comparez `lab:gpu_allocatable` et `lab:gpu_visible`. Un GPU allouable peut déjà être occupé. Une source absente compte pour zéro dans la comparaison. Si les deux totaux sont égaux mais trop bas, suivez [Inventaire incomplet](LabGPUInventoryIncomplete.md).
2. Retrouvez les nœuds avec `max by (node) (kube_node_status_allocatable{resource="nvidia_com_gpu"})`. Comparez à `count by (hostname, gpu, UUID) (DCGM_FI_DEV_GPU_TEMP)`. Chaque ligne de cette seconde requête identifie une carte. Une valeur de 2 sur la même ligne signifie que deux séries la décrivent.
3. Si DCGM en voit moins, ouvrez *Status → Targets* dans Prometheus et vérifiez l’exporteur de mesures. Si Kubernetes en annonce moins, vérifiez le composant NVIDIA qui déclare les cartes à Kubernetes (*device plugin*). Repérez les pods sur le nœud avec `kubectl -n gpu-operator get pods -o wide`.
4. Dans le conteneur du pilote de ce nœud, comparez `nvidia-smi -L` aux identifiants des cartes. Recherchez un [XID](LabGPUXidError.md) si le pilote lui-même perd la carte.

## Comment vérifier la reprise

Contrôlez que les deux sources publient à nouveau des données récentes et que chaque nœud attendu a sa T4 dans les deux inventaires. Deux totaux égaux peuvent cacher un nœud absent de chaque côté ou des cartes différentes.

## Quand passer le relais

Signalez immédiatement une carte perdue par le pilote ou un service indisponible à l’équipe plateforme. Si seul l’exporteur manque, transmettez à l’équipe de supervision le nœud, les deux totaux, la cible et sa dernière collecte réussie.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
