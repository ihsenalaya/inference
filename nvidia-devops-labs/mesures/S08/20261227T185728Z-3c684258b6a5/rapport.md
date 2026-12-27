# S08 · Simulation FinOps sur segments fictifs

Campagne 20261227T185728Z-3c684258b6a5. Du 2026-12-27T18:57:28.128775+00:00 au 2026-12-27T18:57:28.205463+00:00.
Durée de collecte locale ou de rejeu : 0,0127397 s. 16 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Parc A puis B | 80 | 160 | 80 | 80 | 100 % | USD |
| Coût en temps des tentatives | 3 | 4 | 1 | 1 | 33,3333 % | GPU-h/job |
| Parc hors tentatives | 2 | 8 | 6 | 6 | 300 % | GPU-h |
| Retrait des échecs seul | 160 | 160 | 0 | 0 | 0 % | USD |

![Comparaisons](comparaisons.svg)

## Parc A puis B

Source : `brut.json`, intervalles.csv, segments A/B (usd_fictifs), C dérivé de B sans échec, duree_s / 3600

Le temps du parc double à prix fixe.

**Autre explication.** En réel le tarif ou les remises peuvent changer.

**Pour trancher.** Comparer quantité et prix effectif de la même référence.

## Coût en temps des tentatives

Source : `brut.json`, intervalles.csv, segments A/B (reserve_par_succes_h), C dérivé de B sans échec, duree_s / 3600

Les échecs augmentent le temps réservé à livraisons constantes.

**Autre explication.** Des succès plus longs auraient aussi cet effet.

**Pour trancher.** Séparer les durées par état et par job.

## Parc hors tentatives

Source : `brut.json`, intervalles.csv, segments A/B (libre_h), C dérivé de B sans échec, duree_s / 3600

Du temps reste alloué sans job.

**Autre explication.** Une réserve peut protéger un délai de réponse.

**Pour trancher.** Relier les créneaux à une demande et à un objectif.

## Retrait des échecs seul

Source : `brut.json`, intervalles.csv, segments B/C (usd_fictifs), C dérivé de B sans échec, duree_s / 3600

La capacité reste allouée.

**Autre explication.** Un autre mécanisme pourrait la libérer automatiquement.

**Pour trancher.** Observer la fin de facturation côté fournisseur.

## Portée de la décision

Signal B : VERIFIER_CAPACITE. Examiner les segments libres et le propriétaire des processus avant toute action.

Segments et prix inventés. Le drapeau PID ne prouve ni calcul, ni fuite, ni cause de maintien du nœud.
