# S06 · Corrigé du formateur

[Complément du 27 décembre sur AKS, mesures, contre-épreuves et limites](../SEANCE-AZURE.md)

[Cahier](../../labs/S06/README.md) · [Réanalyse de référence](../../mesures/S06/20261227T185726Z-166032e01f86/rapport.md) · [Archive expurgée](../../labs/S06/aks-allreduce-20261227.json)

## Ce que les deux T4 ont réellement fait

L’archive reprend les champs de `.scratch/nccl-1227/bilan-nccl.json`, section `detail`, limités aux événements locaux, somme, mesures AllReduce et fin, ainsi que les compteurs expurgés de `transport_evidence`. PyTorch 2.13.0+cu130, runtime CUDA 13.0 et NCCL 2.29.7 sont les valeurs déclarées dans les journaux. Deux machines distinctes, fenêtre du 27 décembre 2026 de 11 h 03 min 11 s à 11 h 03 min 27 s UTC environ. L’horodatage de fin de série ne date pas chaque itération.

A propose 8, B propose 15, les deux relisent 23. Le champ `transport[].net_channels` indique NET/Socket sur les deux rangs. La présence d’une interface ou un message de découverte ne suffirait pas à prouver le transport. Le contexte est une somme distribuée sur tenseurs. Il reste impossible d’en déduire le temps de génération du chat, un gain commercial ou une performance RDMA.

```python
from statistics import median

def slowest_median(rank0, rank1):
    if not rank0 or len(rank0) != len(rank1):
        raise ValueError("Rangs incomplets")
    if any(type(x) is not int or x <= 0 for group in (rank0, rank1) for x in group):
        raise ValueError("Durées en ns entières positives requises")
    return median(max(a,b) for a,b in zip(rank0, rank1))
```

Pour les vecteurs du test, les maxima par tour valent 10, 9 et 8. La médiane vaut 9. Prendre le maximum des deux médianes peut perdre le tour lent. Chaque série GPU compte 15 couples après trois tours de chauffe exclus, avec barrière avant la mesure et synchronisation CUDA de chaque côté de l’appel.

| Octets par carte | Médiane des maxima en ns | Durée en ms | Volume utile / durée en Go/s |
|---:|---:|---:|---:|
| 8 192 | 625 868 | 0,626 | 0,013 |
| 1 048 576 | 3 015 042 | 3,015 | 0,348 |
| 16 777 216 | 37 667 964 | 37,668 | 0,445 |

De 1 à 16 Mio, environ +34,653 ms (+1 149 %) et +0,098 Go/s (+28 %). Le volume augmente plus vite que le délai. Les frais fixes peuvent mieux s’amortir. Un changement d’algorithme ou un autre trafic pendant la campagne peut aussi influer. Contrôler l’ordre des tailles et collecter les compteurs de la NIC. Les octets de protocole et la contention ne sont pas mesurés. Un seul groupe et quinze répétitions ne donnent pas un p95 de production.

## Diagnostic et correction

1. **Immédiat.** Relever pour chaque rang sa dernière opération terminée, son entrée suivante, son horodatage, sa taille et son état. Préserver la première erreur. Le rang 0 peut subir un retard de préparation du rang 1. Une absence de log peut aussi venir de la collecte. Vérifier la fin de lecture, la disponibilité du processus et les erreurs CPU ou GPU.
2. **Isoler.** Comparer au même pas un petit lot synthétique en mémoire. Si le groupe progresse, mesurer les étapes de S07 sur le lot original. Sinon, vérifier la même séquence de collectives, types, tailles et groupe, puis la phase de découverte, l’interface et les canaux. Un second essai à même topologie avec nccl-tests permet de séparer application et transport.
3. **Vérifier.** La maquette CPU de `brut.json` reçoit un octet qui représente 15 et ajoute 8. Le cas silencieux ne fournit rien, la réception dépasse son délai artificiel puis le retour relit 23. Le défaut réel proposé dans `t4.py` doit échouer à la sélection d’interface et revenir à deux rangs opérationnels avec zéro erreur. Une expiration générique reste indéterminée. Ne jamais présenter le test CPU comme preuve d’un défaut NCCL.
4. **Durable.** Corriger la cause observée, rétablir les paramètres du témoin et relancer tous les rangs depuis le même état validé. Accepter après plusieurs pas au-delà du 42 et comparaison du débit utile avec le témoin. **Prévention.** À 100 GPU, limiter les traces détaillées aux groupes affectés et garder les temps par étape. À 1 000, regrouper par hôte et domaine réseau, capturer le premier retard et échantillonner le détail à la demande.

**Client, après tentative.** “One worker was still loading data when its peer started waiting. We will replay that step with data in memory before we recommend a network upgrade. The previous socket benchmark covers two machines only.”

**Variante autonome.** Les deux rangs annoncent une entrée au même pas, A avec 262 144 FP32, B avec 131 072 FP32. Un test réseau isolé réussit. Demander au candidat de reconstruire les formes du dernier lot, vérifier l’ordre et la taille sur chaque rang, puis refaire le même lot avant de conclure.

**Rappels.** J+1, une opération collective dépend de tous les participants. J+7, distinguer la découverte de la trace des canaux effectivement utilisés. J+21, diviser le volume utile par la durée et discuter les frais fixes. Un point par hypothèses, mesure discriminante, correction vérifiée et compromis client.
