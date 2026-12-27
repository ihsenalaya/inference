# LabGPUPcieReplays · Des données ont dû être retransmises

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** La liaison PCIe transporte des données entre le GPU et le reste du nœud. Le compteur de retransmissions a augmenté sur les 10 dernières minutes. Une hausse isolée suffit à déclencher l’alerte.

**Premier geste.** Notez le nœud, la carte et l’heure. Vérifiez si des requêtes ont ralenti ou échoué au même moment. Conservez la courbe avant de modifier la charge.

## Vérifications

1. Dans Prometheus, recherchez `increase(DCGM_FI_DEV_PCIE_REPLAY_COUNTER[10m])`. Comparez à la courbe du compteur brut. Un événement peut rester visible pendant plusieurs évaluations de la même fenêtre.
2. Sur le tableau 07, vérifiez les codes XID. Si le pilote ne voit plus la carte ou si le code 79 apparaît, suivez la [fiche XID](LabGPUXidError.md).
3. Comparez plusieurs fenêtres distinctes à charge similaire. Le trafic émis et reçu (`DCGM_FI_PROF_PCIE_TX_BYTES` et `DCGM_FI_PROF_PCIE_RX_BYTES`) donne le contexte des transferts. Un trafic élevé seul ne démontre aucune défaillance.

## Comment vérifier la reprise

Attendez une fenêtre complète de 10 minutes avec des mesures présentes et une hausse nulle, puis contrôlez les délais et les erreurs à charge comparable. Le compteur total peut rester positif.

## Quand passer le relais

Signalez immédiatement une perte de carte ou un impact sur les réponses à l’équipe plateforme. Si la hausse revient sur plusieurs fenêtres, joignez les courbes de ce GPU et, si possible, celles d’une autre carte sous une charge comparable.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
