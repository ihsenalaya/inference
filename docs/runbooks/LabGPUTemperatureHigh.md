# LabGPUTemperatureHigh · La température dépasse le seuil du lab

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** Par défaut, `DCGM_FI_DEV_GPU_TEMP` dépasse 85 °C pendant 5 minutes. Le seuil correspond à la limite de fonctionnement relevée sur le T4 du lab. L’alerte seule ne permet pas de savoir si le GPU a déjà ralenti.

**Premier geste.** Réduisez ou suspendez la charge de votre essai sur ce GPU. Si le service est partagé, prévenez la personne qui peut déplacer le trafic. Ne lancez aucun test de puissance.

## Vérifications

1. Sur le tableau 07, relevez le nœud, la carte, le maximum atteint et la tendance après la baisse de charge. Comparez au même instant la puissance et la fréquence.
2. Dans le conteneur du pilote, consultez `nvidia-smi -q -d TEMPERATURE`. Sur [le T4 de novembre](../gpu/07-resultats-seance.md#2-les-vraies-limites-du-t4-confirmées), les limites de fonctionnement, de ralentissement et d’arrêt étaient respectivement de 85, 93 et 96 °C. N’attendez pas l’arrêt pour réagir.
3. Vérifiez `lab:gpu_throttle_hw_slowdown` et les erreurs côté client. Le [bridage](LabGPUThrottling.md) peut aussi avoir d’autres causes.

## Comment vérifier la reprise

Vérifiez une température durablement sous la limite, une [marge thermique](LabGPUThermalMarginLow.md) suffisante et l’absence de ralentissement. Lors de la reprise progressive, surveillez les mêmes signaux et les délais des réponses.

## Quand passer le relais

Alertez immédiatement l’équipe plateforme si la température augmente encore, si le GPU ralentit ou si le service est affecté. Une température élevée persistante à faible charge mérite une vérification du nœud par l’hébergeur.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
