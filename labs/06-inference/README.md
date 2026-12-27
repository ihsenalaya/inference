# Lab 06 · Le serveur génère plus de texte et sert moins de réponses à temps

[Parcours](../README.md) · [Expérience T4](../../docs/gpu/07-resultats-seance.md) · [TP routage llm-d](../../docs/formation/tp-llmd-2t4.md)

## 1. Objectifs pédagogiques

Diagnostiquer une surcharge, choisir entre capacité et routage et expliquer pourquoi un benchmark direct ne mesure pas toute l’expérience utilisateur.

## 2. Concepts

Le **prefill** lit la question. Le **decode** produit ensuite un token, ou fragment de texte, à la fois. Le **KV cache** mémorise des calculs d’attention. PagedAttention attribue ce cache par blocs pour éviter de réserver d’emblée la séquence maximale à chaque demande. Le **continuous batching** réunit à chaque étape des réponses encore en cours et de nouvelles arrivées. Augmenter le nombre de séquences peut améliorer le débit global et espacer les tokens de chaque utilisateur.

Le cache de préfixes réutilise des blocs déjà calculés pour un début de séquence identique. llm-d peut favoriser une copie qui les possède. Il faut mettre en balance cette économie de lecture et le temps déjà passé dans sa file. La quantification AWQ réduit l’espace de stockage des poids. Son effet sur la latence dépend aussi du noyau de calcul choisi et de la qualité exigée.

## 3. Architecture

```mermaid
flowchart LR
  C[Client] --> L[LiteLLM] --> G[Gateway API Istio]
  G --> E[Extension d'inférence et EPP llm-d]
  E -->|choix| G
  G --> A[vLLM A]
  G --> B[vLLM B]
  D[Banc direct] --> A
  A --> P[Prometheus]
  B --> P
  P --> K[KEDA] --> S[KServe]
  S --> A
  S --> B
```

## 4. Prérequis

Python pour l’analyse. Helm et PyYAML pour les manifests. Pour les essais T4, vérifier driver, mémoire libre, image supportant SM 7.5, droits sur les poids et placement. Vérifier séparément la [VM confidentielle](../09-confidential/README.md). Aucun modèle du cluster T4 ne lui est affecté. Une mesure sur une autre version de vLLM constitue une nouvelle expérience.

## 5. Installation

1. Préparer le [poste](../README.md), puis lancer `make preflight`.
2. Lire [les versions](../../gitops/root/versions.yaml) et le [chart existant](../../gitops/serving/chart/values.yaml). KServe 0.21.0 et son API v1alpha2, KEDA 2.21.1 et vLLM 0.32.0 correspondent aux configurations archivées. Vérifier les CRD et les versions actives sur chaque cluster.
3. Rendre un profil, inspecter les ressources demandées et la compatibilité des images. L’installation AKS complète reste une séance payante séparée. Ne pas appliquer ces rendus sur le cluster piloté par Argo CD.

## 6. Commandes commentées

```bash
make benchmark                           # Trois archives, aucun trafic
python3 labs/06-inference/replay.py --json  # p50, p95 et p99 des mesures client
python3 labs/06-inference/render.py reference  # Une copie 1,5B sur T4
python3 labs/06-inference/render.py dp --topology two-hosts
python3 labs/06-inference/render.py load-only --topology two-hosts
python3 labs/06-inference/render.py keda --topology two-hosts
```

## 7. Scripts

[replay.py](replay.py) recompte les succès livrés dans les deux délais et lit les distributions du banc. Fournir `--gpu-usd-hour` avec le prix de la VM pour estimer le coût GPU du temps d’essai seulement. [render.py](render.py) transmet des valeurs temporaires à Helm sans écrire de scénario actif.

[transfer.py](transfer.py) calcule le volume théorique à transférer si deux moteurs séparent lecture et génération. L’exemple prend 1 024 tokens, les dimensions du [modèle 7B documenté](../../docs/guide/01-inference-expliquee.md) et un débit **hypothétique** de 10 Gbit/s.

```bash
python3 labs/06-inference/transfer.py --tokens 1024 --layers 28 --kv-heads 4 --dim 128 --nbytes 2 --gbps 10
```

## 8. Manifestes Kubernetes

Tous les profils rendent le [LLMInferenceService du dépôt](../../gitops/serving/chart/templates/llmisvc.yaml). Utiliser un cluster jetable isolé pour un déploiement autorisé, car les noms et le namespace sont ceux du chart. Le paramètre de topologie décrit une hypothèse, il ne découvre rien.

| Comparaison | Variable et témoin | Conditions |
|---|---|---|
| `reference` et `no-prefix` | Cache de préfixes activé ou désactivé | Une T4, même trace à préfixes répétés |
| `batch-8` et `batch-32` | Maximum de séquences simultanées | Une T4, même offre |
| `quant-ab` | Deux modèles 1,5B, FP16 et AWQ | Deux GPU, valider disponibilité du dépôt de poids, qualité et noyaux |
| `dp` et `load-only` | Deux réplicas dans les deux cas, EPP par défaut ou score de charge seul | Deux T4. Vérifier le profil réellement chargé par l’EPP |
| `keda` | Une à deux copies selon la file totale du modèle | Deux places disponibles, pas de capacité de nœud créée par KEDA |
| `tp` et `pp` | Deux GPU **dans un même pod**. TP répartit les tenseurs, PP des groupes de couches | `--topology two-local` uniquement. Deux VM mono-GPU ne conviennent pas |

La réplication de service est ici un parallélisme de données externe. Elle est distincte du paramètre interne `--data-parallel-size`. Contrôler que les deux pods sont sur des nœuds distincts dans le test T4. Les profils TP/PP sont des rendus de compatibilité, pas une recommandation pour le petit modèle. Vérifier divisibilité des têtes, mémoire et coût des communications.

## 9. Expériences

1. Faire un pronostic avant chaque palier de `make benchmark`. Quel débit sert le plus de réponses à temps par seconde ?
2. Rejouer [la comparaison réelle sur deux T4](../../docs/formation/tp-llmd-2t4.md) et vérifier le dénominateur des hits. Comparer ensuite les deux rendus de routage à capacité fixe.
3. Étudier [le démarrage à froid](../../docs/formation/06-demarrage-a-froid.md) puis Q5 et Q14. L’image présente ne garantit ni poids chargés, ni allocation KV, ni première génération utile.
4. Comparer le temps théorique de transfert à la durée du prefill économisé. Préparer [la variante désagrégée](PREFILL.md) seulement après vérification des versions et du matériel.

## 10. Résultats attendus

| Questions/s visées | À temps sur tous les envois | Réponses utiles/s | Tokens sortants/s | VRAM moyenne, Mio | Pic KV |
|---:|---:|---:|---:|---:|---:|
| 0,5 | 90/90 | 0,44 | 61,7 | 12 835,5 | 3,6 % |
| 1,5 | 212/270 | 0,97 | 177,7 | 13 171,5 | 27,3 % |
| 2,5 | 33/450 | 0,10 | 210,6 | 13 190 | 99,6 % |

Ces trois tests directs sur le 7B incluent l’échauffement côté client. Le cas à 1,5 donne le meilleur débit utile des trois, mais **78,5 % à temps** seraient insuffisants pour un objectif de 95 %. Il faut cibler les points intermédiaires. Le calcul du transfert donne 56 Mio et environ 47 ms pour le transfert en série, hors protocole et concurrence. Aucune mesure RDMA n’en découle.

## 11. Interprétation et piège des fenêtres

**TTFT** mesure le début de la réponse, **TPOT** le temps moyen par token de sortie selon le banc, **ITL** les intervalles individuels et **E2E** la durée complète. Une réponse compte si elle réussit, commence en 5 s et se termine en 30 s maximum. Le p95 donne une borne pour environ 95 % des observations de la population considérée. Diviser le nombre à temps par la durée **complète**, vidange incluse.

Au dernier palier, [le résumé](../../results/2026-11-17-gpu-health-steady-direct-escalier-r2.5/server_window.json) donne 38,125 demandes en attente en moyenne. En alignant [la trace](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) avec `meta.date` moins 15 s et 120 s de recul, les huit points espacés de 15 s valent 84, 71, 56, 35, 9, 0, 0, 0. Leur moyenne vaut **31,875**. La file se vide sur cet extrait. Le [script historique](../../tests/run_window.py) interroge une règle enregistrée. L’alignement et les agrégations sont à vérifier avant d’attribuer l’écart à une cause. Conserver les deux valeurs. Le pic KV et la VRAM totale occupée ne partagent pas le même dénominateur.

## 12. Dépannage

Si TP reste Pending, vérifier que les deux GPU sont disponibles sur le même nœud. Si KEDA reste immobile, lire la requête de son trigger, vérifier qu’elle renvoie une seule valeur et examiner la cible du HPA. Une série vide ne prouve pas une file vide. En OOM, isoler poids, contexte et concurrence.

## 13. Exercice avancé

Répéter trois fois chaque combinaison avec mêmes prompts, chemin, cache initial et délai d’échauffement. Mesurer aussi la qualité. Préparer un tableau de décision avec coût par million, p99, succès à temps et marge de capacité. Distinguer une répétition d’un changement de protocole.

## 14. Entretien

**Doubler les cartes résout-il une file ?** Je vérifie si chaque copie peut servir la requête, puis la distribution du trafic et le délai de mise en service. Le partage d’un modèle entre deux cartes ajoute des échanges. Si le modèle tient sur une carte, je teste d’abord la réplication et le routage à charge comparable.

## 15. Nettoyage

Les rendus passent par la sortie standard. Aucun poids téléchargé. Pour un futur essai autorisé, retirer la variante par son gestionnaire, contrôler le retour du scénario initial, puis suivre le [runbook de pause](../../docs/RUNBOOK.md).

## 16. Références officielles

[KServe 0.21 et KEDA](https://kserve.github.io/website/blog/kserve-0.21-release) · [KEDA 2.21, Prometheus](https://keda.sh/docs/2.21/scalers/prometheus/) · [llm-d et les préfixes](https://llm-d.ai/docs/architecture/kv-management/prefix-cache-aware-routing) · [vLLM, parallélisme](https://docs.vllm.ai/en/stable/serving/parallelism_scaling/) · [vLLM, prefill désagrégé expérimental](https://docs.vllm.ai/en/stable/features/disagg_prefill/)
