# LabGPUXidError · Le pilote signale une erreur

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Critique (`critical`).** Un XID est un code d’erreur NVIDIA. Pendant 1 minute, l’outil de surveillance NVIDIA (DCGM) a rapporté un dernier code supérieur à zéro. Un 79 répété sur la courbe peut représenter un seul événement.

**Premier geste.** Notez l’heure UTC, le nœud, la carte et le code avant tout redémarrage. Suspendez vos nouveaux essais sur cette carte. Vérifiez immédiatement si des réponses échouent.

## Vérifications

1. Dans Prometheus, ouvrez `DCGM_FI_DEV_XID_ERRORS`. La règle regroupe par nœud, numéro, identifiant de carte et code (`hostname`, `gpu`, `UUID`, `err_code`). Retrouvez le pod qui utilisait la carte à l’heure du signal. Il peut avoir changé depuis. La tuile du tableau 07 affiche le plus grand code disponible, voire zéro si la mesure manque.
2. Cherchez `NVRM: Xid` dans le journal du noyau du nœud, y compris les lignes précédentes. Un 45 peut suivre un arrêt. Un 48 suivi d’un 63 exige toujours de traiter [l’erreur mémoire double](LabGPUEccUncorrectable.md).
3. Pour un 79, vérifiez si le pilote voit la carte avec `nvidia-smi -L` et cherchez une simulation documentée au même instant sur cette carte. Le [79 injecté en novembre](../gpu/07-resultats-seance.md#9-injection-dun-xid) a déclenché l’alerte sans couper la liaison.
4. Retrouvez le code dans la [table du lab](../gpu/04-diagnostic-et-optimisation.md#la-table-xid-catalogue-officiel-nvidia) ou le [catalogue NVIDIA](https://docs.nvidia.com/deploy/xid-errors/analyzing-xid-catalog.html). Pour un 13 ou 31, relevez aussi l’application et l’opération en cours.

## Comment vérifier la reprise

Après validation de l’intervention, vérifiez que le pilote voit la carte et que les mesures arrivent. Sur une requête de contrôle autorisée, vérifiez la réponse et l’absence de nouveau XID dans le journal. Le dernier code peut rester affiché. Un test ponctuel réussi ne clôt pas l’incident à lui seul.

## Quand passer le relais

Prévenez immédiatement la personne responsable du cluster en cas d’impact, de carte invisible, de code inexpliqué ou d’erreur mémoire. Pour un 64, un 79 réel ou un 95, gardez la carte hors des essais et transmettez les journaux avant toute décision de réinitialisation ou de remplacement.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
