# S07 · Mesure locale CPU et stockage, délai artificiel

Campagne 20261227T185726Z-df987d8543c6. Du 2026-12-27T18:57:26.662947+00:00 au 2026-12-27T18:57:27.842574+00:00.
Durée de collecte locale ou de rejeu : 1,11455 s. 20 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Première lecture et relecture | 0,2195 | 0,148 | -0,0715 | 0,0715 | -32,574 % | ms |
| Lot avec attente injectée | 0,3557 | 220,734 | 220,379 | 220,379 | 61956,3 % | ms |
| Lecture avant la pause | 0,148 | 0,1489 | 0,0009 | 0,0009 | 0,608108 % | ms |
| CPU du thread avec préparation accrue | 0 | 46,875 | 46,875 | 46,875 | non défini (base nulle) | ms |
| Retour au traitement de référence | 220,734 | 0,7701 | -219,964 | 219,964 | -99,6511 % | ms |

![Comparaisons](comparaisons.svg)

## Première lecture et relecture

Source : `brut.json`, observations.lecture_ms, médiane des tours 1 à 3, première puis relecture

Les données viennent d’être écrites. Le cache est potentiellement déjà chaud.

**Autre explication.** Une inspection antivirus peut influer sur la première ouverture.

**Pour trancher.** Comparer des blocs distincts préexistants avec lectures aléatoires sans purger les caches.

## Lot avec attente injectée

Source : `brut.json`, observations.lot_ms, médiane des tours 1 à 3, relecture puis pause

La pause intervient après la fermeture du fichier.

**Autre explication.** Une désélection du thread peut allonger cette attente.

**Pour trancher.** Comparer attente_ms à pause_demandee_ms puis mesurer le retour sans délai.

## Lecture avant la pause

Source : `brut.json`, observations.lecture_ms, médiane des tours 1 à 3, relecture puis pause

Ce chronomètre s’arrête à la fermeture du fichier.

**Autre explication.** Un autre lecteur peut entrer en concurrence.

**Pour trancher.** Comparer la file disque et une seconde série sans concurrence.

## CPU du thread avec préparation accrue

Source : `brut.json`, observations.cpu_ms, médiane des tours 1 à 3, relecture puis préparation

Le contrôle du même bloc est répété, sans relire le fichier.

**Autre explication.** Les autres processus peuvent retarder le thread sans consommer son temps CPU.

**Pour trancher.** Rapprocher preparation_ms et cpu_ms des limites CPU du conteneur.

## Retour au traitement de référence

Source : `brut.json`, observations.lot_ms, médiane des tours 1 à 3, pause puis retour

Le dernier lot utilise de nouveau un seul contrôle sans injection.

**Autre explication.** Une baisse peut aussi venir du cache.

**Pour trancher.** Refaire les paires dans l’ordre inverse.

## Portée de la décision

Critères locaux atteints. Examiner séparément le temps de lecture et le temps du lot.

Trois blocs sur le même poste, aucun montage distant ni débit GPU validé. Cache froid non démontré.
