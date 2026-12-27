# LabGPUPageRetirementPending · Une zone mémoire doit être écartée

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** Sur ce T4, une page est une zone de mémoire que le pilote peut retirer de l’usage. Pendant 5 minutes, `DCGM_FI_DEV_RETIRED_PENDING` vaut 1. Ce chiffre indique un retrait en attente, quelle que soit la quantité de pages.

**Premier geste.** Avant de programmer une maintenance, recherchez une erreur double non corrigée. Si vous en trouvez une, appliquez immédiatement la [fiche ECC](LabGPUEccUncorrectable.md).

## Vérifications

1. Sur le tableau 07, repérez le nœud et la carte. Comparez `DCGM_FI_DEV_RETIRED_SBE` et `DCGM_FI_DEV_RETIRED_DBE`, les nombres de pages déjà retirées pour erreurs simples et doubles.
2. Dans le conteneur du pilote, comparez `nvidia-smi -q -d PAGE_RETIREMENT` à la mesure de la carte. Relevez l’état en attente et les deux totaux avant intervention.
3. Dans le journal du noyau, cherchez un XID 48 avant le 63 ou un 64 indiquant un échec. Un 63 isolé sur T4 justifie de planifier un redémarrage après transfert du trafic.

## Comment vérifier la reprise

Après maintenance, contrôlez que la mesure est présente et vaut 0, puis vérifiez l’état dans le pilote. Les totaux de pages déjà écartées peuvent rester positifs. Surveillez toute nouvelle augmentation et les erreurs mémoire pendant la reprise.

## Quand passer le relais

Confiez la maintenance à la personne responsable du cluster. Signalez sans attendre un 48 ou un 64. Si le retrait reste en attente après redémarrage ou se répète, transmettez les relevés avant et après intervention au support.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
