# S01 · Corrigé à ouvrir après la tentative

[Complément du 27 décembre sur AKS, mesures, contre-épreuves et limites](../SEANCE-AZURE.md)

[Cahier](../../labs/S01/README.md) · [Protocole](../../labs/S01/plan.md) · [Analyse](../../labs/S01/experience.py) · [Collecteur](../../labs/S01/collect.sh)

## Ce que l’on cherche à établir

Une allocation indique un droit d’accès. Une attribution convaincante réunit l’identité du Pod et de la carte, un processus relié au bon conteneur et du travail terminé pendant une fenêtre connue. Il faut aussi tester l’hypothèse concurrente d’un voisin qui utiliserait la carte. Une mesure de mémoire isolée ne permet pas de trancher.

1. Lire `kubectl --context "$CTX" -n "$NS" get pod "$POD" -o jsonpath='{.metadata.uid}{" "}{.spec.nodeName}{" "}{.spec.containers[*].resources.limits}{"\n"}'` depuis le poste autorisé. Vérifier UID, nœud et conteneur. Rechercher un remplacement si l’UID change.
2. Sur Linux autorisé, `bash labs/S01/collect.sh` rapproche UUID, pilote et activité. Un UUID survit à la renumérotation des index dans le conteneur. Un Mo décimal vaut 1 000 000 octets, un Mio 1 048 576. Une erreur d’accès ou N/A impose une lecture indépendante.
3. Depuis l’hôte uniquement si cette lecture est autorisée, vérifier `grep '^NSpid:' /proc/4890/status` et `cat /proc/4890/cgroup` pour le PID d’exemple. La première commande situe les PID dans les espaces de noms imbriqués. La seconde donne le groupe de ressources à rattacher au conteneur. Vérifier aussi l’instant et la durée de vie du processus pour éviter une réutilisation de PID. Ne pas publier ces chemins. Cette observation reste à faire sur un hôte réel.
4. La sonde du lab produit des matrices de 2 048 lignes remplies de 1. Chaque cellule attendue vaut 2 048. Elle chronomètre des lots synchronisés et contrôle deux cellules hors de la fenêtre. La sonde vérifie le travail de **son propre processus**. Pour établir la preuve sur le vrai serveur du client, instrumenter ses requêtes et ses sorties au même endroit. Une sonde parallèle prouve uniquement la disponibilité de CUDA.
5. Le compteur de multiplications complètes divisé par la durée murale donne des matrices/s. Conserver les fenêtres de chauffe mais les écarter du calcul. Les phases de retour vérifient que l’activité baisse quand on arrête les soumissions. Les allocations mises en cache peuvent rester présentes.

## Lecture de la trace simulée

Dans `brut.json`, cycles 1, 2 et 3, les opérations de calcul sont 400, 408 et 416 pour quatre secondes par fenêtre. Les débits sont 100, 102 et 104 matrices/s. La médiane passe de 0 à 102 puis revient à 0. Une hausse relative depuis zéro est indéfinie. L’activité médiane va de 0 à 85 puis à 1 %. L’écart d’activité initial est de 85 points. La mémoire médiane au repos inclut un contexte créé dans les cycles précédents. Ce sont des valeurs construites. Sur carte réelle, refaire le raisonnement sans exiger ces valeurs. [Détails des exécutions](../README.md).

L’incident PID 1 et 4890 admet au moins deux scénarios. Il peut s’agir du même processus dans deux espaces de noms, bloqué après le calcul, ou du travail d’un voisin. Confronter PID hôte et cgroup, puis instrumenter la sortie. Si le processus est le bon mais les réponses sont bloquées, tester aussi la file de sortie. Une mesure après correction doit inclure un résultat valide et la latence vue du client.

## Correction de code et exploitation

[Solution Bash](jointure.sh). La première ligne choisit le schéma par son en-tête. Les lignes processus complètent une table par UUID. Un PID inaccessible est un état inconnu. Avec l’exemple du cahier, les deux comptages sont respectivement un et zéro PID observé si le relevé est complet. Le script ne consulte aucun hôte.

**Immédiat.** Identifier le dernier résultat valide et limiter les requêtes vers une copie défaillante si le contexte le permet. **Durable.** Exposer des opérations terminées avec une mesure de temps synchronisée sur un échantillon. **Prévention.** Tester une requête connue avant ouverture. À 100 cartes, échantillonner par groupe de pilotes. À 1 000, agréger débit et échecs par service, conserver l’UUID détaillé uniquement pour l’investigation. Mesurer la surcharge de la sonde avant généralisation.

*Customer update.* “The sample shows completed work during the test window. We still need host evidence to attribute the other process. I would verify one request end to end before shifting traffic.”

**Rappels.** J+1, autorisation et visibilité du périphérique, sans garantie de calcul. J+7, les appels CUDA peuvent rendre la main avant la fin des noyaux. J+21, retirer l’attribution si un autre PID explique la hausse, si l’UUID change ou si la liaison au conteneur reste inconnue.

**Variante autonome.** Débit correct, deux cartes visibles côté hôte, index zéro des deux côtés et UUID différents. Fournir l’UUID du conteneur seulement sur demande. Attendre la jointure par UUID, le contrôle du bon processus et une nouvelle requête. Critères sur quatre : deux hypothèses, test discriminant, contrôle après intervention, compromis sur le coût et la certitude.

Sources : [NVIDIA, partage temporel](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html), [device plugin](https://github.com/NVIDIA/k8s-device-plugin), [PyTorch 2.8](https://docs.pytorch.org/docs/2.8/generated/torch.cuda.synchronize.html).

## Après l’exercice sur papier du deuxième Pod

Demande au candidat son unité avant de donner un chiffre. À partir du [relevé du Pod 2](../../mesures/S01/20261227T193129Z-5637d0b2746a/rapport.md), on lit les seules lignes de calcul. Le premier débit est 1 328 ÷ 4,01175 ≈ **331,03 produits/s**. Les deux autres valent **326,49** et **323,72 produits/s**. La valeur centrale est 326,49. Par rapport aux 331,68 du premier Pod, l’écart est de −5,19 produits/s, soit environ −1,56 %. Ces deux exécutions ne suffisent pas à établir un ralentissement durable.

Le compteur de chauffe est passé de 0 à 12 %, soit +12 points. La lecture peut tomber à un autre moment par rapport aux trois produits. Dans les deux cas, on a terminé trois produits et contrôlé 2 048. La mémoire passe de 183 à 199 Mio au deuxième cycle, puis reste à 199 jusqu’au dernier retour. Pour rechercher une fuite, il faut prolonger l’observation à charge identique et distinguer allocations actives et mémoire conservée pour réemploi. Ici un redémarrage ferait disparaître une partie des indices.

**Relance en anglais.** “All three readings say 100 percent, yet the throughput changes. How would you explain that to the customer?”
