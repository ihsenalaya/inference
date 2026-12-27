# 03 - Lire les tableaux de bord du GPU

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Glossaire](../sre/GLOSSAIRE.md)

Le 17 novembre 2026 à 16 h 26 UTC, le GPU travaille à **100 %** et limite sa puissance. Faut-il intervenir ? Vous allez retrouver les mesures qui permettent de répondre, **sans ouvrir Grafana ni démarrer de machine**.

Un **tableau de bord** (*dashboard*) rassemble des graphiques et des chiffres appelés **panneaux**. Dans le lab, **DCGM** mesure le GPU, **Prometheus** conserve les mesures au fil du temps et **Grafana** les affiche. Une suite de valeurs datées pour le même signal s’appelle une **série**.

## 1. Quel tableau de bord ouvrir ?

Pour commencer, retenez deux numéros. Le **07** sert à vérifier la santé du GPU. Le **08** aide à comprendre ce qui limite le service, ce qu’on appelle un **goulot d’étranglement**. Un GPU peut fonctionner correctement pendant que les utilisateurs attendent.

| Votre question | Tableau à ouvrir |
|---|---|
| Le service ralentit-il pour les utilisateurs ? | **00** · Cockpit d’optimisation |
| Où passe le temps d’une requête ? | **01** · Anatomie d’une requête |
| Quelle valeur brute le GPU a-t-il publiée ? | **02** · GPU en profondeur |
| Quelle capacité paie-t-on ? | **03** · Capacité et coût |
| Qu’est-ce qui a changé entre deux essais ? | **04** · Comparaison de runs |
| Une erreur apparaît-elle dans les journaux ? | **05** · Logs |
| Les délais visés sont-ils tenus pour chaque usage ? | **06** · SLO par classe de charge |
| Le GPU est-il visible ? Chauffe-t-il ? A-t-il signalé une erreur ? | **07** · Santé du GPU |
| Où les requêtes attendent-elles ? Que consomme le GPU ? | **08** · Efficacité et goulot du GPU |

<details>
<summary>Si le lab est déjà en marche, retrouver ces panneaux dans Grafana</summary>

1. Vérifiez le cluster sélectionné selon le [guide d’exploitation](../RUNBOOK.md#préparation). Depuis la racine du dépôt, `./lab.sh ui` ouvre les accès locaux et affiche les identifiants. Gardez ce terminal ouvert et ces informations privées.
2. Ouvrez Grafana sur `http://127.0.0.1:3000` et cherchez `07 - Santé du GPU` ou `08 - Efficacité et goulot du GPU` dans le dossier **Lab**.
3. Choisissez la période de votre essai et gardez-la pour les deux tableaux. Par défaut, ils montrent la dernière heure dans le fuseau du navigateur et s’actualisent toutes les 30 s. Dans les archives, le `Z` en fin d’heure indique UTC.
4. Si plusieurs machines participent, relevez le nom du nœud (`hostname`) et le numéro de carte (`gpu`). Deux nœuds peuvent chacun avoir un GPU 0. Fermez les accès locaux avec `Ctrl+C` après la lecture. Le cluster continue à tourner.

Sur le simulateur local sans GPU, les mesures DCGM sont absentes. Pour retrouver les chiffres de novembre, utilisez les fichiers liés ci-dessous.

</details>

## 2. Dashboard 07 - Santé du GPU

### Vérifiez d’abord que les mesures arrivent

Commencez par la dernière ligne, **Services GPU dans Kubernetes**. Kubernetes répartit les applications sur les machines du cluster, appelées **nœuds**.

1. Dans **Mesures GPU présentes**, cherchez `up = 1` pour chaque cible DCGM. Cela indique que Prometheus a pu la lire. À `0`, la collecte a échoué. Si toute la courbe manque, [vérifiez les cibles attendues](../runbooks/LabScrapeTargetMissing.md).
2. Vérifiez qu’une température récente est visible pour chaque GPU. Dans la première ligne, comparez **GPU vus par DCGM** (cartes distinctes avec une température) et **GPU annoncés par Kubernetes** (nombre que Kubernetes peut attribuer). Les deux chiffres sont affichés en bleu. Si le lab attend deux T4 et que les deux tuiles affichent 1, [cherchez la carte manquante](../runbooks/LabGPUInventoryIncomplete.md).
3. Regardez les courbes autour de l’incident. Les panneaux qui affichent un seul chiffre, appelés **tuiles**, retiennent la dernière valeur disponible sur la période. Les tuiles **Code XID maximal**, **Erreurs ECC doubles** et **Bridage matériel / thermique** affichent même `0` si la série manque.

Un **XID** est un code d’erreur NVIDIA. **ECC** désigne la protection de la mémoire contre les erreurs. Une erreur double non corrigée impose de [suivre la fiche ECC](../runbooks/LabGPUEccUncorrectable.md). Pour un code XID, retrouvez la machine et l’heure dans le [journal du nœud](../runbooks/LabGPUXidError.md). Sur plusieurs GPU, la tuile XID donne le plus grand code disponible. Pour connaître l’ordre des événements, il faut le journal.

### Essai guidé · Le GPU chauffe-t-il trop ?

Ouvrez la [série du 17 novembre](../../results/session-gpu-2026-11-17/prometheus/series-gpu.csv) et cherchez `2026-11-17T16:26:00Z`, ligne 826 en comptant l’en-tête. Les valeurs utiles sont reproduites ici.

| Panneau ou signal | Colonne du fichier | Valeur |
|---|---|---:|
| Occupation du GPU (tableau 02) | `gpu_util` | 100 % |
| Température et limite | `temp_c` | 65 °C |
| Puissance et limite | `power_w` | 68,695 W |
| Bridage décodé · plafond logiciel | `lab_sw_power_cap` | 1 |
| Bridage décodé · matériel ou thermique | `lab_hw_slowdown` | 0 |

La **marge thermique** indique combien de degrés séparent le GPU de sa limite de fonctionnement, ici 85 °C. Le **bridage** désigne une réduction de la fréquence de travail du GPU. Une courbe à `1` indique que la raison correspondante est active.

**À vous.** Quelle marge reste-t-il ? Quelle raison de bridage voyez-vous ? Faut-il demander le remplacement du GPU ?

<details>
<summary>Vérifier le calcul et la décision</summary>

Il reste **85 − 65 = 20 °C**. Vous pouvez vérifier la colonne `lab_thermal_headroom_c`. Le GPU adapte sa fréquence au plafond logiciel de puissance. Le signal matériel ou thermique vaut zéro à cet instant. Rien dans ces chiffres ne justifie de remplacer le GPU.

Vérifiez les minutes voisines et les erreurs. Pour savoir si les utilisateurs attendent, passez au tableau 08. Une occupation de 100 % signifie seulement qu’au moins un calcul était actif pendant toute la période mesurée.

</details>

<details>
<summary>Plan des 18 panneaux du 07 et seuils d’alerte</summary>

```text
07 · Santé du GPU
├─ Vue rapide       GPU vus · GPU annoncés · XID · ECC doubles · bridage · marge
├─ Thermique        Température · puissance · marges en W et °C
├─ Horloges         Calcul et mémoire · rapport au maximum · causes · durées
├─ Erreurs          ECC · pages mémoire retirées · XID et rejeux PCIe
└─ Services         Composants prêts / souhaités · cibles DCGM
```

Une **alerte** dépend d’une condition et souvent de sa durée. Les couleurs de Grafana suivent leurs propres seuils. La marge est verte dès 8 °C, orange entre 3 °C inclus et 8 °C exclus et rouge sous 3 °C. **À 4 °C de marge pendant 5 min, la tuile reste orange et l’alerte se déclenche.**

| À surveiller | Condition par défaut et fiche associée |
|---|---|
| Effectifs DCGM et Kubernetes | [Écart pendant 10 min](../runbooks/LabGPUMissing.md) ou [deux inventaires égaux mais incomplets](../runbooks/LabGPUInventoryIncomplete.md). Vérifiez aussi les nombres prêts et souhaités pour le pilote, le composant d’attribution et l’exporteur de mesures. |
| Température | [Marge sous 5 °C pendant 5 min](../runbooks/LabGPUThermalMarginLow.md) ou [température au-dessus de 85 °C pendant 5 min](../runbooks/LabGPUTemperatureHigh.md). |
| Fréquence, aussi appelée horloge | [Ralentissement matériel ou thermique pendant 5 min](../runbooks/LabGPUThrottling.md). Le plafond logiciel seul (`0x4`) est exclu. |
| XID et erreurs mémoire | [XID positif pendant 1 min](../runbooks/LabGPUXidError.md). [ECC double depuis le chargement du pilote](../runbooks/LabGPUEccUncorrectable.md) dès détection. Comparez au cumul sur la vie du GPU. |
| Zones mémoire et liaison avec le nœud | [Retrait de pages en attente pendant 5 min](../runbooks/LabGPUPageRetirementPending.md). [Hausse des retransmissions sur la liaison PCIe en 10 min](../runbooks/LabGPUPcieReplays.md). |

Le rapport d’horloge compare la fréquence des unités de calcul à **1 590 MHz**. Au repos, le lab a relevé **585 MHz**. Le panneau **Puissance et limite** affiche le plafond appliqué par le pilote. Le calcul de marge conserve le repère de **70 W**. Avec une limite appliquée de 65 W et une puissance mesurée de 64 W, la marge affichée vaut donc 6 W, alors qu’il reste 1 W avant le plafond appliqué. Utilisez **Bridage décodé** pour reconnaître le plafond logiciel ([essai S5](07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge)).

</details>

## 3. Dashboard 08 - Efficacité et goulot du GPU

Commencez par la ligne **Saturation**. Il y a saturation quand le service ne parvient plus à absorber le travail au rythme où il arrive.

Reprenez la ligne de **16 h 26 UTC**. Le moteur qui exécute le modèle, **vLLM**, a déjà admis quatre requêtes (`vllm_running = 4`). Aucune n’attend son tour (`vllm_waiting = 0`). Le **cache KV**, la mémoire qui garde le contexte des requêtes, est occupé à environ **0,72 %** (`vllm_kv_usage ≈ 0,00717`).

**Conclusion pour cet instant.** Le GPU est occupé et traite quatre requêtes sans file visible dans vLLM. Pour juger la durée d’attente, examinez toute la période et le délai mesuré par le client.

| Regardez dans cet ordre | Ce que vous cherchez |
|---|---|
| **File d’attente et batch** | Un *batch* est un groupe de requêtes traitées ensemble. Comparez les courbes « en cours » et « en attente ». La file grossit-elle durablement ? |
| **Cache KV et préemptions** | Une *préemption* interrompt une requête déjà admise pour libérer de la place. Sur ce panneau, `0,9` de KV signifie 90 % d’occupation. L’autre courbe compte des préemptions par seconde. |
| **Part du temps de requête passée en prefill** | Le *prefill* est la lecture du texte d’entrée. Le *décodage* produit la réponse morceau par morceau, ou *token* par *token*. Le panneau divise le temps de lecture par la somme des deux phases, hors attente. |
| **Utilisation** | Les unités de calcul (SM) sont-elles actives ? La mémoire (DRAM) travaille-t-elle souvent ? La mémoire réservée (VRAM) peut être élevée dès le démarrage de vLLM, même avec un cache KV presque vide. |

Revenez au **01** pour voir si le temps augmente dans la file, la lecture ou la génération. Une file qui reste [au-dessus de 4 requêtes pendant 5 min](../runbooks/LabRequestsWaiting.md) déclenche une alerte dans le lab. Cela renseigne sur la longueur de la file. Chaque requête peut attendre beaucoup moins de cinq minutes.

<details>
<summary>Plan des 18 panneaux du 08 et lecture de l’énergie, du coût et des estimations</summary>

```text
08 · Efficacité et goulot du GPU
├─ Utilisation      Calcul · activité mémoire relative · VRAM utilisée
├─ Saturation       File et batch · cache KV et préemptions · part du prefill
├─ Estimations      MFU · MBU · comparaison MBU et activité DRAM relative
├─ Énergie et coût  Débit · puissance · tokens/J et kWh par million · J/requête
│                   Coût par million et coût d’inactivité · allocation et usage
└─ Comparaison      Température et puissance · écart thermique · J/token par pod
```

- **Calcul et mémoire.** `SM_ACTIVE` mesure l’activité des unités de calcul. `TENSOR` suit les unités spécialisées dans les calculs matriciels. La courbe mémoire du 08 affiche `DRAM_ACTIVE ÷ 0,8` en pourcentage. Le dénominateur est un maximum pratique. Un résultat de 77 % indique une forte activité des accès à la mémoire. Il ne chiffre pas les octets transférés.
- **Estimations.** Le scénario [`gpu-health`](../../gitops/scenarios/gpu-health.yaml) active les estimations de vLLM. MFU compare le calcul au maximum théorique et MBU compare les transferts mémoire à une bande passante de référence. Sur le 7B AWQ, [le MBU et un calcul simplifié divergent](07-resultats-seance.md#4-decode-pur-contre-prefill-pur). Vérifiez aussi le temps par morceau de texte généré (*token*) et le nombre de requêtes simultanées.
- **Énergie.** Pour mesurer le rendement, lisez `lab:tokens_per_joule` sur cinq minutes de charge stable. La règle compare la production de tokens et l’énergie consommée pendant les mêmes cinq minutes. Le débit affiché séparément est lissé sur une minute. L’estimation en joules par requête divise la puissance instantanée par le débit de succès sur cinq minutes.
- **Coût.** Séparez les dollars par million de tokens des dollars par heure d’inactivité. Le calcul du lab retient 0,526 $/h par nœud GPU, hors nœud système. Le panneau compte comme utilisés les GPU au-dessus de 5 % d’occupation. L’[alerte d’inactivité](../runbooks/LabGPUIdleCost.md) examine chaque GPU indépendamment de son allocation. La moyenne de `GPU_UTIL` sur 30 min doit rester sous 1 % pendant 30 min. Ces deux durées passent à 5 min dans `gpu-health`.
- **Deux GPU.** Comparez des charges semblables dans « Température et puissance par GPU ». Retrouvez l’horloge sur le **07**. Pour estimer les joules par token, le tableau rapproche la puissance et le débit par `namespace` et `pod`. La courbe peut disparaître si le débit est nul ou si une étiquette manque. [Vérifiez l’association entre pod et carte](ASTREINTE.md#suivre-une-carte-sur-deux-nœuds).

Les [formules et leurs limites](02-kpi.md) précisent les unités et les périodes utilisées.

</details>

## 4. Trois scénarios de lecture

| Situation | Première vérification | Suite |
|---|---|---|
| « Le chat répond lentement. » | Sur le 08, la file et le cache KV montent-ils ensemble ? | Comparez le 01 au délai du premier token côté client. Vérifiez le trajet de la requête si la file du moteur reste vide. |
| « Une alerte GPU vient de sonner. » | Sur le 07, identifiez le GPU et l’heure du premier changement. | Notez le signal brut et sa durée. Ouvrez la [fiche de l’alerte](../runbooks/) avant toute intervention. |
| « Le GPU coûte cher au repos. » | Sur le 08, comparez GPU alloués, utilisés et requêtes en cours. | Confirmez que personne n’effectue un test et évaluez le délai de reprise avant de proposer une [pause](../guide/06-cycle-de-vie-et-couts.md). |

## 5. Comment ces dashboards sont fabriqués (traçabilité)

Les définitions exactes des panneaux sont disponibles dans les fichiers du [07](../../gitops/observability/config/dashboards/Lab/lab-gpu-health.json) et du [08](../../gitops/observability/config/dashboards/Lab/lab-gpu-efficiency.json). Pour vérifier un calcul, cherchez le titre du panneau puis son expression (`expr`). Si elle commence par `lab:`, retrouvez la formule dans les [règles Prometheus](../../gitops/observability/config/templates/rules.yaml) et ses [valeurs de référence](../../gitops/observability/config/values.yaml).

<details>
<summary>Fabrication et limites des contrôles du 17 novembre 2026</summary>

Le [générateur](../../tests/gen_dashboards.py) produit les fichiers JSON. Le [modèle de déploiement](../../gitops/observability/config/templates/dashboards.yaml) les place dans des objets Kubernetes appelés *ConfigMaps*. Argo CD applique la configuration et Grafana charge les tableaux.

La [décision D-37](../DECISIONS.md) rapporte 158 requêtes PromQL contrôlées pour leur [syntaxe](../../tests/check_dashboard_promql.py), une [vérification des noms de champs](../../tests/check_dcgm_fields.py) et 18 [tests de règles](../../tests/promtool/lab_rules_test.yml). Le [contrôle des panneaux](../../tests/check_panels.py) sur quatre heures a trouvé des données dans les 36 panneaux du 07 et du 08. Une seule série, même une valeur de repli, suffit au contrôle. La présence de chaque mesure, son exactitude et le rendu visuel restent à vérifier séparément.

Sur tous les tableaux, 101 panneaux ont répondu et 9 sont restés vides sur le **06**. Celui-ci attend des requêtes identifiées par classe dans LiteLLM, la passerelle du lab. Les essais directs la contournent. Un essai via LiteLLM ne suffit pas à alimenter les quatre classes. Vérifiez [le chemin et l’alias de classe](../RUNBOOK.md#mesurer).

</details>

## 6. Exercice (à faire vous-même)

Le test **S4** compare une réponse longue à une question courte (*decode-only*) et une réponse très courte après un long texte (*prefill-only*). Voici les moyennes sur **270 s** dans les fichiers serveur.

| Essai | `dram`, activité de la mémoire | `gpu_util`, occupation du GPU |
|---|---:|---:|
| [Décodage dominant](../../results/2026-11-17-gpu-health-decode-only-direct-s4/server_window.json) | 0,6165 | 94,4 % |
| [Lecture dominante](../../results/2026-11-17-gpu-health-prefill-only-s4/server_window.json) | 0,0483 | 33,3 % |

La courbe mémoire du 08 rapporte l’activité à **0,8**. Quels pourcentages attendez-vous ? L’écart suffit-il à prouver que le décodage est limité par la mémoire ?

<details>
<summary>Voir le corrigé</summary>

- Décodage dominant · `0,6165 ÷ 0,8 × 100 ≈ 77 %`.
- Lecture dominante · `0,0483 ÷ 0,8 × 100 ≈ 6 %`.

La mémoire travaille plus souvent dans le premier essai. Le GPU y est aussi bien plus occupé. Le premier test vise directement vLLM à 0,3 requête/s et l’autre passe par LiteLLM à 0,1 requête/s. Ces moyennes comprennent les moments sans travail. Pour vérifier ce qui limite le décodage, gardez le même trajet et la même charge, puis étudiez le temps par token quand vous changez un seul paramètre.

</details>

**Étape suivante** · [Décider quoi vérifier avant de changer un réglage](04-diagnostic-et-optimisation.md).
