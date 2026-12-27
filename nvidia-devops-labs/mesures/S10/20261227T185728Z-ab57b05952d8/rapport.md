# S10 · Mesure HTTP en boucle locale, modèle factice et effet simulé

Campagne 20261227T185728Z-ab57b05952d8. Du 2026-12-27T18:57:28.849506+00:00 au 2026-12-27T18:57:29.376577+00:00.
Durée de collecte locale ou de rejeu : 0,461446 s. 6 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Effets par demande | 2 | 1 | -1 | 1 | -50 % | effets |
| Reprise sur boucle locale | 4,0899 | 3,9489 | -0,141 | 0,141 | -3,44752 % | ms |

![Comparaisons](comparaisons.svg)

## Effets par demande

Source : `brut.json`, experience.py, essai, médiane de effets par protection (3 par bras)

Une clé commune protège le compteur local.

**Autre explication.** Un registre isolé par région perdrait cette garantie.

**Pour trancher.** Tester deux registres et une écriture concurrente.

## Reprise sur boucle locale

Source : `brut.json`, experience.py, essai, médiane de reprise_ms par protection (3 par bras)

Ce délai inclut la détection et la réponse de B.

**Autre explication.** Le système peut retarder un thread.

**Pour trancher.** Répéter à charge contrôlée, sans conclure sur quelques millisecondes.

## Portée de la décision

Critères locaux atteints. Une nouvelle requête remplace le flux incomplet.

Routage en mémoire à sonde immédiate, appels séquentiels, registre commun sans concurrence. Aucun Front Door ni GPU.
