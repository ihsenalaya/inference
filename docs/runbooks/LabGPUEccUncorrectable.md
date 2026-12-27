# LabGPUEccUncorrectable · Une erreur mémoire n’a pas pu être corrigée

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**Critique (`critical`).** La protection de la mémoire (ECC) signale au moins une erreur double non corrigée depuis le chargement du pilote. L’alerte se déclenche dès la première évaluation positive. Une valeur stable de 1 peut correspondre à un seul événement.

**Premier geste.** Suspendez vos essais sur cette carte et prévenez immédiatement la personne responsable du cluster. Conservez les sorties potentiellement touchées à part et relevez les compteurs avant tout redémarrage.

## Vérifications

1. Sur le tableau 07, relevez le nœud, le GPU et l’heure de la première hausse. Comparez `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` depuis le chargement du pilote au cumul de la carte `DCGM_FI_DEV_ECC_DBE_AGG_TOTAL`.
2. Dans le conteneur du pilote de ce nœud, lisez `nvidia-smi -q -d ECC,PAGE_RETIREMENT`. Notez les erreurs doubles et les zones mémoire en attente de retrait.
3. Cherchez `NVRM: Xid` dans le journal du noyau. Le code 48 signale une erreur double. Un 63 ultérieur indique une opération de retrait sur le T4. Un 64 signale son échec.

## Comment vérifier la reprise

Après intervention autorisée, faites vérifier la mémoire sur une carte libre. Dans le [diagnostic de niveau 2](../gpu/07-resultats-seance.md#8-dcgm-autonome-et-santé), le test mémoire doit avoir été exécuté et réussi. Vérifiez aussi l’absence de retrait en attente et de nouvelle erreur. Le compteur temporaire peut revenir à zéro au redémarrage.

## Quand passer le relais

Transmettez l’identifiant de la carte, les deux compteurs, les codes XID et les requêtes touchées sans leur contenu. L’équipe plateforme décide du retrait du trafic et du redémarrage ou du remplacement du nœud. Un 64 ou une récidive justifie de solliciter le support de l’hébergeur.

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
