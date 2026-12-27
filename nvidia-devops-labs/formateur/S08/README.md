# S08 · Guide formateur et rapport d'incident simulé

[Cahier](../../labs/S08/README.md) · [Intervalles](../../labs/S08/intervalles.csv) · [Calcul et alerte](../../labs/S08/experience.py)

[Rapport du 27 décembre 2026](../../mesures/S08/20261227T185728Z-3c684258b6a5/rapport.md) · Le fichier local `brut.json` de cette campagne conserve les 10 segments du CSV et les 6 segments reconstruits de C.

Présenter le montant puis la volumétrie, ensuite les lignes A et B. Demander la prédiction avant chaque révélation. Au dernier tour, montrer la journée C reconstruite. Aucun incident réel ni coût Azure mesuré.

| Mesure et origine | A | B | Écart B − A |
|---|---:|---:|---:|
| Jobs distincts avec etat=ok | 2 | 2 | 0 |
| Tentatives, segments avec job | 2 | 4 | +2, +100 % |
| GPU-h réservées, somme de duree_s avec job divisée par 3 600 | 6 | 8 | +2, +33,3 % |
| GPU-h actives, actif_s / 3 600 | 5 | 6 | +1, +20 % |
| GPU-h réservées inactives | 1 | 2 | +1, +100 % |
| GPU-h hors job, etat=libre | 2 | 8 | +6, +300 % |
| GPU-h allouées au parc | 8 | 16 | +8, +100 % |
| Montant fictif à 10 USD/GPU-h | 80 | 160 | +80, +100 % |
| GPU-h réservées par job distinct livré | 3 | 4 | +1, +33,3 % |

**Explication.** b1 et b2 sont deux échecs de j1, suivi du succès b3. Trois tentatives donnent deux relances. Les 3 h de b4 avec drapeau PID font partie des 8 h libres. Les ajouter compterait deux fois le même temps. Les créneaux actifs comprennent les calculs des essais perdus. Ils ne mesurent pas la valeur client.

En C, on remplace b1 et b2 par des périodes sans job, sans toucher à la durée du parc. Les réservations repassent de 8 à 6 GPU-h, soit −25 %. Le montant demeure 160 USD. Cela réfute une économie automatique après suppression des échecs. Vérifier si une réserve intentionnelle ou un délai de réduction du parc explique les intervalles disponibles. Demander la chronologie d'allocation et les contraintes de disponibilité.

**Alerte locale.** Le seuil pédagogique exige au moins 1,5 fois la référence et 25 % d'heures libres. Le test `test_signal` couvre l'égalité, le seuil inférieur et le témoin. En B 16/8 et 8/16 déclenchent le signal. C le conserve. Traiter séparément l'absence de référence et l'absence de succès. Deux journées ne suffisent pas à calibrer une alerte pour une activité saisonnière.

**Compte rendu client.** « Deux résultats ont été livrés dans chaque fenêtre. Les heures de parc ont doublé. Deux heures supplémentaires coïncident avec les tentatives et six restent hors job. Nous devons encore établir si ces six heures étaient nécessaires. » Immédiat, conserver journaux et chronologie puis faire confirmer la réserve par son propriétaire. Durable, corriger la cause d'échec, borner les relances avec `backoffLimit` et la durée avec `activeDeadlineSeconds`, vérifier les protections de capacité avant réduction. Prévention, rapprochement quotidien avec la quantité et le tarif de la même référence Azure, validation par FinOps et le propriétaire du service. Rejouer aux mêmes horaires et contrôler livraisons et SLO.

**Diagnostic inédit.** À durée constante, vérifier unité, devise, portée, tarif effectif, fin d'une remise, coûts hors calcul et doublon d'export. Regrouper par référence et ressource puis demander à FinOps le détail de quantité et de prix au même périmètre. Un PID isolé ne justifie aucune interruption. Escalader s'il y a écart inexpliqué sur des lignes stabilisées. À 100 GPU, distinguer les pools et les propriétaires. À 1 000, rapprocher les exports par partition et isoler les exceptions avec preuves échantillonnées.

## Correction de code

```python
from math import isfinite

def temps_par_livraison(tentatives):
    secondes = 0
    succes = set()
    for job, gpu, duree, etat in tentatives:
        if not isinstance(job, str) or not job.strip() or type(gpu) is not int or gpu < 1:
            raise ValueError("Identifiant ou quantité")
        if type(duree) not in (int, float) or not isfinite(duree) or duree < 0:
            raise ValueError("Durée")
        if etat not in ("ok", "echec"):
            raise ValueError("État")
        secondes += gpu * duree
        if etat == "ok":
            succes.add(job)
    return secondes / (3600 * len(succes)) if succes else None
```

Rejeter explicitement toute ligne invalide dans cette version stricte. En exploitation conserver un compteur de lignes en quarantaine et marquer le résultat incomplet.

**Rappels.** 1. Deux durées au numérateur et un seul identifiant au dénominateur. 2. Le fournisseur peut facturer une VM allouée même arrêtée dans l'OS. 3. Relier PID, cgroup, Pod, propriétaire et impact, puis obtenir autorisation et plan de retour.

**Variante autonome.** Un autre jour coûte 150 USD pour 15 GPU-h, 12 GPU-h réservées et quatre livraisons au lieu de deux. Attendre la réponse avant d'indiquer que la consommation réservée par résultat est de 3 GPU-h tandis que le parc consomme 3,75 GPU-h par résultat. Vérifier que le candidat annonce la population, sépare les trois durées, teste l'alerte et chiffre la réserve en risque de service. *The bill doubled, but retries only account for two additional GPU-hours of reserved time.*
