# LabGPULowUtilWithQueue

**Symptôme.** Pendant 10 min, la moyenne de GPU_UTIL sur les GPU est inférieure à 20 % et au moins une requête attend dans vLLM. Ces signaux sont agrégés sur le cluster.

<!-- mots: throttling, gpu_util -->
> **Mots à connaître**
> - **Throttling / limite de puissance** : Watts maximum que le GPU peut consommer : 70 W par défaut sur notre T4, réglable de 60 à 70 W (`nvidia-smi -pl`). Quand il l'atteint, le GPU baisse sa fréquence (throttling).
> - **GPU_UTIL** : Part du temps où au moins un calcul tournait sur le GPU. À 100 %, il faut encore examiner le débit et la file d'attente pour juger la saturation.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- CPU du pod vLLM (tokenisation, scheduling), réseau, `cpu` throttling du conteneur.
- Dashboard 01 : décomposition du temps.

## Leviers d'optimisation

- Vérifier d'abord que le GPU peu actif et la file concernent le même modèle. Comparer les trois [chemins du banc](../services/bench.md) pour localiser le délai.
- Contrôler les ressources CPU disponibles et les paramètres `max-num-seqs` et `max-num-batched-tokens`. Le pod vLLM de référence ne fixe aucune limite CPU.
