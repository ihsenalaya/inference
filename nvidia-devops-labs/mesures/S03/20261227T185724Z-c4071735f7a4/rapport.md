# S03 · Simulation FIFO et rejeu indépendant de mesures AKS du 27/12/2026

Campagne 20261227T185724Z-c4071735f7a4. Du 2026-12-27T18:57:24.917856+00:00 au 2026-12-27T18:57:25.012752+00:00.
Durée de collecte locale ou de rejeu : 0,0248868 s. 16 lignes brutes, échauffements éventuels compris.
La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.

[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)

Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.

Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.

| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |
|---|---:|---:|---:|---:|---:|---|
| Simulation · début de C, quota 1 puis 2 | 135 | 75 | -60 | 60 | -44,4444 % | s |
| Simulation · début de C, quota 2 puis 3 | 75 | 75 | 0 | 0 | 0 % | s |
| Coût fictif des deux cartes, quotas 1 puis 2 | 0,1 | 0,0666667 | -0,0333333 | 0,0333333 | -33,3333 % | USD |
| Archive AKS · moyenne du premier texte, appels 1 puis 2 | 1,3675 | 0,4745 | -0,893 | 0,893 | -65,3016 % | s |

![Comparaisons](comparaisons.svg)

## Simulation · début de C, quota 1 puis 2

Source : `brut.json`, job C, debut_calcul_s pour quota 1 puis 2

La seconde place autorise deux travaux simultanés.

**Autre explication.** Une contrainte d’affinité pourrait également réduire le parallélisme.

**Pour trancher.** Comparer les conditions Admitted des Workloads et PodScheduled des Pods.

## Simulation · début de C, quota 2 puis 3

Source : `brut.json`, job C, debut_calcul_s pour quota 2 puis 3

C attend le placement au lieu de l’admission. Le début reste inchangé.

**Autre explication.** Une contrainte d’affinité pourrait également réduire le parallélisme.

**Pour trancher.** Comparer les conditions Admitted des Workloads et PodScheduled des Pods.

## Coût fictif des deux cartes, quotas 1 puis 2

Source : `brut.json`, 2 × max(fin_s) par quota × tarif_fictif_usd_h / 3600

Une file plus courte réduit ici la durée provisionnée jusqu’à extinction immédiate.

**Autre explication.** Un pool qui reste allumé toute la journée coûterait autant dans les deux cas.

**Pour trancher.** Rapprocher les horaires réels des instances avec les quantités facturées par Azure.

## Archive AKS · moyenne du premier texte, appels 1 puis 2

Source : `brut.json`, results/2026-12-27-aks-t4/mesures.json → direct[].requests[].ttft_s, deux cartes par rang

Le second texte commence plus vite sur ces deux paires.

**Autre explication.** Ordre de passage, cache du préfixe et tunnels influencent aussi la mesure.

**Pour trancher.** Alterner préfixe identique et nouveau après mise en température, sur trois séries indépendantes.

## Portée de la décision

Le plafond, la capacité et la disponibilité du modèle interviennent à des instants distincts.

Aucun contrôleur Kueue ni autoscaler exécuté. Un redémarrage AKS archivé, deux paires de requêtes directes. Taux fictif hors CPU, disques et réseau.
