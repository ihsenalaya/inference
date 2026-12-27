# S05 · Profil PyTorch CPU sous Linux, modèle synthétique

Campagne 20261227T190653Z-01b24d16fdf0. Du 2026-12-27T19:06:53.933832+00:00 au 2026-12-27T19:07:08.778886+00:00.
Durée de collecte locale ou de rejeu : 14,6447 s. 3 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Micro-lot de 16 puis de 4 | 19,7745 | 31,7404 | 11,9659 | 11,9659 | 60,5117 % | ms |
| Pas sans puis avec recalcul | 19,7745 | 10,8165 | -8,95806 | 8,95806 | -45,301 % | ms |

![Comparaisons](comparaisons.svg)

## Micro-lot de 16 puis de 4

Source : `brut.json`, observations[*].runs[0 et 1].elapsed_ms, médianes de trois processus après chauffe

Le second bras prend plus de temps sur ce poste.

**Autre explication.** Ordre fixe, caches et charge de WSL peuvent déplacer la médiane.

**Pour trancher.** Alterner les ordres à nombre de fils égal, puis comparer les paires par processus.

## Pas sans puis avec recalcul

Source : `brut.json`, observations[*].runs[0 et 2].elapsed_ms, médianes de trois processus après chauffe

Le second bras prend moins de temps sur ce poste.

**Autre explication.** Ordre fixe, caches et charge de WSL peuvent déplacer la médiane.

**Pour trancher.** Alterner les ordres à nombre de fils égal, puis comparer les paires par processus.

## Portée de la décision

Écart absolu maximal de perte ou de norme de gradient, bras micro-lot : 5.9604645e-08. Tolérance de 0,00001 respectée.

Trois processus et un seul pas mesuré par bras. Le profil indépendant est hors fenêtre. Aucun résultat de performance GPU.
