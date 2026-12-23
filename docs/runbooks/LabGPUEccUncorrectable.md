# LabGPUEccUncorrectable

**Symptôme.** Le compteur d'erreurs mémoire doubles non corrigeables depuis le chargement du pilote est supérieur à zéro. L'alerte se déclenche dès la détection.

<!-- mots: xid -->
> **Mots à connaître**
> - **XID** : Code d'erreur NVIDIA signalant un problème GPU (ex. 79 : GPU tombé du bus).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Comparer `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` et le cumul à vie `DCGM_FI_DEV_ECC_DBE_AGG_TOTAL`. Vérifier les pages retirées avec `nvidia-smi -q -d PAGE_RETIREMENT`.
- Rechercher un XID 48 puis un éventuel 63 ou 64 dans le journal du noyau.

## Leviers d'optimisation

- Vider le nœud puis le redémarrer ou le remplacer. Si le retrait des pages a échoué (XID 64), remplacer le nœud.
- Effectuer un diagnostic avant la remise en service avec `dcgmi diag -r 2` sur GPU libre.
