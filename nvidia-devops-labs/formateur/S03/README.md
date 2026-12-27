# S03 · Corrigé de la file et du démarrage

[Complément du 27 décembre sur AKS, mesures, contre-épreuves et limites](../SEANCE-AZURE.md)

[Cahier](../../labs/S03/README.md) · [Simulateur](../../labs/S03/experience.py)

**Indice 1.** Demander si le Pod existe. **Indice 2 après nouvelle tentative.** Reconstituer l’ordre des conditions sans présumer que l’autoscaler est actif.

## Simulation et code

| Quota | C admise | C placée | Calcul de C | Fin du lot | Présence des deux cartes |
|---|---:|---:|---:|---:|---:|
| 1 | 120 s | 120 s | 135 s | 180 s | 360 GPU-s |
| 2 | 60 s | 60 s | 75 s | 120 s | 240 GPU-s |
| 3 | 0 s | 60 s | 75 s | 120 s | 240 GPU-s |

Les lignes C du JSON donnent ces temps. Les 3 × 60 = 180 GPU-s réservées incluent 45 GPU-s de préparation et 135 GPU-s de calcul fictif. Passer de 1 à 2 réduit de 60 s le temps avant calcul de C, soit 44,4 %. Le coût théorique passe de 0,10 à 0,0667 USD, soit environ 33,3 % de moins, uniquement si les deux machines s’éteignent dès la fin. Avec 3, l’attente passe du contrôleur d’admission au planificateur. Il manque toujours une carte pour trois tâches simultanées. Un cache de données partagé lent pourrait aussi limiter le parallélisme. Vérifier les intervalles pendant lesquels les tâches calculent effectivement.

```python
def ventiler(ligne):
    a, q, p, c = (ligne[k] for k in ("arrivee_s", "admission_s", "placement_s", "debut_calcul_s"))
    if not 0 <= a <= q <= p <= c:
        raise ValueError("chronologie incohérente")
    return q - a, p - q
```

L’exercice donne 16 puis 4 secondes. Quatre événements simultanés donnent deux zéros. Un placement avant admission invalide cette chronologie et appelle un contrôle des horloges ou du rapprochement des objets.

## Interpréter le rejeu

Dans [les traces](../../../results/2026-12-27-aks-t4/mesures.json), rapprocher `timing[].events` de `direct[]` par nom de Pod et nœud. Du départ au placement, 605 puis 612 secondes. Du placement à Ready, 190 s par Pod, dont 142 s après lancement du conteneur principal. Le dernier Pod est prêt après 802 s, sans additionner les deux branches parallèles. Cette durée inclut des sondes. Des traces de lecture des poids et de compilation manquent pour isoler le chargement pur.

Dans `direct[].requests`, première puis deuxième attente du texte pour A, 1,366 s puis 0,482 s. Pour B, 1,369 s puis 0,467 s. Moyennes descriptives 1,3675 puis 0,4745 s, soit −0,893 s ou environ −65,3 %. Les appels passent par des tunnels locaux, après démarrage. Alterner les préfixes à transport constant pour tester l’effet du cache. Aucune conclusion sur un p95 ni sur l’intérêt d’une troisième VM.

## Incident et variante

FailedCreate après admission dirige vers la création de Pod, par exemple un ResourceQuota du namespace ou une politique d’admission. Lire la raison et le message expurgé du contrôleur, puis comparer les demandes cumulées au quota. Si le plafond est atteint, attendre la libération effective d’une réservation autorisée. Corriger durablement l’alignement des quotas et alerter sur les Jobs admis sans Pod. Exiger un Pod créé, placé et un résultat de calcul valide. Une nouvelle VM ne lève pas un rejet de l’API.

**Variante autonome.** C a un Pod avec FailedScheduling, la file est admise, le nouveau pool porte un autre label. Distinguer affinité et pénurie à partir de la raison du planificateur. Un Pod impossible à placer même après ajout de machine n’est pas résolu par le seul autoscaling.

**Rejeu matériel à préparer avant autorisation.** Vérifier trois LocalQueues de test existantes reliées à des files indépendantes sans emprunt ni préemption. Les plafonds GPU sont respectivement 1, 2 et 3, CPU, mémoire et ResourceQuota doivent accepter trois tâches. Les deux cartes appartiennent au même pool exclusif `workload=inference` avec le taint de S02. Le manifeste historique du dépôt fixe d’autres plafonds, ne pas l’appliquer. S’assurer que Kueue gère les Jobs et que chaque série cible la file convenue. La suspension initiale peut être levée automatiquement par Kueue.

Un opérateur autorisé pourrait générer une seule série avec `python labs/S03/taches.py --queue calcul`, contrôler sa cible, enregistrer les trois UID à la création, conserver les transitions de Workload, PodScheduled, début de conteneur et les valeurs du calcul CUDA, puis vérifier les trois résultats. La boucle matérielle dure environ 15 s et ne reproduit pas les 45 s supposées dans le modèle. Le délai des Jobs suspendus impose un garde-fou externe de six minutes par série, avec retrait sélectif des seuls UID de la série après collecte. Si les trois travaux ne se chevauchent pas, noter le test comme non discriminant. Aucun script de ce module ne crée de ressource.

Rappels J+1, un Job suspendu peut attendre sans Pod. J+7, séparer `main_start`, Ready, envoi client et premier texte reçu. J+21, comparer durée de présence et quantités réellement facturées. 

**Client.** *Two GPUs can handle two jobs at once. I would check where the third job waits before paying for more capacity.* À 100 GPU, vérifier les quotas par équipe et les limites du registre. À 1 000, organiser les arrivées par vagues, suivre les délais du plan de contrôle et tester les caches par domaine. Noter un point par hypothèses, test discriminant, correction vérifiée et compromis. Évaluer l’anglais à part.
