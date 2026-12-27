# LabGPUIdleCost · Une carte reste presque inactive

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Avertissement (`warning`).** Par défaut, la moyenne de l’activité d’une carte (`GPU_UTIL`) sur les 30 dernières minutes reste sous 1 % pendant 30 minutes. Après une charge soutenue, le déclenchement peut prendre près d’une heure. Cette règle ne vérifie ni l’attribution de la carte ni le montant de la facture.

**Premier geste.** Identifiez la carte, le nœud et la personne qui utilise le lab. Avant tout arrêt, vérifiez si un service doit rester disponible, si une mesure est prévue ou si le trafic est bloqué.

## Vérifications

1. Dans Prometheus, lisez `avg_over_time(DCGM_FI_DEV_GPU_UTIL[30m])` pour la carte. Vérifiez la durée du scénario. Dans [gpu-health](../../gitops/scenarios/gpu-health.yaml), la moyenne et le maintien passent chacun à 5 minutes. Les [13 minutes observées en novembre](../gpu/07-resultats-seance.md#7-gpu-alloué-mais-inactif) ne mesurent pas le délai de livraison du message.
2. Sur les tableaux 00 et 03, comparez les requêtes en cours, la file, les réponses et le coût estimé. Si du travail attend, examinez [l’activité faible avec une file](LabGPULowUtilWithQueue.md) avant de supprimer de la capacité.
3. Repérez les pods présents sur ce nœud avec `kubectl -n inference get pods -o wide`. Un modèle peut rester chargé en mémoire entre deux demandes. Si le lab est libre, sauvegardez les résultats et convenez d’une [pause ou d’une réduction du parc](../guide/06-cycle-de-vie-et-couts.md).

## Comment vérifier la reprise

Pour un service attendu, vérifiez que les requêtes prévues aboutissent. Pour une pause autorisée, confirmez l’état réel du cluster ou le nombre de nœuds GPU dans Azure. La disparition des courbes ne confirme pas l’arrêt des frais. L’alerte seule ne déclenche aucun arrêt.

## Quand passer le relais

Si vous ignorez qui utilise la carte ou si le coût continue malgré l’arrêt prévu, contactez le responsable du lab. Si les requêtes n’arrivent plus, signalez une interruption de service et joignez l’heure de la dernière réponse réussie.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
