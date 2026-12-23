# LabCorruptedRequests

**Symptôme.** Le compteur `vllm:corrupted_requests_total` a augmenté sur les 10 dernières minutes.

<!-- mots: alerte, runbook -->
> **Mots à connaître**
> - **Alerte / runbook** : Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Vérifier que le moteur expose cette série. Son absence sur la configuration de référence rend cette alerte inopérante.
- Vérifier le modèle concerné et les sorties aux températures 0 et 0,7. Le test de fumée ne valide pas la qualité des réponses.

## Leviers d'optimisation

- Comparer avec une configuration connue du même modèle. Si la précision FP16 est en cause, tester un modèle compatible avec le T4 et sa mémoire disponible.
