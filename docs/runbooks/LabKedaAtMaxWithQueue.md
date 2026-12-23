# LabKedaAtMaxWithQueue

**Symptôme.** Pendant 5 min, un HPA demande son maximum de réplicas et au moins une requête attend dans le namespace d'inférence.

<!-- mots: keda -->
> **Mots à connaître**
> - **KEDA** : Ajoute ou retire des pods selon la file d'attente de vLLM.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Comparer les réplicas demandés et les pods prêts avec `kubectl -n inference get hpa,deploy,pods`. Avec plusieurs modèles, vérifier quelle file grossit car la règle agrège les files du namespace.
- Sur Azure, contrôler les nœuds et les GPU allouables avec `./lab.sh status`. Un deuxième pod peut rester en attente faute de T4 libre.

## Leviers d'optimisation

- Si un GPU manque, vérifier le quota et le nombre de nœuds prévu dans Terraform. [KEDA](../services/keda.md) ne crée aucun nœud. Le quota du lab permet deux T4.
- Si les deux réplicas servent déjà au maximum, réduire le débit entrant ou tester un modèle plus léger.
