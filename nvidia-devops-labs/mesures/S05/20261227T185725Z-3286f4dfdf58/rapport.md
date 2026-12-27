# S05 · Mesure CPU sur données synthétiques, interruption simulée

Campagne 20261227T185725Z-3286f4dfdf58. Du 2026-12-27T18:57:25.647698+00:00 au 2026-12-27T18:57:25.761552+00:00.
Durée de collecte locale ou de rejeu : 0,0351251 s. 12 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Travail avec interruption | 192 | 208 | 16 | 16 | 8,33333 % | exemples |
| Exemples par calcul après reprise | 16 | 4 | -12 | 12 | -75 % | exemples |
| Erreur quadratique au dernier pas | 0,212741 | 0,212741 | 2,77556e-17 | 2,77556e-17 | 1,30466e-14 % | unité² |

![Comparaisons](comparaisons.svg)

## Travail avec interruption

Source : `brut.json`, observations.computed_examples, médiane des trois graines, continu puis reprise16

Le travail perdu est exécuté une seconde fois après relecture du fichier.

**Autre explication.** Une répétition pourrait aussi venir du chargeur de données.

**Pour trancher.** Aligner trace.cursor et restart_cursor avec les identifiants des exemples.

## Exemples par calcul après reprise

Source : `brut.json`, observations.post_restart_peak, médiane des trois graines, reprise16 puis reprise4

Chaque calcul conserve moins de résidus intermédiaires à la fois.

**Autre explication.** Sur GPU le modèle et son optimiseur peuvent dominer le pic.

**Pour trancher.** Relever max_memory_allocated sur le même pas, puis profiler les opérateurs.

## Erreur quadratique au dernier pas

Source : `brut.json`, observations.final_mse, médiane des trois graines, continu puis reprise4

Comparer aussi les poids et la vitesse graine par graine.

**Autre explication.** Une médiane stable peut cacher deux trajectoires divergentes.

**Pour trancher.** Vérifier trace.weight et trace.velocity à chaque curseur validé.

## Portée de la décision

Toutes les trajectoires finales respectent la tolérance CPU.

Arrêt contrôlé en mémoire, stockage temporaire local. Aucun pic VRAM, crash machine ou délai de réplication mesuré.
