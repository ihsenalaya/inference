# S10 · Guide formateur et contrôle de bascule

[Cahier](../../labs/S10/README.md) · [Serveurs et mesure](../../labs/S10/experience.py)

**Relevé de référence.** Le [rapport local du 27 décembre 2026](../../mesures/S10/20261227T185728Z-ab57b05952d8/rapport.md) couvre six interruptions, trois par bras. Le champ `reprise_ms` de `brut.json` donne ces durées en millisecondes, arrondies ici au centième.

| Bras | Essai 1 | Essai 2 | Essai 3 | Effets pour chaque intention |
|---|---:|---:|---:|---:|
| Sans protection | 4,09 | 3,67 | 4,75 | 2 |
| Avec clé commune | 19,15 | 3,67 | 3,95 | 1 |

La médiane diminue de 4,0899 à 3,9489 ms, soit −0,141 ms ou −3,45 %. La variante a aussi la reprise individuelle la plus lente. La baisse du nombre d'effets est reproductible sur les trois paires. Ces six observations ne permettent pas d'attribuer un gain de vitesse à la clé.

Montrer d'abord `vie_b`, puis `modeles_froids` et `modeles_prets`. La réponse à la sonde de vie peut être 200 alors que la sonde de modèle vaut 503. Le test fait passer B à l'état prêt avant d'introduire la panne. La valeur de cette preuve se limite à l'état programmé dans la maquette.

**Trajectoire attendue, à vérifier dans chaque observation.** A et B prêts, priorité à A. A inscrit une opération et commence à répondre en 200. Seulement trois des sept octets annoncés arrivent. Le client observe un flux tronqué et conserve « bon » comme trace. Les sondes suivantes valent 503 et 200. Il lance une nouvelle requête vers B, puis remplace l'affichage partiel par « bonjour ». Ajouter les deux chaînes produirait « bonbonjour ». Après restauration, le routeur doit sélectionner A. Ce scénario vérifie le choix du retour, sans valider une remontée progressive de charge.

**Métriques.** Ouvrir les observations de la campagne courante et vérifier les trois paires, y compris les erreurs. `reprise_ms` part de l'injection juste avant la réponse partielle de A et finit après lecture complète de B. L'horloge monotone inclut la détection côté client, les sondes séquentielles et le nouvel appel. La médiane est la deuxième valeur triée sur trois. Reprendre les valeurs et écarts du rapport, jamais un p95. Si l'ordonnancement du poste change, le délai peut varier davantage que le coût de la clé. Un test dédié avec plus de répétitions serait nécessaire. Le critère principal est fonctionnel.

Pour la même intention, le témoin doit produire deux effets et la variante un seul, soit −1 et −50 %. Deux appels peuvent encore consommer du calcul. Le registre en mémoire ne démontre ni exclusion mutuelle distribuée ni sûreté après redémarrage. Vérifier la concurrence, la rétention et la perte d'une écriture lors d'une partition. En production, choisir une opération atomique, une clé liée au locataire et au contenu, et conserver l'état « en cours » ou le résultat final. Clarifier ce qui arrive lorsque le registre est inaccessible.

**Différence avec Azure.** Le programme utilise un seul client et sonde immédiatement les deux origines. Front Door évalue ses propres échantillons de santé. La priorité 1 précède 2 parmi les origines admissibles. Quand toutes les sondes échouent, [la documentation Microsoft](https://learn.microsoft.com/en-us/azure/frontdoor/health-probes) décrit une distribution circulaire sur toutes les origines. Le routeur pédagogique renvoie alors None. Les tentatives automatiques [ont des conditions](https://learn.microsoft.com/en-us/azure/frontdoor/routing-methods), particulièrement après l'envoi des en-têtes. Ne pas promettre le transfert d'un flux établi. Prévoir un mécanisme applicatif de reprise ou un nouveau résultat intégral.

**Diagnostic inédit.** Demander les journaux d'origine par version et le nom de destination déjà configuré. Si la même entrée Front Door est utilisée et les deux sondes de modèle échouent, la distribution sur les deux origines est cohérente. Un DNS obsolète est une hypothèse distincte à vérifier par résolution et journaux d'entrée. Protéger la passerelle avec une erreur temporaire explicite, temporisation et limite de relances. Revenir après vérification d'une génération complète, d'une écriture unique et de la capacité en charge. Restaurer d'abord la compatibilité modèle et application.

## Correction et compte rendu

```python
def choisir(sondes):
    for origine, etat in zip(("A", "B"), sondes):
        if etat == (200, 200):
            return origine
    return None
```

« Une réponse commencée a été interrompue. Le client peut recommencer avec la même intention. Nous avons vérifié localement l'intégrité de la seconde réponse et le comptage de l'opération. Le délai régional reste à mesurer. » Immédiat, limiter les appels en échec et signaler les flux partiels. Durable, valider la version attendue et rendre les effets idempotents. Prévention, exercice périodique avec journal d'effets et test de retour. À 100 GPU, valider la capacité de secours par modèle. À 1 000, décaler les relances, limiter les admissions, vérifier la capacité du registre et les dépendances communes.

**Rappels.** 1. Choisir l'origine d'une nouvelle demande. 2. La complétude d'une réponse en cours. 3. La clé d'intention métier, tandis que chaque tentative reçoit sa propre trace.

**Variante autonome.** Deux origines prêtes, la première a validé le débit du compte juste avant une rupture de liaison au registre. Le client attend. Évaluer la capacité à distinguer état inconnu et échec avéré, vérifier l'écriture avant toute relance à effet, contrôler la réponse et expliquer le compromis disponibilité/cohérence. *The backup accepts new requests. A partial response still needs a client-side recovery policy.*
