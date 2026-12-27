# LabScrapeTargetMissing

**Symptôme.** Pendant 10 min, une famille attendue de séries `up` manque. Chaque famille a son propre délai de maintien et son étiquette `source`. La règle cherche LiteLLM, les services vLLM du modèle et, sur Azure avec des nœuds GPU, DCGM. Une cible présente avec `up=0` reste une série existante.

<!-- mots: slo, dcgm -->
> **Mots à connaître**
> - **SLO** : Un objectif chiffré de qualité de service, par exemple « 95 % des réponses commencent en moins de 5 s ».
> - **DCGM** : Outil NVIDIA qui mesure le GPU ; `dcgm-exporter` publie ces mesures pour Prometheus.
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Dans Prometheus, ouvrir *Status → Targets*. Chercher les services finissant par `-kserve-workload-svc` pour vLLM. Le routeur peut rester joignable quand le modèle ne répond plus. La règle attend vLLM sur kind et sur AKS avec GPU, sauf pendant le diagnostic `gpu-health-diag`. Vérifier aussi `up == 0` et les cibles manquantes sur chaque nœud.
- La règle porte `component=scrape`. Cette valeur diffère de celles des alertes SLO (`vllm` ou `litellm`), qui restent donc visibles dans [Alertmanager](../services/alertmanager.md).

## Leviers d'optimisation

- Vérifier les pods prêts, le port `http` du service vLLM et le port `metrics` de LiteLLM sur `/metrics/`. Sur AKS, contrôler aussi le DaemonSet de l'exporteur DCGM.
