# LabVLLMOOMKilled

**Symptôme.** Le dernier arrêt enregistré d'un conteneur du namespace `inference` porte le motif `OOMKilled`. Ce signal concerne la mémoire hôte et peut persister après le redémarrage.

<!-- mots: alerte, runbook -->
> **Mots à connaître**
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Identifier le pod et le conteneur via `kubectl -n inference describe pod <pod>`. Comparer sa consommation à sa limite et à la mémoire disponible sur le nœud.

## Leviers d'optimisation

- Vérifier le placement du pod et la mémoire restante avant d'ajuster sa limite. Pour le serveur vLLM de référence, la limite de mémoire hôte est de 22 Gio.
- Traiter séparément une erreur CUDA dans les journaux avec [LabGPUMemoryHigh](LabGPUMemoryHigh.md).
