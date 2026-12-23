# LabGPUPageRetirementPending

**Symptôme.** DCGM signale pendant 5 min des pages mémoire en attente de retrait. Sur le T4, le retrait prend effet au redémarrage.

<!-- mots: xid, dcgm -->
> **Mots à connaître**
> - **XID** : Code d'erreur NVIDIA signalant un problème GPU (ex. 79 : GPU tombé du bus).
> - **DCGM** : Outil NVIDIA qui mesure le GPU ; `dcgm-exporter` publie ces mesures pour Prometheus.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- `nvidia-smi -q -d PAGE_RETIREMENT` : pages retirées (erreurs simples ou doubles) et en attente.
- Journal du noyau : XID 63.

## Leviers d'optimisation

- Pour un XID 63 isolé, planifier un redémarrage du nœud après l'avoir vidé. En présence du XID 48, suivre [LabGPUEccUncorrectable](LabGPUEccUncorrectable.md).
- Si les retraits se répètent ou échouent (XID 64), remplacer le nœud.
