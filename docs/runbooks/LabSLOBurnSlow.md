# LabSLOBurnSlow

**Symptôme.** Pour la même classe et le même indicateur, le burn rate dépasse 6 sur 6 h et sur 30 min. À trafic régulier, ce rythme consomme plus de 5 % du budget d'erreur de 30 jours en six heures.

<!-- mots: burn rate, budget d'erreur, slo -->
> **Mots à connaître**
> - **Burn rate** : Vitesse de consommation du budget : 1 = on l'épuise juste à la fin de la fenêtre ; 14,4 = en ~50 h pour une fenêtre de 30 jours.
> - **Budget d'erreur** : La marge autorisée : 100 % − objectif. SLO à 95 % → 5 % de requêtes lentes tolérées.
> - **SLO** : Un objectif chiffré de qualité de service, par exemple « 95 % des réponses commencent en moins de 5 s ».
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Comparer `slo:burn_rate:6h` et `slo:burn_rate:30m` par classe et indicateur. Vérifier le trafic et les erreurs côté client comme dans [LabSLOBurnFast](LabSLOBurnFast.md).

## Leviers d'optimisation

- Ouvrir un ticket en indiquant l'évolution de la charge et les changements récents dans Git.
- Comparer avec le dernier essai de référence du même profil dans [la campagne initiale](../BASELINE.md).
