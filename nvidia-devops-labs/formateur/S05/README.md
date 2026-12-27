# S05 · Corrigé du formateur

## Profil CPU complémentaire

[Rapport du profileur PyTorch](../../mesures/S05/20261227T190653Z-01b24d16fdf0/rapport.md) · [Protocole](../../labs/S05/profil_cpu.md)

Les trois processus indépendants sur WSL ont mesuré une médiane de 19,77 ms par pas à 16 exemples en une fois, puis 31,74 ms en quatre groupes de 4. La différence de 11,97 ms représente +60,51 %. Le plus grand écart absolu constaté sur les pertes et les normes de gradient est inférieur à 0,00001. Le temps par pas peut augmenter en raison d’appels supplémentaires. Examiner le nombre de découpages et répéter en ordre inversé. Le troisième bras, qui recalcule les activations, semble plus rapide sur cette courte série. L’ordre fixe et la dispersion rendent une recommandation prématurée. Ces chiffres de CPU ne permettent de déduire ni la mémoire requise sur la carte ni le gain de vitesse sur une T4.

[Cahier](../../labs/S05/README.md) · [Campagne CPU de référence](../../mesures/S05/20261227T185725Z-3286f4dfdf58/rapport.md) · [Expérience](../../labs/S05/experience.py)

## Démontrer la reprise

Faire tracer deux colonnes, travail facturable et progression validée. Dans `brut.json`, choisir la graine 12 et répéter avec 13 et 14. Le témoin exécute 12 × 16 = 192 exemples. Les deux reprises ont perdu le pas 7, recommencent au curseur 96 puis terminent à 192. Elles calculent 208 exemples chacune, soit 16 supplémentaires (+8,33 %). Les éléments de `trace` conservent les deux passages. Ce surcroît de travail ne se convertit pas directement en coût.

Le poids prédit `w × x`. Pour chaque lot, on moyenne les contributions `x × (w × x − y)` sur 16 exemples. On ajoute 60 % de la vitesse précédente puis on retranche un dixième de la nouvelle vitesse au poids. La vitesse fait partie de l’histoire du modèle. La graine restaure le même jeu complet dans ce programme. Sur une vraie pile, restaurer aussi les générateurs aléatoires, l’échantillonneur et sa position par rang, la version des données, le scheduler et le scaler AMP s’ils existent.

En comparant B et C, `post_restart_peak` passe de 16 à 4 (−12, −75 %). Un seul pas d’optimiseur suit quatre micro-lots, la mémoire temporaire du modèle scalaire n’est pas instrumentée. Ne jamais annoncer −75 % de VRAM. Examiner graine par graine `final.weight`, `final.velocity` et `trace.cursor` selon le seuil du plan. Si les poids divergent dès la première mise à jour, comparer d’abord gradient et vitesse juste avant cette mise à jour. Un gradient identique et une vitesse différente orientent vers l’optimiseur. Une normalisation erronée peut aussi multiplier le gradient par quatre.

```python
def reprise_possible(checkpoint_step, cursor, micro, global_batch=16):
    values = checkpoint_step, cursor, micro, global_batch
    return (all(type(v) is int for v in values)
            and checkpoint_step >= 0 and global_batch > 0 and micro > 0
            and global_batch % micro == 0 and cursor == checkpoint_step * global_batch)
```

Tester une étape négative, `global_batch=0` et une chaîne. Ce contrat suppose un lot constant et une capture à la frontière de mise à jour. Un état JSON correct au niveau du schéma peut être faux. En production, valider le manifeste complet et sa provenance avant lecture.

La mesure de référence du 27 décembre 2026 à 18 h 57 min 25 s UTC donne une erreur quadratique médiane de 0,212741 à l’arrondi dans les deux conditions. L’écart de 2,78 × 10⁻¹⁷ en unité² (environ +1,30 × 10⁻¹⁴ %) est compatible avec un changement d’ordre des additions en virgule flottante. Comparer les poids et la vitesse à chaque pas sur les trois graines, car l’arrondi peut aussi masquer une légère divergence.

## 16 Go ou 12 Go

1. Obtenir la capture originale. Identifier libellé, portée, unité et instant. 16 milliards d’octets valent environ 14,90 Gio. L’unité seule ne justifie pas 12 Gio. Distinguer capacité annoncée, mémoire exposée et mémoire libre.
2. Si le total est cohérent et le libre réduit, corréler UUID, PID, contextes du pilote, autres utilisateurs et mode de partage. L’occupation d’un autre processus n’implique aucune fuite. Si le total est réduit, contrôler type de VM, éventuel profil de virtualisation et politique de l’application. Une T4 ne prend pas en charge MIG. Vérifier la [liste NVIDIA des cartes MIG](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/supported-gpus.html).
3. Dans `report.json`, `allocated_B` correspond aux tenseurs actifs et `reserved_B` au périmètre de l’allocateur. L’écart peut simplement représenter un cache réutilisable. Une hausse de `inactive_split_B` sur l’allocateur natif, des tentatives répétées et des blocs libres incompatibles avec la taille demandée justifient un examen. Comparer à formes fixes puis variables. Un objet référencé reste actif même après une libération du cache. Relever les pics après synchronisation et comparer les mêmes couches. La durée d’une passe profilée inclut un surcoût.
4. Multirégion. Au pas 175 le dernier état utilisable en B est 150. Perte potentielle de 25 × 12 = 300 s, soit 5 minutes. Dépassement de 2 minutes du RPO. Les 3 minutes imposent au plus 15 pas de retard total au rythme donné, copie incluse. Négocier le risque avant reprise. Préparer en B un environnement compatible et un lot de vérification. Publier le manifeste seulement après vérification des parties. Révoquer le bail de A avant de confier l’écriture à B. Mesurer aussi le RTO jusqu’au premier pas validé.

## Procédure et décision

**Immédiat.** Geler les relances, préserver le dernier état complet et isoler la première divergence. **Durable.** Restaurer l’état cohérent, reprendre avec accumulation vérifiée, comparer au témoin à curseur égal. **Prévention.** Tester les restaurations, surveiller le retard de réplication et le pic mémoire. À 100 GPU, répartir les parties et limiter les téléchargements simultanés. À 1 000, tester les défaillances partielles, la pression sur les métadonnées et le temps du rang le plus lent.

**Client, après tentative.** “We can resume from a verified checkpoint. The CPU test preserved training progress with smaller batches. We still need a GPU memory profile and a regional recovery drill before committing to a recovery time.”

**Variante autonome.** Les deux régions ont le même pas, la région B a reçu 63 fragments sur 64. Avec un lot global de 128, quatre rangs et des micro-lots de 8, annoncer une stratégie. Attendu du formateur, refuser le manifeste incomplet, chercher le précédent, calculer quatre accumulations par rang et vérifier l’ordre des exemples.

**Rappels.** J+1, état d’optimiseur, curseur et aléatoire. J+7, taille demandée, charge active et blocs de l’allocateur avec un contrôle à formes fixes. J+21, reprendre depuis le dernier état complet disponible dans la région de secours et chiffrer l’écart temporel.

Noter Q2 et Q10 séparément. Pour chaque réponse, un point si le candidat formule des hypothèses, un pour le test discriminant, un pour le contrôle après correction, un pour le compromis client. L’exécution par le formateur ne crédite aucun point.
