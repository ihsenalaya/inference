# Essai de remise en service du 27 décembre 2026

[Formation](../../docs/formation/aks-t4/README.md) · [Chronologie interactive](../../docs/formation/aks-t4/atelier.html) · [Mesures JSON](mesures.json) · [Calculs Python](../../labs/replay_t4.py)

**Résultat observé.** Les deux T4 ont réussi le calcul CUDA. Les deux réplicas de Qwen ont reçu chacun deux requêtes directes. Une cinquième requête a abouti via LiteLLM. L’arrêt du cluster a été contrôlé après l’essai. Il s’agit d’un test fonctionnel court.

## Chronologie UTC

Le départ correspond au relevé local immédiatement avant la commande de démarrage d’un AKS existant. Les conditions Kubernetes donnent les heures des transitions. Les horloges et les sondes ont leur propre précision. Les écarts à la seconde sont indicatifs.

| Étape | Nœud A · fin 000004 | Nœud B · fin 000005 | Source dans le JSON |
|---|---|---|---|
| Demande de démarrage | 09 h 13 min 23 s | 09 h 13 min 23 s | `start` |
| Nœud prêt | 09 h 17 min 02 s | 09 h 17 min 06 s | `cluster.nodes` |
| Pilote prêt | 09 h 22 min 43 s | 09 h 22 min 34 s | `timing`, conteneur du pilote |
| Fin du calcul CUDA, 50 000 éléments | 09 h 23 min 09 s | 09 h 23 min 17 s | `cuda` et `timing` |
| Device plugin prêt | 09 h 23 min 27 s | 09 h 23 min 32 s | `timing` |
| Placement du pod du modèle | 09 h 23 min 28 s | 09 h 23 min 35 s | `PodScheduled` |
| Démarrage du conteneur principal | 09 h 24 min 16 s | 09 h 24 min 23 s | `main_start` |
| Pod prêt | 09 h 26 min 38 s | 09 h 26 min 45 s | `Ready` |
| Temps du placement au pod prêt | 190 s | 190 s | Différence des deux événements |
| Premier relevé des contrôles finaux | 09 h 26 min 46 s | 09 h 26 min 46 s | `cluster.observed`, début de collecte |
| Dernière lecture Prometheus | 09 h 27 min 17 s | 09 h 27 min 17 s | `prom.observed`, début de collecte |

Le nœud système `Standard_D4as_v7` était prêt à 09 h 16 min 34 s. Les deux nœuds `Standard_NC4as_T4_v3` annonçaient chacun un GPU. Les trois utilisaient le kubelet v1.34.13. Les pilotes NVIDIA indiquaient 580.95.05 et 16 384 Mio par carte. Les 21 applications attendues par le contrôle du dépôt étaient synchronisées et saines à la fin.

Les deux pods du modèle étaient prêts **13 min 22 s après le départ**. Les 386 et 389 secondes entre nœud prêt et placement englobent plusieurs opérations en parallèle, dont l’installation du pilote, le préchargement de l’image et le démarrage du device plugin. Il serait incorrect d’attribuer toute cette durée à la compilation du pilote. Sur les deux nœuds, le serveur principal a ensuite mis 142 s à atteindre l’état prêt.

## Protocole et résultats

Le client a ouvert un tunnel local `kubectl port-forward` vers le port 8000 de chaque pod, puis vers le port 4000 du service LiteLLM. Deux appels successifs par pod ont été exécutés en parallèle entre les pods. Après ces quatre flux, le client en a ouvert un via LiteLLM. Le modèle direct était `Qwen/Qwen2.5-7B-Instruct-AWQ` et l’alias était `qwen-7b-awq`. Même question publique, température 0, limite de 96 tokens, texte reçu progressivement. Chaque flux a renvoyé du contenu, 63 tokens de sortie déclarés et un marqueur de fin `[DONE]`.

| Parcours | Délai du premier texte | Durée totale | Compteur direct |
|---|---:|---:|---|
| A · appel 1 | 1,366 s | 2,630 s | |
| A · appel 2 | 0,482 s | 1,814 s | De 0 à 2 sur les deux appels |
| B · appel 1 | 1,369 s | 2,648 s | |
| B · appel 2 | 0,467 s | 1,811 s | De 0 à 2 sur les deux appels |
| LiteLLM | 0,935 s | 2,391 s | Relevé final par pod de 3 sur A et 2 sur B |

Les temps incluent le transport via les tunnels déjà établis. Le client mesure le premier fragment de texte et la fin du flux. Les champs `begin` et `end` encadrent les deux appels et leurs lectures de compteurs. L’appel LiteLLM ne dispose pas d’un horodatage absolu propre. Le compteur supplémentaire sur A est compatible avec le passage de la cinquième question par A. Une trace individuelle serait nécessaire pour le certifier.

## Points de vigilance

- Les premiers téléchargements ont montré `pull QPS exceeded`. Les nouvelles tentatives ont abouti. Les deux exporteurs DCGM ont chacun redémarré une fois après un premier échec de connexion au service DCGM. Ces observations proviennent des événements et journaux lus pendant le test. Le JSON conserve les nombres de redémarrages et les transitions, sans les journaux complets.
- Les deux mesures de mémoire après chargement indiquaient 13 500 Mio par carte dans DCGM et 13 501 Mio dans le pilote. La série Xid était absente. La lecture ECC du pilote était indisponible. Le champ DCGM des erreurs doubles volatiles indiquait 0 sur ces deux relevés.
- Les pics de 87 % et 100 % sont les maxima des deux minutes précédant la requête Prometheus, préchauffage compris. Les appels directs testent chaque copie séparément. Cinq réponses ne mesurent ni la capacité soutenue, ni la qualité du texte, ni la répartition du trafic client en production.
- Aucun test de saturation, d’épuisement de mémoire, de communication NCCL entre hôtes, de RDMA ou de H100 pendant cette séance. La nouvelle [sonde réutilisable](../../labs/06-inference/probe_t4.py) reprend le protocole du client temporaire utilisé sur AKS. Sa version publiée a été contrôlée en simulation après l’arrêt.

## Arrêt et conservation

La demande d’arrêt est horodatée à 09 h 27 min 20 s côté poste, avant la vérification d’état puis l’appel Azure. À 09 h 29 min 18 s, le contrôle d’arrêt était terminé. AKS indiquait `Stopped` et `Succeeded`. Les deux groupes de machines virtuelles affichaient une capacité de 0 et la liste des instances de chacun était vide. L’intervalle entre les contrôles ne correspond pas à une facture. Les disques et les autres ressources conservées ne sont pas évalués ici.

`mesures.json` réunit uniquement les champs du protocole et les observations nécessaires à la formation. Les identifiants de connexion, réponses textuelles, adresses réseau et identifiants matériels ont été écartés. Le fichier du [lecteur hors ligne](../../docs/formation/aks-t4/mesures.js) est dérivé de cette archive. Lancez `make replay-t4` depuis la racine pour vérifier les rapprochements.
