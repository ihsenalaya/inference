#!/usr/bin/env python3
"""Génère docs/runbooks/<alerte>.md. Avec --gpu-only, limite les écritures aux fiches GPU."""
import argparse
import pathlib
import re
import subprocess
import sys

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs/runbooks"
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
 "LabVLLMRestarting": ("Le compteur de redémarrages d'un conteneur `main` du namespace `inference` a augmenté sur les 15 dernières minutes.",
   ["Identifier le pod et son rôle, puis lire `kubectl -n inference describe pod <pod>` et `kubectl -n inference logs <pod> -c main --previous`. Le nom `main` peut aussi désigner le sélecteur EPP."],
   ["En cas de `OOMKilled`, suivre [LabVLLMOOMKilled](LabVLLMOOMKilled.md). Pour une erreur CUDA, examiner la VRAM.",
    "En cas d'échec de la sonde de démarrage, comparer la durée de chargement à `startupFailureThreshold`."]),
 "LabVLLMOOMKilled": ("Le dernier arrêt enregistré d'un conteneur du namespace `inference` porte le motif `OOMKilled`. Ce signal concerne la mémoire hôte et peut persister après le redémarrage.",
   ["Identifier le pod et le conteneur via `kubectl -n inference describe pod <pod>`. Comparer sa consommation à sa limite et à la mémoire disponible sur le nœud."],
   ["Vérifier le placement du pod et la mémoire restante avant d'ajuster sa limite. Pour le serveur vLLM de référence, la limite de mémoire hôte est de 22 Gio.",
    "Traiter séparément une erreur CUDA dans les journaux avec [LabGPUMemoryHigh](LabGPUMemoryHigh.md)."]),
 "LabScrapeTargetMissing": ("Pendant 10 min, une famille attendue de séries `up` manque. Chaque famille a son propre délai de maintien et son étiquette `source`. La règle cherche LiteLLM, les services vLLM du modèle et, sur Azure avec des nœuds GPU, DCGM. Une cible présente avec `up=0` reste une série existante.",
   ["Dans Prometheus, ouvrir *Status → Targets*. Chercher les services finissant par `-kserve-workload-svc` pour vLLM. Le routeur peut rester joignable quand le modèle ne répond plus. La règle attend vLLM sur kind et sur AKS avec GPU, sauf pendant le diagnostic `gpu-health-diag`. Vérifier aussi `up == 0` et les cibles manquantes sur chaque nœud.",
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
GLOSS_KEYS = ["ttft", "tpot", "cache kv", "préemption", "file d'attente", "cold start", "quantization", "cache de préfixes", "keda", "burn rate",
              "budget d'erreur", "slo", "xid", "throttling", "tensor core", "dcgm", "vram", "taint", "goodput", "saturation", "epp", "tls", "gpu_util", "gitops"]


def keys_for(text):
    low = text.lower()
    found = [k for k in GLOSS_KEYS if re.search(r"(?<![\w-])" + re.escape(k) + r"(?![\w-])", low)]
    return (found or ["alerte"])[:6] if found else ["alerte", "runbook"]


# Les fiches GPU expliquent leurs termes au fil des contrôles.
GPU = {}


def gpu(name, title, *, signal, first, checks, recovery, escalate, critical=False):
    level = "Critique (`critical`)" if critical else "Avertissement (`warning`)"
    steps = "\n".join(f"{n}. {check}" for n, check in enumerate(checks, 1))
    GPU[name] = f"""# {name} · {title}

[Astreinte GPU](../gpu/ASTREINTE.md) · [Lire les tableaux de bord](../gpu/03-dashboards.md) · [Glossaire](../sre/GLOSSAIRE.md)

**{level}.** {signal}

**Premier geste.** {first}

## Vérifications

{steps}

## Comment vérifier la reprise

{recovery}

## Quand passer le relais

{escalate}

[Formule de l’alerte](../../gitops/observability/config/templates/rules.yaml) · [Réglages par défaut](../../gitops/observability/config/values.yaml)
"""


gpu(
    "LabGPUXidError", "Le pilote signale une erreur",
    critical=True,
    signal="Un XID est un code d’erreur NVIDIA. Pendant 1 minute, l’outil de surveillance NVIDIA (DCGM) a rapporté un dernier code supérieur à zéro. Un 79 répété sur la courbe peut représenter un seul événement.",
    first="Notez l’heure UTC, le nœud, la carte et le code avant tout redémarrage. Suspendez vos nouveaux essais sur cette carte. Vérifiez immédiatement si des réponses échouent.",
    checks=[
        "Dans Prometheus, ouvrez `DCGM_FI_DEV_XID_ERRORS`. La règle regroupe par nœud, numéro, identifiant de carte et code (`hostname`, `gpu`, `UUID`, `err_code`). Retrouvez le pod qui utilisait la carte à l’heure du signal. Il peut avoir changé depuis. La tuile du tableau 07 affiche le plus grand code disponible, voire zéro si la mesure manque.",
        "Cherchez `NVRM: Xid` dans le journal du noyau du nœud, y compris les lignes précédentes. Un 45 peut suivre un arrêt. Un 48 suivi d’un 63 exige toujours de traiter [l’erreur mémoire double](LabGPUEccUncorrectable.md).",
        "Pour un 79, vérifiez si le pilote voit la carte avec `nvidia-smi -L` et cherchez une simulation documentée au même instant sur cette carte. Le [79 injecté en novembre](../gpu/07-resultats-seance.md#9-injection-dun-xid) a déclenché l’alerte sans couper la liaison.",
        "Retrouvez le code dans la [table du lab](../gpu/04-diagnostic-et-optimisation.md#la-table-xid-catalogue-officiel-nvidia) ou le [catalogue NVIDIA](https://docs.nvidia.com/deploy/xid-errors/analyzing-xid-catalog.html). Pour un 13 ou 31, relevez aussi l’application et l’opération en cours.",
    ],
    recovery="Après validation de l’intervention, vérifiez que le pilote voit la carte et que les mesures arrivent. Sur une requête de contrôle autorisée, vérifiez la réponse et l’absence de nouveau XID dans le journal. Le dernier code peut rester affiché. Un test ponctuel réussi ne clôt pas l’incident à lui seul.",
    escalate="Prévenez immédiatement la personne responsable du cluster en cas d’impact, de carte invisible, de code inexpliqué ou d’erreur mémoire. Pour un 64, un 79 réel ou un 95, gardez la carte hors des essais et transmettez les journaux avant toute décision de réinitialisation ou de remplacement.",
)

gpu(
    "LabGPUEccUncorrectable", "Une erreur mémoire n’a pas pu être corrigée",
    critical=True,
    signal="La protection de la mémoire (ECC) signale au moins une erreur double non corrigée depuis le chargement du pilote. L’alerte se déclenche dès la première évaluation positive. Une valeur stable de 1 peut correspondre à un seul événement.",
    first="Suspendez vos essais sur cette carte et prévenez immédiatement la personne responsable du cluster. Conservez les sorties potentiellement touchées à part et relevez les compteurs avant tout redémarrage.",
    checks=[
        "Sur le tableau 07, relevez le nœud, le GPU et l’heure de la première hausse. Comparez `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` depuis le chargement du pilote au cumul de la carte `DCGM_FI_DEV_ECC_DBE_AGG_TOTAL`.",
        "Dans le conteneur du pilote de ce nœud, lisez `nvidia-smi -q -d ECC,PAGE_RETIREMENT`. Notez les erreurs doubles et les zones mémoire en attente de retrait.",
        "Cherchez `NVRM: Xid` dans le journal du noyau. Le code 48 signale une erreur double. Un 63 ultérieur indique une opération de retrait sur le T4. Un 64 signale son échec.",
    ],
    recovery="Après intervention autorisée, faites vérifier la mémoire sur une carte libre. Dans le [diagnostic de niveau 2](../gpu/07-resultats-seance.md#8-dcgm-autonome-et-santé), le test mémoire doit avoir été exécuté et réussi. Vérifiez aussi l’absence de retrait en attente et de nouvelle erreur. Le compteur temporaire peut revenir à zéro au redémarrage.",
    escalate="Transmettez l’identifiant de la carte, les deux compteurs, les codes XID et les requêtes touchées sans leur contenu. L’équipe plateforme décide du retrait du trafic et du redémarrage ou du remplacement du nœud. Un 64 ou une récidive justifie de solliciter le support de l’hébergeur.",
)

gpu(
    "LabGPUPageRetirementPending", "Une zone mémoire doit être écartée",
    signal="Sur ce T4, une page est une zone de mémoire que le pilote peut retirer de l’usage. Pendant 5 minutes, `DCGM_FI_DEV_RETIRED_PENDING` vaut 1. Ce chiffre indique un retrait en attente, quelle que soit la quantité de pages.",
    first="Avant de programmer une maintenance, recherchez une erreur double non corrigée. Si vous en trouvez une, appliquez immédiatement la [fiche ECC](LabGPUEccUncorrectable.md).",
    checks=[
        "Sur le tableau 07, repérez le nœud et la carte. Comparez `DCGM_FI_DEV_RETIRED_SBE` et `DCGM_FI_DEV_RETIRED_DBE`, les nombres de pages déjà retirées pour erreurs simples et doubles.",
        "Dans le conteneur du pilote, comparez `nvidia-smi -q -d PAGE_RETIREMENT` à la mesure de la carte. Relevez l’état en attente et les deux totaux avant intervention.",
        "Dans le journal du noyau, cherchez un XID 48 avant le 63 ou un 64 indiquant un échec. Un 63 isolé sur T4 justifie de planifier un redémarrage après transfert du trafic.",
    ],
    recovery="Après maintenance, contrôlez que la mesure est présente et vaut 0, puis vérifiez l’état dans le pilote. Les totaux de pages déjà écartées peuvent rester positifs. Surveillez toute nouvelle augmentation et les erreurs mémoire pendant la reprise.",
    escalate="Confiez la maintenance à la personne responsable du cluster. Signalez sans attendre un 48 ou un 64. Si le retrait reste en attente après redémarrage ou se répète, transmettez les relevés avant et après intervention au support.",
)

gpu(
    "LabGPUPcieReplays", "Des données ont dû être retransmises",
    signal="La liaison PCIe transporte des données entre le GPU et le reste du nœud. Le compteur de retransmissions a augmenté sur les 10 dernières minutes. Une hausse isolée suffit à déclencher l’alerte.",
    first="Notez le nœud, la carte et l’heure. Vérifiez si des requêtes ont ralenti ou échoué au même moment. Conservez la courbe avant de modifier la charge.",
    checks=[
        "Dans Prometheus, recherchez `increase(DCGM_FI_DEV_PCIE_REPLAY_COUNTER[10m])`. Comparez à la courbe du compteur brut. Un événement peut rester visible pendant plusieurs évaluations de la même fenêtre.",
        "Sur le tableau 07, vérifiez les codes XID. Si le pilote ne voit plus la carte ou si le code 79 apparaît, suivez la [fiche XID](LabGPUXidError.md).",
        "Comparez plusieurs fenêtres distinctes à charge similaire. Le trafic émis et reçu (`DCGM_FI_PROF_PCIE_TX_BYTES` et `DCGM_FI_PROF_PCIE_RX_BYTES`) donne le contexte des transferts. Un trafic élevé seul ne démontre aucune défaillance.",
    ],
    recovery="Attendez une fenêtre complète de 10 minutes avec des mesures présentes et une hausse nulle, puis contrôlez les délais et les erreurs à charge comparable. Le compteur total peut rester positif.",
    escalate="Signalez immédiatement une perte de carte ou un impact sur les réponses à l’équipe plateforme. Si la hausse revient sur plusieurs fenêtres, joignez les courbes de ce GPU et, si possible, celles d’une autre carte sous une charge comparable.",
)

gpu(
    "LabGPUThermalMarginLow", "La température approche la limite prévue",
    signal="La marge est la différence entre la limite de fonctionnement configurée et la température mesurée. Elle reste sous 5 °C pendant 5 minutes par défaut. Sur le T4 du lab, à 82 °C, la marge vaut 85 − 82 = 3 °C. À 80 °C elle vaut exactement 5 °C et la règle reste inactive.",
    first="N’augmentez plus la charge de votre essai. Notez si la température continue de monter, se stabilise ou redescend.",
    checks=[
        "Dans Prometheus, lisez `lab:gpu_thermal_headroom_celsius` et `DCGM_FI_DEV_GPU_TEMP` pour le même couple nœud et GPU. La tuile du tableau 07 montre la plus petite marge du cluster.",
        "Dans le conteneur du pilote, comparez `nvidia-smi -q -d TEMPERATURE` au [relevé de référence](../gpu/07-resultats-seance.md#2-les-vraies-limites-du-t4-confirmées). Vérifiez la limite de fonctionnement de cette carte.",
        "Comparez la puissance, la fréquence et `lab:gpu_throttle_hw_slowdown`. Une petite marge peut précéder un ralentissement. Vérifiez si un ralentissement est effectivement signalé.",
    ],
    recovery="À charge stable, vérifiez que la marge reste au moins égale au seuil configuré, que la température cesse de monter et que les réponses reviennent aux délais habituels. Suivez la même carte pendant plusieurs évaluations.",
    escalate="Si la température franchit la limite, consultez la [fiche température](LabGPUTemperatureHigh.md). Signalez à l’équipe plateforme une hausse persistante malgré une charge réduite ou un [ralentissement matériel ou thermique](LabGPUThrottling.md).",
)

gpu(
    "LabGPUTemperatureHigh", "La température dépasse le seuil du lab",
    signal="Par défaut, `DCGM_FI_DEV_GPU_TEMP` dépasse 85 °C pendant 5 minutes. Le seuil correspond à la limite de fonctionnement relevée sur le T4 du lab. L’alerte seule ne permet pas de savoir si le GPU a déjà ralenti.",
    first="Réduisez ou suspendez la charge de votre essai sur ce GPU. Si le service est partagé, prévenez la personne qui peut déplacer le trafic. Ne lancez aucun test de puissance.",
    checks=[
        "Sur le tableau 07, relevez le nœud, la carte, le maximum atteint et la tendance après la baisse de charge. Comparez au même instant la puissance et la fréquence.",
        "Dans le conteneur du pilote, consultez `nvidia-smi -q -d TEMPERATURE`. Sur [le T4 de novembre](../gpu/07-resultats-seance.md#2-les-vraies-limites-du-t4-confirmées), les limites de fonctionnement, de ralentissement et d’arrêt étaient respectivement de 85, 93 et 96 °C. N’attendez pas l’arrêt pour réagir.",
        "Vérifiez `lab:gpu_throttle_hw_slowdown` et les erreurs côté client. Le [bridage](LabGPUThrottling.md) peut aussi avoir d’autres causes.",
    ],
    recovery="Vérifiez une température durablement sous la limite, une [marge thermique](LabGPUThermalMarginLow.md) suffisante et l’absence de ralentissement. Lors de la reprise progressive, surveillez les mêmes signaux et les délais des réponses.",
    escalate="Alertez immédiatement l’équipe plateforme si la température augmente encore, si le GPU ralentit ou si le service est affecté. Une température élevée persistante à faible charge mérite une vérification du nœud par l’hébergeur.",
)

gpu(
    "LabGPUThrottling", "Le GPU signale un ralentissement",
    signal="Pendant 5 minutes, `lab:gpu_throttle_hw_slowdown` vaut 1. Le pilote signale au moins une raison matérielle ou thermique de ralentir. Une fréquence basse au repos ou un simple plafond logiciel de puissance ne suffit pas.",
    first="Cessez de monter la charge de votre essai et relevez la raison active avant de toucher aux réglages de puissance ou de fréquence.",
    checks=[
        "Dans le tableau 07, comparez fréquence, puissance, température et marge thermique du même GPU. Vérifiez au même moment si les réponses ralentissent.",
        "Dans le conteneur du pilote, utilisez `nvidia-smi -q -d PERFORMANCE,TEMPERATURE,POWER` pour lire les raisons actives. Un état instantané peut différer de l’état observé quelques minutes plus tôt.",
        "Dans `DCGM_FI_DEV_CLOCK_THROTTLE_REASONS`, plusieurs indicateurs peuvent s’additionner. La règle retient le ralentissement matériel (`0x8`), la protection thermique logicielle ou matérielle (`0x20`, `0x40`) et le frein de puissance matériel (`0x80`). Le plafond logiciel seul (`0x4`) est suivi séparément par `lab:gpu_throttle_sw_power_cap`.",
    ],
    recovery="Vérifiez que la série de ralentissement revient durablement à 0, que la [température](LabGPUTemperatureHigh.md) et la puissance restent stables et que les délais sont habituels à charge comparable. La fréquence maximale de la carte n’est pas une cible de reprise.",
    escalate="Prévenez l’équipe plateforme si le frein matériel de puissance est actif, si la température continue de monter ou si le ralentissement persiste à charge réduite. Joignez les raisons actives et les courbes avant et après réduction de charge.",
)

gpu(
    "LabGPUMemoryHigh", "La mémoire du GPU est presque pleine",
    signal="La part utilisée de la mémoire du GPU (VRAM) dépasse 95 % pendant 5 minutes par défaut. Le moteur vLLM réserve de la mémoire pour les poids du modèle et le cache KV, qui garde les données des textes en cours de traitement. Cette réservation peut rester haute au repos.",
    first="Comparez l’occupation à celle du même modèle juste après son chargement. Si les requêtes échouent ou si l’usage continue de monter, réduisez les nouvelles arrivées de votre essai.",
    checks=[
        "Le tableau 02 montre les deux mesures utilisées. Dans Prometheus, calculez `DCGM_FI_DEV_FB_USED / (DCGM_FI_DEV_FB_USED + DCGM_FI_DEV_FB_FREE)`. Par exemple, 14 400 Mio utilisés et 600 Mio libres donnent 96 %.",
        "Dans le tableau 00, comparez l’occupation du cache du pod (`vllm:kv_cache_usage_perc`), sa file et les [préemptions](LabPreemptions.md), lorsque vLLM interrompt du travail pour libérer du cache.",
        "Recherchez `CUDA out of memory` dans les journaux du modèle. Un arrêt Kubernetes `OOMKilled` oriente vers la [mémoire du nœud](LabVLLMOOMKilled.md). Vérifiez aussi l’arrivée d’un second processus sur le GPU.",
    ],
    recovery="Vérifiez que les requêtes aboutissent sans nouvelle erreur CUDA, que la file se résorbe et que la mémoire se stabilise. Pour lever l’alerte avec le seuil par défaut, le rapport doit revenir à 95 % ou moins avec des mesures présentes.",
    escalate="En cas d’erreurs, de redémarrages ou de croissance continue, transmettez les courbes et le modèle à l’équipe d’inférence. Si la réservation explique seule l’alerte, faites examiner le réglage `gpu-memory-utilization` hors incident. Une réduction peut laisser trop peu de place au [cache KV](LabKVCacheSaturated.md).",
)

gpu(
    "LabGPUMissing", "Kubernetes et NVIDIA ne comptent pas le même nombre de GPU",
    signal="Pendant 10 minutes, le nombre de GPU que Kubernetes déclare allouables diffère du nombre de cartes dont DCGM, l’outil NVIDIA, publie la température. La valeur de l’alerte est l’écart absolu. Une valeur de 1 peut signifier 2 contre 1 ou 1 contre 2.",
    first="Ouvrez le tableau 07 et relevez les deux totaux avant toute intervention. Une collecte interrompue peut suffire à créer l’écart. Cette règle est active sur Azure si `gpuNodes` est positif, hors scénario de partage `gpu-sharing`.",
    checks=[
        "Dans Prometheus, comparez `lab:gpu_allocatable` et `lab:gpu_visible`. Un GPU allouable peut déjà être occupé. Une source absente compte pour zéro dans la comparaison. Si les deux totaux sont égaux mais trop bas, suivez [Inventaire incomplet](LabGPUInventoryIncomplete.md).",
        "Retrouvez les nœuds avec `max by (node) (kube_node_status_allocatable{resource=\"nvidia_com_gpu\"})`. Comparez à `count by (hostname, gpu, UUID) (DCGM_FI_DEV_GPU_TEMP)`. Chaque ligne de cette seconde requête identifie une carte. Une valeur de 2 sur la même ligne signifie que deux séries la décrivent.",
        "Si DCGM en voit moins, ouvrez *Status → Targets* dans Prometheus et vérifiez l’exporteur de mesures. Si Kubernetes en annonce moins, vérifiez le composant NVIDIA qui déclare les cartes à Kubernetes (*device plugin*). Repérez les pods sur le nœud avec `kubectl -n gpu-operator get pods -o wide`.",
        "Dans le conteneur du pilote de ce nœud, comparez `nvidia-smi -L` aux identifiants des cartes. Recherchez un [XID](LabGPUXidError.md) si le pilote lui-même perd la carte.",
    ],
    recovery="Contrôlez que les deux sources publient à nouveau des données récentes et que chaque nœud attendu a sa T4 dans les deux inventaires. Deux totaux égaux peuvent cacher un nœud absent de chaque côté ou des cartes différentes.",
    escalate="Signalez immédiatement une carte perdue par le pilote ou un service indisponible à l’équipe plateforme. Si seul l’exporteur manque, transmettez à l’équipe de supervision le nœud, les deux totaux, la cible et sa dernière collecte réussie.",
)

gpu(
    "LabGPUInventoryIncomplete", "Les deux inventaires sont inférieurs à la capacité prévue",
    signal="Dans ce lab Azure, chaque nœud GPU doit apporter une T4. Pendant 10 minutes, Kubernetes et l’outil NVIDIA DCGM donnent le même total, inférieur au nombre configuré (`gpuNodes`). La règle s’applique si ce nombre est positif, hors scénario de partage `gpu-sharing`.",
    first="Confirmez combien de nœuds sont réellement prévus avant d’en demander un autre. Vérifiez s’il y a une réduction volontaire du parc, un démarrage ou une maintenance en cours.",
    checks=[
        "La valeur de l’alerte donne le nombre observé. Si chaque source compte une carte sur deux prévues, elle affiche 1. Si les deux sources manquent, elle affiche 0 même si deux cartes étaient prévues. Si les totaux diffèrent, utilisez [LabGPUMissing](LabGPUMissing.md).",
        "Lisez `lab:gpu_allocatable` et `lab:gpu_visible` dans Prometheus. Inspectez aussi les séries brutes `kube_node_status_allocatable{resource=\"nvidia_com_gpu\"}` et `DCGM_FI_DEV_GPU_TEMP`. Dans *Status → Targets*, vérifiez les collectes de kube-state-metrics et de l’exporteur NVIDIA. Une mesure absente laisse le nombre réel de cartes inconnu.",
        "Comparez `kubectl get nodes -o wide` aux nœuds attendus, puis `kubectl -n gpu-operator get pods -o wide` au tableau 07. Pour chaque nœud présent, vérifiez que le pilote, le composant d’attribution et l’exporteur sont prêts.",
        "Si le nœud vient d’arriver, comparez la progression aux [étapes du démarrage](../formation/06-demarrage-a-froid.md). Dans `kubectl -n inference get pods -o wide`, relevez les modèles qui attendent encore une carte.",
    ],
    recovery="Vérifiez que chaque nœud attendu est prêt, que les deux inventaires publient la carte correspondante et que les modèles prévus disposent de leurs GPU. Si le nombre attendu a changé, confirmez la valeur réellement déployée avec le responsable du lab.",
    escalate="Si un nœud attendu reste absent ou si des requêtes sont bloquées, prévenez l’équipe plateforme avec le nombre prévu, le nombre observé et la chronologie. Si les nœuds sont bien là mais les mesures manquent, transmettez l’état des cibles à l’équipe de supervision.",
)

gpu(
    "LabGPUIdleCost", "Une carte reste presque inactive",
    signal="Par défaut, la moyenne de l’activité d’une carte (`GPU_UTIL`) sur les 30 dernières minutes reste sous 1 % pendant 30 minutes. Après une charge soutenue, le déclenchement peut prendre près d’une heure. Cette règle ne vérifie ni l’attribution de la carte ni le montant de la facture.",
    first="Identifiez la carte, le nœud et la personne qui utilise le lab. Avant tout arrêt, vérifiez si un service doit rester disponible, si une mesure est prévue ou si le trafic est bloqué.",
    checks=[
        "Dans Prometheus, lisez `avg_over_time(DCGM_FI_DEV_GPU_UTIL[30m])` pour la carte. Vérifiez la durée du scénario. Dans [gpu-health](../../gitops/scenarios/gpu-health.yaml), la moyenne et le maintien passent chacun à 5 minutes. Les [13 minutes observées en novembre](../gpu/07-resultats-seance.md#7-gpu-alloué-mais-inactif) ne mesurent pas le délai de livraison du message.",
        "Sur les tableaux 00 et 03, comparez les requêtes en cours, la file, les réponses et le coût estimé. Si du travail attend, examinez [l’activité faible avec une file](LabGPULowUtilWithQueue.md) avant de supprimer de la capacité.",
        "Repérez les pods présents sur ce nœud avec `kubectl -n inference get pods -o wide`. Un modèle peut rester chargé en mémoire entre deux demandes. Si le lab est libre, sauvegardez les résultats et convenez d’une [pause ou d’une réduction du parc](../guide/06-cycle-de-vie-et-couts.md).",
    ],
    recovery="Pour un service attendu, vérifiez que les requêtes prévues aboutissent. Pour une pause autorisée, confirmez l’état réel du cluster ou le nombre de nœuds GPU dans Azure. La disparition des courbes ne confirme pas l’arrêt des frais. L’alerte seule ne déclenche aucun arrêt.",
    escalate="Si vous ignorez qui utilise la carte ou si le coût continue malgré l’arrêt prévu, contactez le responsable du lab. Si les requêtes n’arrivent plus, signalez une interruption de service et joignez l’heure de la dernière réponse réussie.",
)

gpu(
    "LabGPULowUtilWithQueue", "Des requêtes attendent alors que la carte est peu active",
    signal="Pendant 10 minutes, une carte reste sous 20 % d’activité par défaut et le même pod vLLM a des requêtes en attente. Un pod est l’unité Kubernetes qui héberge ici le serveur du modèle. La file peut se renouveler pendant ces 10 minutes.",
    first="Notez la carte et le pod concernés. Si les délais ou les erreurs augmentent, réduisez les nouvelles arrivées de votre essai et conservez les courbes avant de modifier le serveur.",
    checks=[
        "Dans Prometheus, comparez `DCGM_FI_DEV_GPU_UTIL{namespace=\"inference\",pod!=\"\"}` et `vllm:num_requests_waiting{namespace=\"inference\",pod!=\"\"}`. Retrouvez le même nom de pod sur les deux courbes. Si ce lien manque, l’alerte peut rester silencieuse même avec une file.",
        "Sur les tableaux 00 et 01, comparez la longueur de file, le temps d’attente et les réponses terminées. Contrôlez aussi le [cache KV](LabKVCacheSaturated.md), la mémoire de travail du modèle, et les [préemptions](LabPreemptions.md).",
        "Comparez l’activité du processeur du nœud (CPU), les redémarrages et les erreurs du pod. Vérifiez ses limites avant de suspecter un bridage. Le pod vLLM de référence ne fixe aucune limite CPU. Une carte peu active ne suffit pas à désigner le CPU ou le réseau.",
        "Si le problème revient hors incident, comparez les [trois trajets du banc](../services/bench.md) avec le même profil, le même débit et la même durée. Notez le débit réellement envoyé et le temps jusqu’au premier token de réponse.",
    ],
    recovery="Vérifiez sur le même pod que la file se résorbe, que les requêtes aboutissent dans les délais attendus et que les deux mesures restent présentes. Une activité remontée au-dessus de 20 % peut éteindre l’alerte avec une file toujours pleine.",
    escalate="Si le service reste lent à charge réduite, transmettez à l’équipe d’inférence le pod, le GPU et les courbes de file, de débit et de délai. Si le lien entre le pod et la carte manque, demandez à l’équipe de supervision de vérifier les étiquettes des séries.",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-only", action="store_true", help="Régénérer uniquement les fiches GPU")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, sheet in GPU.items():
        (OUT / f"{name}.md").write_bytes(sheet.encode("utf-8"))
    if args.gpu_only:
        print(len(GPU), "runbooks GPU")
        return

    for name, (sym, checks, levers) in R.items():
        body = "\n".join(checks) + "\n" + "\n".join(levers) + "\n" + sym
        (OUT / f"{name}.md").write_text(
            f"# {name}\n\n**Symptôme.** {sym}\n\n<!-- mots: {', '.join(keys_for(body))} -->\n<!-- /mots -->\n\n## Vérifications\n\n" + "\n".join(f"- {c}" for c in checks) +
            "\n\n## Leviers d'optimisation\n\n" + "\n".join(f"- {l}" for l in levers) + "\n")
    print(len(R) + len(GPU), "runbooks")
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("gen_doc_boxes.py"))], check=False)


if __name__ == "__main__":
    main()
