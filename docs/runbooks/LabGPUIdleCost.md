# LabGPUIdleCost

**Symptôme.** Par défaut, Prometheus calcule la moyenne de `GPU_UTIL` sur les 30 dernières minutes. Elle doit rester sous 1 % pendant 30 min pour déclencher l'alerte. Après une charge soutenue, le délai total peut approcher une heure.

<!-- mots: gpu_util -->
> **Mots à connaître**
> - **GPU_UTIL** : Part du temps où au moins un calcul tournait sur le GPU. À 100 %, il faut encore examiner le débit et la file d'attente pour juger la saturation.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Sur le dashboard 03, comparer activité, requêtes en cours et coût horaire. Vérifier si une mesure ou un diagnostic est prévu.
- Le scénario `gpu-health` ramène les deux durées à 5 min. Lors de la [séance GPU](../gpu/07-resultats-seance.md#7-gpu-alloué-mais-inactif), 13 min ont séparé le premier état `pending` observé du premier état `firing` dans Prometheus. Le délai de livraison du message reste inconnu.

## Leviers d'optimisation

- Si le lab est inutilisé, choisir une pause du cluster (`./lab.sh stop`) ou réduire le pool GPU (`./lab.sh gpu-scale 0`). L'alerte seule ne déclenche aucun arrêt.
- Avant de détruire le lab, conserver les mesures utiles. Voir le [guide du cycle de vie](../guide/06-cycle-de-vie-et-couts.md).
