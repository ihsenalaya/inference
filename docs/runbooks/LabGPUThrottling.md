# LabGPUThrottling · Le GPU signale un ralentissement

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** Pendant 5 minutes, `lab:gpu_throttle_hw_slowdown` vaut 1. Le pilote signale au moins une raison matérielle ou thermique de ralentir. Une fréquence basse au repos ou un simple plafond logiciel de puissance ne suffit pas.

**Premier geste.** Cessez de monter la charge de votre essai et relevez la raison active avant de toucher aux réglages de puissance ou de fréquence.

## Vérifications

1. Dans le tableau 07, comparez fréquence, puissance, température et marge thermique du même GPU. Vérifiez au même moment si les réponses ralentissent.
2. Dans le conteneur du pilote, utilisez `nvidia-smi -q -d PERFORMANCE,TEMPERATURE,POWER` pour lire les raisons actives. Un état instantané peut différer de l’état observé quelques minutes plus tôt.
3. Dans `DCGM_FI_DEV_CLOCK_THROTTLE_REASONS`, plusieurs indicateurs peuvent s’additionner. La règle retient le ralentissement matériel (`0x8`), la protection thermique logicielle ou matérielle (`0x20`, `0x40`) et le frein de puissance matériel (`0x80`). Le plafond logiciel seul (`0x4`) est suivi séparément par `lab:gpu_throttle_sw_power_cap`.

## Comment vérifier la reprise

Vérifiez que la série de ralentissement revient durablement à 0, que la [température](LabGPUTemperatureHigh.md) et la puissance restent stables et que les délais sont habituels à charge comparable. La fréquence maximale de la carte n’est pas une cible de reprise.

## Quand passer le relais

Prévenez l’équipe plateforme si le frein matériel de puissance est actif, si la température continue de monter ou si le ralentissement persiste à charge réduite. Joignez les raisons actives et les courbes avant et après réduction de charge.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
