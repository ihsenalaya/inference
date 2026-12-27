# 05 - Le GPU T4 : ce qu'il permet, ce qu'il interdit, comment le lire

Pour aller plus loin (santé du GPU, KPI, dashboards, arbres de décision, séance de mesures) : le [dossier docs/gpu](../gpu/README.md).

Le GPU est la pièce chère du lab (0,526 $/h) et celle qui borne tout : sa **mémoire** décide quel modèle tient, sa **puissance de calcul** décide combien de requêtes par seconde passent.
Ce chapitre présente la carte, ce qu'elle ne sait pas faire, et comment lire ses compteurs sans se tromper.

<!-- mots: nvidia t4, compute capability, tensor core, vram, dcgm, gpu_util, throttling, xid -->
> **Mots à connaître**
> - **NVIDIA T4** : Le GPU du lab : architecture Turing, 16 Go, 70 W maximum, pas de bf16 ni FP8. Peu cher, peu puissant.
> - **Compute capability** : Numéro de génération d'un GPU (T4 = 7.5). Il décide des fonctions disponibles.
> - **Tensor core** : Unité du GPU spécialisée en multiplications de matrices, très rapide pour l'IA.
> - **GPU / VRAM** : Le processeur de calcul (ici un NVIDIA T4) et sa mémoire (16 Go). Le modèle et le cache KV doivent y tenir.
> - **DCGM** : Outil NVIDIA qui mesure le GPU ; `dcgm-exporter` publie ces mesures pour Prometheus.
> - **GPU_UTIL** : Part du temps où au moins un calcul tournait sur le GPU. À 100 %, il faut encore examiner le débit et la file d'attente pour juger la saturation.
> - **Throttling / limite de puissance** : Watts maximum que le GPU peut consommer : 70 W par défaut sur notre T4, réglable de 60 à 70 W (`nvidia-smi -pl`). Quand il l'atteint, le GPU baisse sa fréquence (throttling).
> - **XID** : Code d'erreur NVIDIA signalant un problème GPU (ex. 79 : GPU tombé du bus).
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## 1. La carte

| Caractéristique | Valeur | Source |
|---|---|---|
| GPU | NVIDIA Tesla T4, architecture **Turing**, compute capability **7.5** | (observé) `nvidia-smi` : `Tesla T4`, `modelName` DCGM |
| VRAM | 16 Go nominaux. Le [relevé du 17 novembre](../../results/gpu-2026-11-17-statique/nvidia-driver-daemonset-nssxp-nvidia-smi-q.txt) indique 15 360 MiB au total. | (observé) Vérifier le total de la carte mesurée avant de calculer sa part occupée. |
| Bande passante mémoire | **320 Go/s** (la fiche NVIDIA de mars 2019 indique **300 Go/s**) | documents NVIDIA (doc) ; écart détaillé dans [docs/gpu/SOURCES.md](../gpu/SOURCES.md) |
| Puissance maximale | 70 W, **réglable de 60 à 70 W** | (observé) `nvidia-smi -q -d POWER` ; la consommation en charge atteint 58 à 68 W en moyenne (pointes instantanées à 103 W), 31 W à vide (observé le 17/11) |
| Horloges SM / mémoire | repos 585 MHz, **maximum 1 590 MHz** / 5 001 MHz | (observé) `nvidia-smi -q -d CLOCK` le 17/11 ; sous charge soutenue l'horloge reste vers 1 000-1 200 MHz : le plafond de puissance la limite |
| Seuils thermiques | fonctionnement 85 °C, ralentissement 93 °C, arrêt 96 °C | (observé) `nvidia-smi -q -d TEMPERATURE` ; maximum vu en charge : 69 °C |
| Tensor cores FP16 | jusqu'à 65 TFLOP/s | fiche produit NVIDIA (doc) |
| VM Azure | `Standard_NC4as_T4_v3` : 4 vCPU (4 **cœurs**, 1 thread/cœur, AMD EPYC 7V12), 28 Gio, disque temporaire de 180 Go | (observé) `lscpu` |
| Driver / CUDA | 580.95.05 / 13.0 | (observé) `nvidia-smi` |

## 2. Ce que Turing ne sait pas faire

| Absent | Conséquence dans ce lab |
|---|---|
| **bfloat16** | on impose `--dtype float16` (en bf16, vLLM refuse ou émule). Les modèles instables en FP16 (ex. Gemma 3) sont exclus |
| **FP8** (calcul et cache KV) | pas de quantization FP8 ; le cache KV en FP8 n'est pas disponible avec le backend Triton |
| **FlashAttention 2/3** | exige compute capability >= 8.0 (log vLLM : `FA2 is only supported on devices with compute capability >= 8`) |
| **MIG** (partition matérielle du GPU) | absent ; le partage passe par time-slicing ou MPS |
| FlashInfer sur la configuration de référence | vLLM v0.32.0 a choisi `TRITON_ATTN` sur le T4. L'effet du backend sur le prefill long reste à vérifier avec [l'expérience V1](../sre/EXPERIENCE-V1.md). |

Quantizations supportées sur Turing d'après la doc vLLM consultée : AWQ, GPTQ, Marlin (hors MXFP4), INT8 W8A8. Nous utilisons **AWQ + Marlin** (observé dans les logs).

## 3. Lire un GPU en inférence

Quatre signaux DCGM de base, à lire **ensemble** (dashboard 02), puis les compteurs de profilage fins ajoutés le 17/11 :

| Signal | Ce qu'il mesure vraiment | Piège |
|---|---|---|
| `DCGM_FI_DEV_GPU_UTIL` | part du temps où **au moins un noyau** tournait | rapport cyclique : 100 % ne veut pas dire « saturé » |
| `DCGM_FI_PROF_GR_ENGINE_ACTIVE` | part du temps où le moteur graphique est occupé | une forte activité ne suffit pas pour conclure à une saturation du calcul |
| `DCGM_FI_PROF_DRAM_ACTIVE` | part du temps où l'interface mémoire est active | le lab utilise 0,8 comme repère pratique. La valeur de 0,62 en décodage correspond à environ 78 % de ce repère |
| `DCGM_FI_DEV_POWER_USAGE` | puissance instantanée | une pointe peut dépasser 70 W. Pour confirmer l'effet du plafond logiciel, examiner le bit `0x4` du masque de bridage |
| `DCGM_FI_PROF_SM_ACTIVE` | part du temps où au moins un groupe de threads (warp) tourne sur une unité de calcul (SM), en moyenne sur les SM | plus fin que `GPU_UTIL` ; 0,88 à 0,97 en charge (observé) |
| `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE` | part du temps où les tensor cores travaillent | 0,04 à 0,14 avec le 1,5B FP16, **0,28 à 0,32 avec le 7B AWQ** (observé) |

Valeurs lues sur ce lab pendant les sweeps (**observé**) : utilisation moyenne 71 % (7B) et 77 % (1,5B), moteur actif 78-84 %, DRAM active 16-22 %, puissance 55-65 W.
La faible activité mémoire oriente ici le diagnostic vers le calcul. Pour déterminer la limite sur une charge donnée, croiser les indicateurs avec le débit, la file, le cache KV et les causes de bridage.
La séance GPU du 17/11/2026 a précisé ce tableau (decode pur contre prefill pur, escalier de charge, limite de puissance, DCGM, XID) : voir [docs/gpu/07-resultats-seance.md](../gpu/07-resultats-seance.md).

## 4. Les trois états d'un GPU d'inférence

| État | GPU_UTIL | ENGINE_ACTIVE | DRAM_ACTIVE | Puissance |
|---|---|---|---|---|
| Au repos, modèle chargé | 0 | 0 | ~0 | ~30 W (observé 28-31 W) |
| Charge modérée (1 req/s, 7B) | non relevé | 65 % (observé) | 26 % (observé) | ~60-65 W |
| Saturation | 70-100 % | 78-84 % | 16-22 % | 60-65 W (plafond 70 W) |

Valeurs relevées le 17/11 sur le cluster n° 2, détail et interprétation : [module 5 de la formation](../formation/05-lire-un-gpu.md). Exemples : à vide 30,6 W et horloge 585 MHz ; interactif 1,5B à 2 req/s `GPU_UTIL` 100 %, 68 W, 1 142 MHz ;
sur le lot 1,5B, `GPU_UTIL` vaut 83 %. Le goodput client est de 933 tokens/s sur le lot et de 284 tokens/s en interactif. Les deux profils ont des longueurs et des charges différentes. **`GPU_UTIL` à 100 % ne permet pas de conclure à la saturation.** Voir les [débits effectivement mesurés](../sre/SLO.md).

Le tarif du lab pour un T4 allumé reste de 0,526 $/h même sans trafic. Par défaut, [LabGPUIdleCost](../runbooks/LabGPUIdleCost.md) se déclenche quand la moyenne d'utilisation des 30 dernières minutes reste inférieure à 1 % pendant 30 min. Après une charge soutenue, le délai peut approcher une heure. L'alerte laisse le cluster allumé.

## 5. La santé du GPU (ce qu'on surveille)

| Signal | Alerte | Que faire |
|---|---|---|
| `DCGM_FI_DEV_XID_ERRORS` supérieur à 0 pendant 1 min | [LabGPUXidError](../runbooks/LabGPUXidError.md) | vérifier la collecte, le journal du noyau et le code XID. Distinguer une injection de test d'une panne réelle |
| Température supérieure à 80 °C pendant 5 min | [LabGPUThermalMarginLow](../runbooks/LabGPUThermalMarginLow.md) | la marge avant la limite de fonctionnement de 85 °C est inférieure à 5 °C |
| Température supérieure à 85 °C pendant 5 min | [LabGPUTemperatureHigh](../runbooks/LabGPUTemperatureHigh.md) | réduire la charge et suivre le refroidissement |
| Ralentissement matériel ou thermique pendant 5 min | [LabGPUThrottling](../runbooks/LabGPUThrottling.md) | lire le masque de bridage. Le bit `0x4` seul ne déclenche pas l'alerte |
| `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` supérieur à zéro | [LabGPUEccUncorrectable](../runbooks/LabGPUEccUncorrectable.md) | isoler le nœud et effectuer un diagnostic sur GPU libre |
| Mémoire utilisée au-delà de 95 % pendant 5 min | [LabGPUMemoryHigh](../runbooks/LabGPUMemoryHigh.md) | examiner la préallocation vLLM et l'occupation du cache KV avant de conclure à un manque de mémoire |

Détail des procédures (cordon, drain, remplacement, montée de driver) : phase « opérations GPU » du plan de campagne (non encore menée sur ce lab).

## 6. Le CPU, partenaire du GPU

vLLM a besoin de CPU pour tokeniser, servir l'API et streamer. Recommandation vLLM : 2 + N cœurs **physiques** pour N GPU, soit 3 pour 1 GPU (doc).
Le nœud a 4 cœurs physiques et Kubernetes annonce 3 860 m allouables. Les pods y réservent 2 865 m, dont 2 500 m pour vLLM. Une réservation CPU décrit une demande de ressources, distincte de la consommation mesurée.
Le conteneur vLLM de référence ne fixe aucune limite CPU. La consommation observée atteint 1,1 cœur pendant les sweeps et 0,16 à 0,36 cœur en moyenne sur les essais du 17/11. Ces moyennes donnent peu d'indices d'une saturation CPU prolongée, mais peuvent cacher des pointes.

## 7. Ce qu'un GPU plus récent changerait (raisonnement, non déployé)

- **bfloat16** étend la plage numérique à taille égale avec FP16. **FP8** peut réduire l'espace mémoire si le modèle et le moteur prennent en charge ce format.
- **FlashAttention ou FlashInfer** pourraient accélérer le prefill long. Vérifier le backend réellement sélectionné et mesurer l'effet sur la latence.
- **MIG** (A100/H100 et autres) : partage avec isolation matérielle.
- **Plus de bande passante** : decode plus rapide (le T4 a 300 à 320 Go/s selon les documents NVIDIA ; les générations suivantes ont plusieurs fois plus).
Ces effets restent à mesurer sur le modèle et la charge visés.
