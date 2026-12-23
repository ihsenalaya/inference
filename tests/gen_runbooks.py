#!/usr/bin/env python3
"""Génère docs/runbooks/<alerte>.md (symptôme, vérifications, leviers d'optimisation)."""
import pathlib
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs/runbooks"
OUT.mkdir(parents=True, exist_ok=True)
R = {
 "LabQueueTimeHigh": ("Le p95 du temps passé en file avant le prefill, calculé sur 5 min par modèle, reste supérieur à 5 s pendant 5 min avec les seuils par défaut.",
   ["Dashboard 00 ligne 2 : requêtes en attente, usage du cache KV."],
   ["Comparer la charge par pod sur le dashboard 00. Vérifier si un GPU libre permet un réplica supplémentaire avant de modifier le scénario ou le seuil KEDA.", "Tester un `max-num-seqs` plus grand si le cache KV le permet."]),
 "LabRequestsWaiting": ("Par défaut, plus de 4 requêtes attendent pour un même modèle à chaque évaluation pendant 5 min. La file peut se renouveler pendant tout ce temps.",
   ["Comparer `lab:requests_waiting` (somme des réplicas) et `lab:queue_seconds:p95` (durée d'attente). Regarder la file par pod, le cache KV et les GPU disponibles."],
   ["Réduire le débit entrant si la file continue de croître.", "Pour `baseline-7b`, un deuxième nœud T4 permet un deuxième réplica. Dans `baseline-7b-keda`, le HPA peut demander ce réplica, mais le nœud doit déjà exister.",
    "Vérifier quand le nouveau pod est prêt. Lors de l'essai [KEDA](../services/keda.md), le démarrage a pris 6 min 51 s après la décision."]),
 "LabSLOBurnFast": ("Pour la même classe et le même indicateur, le burn rate dépasse 14,4 sur 1 h et sur 5 min. À trafic régulier, ce rythme consomme plus de 2 % du budget d'erreur de 30 jours en une heure.",
   ["Dashboard « SLO par classe » : quelle classe, quel SLI (availability, ttft, e2e) ?", "`slo:burn_rate:5m` et `slo:burn_rate:1h` par classe et SLI.",
    "Cause côté serveur ou côté charge ? File vLLM (`lab:requests_waiting`), cache KV, surcharge (débit entrant > plateau).", "Une seule classe touchée : regarder le profil de cette classe (prompts plus longs ? débit plus haut ?)."],
   ["En cas de surcharge, limiter le débit de la classe dans LiteLLM. Vérifier les GPU disponibles et le scénario avant de demander un réplica. [KEDA](../services/keda.md) ajuste le nombre de pods sur les nœuds existants.", "Pour la classe RAG, mesurer le prefill et tester des prompts plus courts ou un modèle plus petit.", "Avant de modifier le SLO, vérifier que l'objectif correspond encore à l'usage."]),
 "LabSLOBurnSlow": ("Pour la même classe et le même indicateur, le burn rate dépasse 6 sur 6 h et sur 30 min. À trafic régulier, ce rythme consomme plus de 5 % du budget d'erreur de 30 jours en six heures.",
   ["Comparer `slo:burn_rate:6h` et `slo:burn_rate:30m` par classe et indicateur. Vérifier le trafic et les erreurs côté client comme dans [LabSLOBurnFast](LabSLOBurnFast.md)."],
   ["Ouvrir un ticket en indiquant l'évolution de la charge et les changements récents dans Git.", "Comparer avec le dernier essai de référence du même profil dans [la campagne initiale](../BASELINE.md)."]),
 "LabGPUXidError": ("DCGM rapporte un code XID supérieur à zéro pendant 1 min. Il s'agit du dernier code enregistré par le GPU.",
   ["Lire `DCGM_FI_DEV_XID_ERRORS` par `hostname` et `gpu`, puis chercher `NVRM: Xid` dans le journal du noyau. La tuile XID peut afficher zéro quand la série est absente. Contrôler aussi la collecte DCGM et la température du même GPU.",
    "Consulter la [table XID du lab](../gpu/04-diagnostic-et-optimisation.md) et le [catalogue NVIDIA](https://docs.nvidia.com/deploy/xid-errors/).",
    "Comparer `nvidia-smi -q` dans le pod du pilote et `dcgmi health -c` dans `nvidia-dcgm`. Un succès de `dcgmi diag -r 1` ne suffit pas à écarter un XID."],
   ["**13 ou 31** — Redémarrer l'application concernée. Si l'erreur se répète sur le même GPU, lancer les diagnostics DCGM une fois le GPU libre.",
    "**43 isolé** — Surveiller. **45** — Rechercher le XID précédent.",
    "**48** — Suivre [LabGPUEccUncorrectable](LabGPUEccUncorrectable.md), y compris si un 63 suit. **63 isolé** — Planifier un redémarrage du nœud. **64** — Remplacer le nœud.",
    "**79** — Distinguer une [injection de test](../gpu/07-resultats-seance.md) d'une perte réelle du lien PCIe. En cas de panne réelle, vider et remplacer le nœud puis contacter le support.",
    "**94** — Redémarrer l'application touchée. **95** — Vider le nœud et réinitialiser le GPU avant de relancer. Sur la VM, un redémarrage du nœud peut être nécessaire.",
    "**119 ou 120** — Redémarrer le nœud. Si l'erreur revient, examiner la version du pilote."]),
 "LabGPUThrottling": ("Pendant 5 min, le GPU signale un ralentissement matériel ou thermique. Le seul bit 0x4, plafond de puissance logiciel, ne déclenche pas cette alerte.",
   ["Dashboard 07 « Santé du GPU », ligne « Horloges et bridage ».", "`nvidia-smi -q -d PERFORMANCE,TEMPERATURE,POWER` depuis le pod du pilote : quelles raisons sont actives ?",
    "Masque `DCGM_FI_DEV_CLOCK_THROTTLE_REASONS` : 0x8 ralentissement matériel, 0x20 ralentissement thermique logiciel, 0x40 ralentissement thermique matériel, 0x80 frein de puissance matériel."],
   ["Thermique : réduire la charge ; si cela dure, signaler le nœud et le remplacer (sur Azure, le refroidissement n'est pas à notre portée).", "Frein de puissance matériel (0x80) : cause externe à la carte (alimentation) : remplacer le nœud.",
    "Comparer avec l'autre GPU (dashboard 08, ligne « Comparer les GPU ») pour distinguer un nœud défaillant d'une charge trop forte."]),
 "LabGPUThermalMarginLow": ("La marge thermique reste inférieure à 5 °C pendant 5 min. Avec la limite de fonctionnement du T4 fixée à 85 °C, cela correspond à une température supérieure à 80 °C.",
   ["Dashboard 07 : température, marge thermique, puissance.", "`nvidia-smi -q -d TEMPERATURE` : seuils réels de ce GPU (Max Operating, Slowdown, Shutdown)."],
   ["Réduire la charge continue ou ajouter un réplica pour la répartir.", "Si la marge reste faible à charge modérée, le nœud est suspect : le comparer à l'autre GPU et le remplacer si besoin."]),
 "LabGPUEccUncorrectable": ("Le compteur d'erreurs mémoire doubles non corrigeables depuis le chargement du pilote est supérieur à zéro. L'alerte se déclenche dès la détection.",
   ["Comparer `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` et le cumul à vie `DCGM_FI_DEV_ECC_DBE_AGG_TOTAL`. Vérifier les pages retirées avec `nvidia-smi -q -d PAGE_RETIREMENT`.",
    "Rechercher un XID 48 puis un éventuel 63 ou 64 dans le journal du noyau."],
   ["Vider le nœud puis le redémarrer ou le remplacer. Si le retrait des pages a échoué (XID 64), remplacer le nœud.", "Effectuer un diagnostic avant la remise en service avec `dcgmi diag -r 2` sur GPU libre."]),
 "LabGPUPageRetirementPending": ("DCGM signale pendant 5 min des pages mémoire en attente de retrait. Sur le T4, le retrait prend effet au redémarrage.",
   ["`nvidia-smi -q -d PAGE_RETIREMENT` : pages retirées (erreurs simples ou doubles) et en attente.", "Journal du noyau : XID 63."],
   ["Pour un XID 63 isolé, planifier un redémarrage du nœud après l'avoir vidé. En présence du XID 48, suivre [LabGPUEccUncorrectable](LabGPUEccUncorrectable.md).", "Si les retraits se répètent ou échouent (XID 64), remplacer le nœud."]),
 "LabGPUPcieReplays": ("Le compteur de retransmissions PCIe a augmenté sur les 10 dernières minutes.",
   ["`DCGM_FI_DEV_PCIE_REPLAY_COUNTER` ; débit PCIe (`DCGM_FI_PROF_PCIE_TX_BYTES` / `RX`)."],
   ["Vérifier si les retransmissions se répètent sur le même GPU et rechercher des XID. En cas de perte du lien, suivre [LabGPUXidError](LabGPUXidError.md)."]),
 "LabGPUMissing": ("Pendant 10 min, le nombre total de GPU allouables dans Kubernetes diffère du nombre de séries de température DCGM.",
   ["Comparer `lab:gpu_allocatable` et `lab:gpu_visible`. Repérer le nœud concerné avec `./lab.sh status`, puis vérifier les pods du plugin et de l'exporteur dans `gpu-operator`.",
    "Contrôler la collecte Prometheus et lancer `nvidia-smi -L` depuis le pod du pilote. Un écart peut provenir de la collecte."],
   ["Traiter d'abord le composant en défaut. Si le pilote ne voit plus le GPU, vérifier les XID et suivre [LabGPUXidError](LabGPUXidError.md)."]),
 "LabKVCacheSaturated": ("Pour un modèle, le maximum d'occupation du cache KV parmi les réplicas dépasse 90 % pendant 5 min avec les seuils par défaut.",
   ["Dashboard 00 : usage du cache KV, préemptions."],
   ["Réduire `max-model-len` ou `max-num-seqs`.", "Augmenter `gpu-memory-utilization` (avec prudence sur 16 Go).", "Modèle quantizé : plus de place pour le KV (le KV en FP8 n'est pas dispo sur Triton)."]),
 "LabPreemptions": ("Le taux de préemptions vLLM du modèle, calculé sur 5 min, reste supérieur à 0,1 par seconde pendant 5 min avec le seuil par défaut.",
   ["`vllm:num_preemptions_total`, usage du cache KV."],
   ["Suivre [LabKVCacheSaturated](LabKVCacheSaturated.md).", "Tester une limite de débit par équipe dans LiteLLM. Les quotas de requêtes ou de tokens par minute régulent les arrivées sans plafonner directement la concurrence."]),
 "LabKedaAtMaxWithQueue": ("Pendant 5 min, un HPA demande son maximum de réplicas et au moins une requête attend dans le namespace d'inférence.",
   ["Comparer les réplicas demandés et les pods prêts avec `kubectl -n inference get hpa,deploy,pods`. Avec plusieurs modèles, vérifier quelle file grossit car la règle agrège les files du namespace.",
    "Sur Azure, contrôler les nœuds et les GPU allouables avec `./lab.sh status`. Un deuxième pod peut rester en attente faute de T4 libre."],
   ["Si un GPU manque, vérifier le quota et le nombre de nœuds prévu dans Terraform. [KEDA](../services/keda.md) ne crée aucun nœud. Le quota du lab permet deux T4.",
    "Si les deux réplicas servent déjà au maximum, réduire le débit entrant ou tester un modèle plus léger."]),
 "LabGPUTemperatureHigh": ("La température du GPU dépasse 85 °C pendant 5 min avec le seuil par défaut.", ["Dashboard 07, température, puissance et bridage."],
   ["Réduire la charge continue.", "Un T4 passif dépend du refroidissement du châssis Azure : remplacer le nœud si persistant."]),
 "LabGPUMemoryHigh": ("La mémoire utilisée dépasse 95 % du total utilisé et libre pendant 5 min avec le seuil par défaut.", ["Comparer la VRAM sur le dashboard 02 et l'occupation du cache KV sur le dashboard 00. vLLM préalloue une grande partie de la VRAM dès le démarrage."],
   ["Rechercher une erreur CUDA ou une hausse inhabituelle de la mémoire. Évaluer une baisse de `gpu-memory-utilization` en vérifiant que le cache KV reste suffisant."]),
 "LabGPUIdleCost": ("Par défaut, Prometheus calcule la moyenne de `GPU_UTIL` sur les 30 dernières minutes. Elle doit rester sous 1 % pendant 30 min pour déclencher l'alerte. Après une charge soutenue, le délai total peut approcher une heure.",
   ["Sur le dashboard 03, comparer activité, requêtes en cours et coût horaire. Vérifier si une mesure ou un diagnostic est prévu.",
    "Le scénario `gpu-health` ramène les deux durées à 5 min. Lors de la [séance GPU](../gpu/07-resultats-seance.md#7-gpu-alloué-mais-inactif), 13 min ont séparé le premier état `pending` observé du premier état `firing` dans Prometheus. Le délai de livraison du message reste inconnu."],
   ["Si le lab est inutilisé, choisir une pause du cluster (`./lab.sh stop`) ou réduire le pool GPU (`./lab.sh gpu-scale 0`). L'alerte seule ne déclenche aucun arrêt.",
    "Avant de détruire le lab, conserver les mesures utiles. Voir le [guide du cycle de vie](../guide/06-cycle-de-vie-et-couts.md)."]),
 "LabGPULowUtilWithQueue": ("Pendant 10 min, la moyenne de GPU_UTIL sur les GPU est inférieure à 20 % et au moins une requête attend dans vLLM. Ces signaux sont agrégés sur le cluster.",
   ["CPU du pod vLLM (tokenisation, scheduling), réseau, `cpu` throttling du conteneur.", "Dashboard 01 : décomposition du temps."],
   ["Vérifier d'abord que le GPU peu actif et la file concernent le même modèle. Comparer les trois [chemins du banc](../services/bench.md) pour localiser le délai.",
    "Contrôler les ressources CPU disponibles et les paramètres `max-num-seqs` et `max-num-batched-tokens`. Le pod vLLM de référence ne fixe aucune limite CPU."]),
 "LabVLLMRestarting": ("Le compteur de redémarrages d'un conteneur `main` du namespace `inference` a augmenté sur les 15 dernières minutes.",
   ["Identifier le pod et son rôle, puis lire `kubectl -n inference describe pod <pod>` et `kubectl -n inference logs <pod> -c main --previous`. Le nom `main` peut aussi désigner le sélecteur EPP."],
   ["En cas de `OOMKilled`, suivre [LabVLLMOOMKilled](LabVLLMOOMKilled.md). Pour une erreur CUDA, examiner la VRAM.",
    "En cas d'échec de la sonde de démarrage, comparer la durée de chargement à `startupFailureThreshold`."]),
 "LabVLLMOOMKilled": ("Le dernier arrêt enregistré d'un conteneur du namespace `inference` porte le motif `OOMKilled`. Ce signal concerne la mémoire hôte et peut persister après le redémarrage.",
   ["Identifier le pod et le conteneur via `kubectl -n inference describe pod <pod>`. Comparer sa consommation à sa limite et à la mémoire disponible sur le nœud."],
   ["Vérifier le placement du pod et la mémoire restante avant d'ajuster sa limite. Pour le serveur vLLM de référence, la limite de mémoire hôte est de 22 Gio.",
    "Traiter séparément une erreur CUDA dans les journaux avec [LabGPUMemoryHigh](LabGPUMemoryHigh.md)."]),
 "LabScrapeTargetMissing": ("Pendant 10 min, il manque une famille de séries `up` attendue pour vLLM ou Qwen, DCGM ou LiteLLM. Une cible présente avec `up=0` reste une série existante.",
   ["Dans Prometheus, ouvrir *Status → Targets*. Comparer les noms de jobs aux sélecteurs de la règle et vérifier les ServiceMonitors. Sur kind sans GPU, DCGM est absent par construction.",
    "La règle porte `component=scrape`. Cette valeur diffère de celles des alertes SLO (`vllm` ou `litellm`), qui restent donc visibles dans [Alertmanager](../services/alertmanager.md)."],
   ["Vérifier les pods prêts, le port `http` du service vLLM et le port `metrics` de LiteLLM sur `/metrics/`. Sur AKS, contrôler aussi le DaemonSet de l'exporteur DCGM."]),
 "LabLiteLLMDown": ("Le déploiement LiteLLM reste sans réplica disponible pendant 5 min.", ["Lire `kubectl -n gateway describe deploy/litellm`, les événements des pods et les journaux. Contrôler PostgreSQL."],
   ["Vérifier la présence de `litellm-secrets` et l'accès à la base.", "Si le pod a subi un `OOMKilled`, comparer sa consommation à la limite actuelle de 2 Gio. La limite de 1,25 Gio correspond à l'incident historique."]),
 "LabLiteLLMBudgetNearlyExhausted": ("La part de budget restante calculée par la règle est inférieure à 10 % pendant 5 min.", ["Vérifier l'équipe, les séries `litellm_remaining_team_budget_metric` et `litellm_spend_metric_total` ainsi que la dépense réellement comptabilisée."],
   ["Rechercher une hausse de trafic et revoir les quotas de l'équipe. Confirmer le budget prévu avant toute modification."]),
 "LabArgoAppUnhealthy": ("Pendant 15 min, une application Argo CD reste désynchronisée ou son état de santé diffère de `Healthy` et `Progressing`.", ["`lab.sh status`, UI Argo CD (`lab.sh ui`), `kubectl -n argocd get app <nom> -o yaml`."],
   ["Ordre des vagues, CRD manquantes, ressources refusées (ServerSideApply).", "Self-heal corrige les modifications manuelles."]),
 "LabCorruptedRequests": ("Le compteur `vllm:corrupted_requests_total` a augmenté sur les 10 dernières minutes.", ["Vérifier que le moteur expose cette série. Son absence sur la configuration de référence rend cette alerte inopérante.", "Vérifier le modèle concerné et les sorties aux températures 0 et 0,7. Le test de fumée ne valide pas la qualité des réponses."],
   ["Comparer avec une configuration connue du même modèle. Si la précision FP16 est en cause, tester un modèle compatible avec le T4 et sa mémoire disponible."]),
 "LabTestAlert": ("Alerte de test (active seulement si `lab_test_alert_enabled == 1`).", ["Vérifier la réception par le récepteur Alertmanager."], ["Aucun."]),
 "EPPHighErrorRatio": ("Le taux global d'erreurs EPP sur 5 min dépasse 5 % pendant 10 min.", ["Identifier les pools concernés et consulter `kubectl -n inference logs deploy/<modèle>-kserve-router-scheduler`."], ["Vérifier la liaison TLS Gateway → EPP et les pods vLLM prêts."]),
 "EPPCriticalErrorRatio": ("Le taux global d'erreurs EPP sur 5 min dépasse 20 % pendant 5 min.", ["Suivre [EPPHighErrorRatio](EPPHighErrorRatio.md)."], ["Vérifier la chronologie du dernier changement de scénario avant d'envisager un retour en arrière."]),
 "EPPNoReadyEndpoints": ("Le pool signale zéro pod prêt pendant 2 min.", ["Contrôler les pods avec `kubectl -n inference get pods`. Vérifier le scénario actif. Le scénario `gpu-health-diag` demande zéro réplica."], ["Pendant un démarrage à froid, vérifier la progression du chargement du modèle. En l'absence de progression, consulter les événements du pod."]),
 "EPPMetricsAbsent": ("Aucune série `llm_d_epp_ready_endpoints` n'est collectée dans le cluster depuis 5 min.", ["Vérifier le ServiceMonitor `lab-epp` et l'état de sa cible dans Prometheus."], ["Vérifier l'authentification de `/metrics` avec le jeton du ServiceAccount Prometheus."]),
 "EPPDataLayerPollErrors": ("Le taux d'erreurs d'interrogation d'une source EPP sur 5 min dépasse 0,05 par seconde pendant 10 min.", ["Identifier `source_type` et lire les journaux de l'EPP."], ["Vérifier la liaison entre l'EPP et les pods vLLM sur le port 8000."]),
 "EPPDataLayerExtractErrors": ("Le taux d'erreurs d'extraction des données EPP sur 5 min dépasse 0,05 par seconde pendant 10 min.", ["Vérifier `source_type`, `extractor_type` et les noms de métriques attendus."], ["Contrôler la compatibilité des versions de vLLM et de l'EPP."]),
 "EPPExtProcStreamErrors": ("Pour un code autre que `OK` ou `Canceled`, le taux de flux ext_proc en erreur sur 5 min dépasse 0,05 par seconde pendant 10 min.", ["Consulter les journaux d'`istio-proxy` sur le dashboard 05 de Loki."], ["Vérifier la `DestinationRule` TLS vers le service EPP."]),
}
# Mots du glossaire repérés dans le texte d'un runbook : ils alimentent la boîte « Mots à connaître » (tests/gen_doc_boxes.py).
import re, subprocess, sys
GLOSS_KEYS = ["ttft", "tpot", "cache kv", "préemption", "file d'attente", "cold start", "quantization", "cache de préfixes", "keda", "burn rate",
              "budget d'erreur", "slo", "xid", "throttling", "tensor core", "dcgm", "vram", "taint", "goodput", "saturation", "epp", "tls", "gpu_util", "gitops"]


def keys_for(text):
    low = text.lower()
    found = [k for k in GLOSS_KEYS if re.search(r"(?<![\w-])" + re.escape(k) + r"(?![\w-])", low)]
    return (found or ["alerte"])[:6] if found else ["alerte", "runbook"]


for name, (sym, checks, levers) in R.items():
    body = "\n".join(checks) + "\n" + "\n".join(levers) + "\n" + sym
    (OUT / f"{name}.md").write_text(
        f"# {name}\n\n**Symptôme.** {sym}\n\n<!-- mots: {', '.join(keys_for(body))} -->\n<!-- /mots -->\n\n## Vérifications\n\n" + "\n".join(f"- {c}" for c in checks) +
        "\n\n## Leviers d'optimisation\n\n" + "\n".join(f"- {l}" for l in levers) + "\n")
print(len(R), "runbooks")
subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("gen_doc_boxes.py"))], check=False)
