# S11 · Guide formateur et fiche de décision

[Cahier](../../labs/S11/README.md) · [Hypothèses et calcul](../../labs/S11/experience.py)

[Rapport du 27 décembre 2026](../../mesures/S11/20261227T185729Z-1b39d09c2a64/rapport.md) · Les six lignes représentent six hypothèses, sans mesure de consommation.

**Avant la réponse.** Exiger un calendrier, une unité de facturation et une définition de « prêt ». Demander ensuite au candidat s'il protège une obligation, un revenu ou un temps de confort. Les montants suivants sont entièrement fictifs.

## Bilan de référence sur 30 jours

Deux cartes × 4 h/j × 30 jours donnent 240 GPU-h. Deux cartes × 24 h/j × 30 jours donnent 1 440 GPU-h. L'écart est 1 200 GPU-h, soit +500 % du scénario planifié. Le coût continu est six fois le coût planifié.

| Prix fictif USD/GPU-h | 4 h, USD | 24 h, USD | Surcoût USD | Événements à 2 000 USD évitables |
|---:|---:|---:|---:|---:|
| 30 | 7 200 | 43 200 | 36 000 | 18 |
| 35 | 8 400 | 50 400 | 42 000 | 21 |
| 40 | 9 600 | 57 600 | 48 000 | 24 |

Source des hypothèses, observations 1, 3 et 5 produites par `run`. Soustraire les montants pour obtenir la perte mensuelle qu'il faudrait éviter afin d'atteindre l'équilibre. Diviser par la perte évitable par événement et arrondir à l'entier supérieur. À égalité exacte, pas de gain financier. Pour une économie stricte, dépasser le seuil.

**Préparation facturée en plus.** Les observations 2, 4 et 6 portent le temps planifié à 255 GPU-h. Le coût passe à 7 650, 8 925 ou 10 200 USD, soit +6,25 % par rapport aux 4 heures. Au prix central, le surcoût du continu tombe de 42 000 à 41 475 USD, soit −525 USD et −1,25 %. Le seuil entier reste 21 incidents. L'hypothèse concurrente est une réservation facturée sur une autre assiette. Vérifier les lignes de consommation et les engagements avant d'utiliser ce modèle. Les 15 minutes sont hypothétiques et ne proviennent d'aucune campagne Azure.

**Diagnostic inédit.** La perte brute mensuelle est de 48 000 USD. Si douze événements ne dépendent pas du GPU, la part évitable atteint au mieux 24 000 USD. Face à un surcoût de 42 000 USD, il manque au moins 18 000 USD. Au prix central, privilégier la plage planifiée si le client accepte le délai hors plage. Reconsidérer en cas d'obligation de disponibilité, de changement de profil ou de pertes réellement évitables supérieures au seuil. Contrôler les événements par cause et horaire, mesurer le temps jusqu'à la première réponse correcte et examiner les dépendances communes.

## Correction de code

```python
def occurrences(surcout, perte, fraction_evitee_pct):
    if any(type(n) is not int or n < 0 for n in (surcout, perte, fraction_evitee_pct)):
        raise ValueError("Entier non négatif requis")
    if fraction_evitee_pct > 100:
        raise ValueError("Pourcentage incohérent")
    if not surcout:
        return 0
    gain = perte * fraction_evitee_pct
    return (100*surcout + gain - 1) // gain if gain else None
```

Le facteur 100 maintient les unités et évite un arrondi intermédiaire. Pour vérifier n, contrôler que n × gain couvre 100 × surcoût et que (n − 1) × gain n'y parvient pas si n est positif.

## Restitution

**Direction.** « Au prix fictif central, la garde permanente ajoute 42 000 USD par mois. Aujourd'hui nous n'avons identifié que 24 000 USD de pertes potentiellement évitables. Je recommande le créneau planifié sous réserve de vos engagements hors horaires. » *I would keep scheduled capacity and revisit the decision when the avoidable monthly loss exceeds the premium.*

**Plateforme.** Immédiat, documenter le créneau et mesurer les demandes hors horaires. Durable, automatiser un démarrage anticipé avec vérification applicative et plan de retour, uniquement après autorisation. Prévention, revue mensuelle FinOps des volumes, des prix et des incidents. À 100 GPU, comparer des pools mutualisés et des réserves par classe de service. À 1 000, modéliser les pointes corrélées, la capacité perdue par région et les engagements de prix au lieu d'extrapoler une paire de cartes.

**Rappels.** 1. Une vraie réponse validée par le chemin attendu. 2. Seulement la perte que le changement de capacité évite. 3. Aucun seuil fini si le surcoût est positif, zéro si les options coûtent déjà autant.

**Variante autonome.** Deux cartes, 8 heures par jour contre 24, 30 jours, 35 USD/GPU-h. Chaque panne évitable coûte 1 500 USD. Attendre la réponse puis vérifier 480 contre 1 440 GPU-h, 33 600 USD supplémentaires et 23 événements minimum. Vérifier que le candidat distingue hypothèse et facture, justifie son seuil, présente une objection crédible et demande une mesure de contrôle.
