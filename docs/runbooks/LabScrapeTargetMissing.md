# LabScrapeTargetMissing

**Symptôme.** Pendant 10 min, il manque une famille de séries `up` attendue pour vLLM ou Qwen, DCGM ou LiteLLM. Une cible présente avec `up=0` reste une série existante.

<!-- mots: slo, dcgm -->
> **Mots à connaître**
> - **SLO** : Un objectif chiffré de qualité de service, par exemple « 95 % des réponses commencent en moins de 5 s ».
> - **DCGM** : Outil NVIDIA qui mesure le GPU ; `dcgm-exporter` publie ces mesures pour Prometheus.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Dans Prometheus, ouvrir *Status → Targets*. Comparer les noms de jobs aux sélecteurs de la règle et vérifier les ServiceMonitors. Sur kind sans GPU, DCGM est absent par construction.
- La règle porte `component=scrape`. Cette valeur diffère de celles des alertes SLO (`vllm` ou `litellm`), qui restent donc visibles dans [Alertmanager](../services/alertmanager.md).

## Leviers d'optimisation

- Vérifier les pods prêts, le port `http` du service vLLM et le port `metrics` de LiteLLM sur `/metrics/`. Sur AKS, contrôler aussi le DaemonSet de l'exporteur DCGM.
