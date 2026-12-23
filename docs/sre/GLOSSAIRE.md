# Glossaire · Les mots de l’inférence et du SRE

[Accueil SRE](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Guide du cluster](../guide/README.md)

Le **SRE** (*Site Reliability Engineering*) est la pratique qui consiste à mesurer la fiabilité d’un service et à l’améliorer. Pour un chat, on veut par exemple savoir si les utilisateurs reçoivent une réponse et combien de temps ils l’attendent.

**Si vous débutez**, lisez les douze mots ci-dessous puis revenez chercher les termes dont vous avez besoin. Pour trouver un sigle, utilisez `Ctrl+F` ou `⌘F`.

| Ce que vous cherchez à comprendre | Où aller |
|---|---|
| Ce que le modèle reçoit et comment il répond | [Le texte](#1-le-modèle-et-le-texte) · [La requête](#2-ce-qui-se-passe-pendant-une-requête) |
| Les chiffres des essais et les alertes | [Les mesures](#3-les-mesures) · [La fiabilité](#5-fiabilité-sre) · [Les outils de suivi](#8-observabilité) |
| Les machines et les logiciels du lab | [GPU](#4-le-gpu) · [Kubernetes](#6-kubernetes-et-le-cluster) · [Composants](#7-les-composants-du-lab-en-une-ligne) · [Identités](#9-sécurité-et-identités) |

## Les 12 mots à connaître en premier

| Mot | En une phrase |
|---|---|
| **Inférence** | Faire répondre un modèle déjà entraîné (par opposition à l'entraîner). Ce cluster ne fait que ça. |
| **LLM** | *Large Language Model* : un modèle qui produit du texte, un morceau (token) à la fois. |
| **Token** | Le morceau de texte que le modèle lit et écrit (un mot courant fait environ 1 à 2 tokens). C'est l'unité de tous les calculs. |
| **Prefill** | Première phase : le modèle lit tout le prompt d'un coup. Plus le prompt est long, plus c'est long. |
| **Decode** | Deuxième phase : le modèle écrit la réponse token par token. Plus la réponse est longue, plus c'est long. |
| **Cache KV** | Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU. |
| **TTFT** | *Time To First Token* : attente avant le premier token de la réponse. C'est ce que l'utilisateur ressent en premier. |
| **TPOT** | *Time Per Output Token* : durée moyenne entre deux tokens de la réponse. C'est la « fluidité » du texte qui s'affiche. |
| **GPU / VRAM** | Le processeur de calcul (ici un NVIDIA T4) et sa mémoire (16 Go). Le modèle et le cache KV doivent y tenir. |
| **vLLM** | Le programme qui charge le modèle sur le GPU et répond aux requêtes. Le « moteur ». |
| **SLO** | Un objectif chiffré de qualité de service, par exemple « 95 % des réponses commencent en moins de 5 s ». |
| **GitOps** | L'état voulu du cluster est écrit dans Git ; Argo CD le fait appliquer. On ne modifie pas le cluster à la main. |

**Exemple.** Vous envoyez un document et une question. Le modèle traite le texte d’entrée (*prefill*), puis génère la suite (*decode*). Le temps que vous attendez avant de voir la réponse (*TTFT*) inclut aussi le trajet de la requête et l’attente dans la file.

Deux précisions pour le lab. Le moteur peut découper le traitement d’un long texte en plusieurs blocs. Quand un [objectif](SLO.md) est écrit `≤ 5 s`, une mesure de 5,00 s exactement respecte le délai.

## 1. Le modèle et le texte

Un *prompt* contient ce que vous envoyez au modèle. Le contexte disponible doit aussi laisser de la place à la réponse. Quand le lab parle d’**API**, il désigne la façon dont un programme envoie sa demande au service et reçoit le résultat.

| Mot | Définition |
|---|---|
| **Paramètres / poids** | Les nombres appris par le modèle. « 7B » = 7 milliards. Ils sont chargés une fois dans la VRAM. |
| **Prompt** | Texte transmis au modèle, comprenant la question, les consignes, l’historique et les éventuels documents. |
| **Contexte / `max-model-len`** | Nombre maximal de tokens que peuvent occuper ensemble le texte d’entrée et la réponse. Avec la limite de 4 096 du lab, une entrée de 3 500 tokens laisse au plus 596 tokens à générer. |
| **FP16** | Format qui représente un nombre sur 16 bits, soit deux octets. Le petit modèle du lab stocke ses poids dans ce format. |
| **Quantization / AWQ** | Stocker les poids sur 4 bits au lieu de 16 pour réduire la mémoire. Le 7B AWQ pèse **5,29 Gio** (observé) au lieu d'environ 14 (calcul). |
| **Marlin** | Programme qui permet au GPU de calculer avec les poids compressés du modèle 7B. Le journal de démarrage indique `MarlinLinearKernel`. |
| **API compatible OpenAI** | Une façon standard de parler à un LLM : `POST /v1/chat/completions`. Tous les composants du lab la parlent. |
| **Streaming** | La réponse arrive token par token au lieu d'un bloc à la fin. |
| **Température** | Réglage qui influence le choix du prochain token. À 0, on limite la part de hasard. Cela ne garantit pas deux réponses identiques. |

Dans les essais, le profil **RAG** (*Retrieval-Augmented Generation*, génération assistée par recherche de documents) simule une longue entrée. Une application RAG commence par chercher les passages utiles. Ce temps de recherche reste hors de l’essai.

## 2. Ce qui se passe pendant une requête

Le **client** envoie une demande. Le **serveur** la reçoit et produit la réponse. Un même serveur peut traiter plusieurs demandes à la fois. Leur nombre à un instant donné s’appelle la **concurrence**.

| Mot | Définition |
|---|---|
| **Batching continu** | vLLM traite ensemble les requêtes en cours, token par token ; une nouvelle requête rejoint le groupe sans attendre la fin des autres. |
| **Attention** | Calcul qui relie les tokens entre eux. Le logiciel qui effectue ce calcul est appelé *backend d’attention*. Le lab a observé `TRITON_ATTN` avec vLLM v0.32.0 sur le T4. |
| **Cache de préfixes** | Réutilise le cache KV quand deux requêtes commencent par le même texte (même consigne système). Taux de réussite = *hit ratio*. |
| **Préemption** | Le moteur suspend une requête pour libérer de la mémoire. Il peut devoir refaire certains calculs quand il la reprend. |
| **File d'attente** | Requêtes acceptées mais pas encore calculées (`waiting`). `running` = en cours de calcul. Une file qui grossit = capacité dépassée. |
| **Cold start** | Délai de démarrage à froid. Sur le 1,5B, 721 s se sont écoulées entre la création du nœud GPU et le passage du pod vLLM à `Ready`. |
| **torch.compile / graphes CUDA** | Optimisations faites au démarrage de vLLM : compiler le modèle et préenregistrer des séquences d'opérations GPU. Elles allongent le démarrage et accélèrent ensuite. |

Une file qui augmente pendant quelques secondes peut correspondre à un pic passager. Pour vérifier une saturation, suivez aussi le débit servi et les délais quand la charge se maintient.

## 3. Les mesures

Pour lire un essai, commencez par **l’unité**. Secondes (`s`) ou millisecondes (`ms`) indiquent une durée. Requêtes par seconde (`req/s`) et tokens par seconde (`tok/s`) indiquent un débit. Une seconde vaut 1 000 ms.

| Mot dans les fichiers | Comment le lire |
|---|---|
| **Banc de charge** | Programme qui imite des utilisateurs en envoyant des requêtes à un rythme choisi. |
| **Mesure de référence / baseline** | Mesure prise avant un changement pour pouvoir comparer le résultat après. Gardez les mêmes conditions d’essai. |
| **Profil de charge** | Recette de l’essai, avec la taille des textes et le type de réponse. Le profil `long-prompt` simule le RAG. |
| **Essai / run** | Une exécution du banc. Le lab conserve ses fichiers ensemble sous `results/`. |
| **Palier / stage** | Partie d’un essai où le banc vise une cadence donnée. Vérifiez si ce palier correspond à l’échauffement ou à la mesure. |
| **Fenêtre de mesure** | Période retenue pour le calcul. Le client et le serveur peuvent observer des périodes différentes. |
| **CSV** | Tableau de données. Dans `requests.csv`, une ligne correspond à une requête. |
| **JSON** | Format associant des noms à des valeurs. Dans `goodput.json`, `"good": 53` signifie que 53 réponses respectent tous les critères du client. |
| **E2E** | *End to end*. Durée totale d’une requête, du départ à la fin de la réponse. Elle comprend le TTFT. |
| **Timeout** | Le programme atteint sa limite d’attente et abandonne la requête. Le serveur peut encore être en train de travailler. |

### Lire les statistiques

Un chat peut terminer beaucoup de réponses par seconde tout en faisant attendre chaque utilisateur. Comparez ensemble **la durée, le débit et les erreurs**.

| Mot | Définition |
|---|---|
| **Latence de bout en bout** | Durée entre l'envoi et le dernier token de la réponse. |
| **Débit** | Quantité servie par seconde : **req/s** (requêtes) ou **tokens/s** (tokens de sortie). |
| **Percentile (p50, p95, p99)** | p95 = 95 % des requêtes vont plus vite que cette valeur. Le p50 est la médiane. Le p95 montre les cas lents. |
| **Saturation / plateau** | Point où le serveur ne peut plus servir davantage : le débit n'augmente plus et la file grossit. |
| **Boucle ouverte / fermée** | Ouverte : on impose un débit d'arrivée (comme de vrais utilisateurs) ; elle révèle les files. Fermée : N clients attendent chacun leur réponse ; elle masque la surcharge. |
| **Échauffement** | Phase initiale qui laisse le moteur se stabiliser. Les essais par classe prévoient 60 s, l'escalier GPU 30 s. Vérifiez le palier utilisé pour la mesure. |
| **Bruit de mesure / CV** | Variation entre répétitions d'un même essai. Le coefficient de variation (écart-type divisé par la moyenne) décrit cette dispersion pour le protocole étudié. |
| **Goodput** | Débit utile. Le banc compte les requêtes réussies qui respectent tous les délais de leur classe, ou les tokens de sortie de ces requêtes, par seconde. |
| **Histogramme / seau (bucket)** | Façon de compter les durées par tranches (≤ 1 s, ≤ 2 s, ≤ 5 s...). Les quantiles calculés dessus sont approximatifs. |

**Exemple de lecture.** Pour 100 réponses classées de la plus rapide à la plus lente, regardez la réponse du milieu pour comprendre le p50 et celle proche de la 95ᵉ position pour le p95. Si dix autres requêtes ont échoué, elles n’apparaissent pas dans les percentiles de durée du client. Vérifiez aussi le compteur d’échecs.

Le [premier diagnostic](PREMIER-DIAGNOSTIC.md) montre comment retrouver ces chiffres dans un essai. Pour les trois sens de « vitesse » et le débit utile, voir les [quatre débits d’un même lot](SLO.md#quatre-débits-pour-un-même-lot).

## 4. Le GPU

Le GPU effectue les calculs du modèle. Pour débuter, repérez **GPU_UTIL** (activité), **VRAM** (mémoire) et **puissance** (watts). Une carte peut être très occupée tout en répondant à temps. Vérifiez la file et le délai des utilisateurs avant d’envisager un GPU supplémentaire.

**Unité d’énergie.** Un GPU à 60 watts pendant 10 secondes consomme 600 joules. S’il produit 1 200 tokens pendant ces mêmes 10 secondes, son rendement vaut 2 tokens par joule. Comparez toujours les mêmes périodes.

| Mot | Définition |
|---|---|
| **NVIDIA T4** | Le GPU du lab : architecture Turing, 16 Go, 70 W maximum, pas de bf16 ni FP8. Peu cher, peu puissant. |
| **Compute capability** | Numéro de génération d'un GPU (T4 = 7.5). Il décide des fonctions disponibles. |
| **Tensor core** | Unité du GPU spécialisée en multiplications de matrices, très rapide pour l'IA. |
| **SM / warp** | SM : unité de calcul du GPU (le T4 en a 40, doc NVIDIA) ; warp : groupe de 32 threads qui avancent ensemble. |
| **Noyau GPU (kernel)** | Petit programme exécuté sur le GPU. À ne pas confondre avec le noyau Linux du nœud. |
| **DCGM** | Outil NVIDIA qui mesure le GPU ; `dcgm-exporter` publie ces mesures pour Prometheus. |
| **GPU_UTIL** | Part du temps où au moins un calcul tournait sur le GPU. À 100 %, il faut encore examiner le débit et la file d'attente pour juger la saturation. |
| **SM_ACTIVE / TENSOR / DRAM_ACTIVE** | Compteurs plus fins : unités de calcul actives / tensor cores actifs / mémoire du GPU active. |
| **Throttling / limite de puissance** | Watts maximum que le GPU peut consommer : 70 W par défaut sur notre T4, réglable de 60 à 70 W (`nvidia-smi -pl`). Quand il l'atteint, le GPU baisse sa fréquence (throttling). |
| **Plafond de puissance (SW power cap)** | Le GPU baisse **lui-même** son horloge pour rester sous sa limite de puissance. C'est le bit `0x4` du masque de bridage : **normal** sous forte charge. |
| **Verrouillage d'horloge** | Fixer la fréquence du GPU (`nvidia-smi -lgc min,max`) ; `-rgc` rend la main au GPU. Sert à mesurer l'énergie par token à chaque fréquence. |
| **Tokens par joule** | Tokens produits pour chaque joule consommé (= tokens par seconde ÷ watts). Mesure d'efficacité énergétique. |
| **dcgmi** | Commande de DCGM : état de santé (`dcgmi health`), diagnostics (`dcgmi diag -r 1/2/3`), injection d'erreurs de test (`dcgmi test --inject`). |
| **XID** | Code d'erreur NVIDIA signalant un problème GPU (ex. 79 : GPU tombé du bus). |
| **ECC / SBE / DBE** | Code qui détecte et corrige les erreurs de la mémoire du GPU. SBE = erreur simple, corrigée ; DBE = erreur double, non corrigeable (grave). |
| **Retrait de pages (page retirement)** | Sur les GPU avant l'A100 (dont le T4), une zone mémoire défaillante est mise de côté définitivement ; le retrait prend effet au redémarrage. |
| **Horloge (clock)** | Fréquence de travail du GPU, en MHz (≈ 585 au repos sur le T4, 1 590 au maximum, relevé par `nvidia-smi -q` sur notre GPU). Elle baisse quand le GPU est bridé. |
| **Raisons de bridage (clock event reasons)** | Les causes qui font baisser l'horloge : repos, plafond de puissance, ralentissement thermique ou matériel... Un masque de bits (`DCGM_FI_DEV_CLOCK_THROTTLE_REASONS`) à décoder. |
| **nvidia-smi** | Commande NVIDIA qui affiche l'état du GPU : température, puissance, horloges, mémoire, erreurs. |
| **Roofline** | Graphique qui dit si un calcul est limité par la mémoire ou par le calcul, selon le nombre d'opérations faites par octet lu. |
| **MFU / MBU** | Estimations de la part utilisée du calcul maximal (MFU) et de la bande passante mémoire maximale (MBU). Sur le 7B AWQ, le MBU fourni par vLLM diverge des autres mesures. |
| **DCGM hostengine** | Le processus DCGM qui collecte les mesures du GPU ; l'exporteur peut l'embarquer ou se connecter à un hostengine séparé (doc DCGM). |
| **MIG / MPS / time-slicing** | Trois approches du partage du GPU. MIG crée des partitions matérielles, MPS fait travailler plusieurs processus ensemble et le partage temporel leur accorde des créneaux à tour de rôle. Le T4 du lab ne prend pas en charge MIG. |
| **Driver / device plugin** | Pilote du GPU installé sur le nœud / composant qui déclare `nvidia.com/gpu` à Kubernetes. |

## 5. Fiabilité (SRE)

**SLI, SLO et budget d’erreur dans un même exemple.** Vous visez 95 % de réponses commençant en 10 s ou moins sur 30 jours. C’est le **SLO**. Vous mesurez 960 réponses à temps sur 1 000, soit 96 %. C’est le **SLI**. Vous pouviez tolérer 50 retards et vous en avez compté 40. Vous avez donc utilisé 40 ÷ 50 = **80 % du budget** de ce délai.

Le **burn rate** compare deux proportions, la part d’erreurs observée et la part tolérée. Le convertir en temps avant épuisement suppose un trafic régulier et un rythme qui persiste. Un graphique vide ne prouve ni le succès ni l’échec du service.

| Mot | Définition |
|---|---|
| **SLI** | L'indicateur mesuré (par exemple : part de requêtes avec un TTFT ≤ 5 s). |
| **Objectif sur 30 jours** | La cible du lab s’évalue sur les 30 jours qui précèdent le moment de la mesure. Un essai de 10 minutes donne seulement un premier point de comparaison. |
| **SLA** | *Service Level Agreement*. Accord de service avec un client, qui peut prévoir des conséquences si les engagements ne sont pas tenus. Les objectifs de ce lab servent à apprendre. |
| **Incident** | Événement qui dégrade le service et appelle une intervention. Un chat qui répond systématiquement trop tard peut constituer un incident, même sans erreur technique. |
| **Budget d'erreur** | La marge autorisée : 100 % − objectif. SLO à 95 % → 5 % de requêtes lentes tolérées. |
| **Disponibilité** | Part des requêtes qui réussissent (pas d'erreur du côté serveur). |
| **4xx / 5xx** | Codes de réponse HTTP : 4xx = erreur du côté client (requête invalide, contexte trop long) ; 5xx = erreur du côté serveur ; 408 = délai dépassé. |
| **Burn rate** | Vitesse de consommation du budget : 1 = on l'épuise juste à la fin de la fenêtre ; 14,4 = en ~50 h pour une fenêtre de 30 jours. |
| **Méthode USE** | Pour chaque ressource, on regarde l'Utilisation (est-elle occupée ?), la Saturation (y a-t-il de la file ?) et les Erreurs. |
| **Marge (headroom)** | Ce qu'il reste avant une limite : degrés avant la limite thermique, watts avant le plafond de puissance. |
| **Classe de charge** | Un type d'usage avec son propre SLO : interactive, RAG, multi-tour, lot (embeddings non couverte). |
| **RAG** | Question accompagnée de longs documents retrouvés par ailleurs : prompt très long, réponse courte. |
| **Alerte / runbook** | Notification d'un problème / fiche qui dit quoi vérifier et quoi faire (`docs/runbooks/`). |
| **Page / ticket** | Alerte urgente qui doit réveiller quelqu'un / alerte à traiter pendant les heures ouvrées. |
| **Fenêtre glissante** | Période qui avance avec le temps (« les 30 derniers jours »). |
| **promtool** | Outil qui teste les règles Prometheus avec des données fabriquées (`tests/promtool/`). |
| **Game day** | Exercice où l’équipe simule un incident pour vérifier la détection, les décisions et le rétablissement du service. |

**Dans ce lab**, la classe *batch* correspond au traitement par lot. Un *ticket* ou une *page* décrit le degré d’urgence attendu. Le récepteur de test du cluster sert à vérifier la livraison des alertes.

Une erreur `400` de contexte trop long pénalise le débit utile du client. La règle de disponibilité du serveur exclut les `400`. Pour le cas particulier des `408`, consultez les [différences entre client et serveur](SLO.md#4-pourquoi-le-client-et-le-serveur-ne-comptent-pas-la-même-chose).

## 6. Kubernetes et le cluster

**Du plus grand au plus petit.** Le cluster regroupe des machines, appelées nœuds. Sur une machine, Kubernetes lance des *pods*. Le pod du moteur vLLM contient le programme qui sert le modèle. Un **réplica** est une copie de ce service, capable de recevoir des requêtes.

| Mot | Définition |
|---|---|
| **Kubernetes / cluster** | Système qui fait tourner des programmes en conteneurs sur plusieurs machines et les maintient en vie. |
| **Nœud / pool de nœuds** | Une machine (VM) du cluster / un groupe de machines identiques. Le lab a un pool « système » et un pool « GPU ». |
| **Pod** | La plus petite unité qui tourne : un ou plusieurs conteneurs. Un pod vLLM = un modèle sur un GPU. |
| **Namespace** | Un « dossier » qui range les objets (`inference`, `gateway`, `monitoring`...). |
| **Deployment / DaemonSet / Job** | Programme à N copies / une copie par nœud / tâche qui se termine (un bench). |
| **Service** | Adresse stable devant un ou plusieurs pods. |
| **ConfigMap / Secret** | Configuration / données sensibles (mots de passe, clés) injectées dans les pods. |
| **Taint / toleration** | « Chasse-pods » posé sur le nœud GPU (`sku=gpu`) / autorisation pour les pods qui doivent y aller. |
| **CRD / opérateur** | Nouveau type d'objet ajouté à Kubernetes / programme qui gère ces objets (ex. `LLMInferenceService`). |
| **Probe (readiness)** | Test qui dit à Kubernetes si un pod est prêt à recevoir du trafic. |
| **AKS** | Kubernetes managé par Azure : Azure gère le « cerveau », vous payez les machines. |
| **PVC / disque persistant** | Demande de stockage qui survit au redémarrage d'un pod (disque managé Azure). Prometheus, Loki et PostgreSQL en ont un. |
| **VMSS** | Groupe de machines virtuelles identiques d'Azure qui se trouve derrière un pool de nœuds. |
| **Terraform** | Décrit l'infrastructure Azure (AKS, pools, secrets) dans des fichiers et la crée ou la détruit : `apply` / `destroy`. |
| **Helm / chart** | Gabarit de manifestes Kubernetes avec des valeurs ; un *chart* = un paquet. |
| **Argo CD / Application** | Applique ce qui est dans Git sur le cluster. Une *Application* = un composant suivi. |
| **Sync wave / self-heal / prune** | Ordre d'application / remet en place toute modification manuelle / supprime ce qui a disparu de Git. |
| **App-of-apps** | Une Application racine qui crée toutes les autres (`gitops/root`). |
| **Scénario** | Un fichier `gitops/scenarios/*.yaml` qui choisit le modèle et les réglages ; un seul est actif. |

## 7. Les composants du lab, en une ligne

Pour suivre une requête, commencez par **LiteLLM**. La passerelle transmet la requête à **Istio**, qui demande à **llm-d** quel pod choisir, puis envoie la requête à **vLLM**. Le [schéma d’architecture](../ARCHITECTURE.md) montre aussi les trajets plus courts utilisés pour certains tests.

| Composant | Rôle |
|---|---|
| **Moteur d’inférence** | Programme qui utilise le modèle pour générer la réponse. Le moteur du lab est vLLM. |
| **llm-d / EPP** | *Endpoint Picker* : choisit le pod vLLM le mieux placé (peu chargé, cache de préfixes) pour chaque requête. |
| **KServe / `LLMInferenceService`** | Un seul objet déclare un modèle ; KServe crée les pods, le routage et le choix du pod. |
| **Gateway API / GIE / Istio** | Standard de routage HTTP / son extension pour l'inférence / l'implémentation qui fait tourner la Gateway (Envoy). |
| **LiteLLM** | Passerelle OpenAI-compatible : clés virtuelles, budgets, limites, métriques par client. |
| **KEDA** | Ajoute ou retire des pods selon la file d'attente de vLLM. |
| **GPU Operator** | Composant qui installe sur les machines le pilote NVIDIA et les outils dont Kubernetes a besoin pour utiliser le GPU. |
| **Prometheus / Alertmanager** | Stocke les métriques / envoie les alertes. |
| **Grafana / Loki / Alloy** | Tableaux de bord / stockage des logs / agent qui collecte les logs. |
| **Bench (inference-perf)** | Génère de la charge pour mesurer. |
| **Clé virtuelle** | Clé d'API LiteLLM par client ; l'alias de la clé sert ici à identifier la **classe de charge**. |
| **Pré-tirage d'image (`image-prepull`)** | Téléchargement anticipé du logiciel vLLM sur le nœud GPU. Le modèle et ses poids sont téléchargés séparément. |

**Qui ajoute un réplica ?** KEDA fournit les mesures au contrôleur Kubernetes appelé **HPA**, qui ajuste le nombre de copies du modèle. Pour qu’une deuxième copie démarre sur le 7B du lab, il faut aussi un deuxième GPU disponible. Voir la [chronologie de l’essai](../services/keda.md).

## 8. Observabilité

L’**observabilité** consiste à comprendre ce qui se passe à l’intérieur du service à partir des informations qu’il produit. Une métrique montre par exemple que le nombre d’erreurs augmente. Un **journal** (*log*) peut donner le message d’erreur précis.

| Mot | Définition |
|---|---|
| **Métrique** | Un nombre mesuré dans le temps (ex. `vllm:num_requests_waiting`). *Counter* = ne fait que monter ; *gauge* = monte et descend. |
| **Label** | Information attachée à une mesure ou à une alerte. Par exemple, `class=rag` indique l’usage concerné et `sli=ttft` désigne le délai du premier token. |
| **Firing** | État d’une alerte dont les conditions sont réunies. Pour vérifier la livraison, contrôlez aussi le message reçu à destination. |
| **Scrape / cible** | Prometheus interroge périodiquement chaque programme exposant `/metrics`. |
| **PromQL** | Langage de requête de Prometheus. |
| **Recording rule** | Requête PromQL précalculée et enregistrée comme nouvelle métrique (nom en `lab:` ou `slo:`). |
| **Dashboard / panneau / annotation** | Page Grafana / un graphique / un repère de temps (début et fin d'un bench). |
| **ServiceMonitor / PrometheusRule** | Objets qui déclarent à Prometheus quoi scruter / quelles règles et alertes appliquer. |

## 9. Sécurité et identités

Pour lire un diagnostic d’accès, distinguez l’**authentification** (qui fait la demande ?) et l’**autorisation** (qu’a-t-il le droit de faire ?). Un `ClusterRole` définit des permissions. Leur portée effective dépend aussi de la façon dont ce rôle est attribué.

| Mot | Définition |
|---|---|
| **Authentification** | Prouver qui on est (mot de passe, clé d'API, certificat, jeton). |
| **ServiceAccount / jeton** | L'identité d'un programme dans Kubernetes et le « badge » temporaire qu'il présente à l'API. |
| **RBAC / ClusterRole** | Les droits donnés à une identité (par exemple « lire les pods »). Un *ClusterRole* vaut pour tout le cluster. |
| **TLS / mTLS** | Chiffrement d'un échange ; en *mTLS* les deux côtés prouvent aussi leur identité. |
| **NetworkPolicy** | Règle qui précise quels échanges réseau sont autorisés pour les pods concernés. |
| **Digest d'image** | Empreinte exacte d'une image de conteneur : on « épingle » la version au lieu d'un tag qui peut changer. |
| **Webhook** | Adresse HTTP qui reçoit des messages d'un autre programme (ici : les alertes d'Alertmanager). |

[Retour à l’accueil SRE](README.md) · [Retrouver les preuves des essais](../reference/README.md)
