# S09 · Guide formateur

[Cahier](../../labs/S09/README.md) · [Programme et provenance](../../labs/S09/experience.py)

[Premier rapport du 27 décembre 2026](../../mesures/S09/20261227T185728Z-d72ae8c7cfc3/rapport.md) · Les 767 lignes de cette campagne regroupent 731 mesures archivées et 36 demandes simulées.

**Étape 1.** Demander d'abord ce que le client veut recevoir et quand. Distinguer une proportion de requêtes et la livraison intégrale d'un rapport. Le lab compte chaque demande. Les 95 % de conformité conjointe servent de cible pédagogique. Deux objectifs marginaux de 95 % ne garantissent pas 95 % sur l'intersection.

**Étape 2. Archives.** Les mesures [chat](../../../results/2026-11-17-baseline-7b-interactive-class/goodput.json) et [batch](../../../results/2026-11-17-baseline-7b-batch-class/goodput.json) proviennent de tirs différents. Dans chaque requests.csv, le dernier départ + 1 µs borne à droite une fenêtre de 300 secondes. Le programme conserve le numéro de ligne de chaque observation incluse. On retire les départs antérieurs, sans prétendre que le serveur était à l'équilibre.

| Population | Envois | Erreurs | Succès tardifs | Conformes | Débit utile |
|---|---:|---:|---:|---:|---:|
| Chat | 300 | 0 | 0 | 300/300 | 1 demande/s |
| Batch | 431 | 238 | 2 | 191/431 | 0,637 demande/s |

Le batch livre à temps 44,32 % des demandes. Le taux de 191/193 parmi les seuls succès serait de 98,96 %, soit une surestimation d'environ 54,65 points calculée avant arrondi. Les 238 erreurs restent dans le dénominateur même quand le TTFT manque. Demander la chronologie client et serveur pour distinguer saturation et expiration de délai. Les profils de tokens et les cadences varient. Il serait injustifié d'attribuer l'écart à la seule classe.

**Étape 3. Expérience appariée.** Les arrivées synthétiques ont lieu sur [0,120[ secondes, trois vagues de 6 demandes. Chaque médiane utilise la moyenne des deux valeurs centrales pour un effectif pair. Les retards nuls comptent. Les vagues sont identiques, aucun intervalle de confiance.

| Mesure de simuler | Commun | Dédié | Écart |
|---|---:|---:|---:|
| TTFT médian, 12 chats | 11 s | 2 s | −9 s, −81,8 % |
| Retard médian, 6 lots | 0 s | 3 s | +3 s, relatif indéfini |
| Chats à temps | 0/12 | 12/12 | +100 points, relatif indéfini |
| Lots à temps | 6/6 | 3/6 | −50 points, −50 % |

Dans la file commune, les deux serveurs finissent les lots à t=12. Le premier chat arrivé à t=1 reçoit son premier jeton à 12,5, soit 11,5 s d'attente jusqu'au jeton. En dédié, les deux lots terminent à 12 puis 24 s. Le second dépasse de 6 s son échéance de 18 s. En réduisant le traitement à 9 s par lot, le second finit exactement à l'échéance. Cela ne prouve aucune accélération possible sur machine réelle. Tester un décalage d'horaire, le découpage des tâches et une capacité minimale de secours avec trafic représentatif.

**Exercice de code.** Le contrat local suppose que les entrées sont déjà typées. Faire discuter le traitement des invalides avant d'afficher la correction.

```python
from math import isfinite

def indicateurs(rows):
    retards = []
    for erreur, duree, budget in rows:
        if type(erreur) is not bool or not isfinite(budget) or budget < 0:
            raise ValueError("État ou budget")
        if not erreur:
            if duree is None or not isfinite(duree) or duree < 0:
                raise ValueError("Durée attendue")
            retards.append(max(0, duree - budget))
    return (retards.count(0)/len(rows) if rows else None, max(retards, default=None))
```

**Diagnostic inédit.** L'intersection de deux ensembles de 185 et 188 succès au sein de 190 vaut au minimum 183 et au maximum 185. Parmi 200 demandes, entre 91,5 % et 92,5 % sont conformes. Impossible d'atteindre 95 %. Vérifier la clé de corrélation et les seuils individuels.

**Compte rendu.** « Les retards du chat diminuent dans la simulation dédiée. La moitié des lots dépasse alors le délai. Je propose un créneau de soumission contrôlé avec retour à la politique précédente si une classe régresse. » Immédiat, décaler les nouveaux lots non urgents avec leur propriétaire. Durable, tester les priorités et le découpage sur une trace identique. Prévention, alerter sur les deux populations avec un seuil minimal d'observations. À 100 GPU, valider les objectifs par pool. À 1 000, tester la perte d'une zone et les goulets partagés, notamment le stockage.

**Rappels.** 1. Demande en échec ou TTFT manquant hors cible du chat, latence numérique manquante exclue de la médiane avec effectif publié. 2. Des réponses inutilisables peuvent augmenter le débit. 3. Conserver arrivées, charge par demande, travail disponible et seuils.

**Variante autonome.** Deux batch de 8 s, cinq chats espacés d'une seconde. Faire dessiner le planning et calculer la dernière réponse. En dédié les deux lots finissent à 8 et 16, les cinq chats commencent à 1, 3, 5, 7 et 9, le dernier TTFT vaut 4,5 s. Valider le candidat s'il choisit un dénominateur juste, vérifie les paires, teste les deux classes et annonce la limite d'une simulation. *This policy protects chat latency, but it may delay overnight reports.*
