# LabGPUMissing

**Symptôme.** Pendant 10 min, le nombre total de GPU allouables dans Kubernetes diffère du nombre de séries de température DCGM.

<!-- mots: xid, dcgm -->
> **Mots à connaître**
> - **XID** : Code d'erreur NVIDIA signalant un problème GPU (ex. 79 : GPU tombé du bus).
> - **DCGM** : Outil NVIDIA qui mesure le GPU ; `dcgm-exporter` publie ces mesures pour Prometheus.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Comparer `lab:gpu_allocatable` et `lab:gpu_visible`. Repérer le nœud concerné avec `./lab.sh status`, puis vérifier les pods du plugin et de l'exporteur dans `gpu-operator`.
- Contrôler la collecte Prometheus et lancer `nvidia-smi -L` depuis le pod du pilote. Un écart peut provenir de la collecte.

## Leviers d'optimisation

- Traiter d'abord le composant en défaut. Si le pilote ne voit plus le GPU, vérifier les XID et suivre [LabGPUXidError](LabGPUXidError.md).
