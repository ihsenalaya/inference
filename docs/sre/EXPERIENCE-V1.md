# Expérience V1 - le prefill long est-il lent à cause de la version de vLLM ?

**En une phrase.** Sur le T4, lire un long prompt (le prefill) est très lent ; on soupçonne que la version actuelle de vLLM a perdu un noyau d'attention rapide, et cette expérience le vérifie en changeant **uniquement** la version de vLLM.

<!-- mots: prefill, attention, ttft, rag, bruit de mesure, cold start -->
> **Mots à connaître**
> - **Prefill** : Première phase : le modèle lit tout le prompt d'un coup. Plus le prompt est long, plus c'est long.
> - **Attention** : Le calcul qui relie chaque token aux précédents. Il existe plusieurs implémentations (« backends ») ; sur T4 vLLM utilise **Triton** (`TRITON_ATTN`).
> - **TTFT** : *Time To First Token* : attente avant le premier token de la réponse. C'est ce que l'utilisateur ressent en premier.
> - **RAG** : Question accompagnée de longs documents retrouvés par ailleurs : prompt très long, réponse courte.
> - **Bruit de mesure / CV** : Variation d'un run à l'autre. CV = écart-type / moyenne. Un écart plus petit que le bruit n'est pas un gain.
> - **Cold start** : Délai entre « on demande un GPU / un pod » et « il répond ». Ici : **721 s** pour un nœud GPU, **~3,5 min** pour changer de modèle (observé).
> - Tous les mots : [glossaire](GLOSSAIRE.md).
<!-- /mots -->

État : **préparée, non exécutée** (aucun cluster n'existe ; le scénario est vérifié par `helm template`). Écrite le 23/12/2026.

## 1. Le soupçon, avec ses preuves

| Fait | Source |
|---|---|
| Sur notre 7B, un long prompt (2 000 à 3 500 tokens) donne un TTFT p50 de **4,6 s** et p95 de **13,2 s** à seulement 0,1 req/s ; la classe RAG rate son SLO (88,3 % de requêtes bonnes pour 95 % visés) | [SLO.md](SLO.md) §2.2 (observé) |
| Un seul long prefill multiplie par dix le temps par token des autres requêtes (TPOT 0,020 s -> 0,20 s) | [SEANCES.md](SEANCES.md) (observé) |
| Dans les logs de vLLM v0.32.0, le backend d'attention est `TRITON_ATTN` | [ETAT-DES-LIEUX.md](ETAT-DES-LIEUX.md) §1 (observé) |
| Régression signalée : FlashInfer n'est plus disponible sur les GPU Turing (SM75, dont le T4) **à partir de vLLM v0.24.0** ; la v0.23.0 fonctionnait | issue vllm-project/vllm#47549 (doc, relevée le 23/12/2026) |
| Le correctif (PR #55380) est **toujours ouvert** (dernière activité le 20/12/2026), il n'est dans aucune version publiée (la dernière est v0.35.0, du 08/12/2026) ; les mesures de la PR viennent d'une RTX 2080 Ti, pas d'un T4 | `gh api` (doc) |

Ce qui n'est **pas** établi : que FlashInfer soit plus rapide que Triton sur un T4 pour notre 7B AWQ, ni que le goulot du prefill soit l'attention plutôt que les noyaux AWQ. L'expérience sert à le savoir.

## 2. Ce qu'on compare

| | A (référence) | B (essai) |
|---|---|---|
| Scénario | `baseline-7b` ; le chart plafonne les réplicas au nombre de nœuds GPU, donc **1 réplica** avec 1 nœud | `attn-v0-23` ([fichier](../../gitops/scenarios/attn-v0-23.yaml)) |
| Image vLLM | v0.32.0 (`sha256:befccf0e...`) | v0.23.0 (`sha256:6d8429e3...`) |
| Modèle, `max-model-len`, mémoire GPU, cache de préfixes | identiques | identiques |

Une seule variable change. Les deux sont mesurés **dans la même séance, sur le même nœud**, car comparer à des mesures d'un autre jour mélangerait la version de vLLM et l'état du cluster (l'état des lieux a déjà un écart non élucidé de ce type).

## 3. Protocole

1. `./lab.sh preflight && ./lab.sh up` (démarrage à froid : ~19 min avec le pré-tirage, [module 6](../formation/06-demarrage-a-froid.md)). Le scénario actif doit être `baseline-7b` avec 1 nœud GPU.
2. **A.** Pour `i` de 1 à 3 : `RAG_RATE=0.1 DURATION=600 WARMUP=60 TAG=v32-r$i tests/classes.sh rag`. Relever dans le journal du pod le backend d'attention choisi (`kubectl -n inference logs <pod vllm> | grep -i attention`).
3. Relever aussi `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE` et `SM_ACTIVE` pendant le run (dashboard 07), pour dire si le GPU calcule mieux et pas seulement plus vite.
4. `./lab.sh scenario attn-v0-23` ; attendre le pod Ready (compter ~3-4 min de plus : l'image de la v0.23.0 n'est pas pré-tirée). Vérifier que le backend annoncé dans les logs a changé (sinon l'expérience ne teste rien : s'arrêter et le noter).
5. **B.** Les mêmes 3 runs, `TAG=v23-r$i`.
6. **Contrôle de qualité** : 10 prompts fixes à température 0 sur A puis B (`lab.sh` smoke ou `curl`), comparer les réponses. Des réponses différentes ne sont pas forcément fausses (arrondis), mais il faut les lire.
7. **Collecter avant de détruire** : `tests/run_window.py` et `tests/goodput.py` sur chaque run, instantané des métriques (`lab.sh snapshot-metrics`), journaux vLLM des deux versions. Puis `./lab.sh down --yes`.

Coût estimé : ~1 h 30 de mesures + ~25 min de démarrage ≈ 2 h de T4 + système, soit **≈ 1,5 $** (0,708 $/h, estimation).

## 4. Règle de décision (écrite avant de mesurer)

Le bruit mesuré sur le 7B limite ce qu'on peut affirmer ([module 1](../formation/01-mesurer-sans-se-tromper.md)) : TTFT p50 CV 10,5 %, p95 CV 29 %.

| Résultat sur 3 répétitions | Conclusion |
|---|---|
| TTFT p50 de B plus bas d'au moins **20 %** que A, et p95 d'au moins **50 %** | **Gain déclaré.** Piste suivante : construire une image à partir de la PR #55380 (accord requis pour un fork) ou attendre sa publication |
| Entre les deux seuils | **Pas de conclusion** : noter l'écart, ne pas le présenter comme un gain |
| Pas de différence, ou backend identique dans les logs | **Hypothèse non confirmée** : le goulot est ailleurs (noyaux AWQ, chunked prefill, `--max-num-batched-tokens`) ; passer à V3/V4 |

## 5. Risques connus

- v0.23.0 est plus ancienne de neuf versions : un argument de ligne de commande ou un nom de métrique peut avoir changé. Si le pod refuse de démarrer ou si un dashboard se vide, c'est une **découverte**, à consigner (les noms `vllm:*` utilisés par les règles du lab sont à revérifier).
- L'image est plus lourde à tirer que celle du pré-tirage ; le délai de démarrage de B n'est **pas** comparable à celui de A.
- `--enable-mfu-metrics` n'existe pas forcément en v0.23.0 : il n'est volontairement pas dans ce scénario.
- Un seul modèle (7B AWQ) et une seule forme de charge (prompts de 2 000 à 3 500 tokens) : la conclusion ne vaut que pour eux.
