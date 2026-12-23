# LabVLLMRestarting

**Symptôme.** Le compteur de redémarrages d'un conteneur `main` du namespace `inference` a augmenté sur les 15 dernières minutes.

<!-- mots: vram, epp -->
> **Mots à connaître**
> - **GPU / VRAM** : Le processeur de calcul (ici un NVIDIA T4) et sa mémoire (16 Go). Le modèle et le cache KV doivent y tenir.
> - **llm-d / EPP** : *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Identifier le pod et son rôle, puis lire `kubectl -n inference describe pod <pod>` et `kubectl -n inference logs <pod> -c main --previous`. Le nom `main` peut aussi désigner le sélecteur EPP.

## Leviers d'optimisation

- En cas de `OOMKilled`, suivre [LabVLLMOOMKilled](LabVLLMOOMKilled.md). Pour une erreur CUDA, examiner la VRAM.
- En cas d'échec de la sonde de démarrage, comparer la durée de chargement à `startupFailureThreshold`.
