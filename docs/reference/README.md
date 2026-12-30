# Références : photos du cluster

Ces fichiers sont des **captures brutes** du cluster réel (16/11/2026, 7B AWQ, 2 nœuds GPU), prises avant sa destruction. Ils ne sont pas rédigés : ce sont des preuves auxquelles les autres documents renvoient quand ils écrivent **(observé)**.
Si vous débutez, lisez d'abord le [guide](../guide/README.md) ; ouvrez ces fichiers seulement pour vérifier un détail. Les mots : [glossaire](../sre/GLOSSAIRE.md).

| Fichier | Ce que c'est | À quoi ça sert |
|---|---|---|
| [workloads.txt](workloads.txt) | La liste de tous les programmes qui tournent (pods, images, ressources demandées, ports, identités) | Savoir qui tourne où, avec quelles ressources |
| [services.txt](services.txt) | Les adresses internes (Services) et leurs ports | Connaître les ports (ex. 4000 LiteLLM, 9002 EPP) |
| [routing.yaml](routing.yaml) | La Gateway, la route HTTP et le pool d'inférence créés pour un modèle | Voir comment une requête est aiguillée (`/inference/<modèle>/...` -> pool + EPP) |
| [llminferenceservice.yaml](llminferenceservice.yaml) | L'objet `LLMInferenceService` d'un modèle, tel que le cluster le voit | Voir tout ce que KServe a déduit d'un seul objet déclaré |
| [crd-groups.txt](crd-groups.txt) | Les nouveaux types d'objets ajoutés à Kubernetes (CRD) | Savoir quels composants ont étendu Kubernetes |

Ces captures sont **datées** : elles ne suivent pas les changements du 17/11 (par exemple les 4 clés de classe de charge LiteLLM, le DaemonSet de pré-tirage ou les 21 Applications Argo CD).

## Vérifier un chiffre dans les résultats

Pour choisir un essai, commencez par le [guide des résultats](../../results/README.md). Le [lecteur hors ligne](../formation/resultats.html) pointe vers le rapport exact de chaque palier et, quand les données existent, vers le détail des envois.

Prenez par exemple [le lot du 1,5B](../../results/2026-11-17-small-fp16-batch-class/). Chaque fichier répond à une question différente.

| Fichier | Ce qu'il permet de vérifier |
|---|---|
| [meta.json](../../results/2026-11-17-small-fp16-batch-class/meta.json) | Quel modèle, quel scénario et quel chemin ont servi à l'essai ? Ici, le banc passe par LiteLLM. |
| [stage_1_lifecycle_metrics.json](../../results/2026-11-17-small-fp16-batch-class/stage_1_lifecycle_metrics.json) | Après l'échauffement, le banc visait 7 req/s (`requested_rate`), en a envoyé 4,16/s (`achieved_rate`) et a mesuré 3,63 réussites/s (`successes.throughput.requests_per_sec`). |
| [goodput.json](../../results/2026-11-17-small-fp16-batch-class/goodput.json) | Parmi les envois des 300 dernières secondes, 1 112 ont réussi dans le délai de la classe. Cela donne 3,707 requêtes conformes/s sur cette fenêtre. |
| [server_window.json](../../results/2026-11-17-small-fp16-batch-class/server_window.json) | Les mesures serveur et GPU portent ici sur 270 s. La fin de la fenêtre est estimée à partir de la date de collecte. |

Le débit des réussites sur tout le palier et le débit utile sur les derniers envois ont des dénominateurs différents. La [fiche du module 2](../formation/02-approfondir-les-indicateurs.md#client-serveur) explique aussi la différence entre les mesures du client et celles du serveur.

## Captures de la séance GPU (17/11/2026)

Les sorties brutes de la séance GPU sont dans [`results/session-gpu-2026-11-17/`](../../results/session-gpu-2026-11-17/) (et non ici, car elles sont nombreuses et volumineuses) ; le [chapitre 07 du dossier GPU](../gpu/07-resultats-seance.md) dit lesquelles lire :

| Dossier | Contenu |
|---|---|
| `nvidia-smi/` | `nvidia-smi -q` par section (horloges acceptées, puissance, températures, ECC, pages retirées, bridage), topologie, version du pilote |
| `dcgm/` | toutes les sorties de `dcgmi` (découverte, groupes, santé, `diag -r 1/2/3` avec vLLM chargé puis GPU libre, `dmon`, injection d'un XID 79) |
| `prometheus/` | catalogue des 3 885 noms de métriques, état des 359 règles, séries du GPU toutes les 15 s (`series-gpu.csv`), métriques brutes de l'exporteur, alertes finales |
| `cluster/` | nœud GPU (labels, capacités), pods, applications Argo CD, ClusterPolicy du GPU Operator et événements |

Les fichiers `*.log` restent locaux ([.gitignore](../../.gitignore)). Cela inclut les journaux de vLLM, de l'exporteur, du récepteur d'alertes et les trois fichiers de `results/2026-11-17-slo-alert-test/`. Pour l'alerte de consommation du budget d'erreur, le dépôt conserve le [compte rendu de l'essai](../sre/SLO.md).
