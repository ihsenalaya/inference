# LabGPUXidError

**Symptôme.** DCGM rapporte un code XID supérieur à zéro pendant 1 min. Il s'agit du dernier code enregistré par le GPU.

<!-- mots: xid, dcgm -->
> **Mots à connaître**
> - **XID** : Code d'erreur NVIDIA signalant un problème GPU (ex. 79 : GPU tombé du bus).
> - **DCGM** : Outil NVIDIA qui mesure le GPU ; `dcgm-exporter` publie ces mesures pour Prometheus.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Lire `DCGM_FI_DEV_XID_ERRORS` par `hostname` et `gpu`, puis chercher `NVRM: Xid` dans le journal du noyau. La tuile XID peut afficher zéro quand la série est absente. Contrôler aussi la collecte DCGM et la température du même GPU.
- Consulter la [table XID du lab](../gpu/04-diagnostic-et-optimisation.md) et le [catalogue NVIDIA](https://docs.nvidia.com/deploy/xid-errors/).
- Comparer `nvidia-smi -q` dans le pod du pilote et `dcgmi health -c` dans `nvidia-dcgm`. Un succès de `dcgmi diag -r 1` ne suffit pas à écarter un XID.

## Leviers d'optimisation

- **13 ou 31** — Redémarrer l'application concernée. Si l'erreur se répète sur le même GPU, lancer les diagnostics DCGM une fois le GPU libre.
- **43 isolé** — Surveiller. **45** — Rechercher le XID précédent.
- **48** — Suivre [LabGPUEccUncorrectable](LabGPUEccUncorrectable.md), y compris si un 63 suit. **63 isolé** — Planifier un redémarrage du nœud. **64** — Remplacer le nœud.
- **79** — Distinguer une [injection de test](../gpu/07-resultats-seance.md) d'une perte réelle du lien PCIe. En cas de panne réelle, vider et remplacer le nœud puis contacter le support.
- **94** — Redémarrer l'application touchée. **95** — Vider le nœud et réinitialiser le GPU avant de relancer. Sur la VM, un redémarrage du nœud peut être nécessaire.
- **119 ou 120** — Redémarrer le nœud. Si l'erreur revient, examiner la version du pilote.
