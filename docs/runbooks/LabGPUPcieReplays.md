# LabGPUPcieReplays

**Symptôme.** Le compteur de retransmissions PCIe a augmenté sur les 10 dernières minutes.

<!-- mots: xid -->
> **Mots à connaître**
> - **XID** : Code d'erreur NVIDIA signalant un problème GPU (ex. 79 : GPU tombé du bus).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- `DCGM_FI_DEV_PCIE_REPLAY_COUNTER` ; débit PCIe (`DCGM_FI_PROF_PCIE_TX_BYTES` / `RX`).

## Leviers d'optimisation

- Vérifier si les retransmissions se répètent sur le même GPU et rechercher des XID. En cas de perte du lien, suivre [LabGPUXidError](LabGPUXidError.md).
