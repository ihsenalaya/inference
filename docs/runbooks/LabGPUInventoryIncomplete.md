# LabGPUInventoryIncomplete · Les deux inventaires sont inférieurs à la capacité prévue

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** Dans ce lab Azure, chaque nœud GPU doit apporter une T4. Pendant 10 minutes, Kubernetes et l’outil NVIDIA DCGM donnent le même total, inférieur au nombre configuré (`gpuNodes`). La règle s’applique si ce nombre est positif, hors scénario de partage `gpu-sharing`.

**Premier geste.** Confirmez combien de nœuds sont réellement prévus avant d’en demander un autre. Vérifiez s’il y a une réduction volontaire du parc, un démarrage ou une maintenance en cours.

## Vérifications

1. La valeur de l’alerte donne le nombre observé. Si chaque source compte une carte sur deux prévues, elle affiche 1. Si les deux sources manquent, elle affiche 0 même si deux cartes étaient prévues. Si les totaux diffèrent, utilisez [LabGPUMissing](LabGPUMissing.md).
2. Lisez `lab:gpu_allocatable` et `lab:gpu_visible` dans Prometheus. Inspectez aussi les séries brutes `kube_node_status_allocatable{resource="nvidia_com_gpu"}` et `DCGM_FI_DEV_GPU_TEMP`. Dans *Status → Targets*, vérifiez les collectes de kube-state-metrics et de l’exporteur NVIDIA. Une mesure absente laisse le nombre réel de cartes inconnu.
3. Comparez `kubectl get nodes -o wide` aux nœuds attendus, puis `kubectl -n gpu-operator get pods -o wide` au tableau 07. Pour chaque nœud présent, vérifiez que le pilote, le composant d’attribution et l’exporteur sont prêts.
4. Si le nœud vient d’arriver, comparez la progression aux [étapes du démarrage](../formation/06-demarrage-a-froid.md). Dans `kubectl -n inference get pods -o wide`, relevez les modèles qui attendent encore une carte.

## Comment vérifier la reprise

Vérifiez que chaque nœud attendu est prêt, que les deux inventaires publient la carte correspondante et que les modèles prévus disposent de leurs GPU. Si le nombre attendu a changé, confirmez la valeur réellement déployée avec le responsable du lab.

## Quand passer le relais

Si un nœud attendu reste absent ou si des requêtes sont bloquées, prévenez l’équipe plateforme avec le nombre prévu, le nombre observé et la chronologie. Si les nœuds sont bien là mais les mesures manquent, transmettez l’état des cibles à l’équipe de supervision.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
