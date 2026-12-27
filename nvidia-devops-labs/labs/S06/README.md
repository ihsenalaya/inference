# S06 · Les deux T4 calculent. Pourquoi leur somme échoue-t-elle ?

[Retour au cours](../../README.md) · [Suivre les deux rangs](../../cas-aks.html#nccl) · [Q8](../../PARCOURS.md) · [Vocabulaire](vocab.csv) · [Suite](../S07/README.md)

Le 27 décembre à 19 h 33 UTC, sur AKS, une T4 calcule **8** et l’autre **15**. Pourtant, aucune des deux ne reçoit **23**. Sur la seconde machine, un message réseau indique `got 0 bytes`. Faut-il acheter un réseau plus rapide ?

Cette panne a été provoquée volontairement sur deux Pods temporaires. Lis d’abord ce qui devait se passer, puis les deux journaux côte à côte. Tu peux aussi [commencer par l’enquête sans aide](../S01/preuves.md).

## 1. Deux cartes, deux façons de travailler

Le matin, [chaque copie de Qwen](../../../results/2026-12-27-aks-t4/README.md) pouvait traiter seule une question. Le routeur choisissait une destination pour la requête. Dans ce cas, ajouter une copie permet de servir d’autres demandes en parallèle.

Le soir, les copies de Qwen sont suspendues. Deux programmes PyTorch doivent maintenant produire **un résultat commun**. Chaque programme porte un numéro appelé **rang**. La carte porte aussi un numéro, mais local à son programme. Les rangs 0 et 1 voient chacun leur propre `cuda:0` sur deux machines différentes.

```mermaid
flowchart TD
  A["Pod A · rang 0"] --> B["CUDA sur T4 A · 2 × 4 = 8"]
  C["Pod B · rang 1"] --> D["CUDA sur T4 B · 3 × 5 = 15"]
  B --> E["NCCL AllReduce SUM · 8 + 15"]
  D --> E
  E --> F["Rang 0 reçoit 23"]
  E --> G["Rang 1 reçoit 23"]
```

**CUDA** permet au programme de lancer le calcul sur sa carte. **NCCL** est la bibliothèque NVIDIA qui coordonne les échanges entre GPU. **AllReduce** est une opération collective. La partie *Reduce* combine les contributions, ici par addition. La partie *All* rend le résultat à chaque participant. Le bloc central du dessin représente l’opération logique. Il n’y a pas de troisième serveur qui additionne les valeurs.

Pour deux tableaux, on additionne les valeurs de même position. Par exemple, `[2, 4]` et `[3, 5]` donneraient `[5, 9]` sur les deux cartes. En [entraînement distribué](../../../labs/03-distributed/README.md), cette opération sert à combiner les corrections calculées sur des exemples différents. Les deux programmes doivent appeler les mêmes opérations dans le même ordre.

## 2. Pourquoi un seul défaut produit deux messages

Avant d’échanger les nombres, les participants doivent former leur groupe. C’est le **rendez-vous**. PyTorch utilise ici un service de coordination appelé **TCPStore** pour partager des informations, notamment l’identifiant du groupe NCCL. Une **interface réseau** est le point de connexion que le programme choisit pour communiquer, par exemple `eth0` dans le Pod.

La [sonde PyTorch](torch_pair.py) lance trois processus successifs par rang. Elle impose le transport *Socket* pour toute l’expérience. Au milieu, elle donne aux deux processus un nom d’interface inexistant via `NCCL_SOCKET_IFNAME`. Elle ne change aucune carte réseau de la VM.

| Phase | Côté rang 0 | Côté rang 1 | Dernière étape confirmée des deux côtés |
|---|---|---|---|
| Témoin, configuration habituelle du lab | 8 puis 23 | 15 puis 23 | Somme reçue |
| Défaut volontaire | 8 puis `no socket interface` | 15 puis `ncclUniqueId` et `got 0 bytes` | Calcul local terminé |
| Retour, sélection forcée retirée | 8 puis 23 | 15 puis 23 | Somme reçue à nouveau |

Si les données locales sont absentes, lis le [rapport de la paire](../../mesures/S06/20261227T193310Z-b6fb81050a81/rapport.md) et le tableau ci-dessus. Dans la copie locale de la séance, les événements des deux rangs figurent dans `mesures/S06/20261227T193310Z-b6fb81050a81/gpu.json`, lignes `kind=status`. Ce fichier brut reste hors Git. Regarde `local` pour le calcul sur place et `output` pour la somme. Dans le cas `defaut`, `ok=true` signifie que la sonde a reconnu la panne prévue. Le code de sortie de l’enfant vaut 1 et `output` vaut `null`.

```mermaid
sequenceDiagram
  participant A as Rang 0
  participant B as Rang 1
  A->>A: Calcul local terminé, 8
  B->>B: Calcul local terminé, 15
  B->>A: Attend les informations du groupe
  A->>A: Aucune interface ne correspond
  A--xB: Connexion interrompue
  B->>B: Lecture de zéro octet
```

Le dessin résume le mécanisme probable à partir des deux journaux. Le rang 0 ne trouve aucune interface admissible. Le rang 1 attend un identifiant et voit la connexion se fermer. La lecture de zéro octet décrit la conséquence côté attente. Elle ne mesure pas un débit de zéro Go/s pendant une copie.

**Décision.** Les deux multiplications réussissent, le groupe échoue pendant sa formation, puis la somme revient sur les deux machines après retrait de la contrainte. Nous pouvons incriminer ce réglage dans l’expérience. Dans un incident inconnu, la disparition d’un Pod pourrait aussi couper la connexion. Il faudrait rapprocher la première erreur des deux rangs des événements Kubernetes et des redémarrages avant de modifier le réseau.

Un [premier essai](../../mesures/S06/20261227T193037Z-1a9a3cdf345d/rapport.md) avait laissé le message du rang 1 sans classification. Le lecteur ne reconnaissait pas encore cette fermeture. Les essais suivants ont conservé les deux signaux. C’est pourquoi lire le texte d’erreur reste utile même si un outil résume l’essai par « échec ».

## 3. La somme revient. Le réseau est-il devenu plus rapide ?

Une fois la somme de deux nombres vérifiée, la sonde recommence avec des tableaux. Chaque case vaut 1 sur A et 2 sur B. Chaque case du résultat doit donc valoir 3 sur chaque carte. On mesure seulement les phases où le groupe fonctionne.

| Volume par carte | [Premier essai validé](../../mesures/S06/20261227T193310Z-b6fb81050a81/rapport.md), témoin → retour | [Troisième essai validé](../../mesures/S06/20261227T193426Z-2c647b0068e7/rapport.md), témoin → retour |
|---|---:|---:|
| 8 Kio | 0,465 → 0,520 ms | 0,516 → 0,566 ms |
| 1 Mio | 3,802 → 2,556 ms | 2,687 → 4,406 ms |
| 16 Mio | 35,379 → 34,777 ms | 33,854 → 36,703 ms |

**Comment lire une case.** Trois tours de chauffe sont écartés. À chacun des quinze tours suivants, on retient la durée la plus longue des deux rangs. On trie ces quinze durées et on garde la huitième, la médiane. Le programme attend la fin effective du travail CUDA avant d’arrêter le chronomètre. Sinon on risquerait de mesurer seulement l’envoi de la commande.

À 1 Mio, le premier essai gagne environ 1,246 ms, le [deuxième](../../mesures/S06/20261227T193349Z-47b8f3b519f5/rapport.md) reste proche de 2,56 ms et le troisième perd 1,719 ms. **Le fonctionnement est rétabli. Un gain de vitesse durable reste à démontrer.** Les processus, les ports et la charge ambiante peuvent varier entre les groupes.

Le débit et le délai peuvent monter ensemble. Au premier témoin, passer de 1 à 16 Mio multiplie le volume par 16 et la durée par environ 9,3. On attend plus longtemps mais on transmet davantage de données utiles par seconde. Le débit logique monte de 0,276 à 0,474 Go/s. Il s’agit du volume du tableau divisé par la durée, sans compter le détail des échanges physiques.

<details>
<summary>Pour aller plus loin · du GPU à la carte réseau</summary>

Un chemin possible passe par le bus PCIe qui relie la carte au serveur, la mémoire hôte puis la carte réseau, aussi appelée NIC. Sur une machine NUMA, le temps d’accès à la mémoire dépend du processeur qui l’utilise. RDMA permet des accès directs à des zones mémoire enregistrées. GPUDirect RDMA étend ce principe à la mémoire GPU. Ici on a observé `NET/Socket` sur `eth0` avec PyTorch et NCCL 2.29.7. La topologie physique reste inconnue. Aucun essai RDMA, aucune mesure du débit du chat et aucune exécution du binaire `nccl-tests` dans cette campagne.

</details>

## 4. Enquête locale, sans Azure

[Plan](plan.md) · Python 3.10+.

Depuis `nvidia-devops-labs/`, commence par les [observations Azure](../S01/preuves.md). Masque l’un des rangs puis explique quelle conclusion devient impossible. Pour comparer à une autre panne, où un participant cesse d’envoyer ses données sur une maquette CPU, utilise les commandes suivantes.

```bash
python lab.py plan --lab S06
python lab.py run --lab S06
python lab.py report --lab S06
```

- **Archive réelle.** [Extrait des deux T4](aks-allreduce-20261227.json) du 27 décembre 2026. Numéro du rang dans `rank`, taille par GPU en octets dans `block_B`, temps individuels en ns dans `ns`. Le pilote de la campagne initiale attendait la fin CUDA avant et après le calcul. Cherche les deux résultats et la trace du chemin de données. Le test d’origine utilisait PyTorch.
- **Nouvelle maquette CPU.** Dans `brut.json`, filtre `orig=maquette_CPU`. Les deux extrémités de communication sont sur ton poste. Relève `cas`, `statut`, `attente_ns` et `total`. Le tour 0 sert à chauffer. Quels échecs sont attendus ? Quel champ montre la reprise ?
- **Code.** Complète [exercice.py](exercice.py), puis exécute `python labs/S06/exercice.py`. Recalcule une ligne du rapport à la main. Que se passe-t-il si le rang le plus lent change à chaque tour ?

**Bonne pratique.** Synchroniser les cartes rend une durée de calcul interprétable. Cette synchronisation ajoute du travail et peut masquer le recouvrement entre communication et calcul. Comparer ensuite les pas complets en conditions normales. Se contenter du temps de lancement CPU donne une durée trompeuse.

<details>
<summary>Extension opérateur · rejouer sur une paire de T4 déjà autorisée</summary>

### Trois façons de travailler sur les deux cartes

| Parcours | Condition | Ce que tu vérifies |
|---|---|---|
| Relecture locale ci-dessus | Poste avec Python | Les traces archivées et une panne de participation reproduite sur CPU. |
| [Campagne PyTorch](plan_paire.md) | Deux T4 de lab et une allocation expressément autorisée | La somme, le transport Socket, la sélection d’une interface absente et le retour au témoin. |
| Binaire nccl-tests ci-dessous | Deux conteneurs dédiés déjà équipés du binaire | Le fonctionnement du banc de mesure NVIDIA indépendant de PyTorch. |

La [sonde PyTorch](torch_pair.py) tourne dans les Pods de la [campagne dédiée](campagne_paire.py). Chaque phase s’exécute dans son propre processus. Le script n’altère aucune interface réseau. Si le formateur te fournit deux fichiers de lignes OBS expurgées, tu peux les analyser sur le poste, sans nouveau déploiement.

```bash
python labs/S06/paire.py rang0.log rang1.log
```

Le [lecteur](paire.py) exige les deux rangs. Compare les événements `local`, `status`, `measurement` et `finish` de chaque côté. Lis les erreurs avant de conclure. Les durées de calcul `ns` excluent `warmup_ns`. La durée `elapsed_s` inclut, elle, le démarrage du processus. Note si le premier groupe et le groupe rétabli ont fonctionné sur la même interface. Sur un essai incomplet, conserve les traces et marque les résultats manquants.

### Rejouer le test PyTorch sur une paire isolée

Procédure pour un opérateur ayant reçu l’accord pour deux Pods dans le même namespace de formation. Sur le poste, suivre [les contrôles de cible de S01](../S01/materiel.md). Vérifier que les deux nœuds sont distincts et libres, le client Python Kubernetes disponible, les deux images identiques, les communications privées entre ces deux Pods permises et la durée autorisée suffisante. Les ports de rendez-vous 29500 à 29502 sont internes au test. Aucun Service, changement de règle ou privilège hôte. Définir CTX, NS, NS_UID, les deux noms NODE_A et NODE_B et leurs UID_A et UID_B à partir des valeurs vérifiées.

```bash
python labs/S06/campagne_paire.py --context "$CTX" --namespace "$NS" --ns-uid "$NS_UID" \
  --nodes "$NODE_A" "$NODE_B" --uids "$UID_A" "$UID_B" \
  --autorisation "$CTX/$NS/$NODE_A/$NODE_B"
```

Le poste relève les deux journaux, conserve seulement les événements OBS et vérifie chaque retrait avec la précondition UID. La durée maximale de vie active de chaque Pod est de six minutes. Vérifier les deux champs `retrait` dans `etat.json` et les deux codes de sortie. Si un rang a échoué, garder `gpu.json` et `meta.json`. Ne pas reprendre tant que l’identité et le retrait des deux objets ne sont pas établis. Cette opération ne désalloue pas les VM.

### Extension nccl-tests sur deux T4

Le [lanceur](t4.py) fonctionne **dans deux conteneurs Linux de lab déjà réservés et autorisés**, sur deux hôtes différents, avec un CPU et une T4 dédiée par conteneur, une limite de mémoire hôte et la même image. Nécessite `nvidia-smi` et une version de [nccl-tests sans MPI](https://github.com/NVIDIA/nccl-tests) qui accepte `NCCL_TESTS_COMM_NRANKS`, installée sous `/opt/nccl-tests/build/`. Demande à l’opérateur la version du binaire, les deux noms de conteneur, l’IPv4 privée du premier, les interfaces et un port libre autorisés. Vérifie le contrat réseau avant tout essai. Ne crée aucune règle. Le script ne réserve ni GPU ni budget.

Dans chaque terminal autorisé, `hostname` doit correspondre à la cible convenue. `ip -br addr` donne l’interface et le préfixe, `nvidia-smi topo -m` la topologie visible par la VM. Ne conserve pas d’adresse dans tes notes. Définis `HOTE`, `IP0`, `PORT`, `RANG` (0 ou 1) et `NIC` selon l’inventaire. Depuis la copie du sous-projet, lance les deux commandes correspondantes presque simultanément sur A et B. La commande ci-dessous est identique sur les deux terminaux, les valeurs locales changent.

```bash
python labs/S06/t4.py --approved-host "$HOTE" --leader "$IP0" --port "$PORT" --rank "$RANG" --nic "$NIC"
```

Exécute trois témoins en changeant le port commun à chaque essai. Un appel dure au plus 75 s de test et 5 s d’inventaire. Conserve chaque sortie JSON expurgée séparément avec l’heure UTC, le numéro du tour et le code retour. Contrôle `two_ranks`, `network_socket` et les colonnes `#wrong`. Dans `rows`, taille en octets, temps en µs et débits en Go/s. Ces lignes agrègent 15 tours après trois échauffements. Compare toujours la même colonne, par exemple hors place. Toute preuve manquante suspend le verdict.

Seulement après un témoin sain, rejoue une fois avec `--fault` ajouté sur les deux terminaux puis une fois sans cette option. Le défaut cible une interface inexistante dans les deux processus enfants. Documente la différence entre un avertissement précis et une simple expiration. Ce test force le transport Socket. Aucune conclusion RDMA. Cinq lancements représentent au plus 400 s de processus par hôte, hors attente de l’opérateur.

**Nettoyage.** Les sockets locales sont fermées à chaque tour. Le lanceur borne ses processus et ne modifie aucun objet Kubernetes. Vérifie que le processus de test a quitté chaque conteneur et que la mémoire revient à son niveau initial. En cas d’écart, conserve les traces et alerte le propriétaire de l’allocation avant toute action.

</details>

## 5. Diagnostic inédit et présentation

Données fictives. Les deux rangs finissent le pas 41. Le rang 0 entre en AllReduce au pas 42. Le dernier événement du rang 1 commence une lecture. Les compteurs de la carte réseau restent plats. Quelle preuve manque ? Écris le premier contrôle, un test de correction, puis une procédure de cinq lignes. Défends en anglais une solution immédiate, une correction durable et une prévention. Que changes-tu à 100 et à 1 000 GPU pour identifier le premier rang en retard sans multiplier les journaux ?

**Rappels.** J+1, pourquoi le rang qui attend peut-il être sain ? J+7, quelle preuve sépare découverte et transfert ? J+21, pourquoi le débit logique peut-il monter avec la latence ?

[Dates](../../PROGRESSION.md) · [AllReduce dans NCCL 2.29.7](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2297/user-guide/docs/usage/collectives.html) · [Configuration 2.29.7](https://docs.nvidia.com/deeplearning/nccl/archives/nccl_2297/user-guide/docs/env.html) · [Diagnostic réseau NVIDIA](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting/networking_troubleshooting.html) · [Réseau et RDMA du dépôt](../../../labs/04-rdma/README.md).
