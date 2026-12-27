# S07 · Corrigé du formateur

[Cahier](../../labs/S07/README.md) · [Campagne locale de référence](../../mesures/S07/20261227T185726Z-df987d8543c6/rapport.md) · [Calcul](../../labs/S07/experience.py)

## Interpréter le témoin et sa perturbation

Le rapport de référence relit `brut.json` du 27 décembre 2026 à 18 h 57 min 26–27 s UTC. Il contient quatre blocs de cinq observations dont un bloc de chauffe. On prend la valeur centrale des trois répétitions retenues pour chaque condition. Les trois blocs exécutés dans le même processus ne suffisent pas à caractériser les extrêmes.

| Indicateur médian | Avant | Après | Interprétation et vérification |
|---|---:|---:|---|
| Première lecture puis relecture | 0,2195 ms | 0,148 ms | −0,0715 ms (−32,6 %). Le fichier venait d’être écrit. Répéter sur des blocs préexistants distincts avant d’attribuer l’effet au cache. |
| Lot complet avec attente injectée | 0,3557 ms | 220,734 ms | +220,379 ms (environ +61 956 %). Cette variation spectaculaire dépend d’une base minuscule. Préférer l’écart en ms devant le client. |
| Lecture lors de ces deux conditions | 0,148 ms | 0,1489 ms | +0,0009 ms (+0,61 %). La pause est mesurée après la fermeture. Pour identifier un autre retard, vérifier le détail de chaque tour. |
| CPU avec davantage de contrôles | 0 ms | 46,875 ms | +46,875 ms. Pas de pourcentage sur une base nulle. L’horloge du thread peut manquer de résolution. Allonger le travail utile par bloc pour vérifier. |
| Suppression de la perturbation | 220,734 ms | 0,7701 ms | −219,964 ms (−99,65 %). Le lot repasse sous 200 ms tout en restant différent du témoin. Rejouer en ordre inverse pour écarter une dérive. |

Le scénario local illustre comment un chronomètre mal nommé peut induire un achat inutile. Le temps de lecture peut inclure des pages en cache, sans accès matériel. La durée du lot comprend aussi une attente et la préparation. Le temps CPU est une autre vue des mêmes événements. Les médianes de trois étapes n’additionnent pas nécessairement leurs valeurs au même tour.

```python
from math import isfinite

def fraction(lecture_ms, lot_ms):
    if any(type(x) not in (int, float) or not isfinite(x) for x in (lecture_ms,lot_ms)):
        return None
    if lot_ms <= 0 or not 0 <= lecture_ms <= lot_ms:
        return None
    return (lecture_ms / lot_ms) * 100
```

Ajouter `False`, l’infini et une lecture égale à la durée du lot. Tester les pourcentages avec une tolérance si les entrées sont fractionnaires. La médiane des fractions répond à une question sur le lot typique, le rapport des sommes répond à une question sur le temps cumulé.

## Procédure pour l’incident inédit

1. **Immédiat.** Faire corriger l’étiquette. Les 8 ms de lecture représentent environ 3,08 % des 260 ms. Les 240 ms de préparation laissent 12 ms pour le reste, sous l’hypothèse de phases sans recouvrement. Le temps CPU ne s’ajoute pas.
2. **Discriminer.** Un thread peu actif pendant une préparation longue peut attendre un quota CPU, un verrou ou une file externe. La hausse de `nr_throttled` concerne le groupe entier. Aligner les deltas de limitation avec les lots et le profil d’attente du worker. Un autre conteneur ou processus peut contribuer à la charge observée.
3. **Vérifier en lab autorisé.** Garder les mêmes données et le même nombre de lecteurs. Comparer à un témoin disposant d’une enveloppe CPU suffisante. Si limite et délai baissent ensemble puis reviennent lors du retour au témoin, la contention CPU est plausible. Sinon, séparer verrou, décompression et attente du chargeur. Ajouter des lecteurs avant ce tri peut accentuer les files.
4. **Durable.** Calibrer les workers, la limite CPU et la profondeur de préchargement. Comparer débit utile, attente GPU, mémoire et coût. N’acheter du stockage qu’après reproduction d’une saturation liée aux opérations utiles et essai de capacité qui résout le symptôme. Pour un montage, comparer les relevés client, service, réseau et taille des requêtes. Azure Files expose des agrégats, leur différence n’est pas une mesure directe du trajet d’un paquet.
5. **Prévention.** À 100 GPU, distinguer les fichiers chauds, les ouvertures et les lectures par lot, construire un essai à concurrence progressive. À 1 000, décaler les démarrages, répartir les fichiers, surveiller les métadonnées et la contention par domaine, puis tester une panne de cache. Définir un seuil de recul sur les délais et erreurs de l’application.

**Client, après tentative.** “The batch took 260 milliseconds. File reads accounted for eight. We will check CPU limits and waiting time before buying storage. A controlled replay will tell us whether the change helps.”

**Variante autonome.** Le cache chaud répond en 3 ms, la première ouverture de nombreux petits fichiers prend 280 ms et le débit en Mo/s reste faible. Réclamer un essai à volume identique avec moins d’ouvertures. Comparer nombre d’opérations, attente de métadonnées, réseau et temps CPU de décompression. Un regroupement peut accélérer la lecture séquentielle et pénaliser l’accès aléatoire.

**Rappels.** J+1, additionner les phases disjointes du même lot. J+7, une relecture renseigne sur ce chemin dans cet état du cache. J+21, demander une corrélation instrumentée puis un essai comparatif sur le même trafic. Noter un point par hypothèses, mesure discriminante, vérification de correction et compromis client.
