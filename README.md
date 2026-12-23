# Lab d'inférence LLM sur AKS (T4)

vLLM · llm-d · KServe · Istio · LiteLLM · KEDA · Prometheus / Grafana / Alertmanager · Loki — **100 % Terraform + GitOps (Argo CD)**.

Lab d'apprentissage de l'optimisation d'inférence (GPU, modèles, cluster) : reproductible, bon marché, mesurable.
Ce n'est pas une production.

**En une phrase.** Un petit cluster Azure (1 GPU T4) sur lequel on fait tourner un modèle de langage, qu'on crée et détruit par des commandes, et dont on mesure tout (vitesse, mémoire, coût) pour apprendre à l'optimiser.

**Si vous débutez**, suivez le **[parcours de lecture](docs/PARCOURS.md)** (≈ 8 heures en 6 étapes : comprendre, mesurer, optimiser, raconter). En résumé : le [glossaire](docs/sre/GLOSSAIRE.md) (les 12 premiers mots), le [guide](docs/guide/README.md), puis la [formation](docs/formation/README.md).

<!-- mots: inférence, llm, token, vram, vllm, gitops -->
> **Mots à connaître**
> - **Inférence** : Faire répondre un modèle déjà entraîné (par opposition à l'entraîner). Ce cluster ne fait que ça.
> - **LLM** : *Large Language Model* : un modèle qui produit du texte, un morceau (token) à la fois.
> - **Token** : Le morceau de texte que le modèle lit et écrit (un mot courant fait environ 1 à 2 tokens). C'est l'unité de tous les calculs.
> - **GPU / VRAM** : Le processeur de calcul (ici un NVIDIA T4) et sa mémoire (16 Go). Le modèle et le cache KV doivent y tenir.
> - **vLLM** : Le programme qui charge le modèle sur le GPU et répond aux requêtes. Le « moteur ».
> - **GitOps** : L'état voulu du cluster est écrit dans Git ; Argo CD le fait appliquer. On ne modifie pas le cluster à la main.
> - Tous les mots : [glossaire](docs/sre/GLOSSAIRE.md).
<!-- /mots -->

## Architecture

```mermaid
flowchart LR
  C[client / banc de charge] --> L[LiteLLM<br/>clés virtuelles, budgets, quotas]
  L --> G[Gateway Istio<br/>Gateway API, classe istio]
  G -.->|choix du pod via ext_proc TLS| E[EPP llm-d<br/>cache de préfixes, file, charge]
  G --> V1[pod vLLM<br/>1 x T4]
  G --> V2[pod vLLM<br/>2e T4 optionnel]
  subgraph GitOps
    A[Argo CD] -.-> L
    A -.-> G
    A -.-> K[KServe LLMInferenceService]
  end
  K -.-> E
  K -.->|si autoscaling activé| KEDA
  KEDA -.->|lit la file vLLM| P
  P[(Prometheus)] --- V1 & E & G & L
  P --> GR[Grafana] --- LK[(Loki + Alloy)]
  P --> AM[Alertmanager]
  T[Terraform] --> AKS[AKS Free<br/>pool système D4as_v7 + pool T4]
  T --> A
```

Détails : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). **Documentation technique complète (inférence, architecture, sécurité, observabilité, GPU, une fiche par service) : [docs/guide/](docs/guide/README.md) et [docs/services/](docs/services/00-index.md).** **Santé et efficacité du GPU (signaux, KPI, dashboards, arbres de décision, séance de mesures) : [docs/gpu/](docs/gpu/README.md).** **Formation avec les vrais chiffres du cluster (mesure, classes de charge, SLO, burn rate, lire un GPU, démarrage à froid) : [docs/formation/](docs/formation/README.md) ; campagne SRE : [docs/sre/](docs/sre/SEANCES.md).** Décisions et écarts avec le prompt d'origine : [docs/DECISIONS.md](docs/DECISIONS.md).

## Démarrage en cinq commandes

Pour rejouer les essais sur AKS, consultez la [préparation sous Bash](docs/RUNBOOK.md#préparation). `up` crée des ressources facturées et `down` détruit le lab. Pour étudier les [mesures archivées](docs/reference/README.md), il suffit de lire les fichiers du dépôt.

```bash
test -f .env || cp .env.example .env  # renseigner AZ_SUBSCRIPTION_ID avant de continuer
./lab.sh preflight              # outils, session az, quota T4, SKU, providers
./lab.sh up                     # terraform apply + Argo CD + attente de convergence + smoke
./lab.sh bench smoke            # puis sweep, steady, shared-prefix, multi-turn, long-prompt, burst
./lab.sh down                   # après collecte des résultats, confirmer la destruction
```

Autres commandes : `status`, `ui` (port-forwards Grafana/Prometheus/Alertmanager/Argo CD/LiteLLM), `scenario <nom>`,
`gpu-scale <0-2>`, `stop` / `start`, `cost`, `versions`, `idle` et `snapshot-metrics` (ces deux dernières commandes restent à tester sur cluster).
Pour [kind sans GPU](docs/RUNBOOK.md#tests), définissez `KIND_DISABLE` même si sa valeur est vide.
Pour [mesurer par classe](docs/RUNBOOK.md#mesurer), ouvrez le tunnel Prometheus sur le port local 19090 avant de lancer `tests/classes.sh`.

## Coûts (eastus, Linux, pay-as-you-go, Azure Retail Prices du 16/11/2026)

| Poste | Prix |
|---|---|
| `Standard_NC4as_T4_v3` (1 GPU T4, 4 vCPU, 28 Gio) | 0,526 $/h |
| `Standard_D4as_v7` (pool système, 4 vCPU, 16 Gio) | 0,182 $/h |
| AKS tier Free, disque OS T4 éphémère, ~1 IP publique | ~0 |
| **1 T4 + système** | **0,708 $/h (≈ 17 $/jour)** |
| 2 T4 + système | 1,234 $/h (≈ 29,6 $/jour) |

Lors des essais, l'abonnement disposait de 8 vCPU T4 (2 nœuds) en `eastus` uniquement et de 3 vCPU Spot, insuffisants pour un T4.
Pour réduire le coût, utilisez `./lab.sh stop`, `./lab.sh gpu-scale 0` ou `./lab.sh down`.
Par défaut, [LabGPUIdleCost](docs/runbooks/LabGPUIdleCost.md) se déclenche si l'utilisation moyenne du GPU sur 30 min reste inférieure à 1 % pendant 30 min. Après une charge soutenue, l'attente peut donc approcher une heure. L'alerte ne commande aucun arrêt.

## Structure

```
lab.sh                  pilotage (kind et AKS)
infra/terraform/        AKS, pool GPU, Argo CD, secrets, application racine
gitops/root/            une Application par composant et versions des charts amont dans versions.yaml
gitops/platform|observability|gateway|serving|bench   composants
gitops/scenarios/       un fichier par scénario ; gitops/active-<env>.yaml = scénario actif (Git)
tests/                  static.sh (validations gratuites), promtool, scripts de mesure (classes, goodput, bruit, démarrage à froid), générateurs de docs
results/                mesures des bancs de charge et captures GPU (les fichiers .log restent locaux)
docs/                   guide/ (comprendre), formation/ (apprendre avec les chiffres), services/ (une fiche par composant), sre/ (SLO, séances, glossaire),
                        ARCHITECTURE, DECISIONS, RUNBOOK, METRIQUES, BASELINE, reference/, runbooks/
```

Terraform génère les secrets AKS du lab et conserve son état local hors de Git. Les exceptions historiques du scan sont décrites dans [D-47](docs/DECISIONS.md).
Par défaut, le cluster appartient à `inflab-rg` et ses nœuds à `inflab-aks-nodes`. Le budget Terraform cible le premier groupe. Le lab n'utilise aucun snapshot Azure.
