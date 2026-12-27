# LabGPUThermalMarginLow · La température approche la limite prévue

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** La marge est la différence entre la limite de fonctionnement configurée et la température mesurée. Elle reste sous 5 °C pendant 5 minutes par défaut. Sur le T4 du lab, à 82 °C, la marge vaut 85 − 82 = 3 °C. À 80 °C elle vaut exactement 5 °C et la règle reste inactive.

**Premier geste.** N’augmentez plus la charge de votre essai. Notez si la température continue de monter, se stabilise ou redescend.

## Vérifications

1. Dans Prometheus, lisez `lab:gpu_thermal_headroom_celsius` et `DCGM_FI_DEV_GPU_TEMP` pour le même couple nœud et GPU. La tuile du tableau 07 montre la plus petite marge du cluster.
2. Dans le conteneur du pilote, comparez `nvidia-smi -q -d TEMPERATURE` au [relevé de référence](../gpu/07-resultats-seance.md#2-les-vraies-limites-du-t4-confirmées). Vérifiez la limite de fonctionnement de cette carte.
3. Comparez la puissance, la fréquence et `lab:gpu_throttle_hw_slowdown`. Une petite marge peut précéder un ralentissement. Vérifiez si un ralentissement est effectivement signalé.

## Comment vérifier la reprise

À charge stable, vérifiez que la marge reste au moins égale au seuil configuré, que la température cesse de monter et que les réponses reviennent aux délais habituels. Suivez la même carte pendant plusieurs évaluations.

## Quand passer le relais

Si la température franchit la limite, consultez la [fiche température](LabGPUTemperatureHigh.md). Signalez à l’équipe plateforme une hausse persistante malgré une charge réduite ou un [ralentissement matériel ou thermique](LabGPUThrottling.md).

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
