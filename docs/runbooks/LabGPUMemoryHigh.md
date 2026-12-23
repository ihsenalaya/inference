# LabGPUMemoryHigh

**Symptôme.** La mémoire utilisée dépasse 95 % du total utilisé et libre pendant 5 min avec le seuil par défaut.

<!-- mots: cache kv, vram -->
> **Mots à connaître**
> - **Cache KV** : Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU.
> - **GPU / VRAM** : Le processeur de calcul (ici un NVIDIA T4) et sa mémoire (16 Go). Le modèle et le cache KV doivent y tenir.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Comparer la VRAM sur le dashboard 02 et l'occupation du cache KV sur le dashboard 00. vLLM préalloue une grande partie de la VRAM dès le démarrage.

## Leviers d'optimisation

- Rechercher une erreur CUDA ou une hausse inhabituelle de la mémoire. Évaluer une baisse de `gpu-memory-utilization` en vérifiant que le cache KV reste suffisant.
