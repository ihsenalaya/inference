# LabSLOBurnFast

**Symptôme.** Pour la même classe et le même indicateur, le burn rate dépasse 14,4 sur 1 h et sur 5 min. À trafic régulier, ce rythme consomme plus de 2 % du budget d'erreur de 30 jours en une heure.

<!-- mots: ttft, cache kv, keda, burn rate, budget d'erreur, slo -->
> **Mots à connaître**
> - **TTFT** : *Time To First Token* : attente avant le premier token de la réponse. C'est ce que l'utilisateur ressent en premier.
> - **Cache KV** : Mémoire où le modèle garde ce qu'il a déjà « compris » du texte, pour ne pas le refaire à chaque token. Il vit dans la mémoire du GPU.
> - **KEDA** : Ajoute ou retire des pods selon la file d'attente de vLLM.
> - **Burn rate** : Vitesse de consommation du budget : 1 = on l'épuise juste à la fin de la fenêtre ; 14,4 = en ~50 h pour une fenêtre de 30 jours.
> - **Budget d'erreur** : La marge autorisée : 100 % − objectif. SLO à 95 % → 5 % de requêtes lentes tolérées.
> - **SLO** : Un objectif chiffré de qualité de service, par exemple « 95 % des réponses commencent en moins de 5 s ».
> - Tous les mots : [glossaire](../sre/GLOSSAIRE.md).
<!-- /mots -->

## Vérifications

- Dashboard « SLO par classe » : quelle classe, quel SLI (availability, ttft, e2e) ?
- `slo:burn_rate:5m` et `slo:burn_rate:1h` par classe et SLI.
- Cause côté serveur ou côté charge ? File vLLM (`lab:requests_waiting`), cache KV, surcharge (débit entrant > plateau).
- Une seule classe touchée : regarder le profil de cette classe (prompts plus longs ? débit plus haut ?).

## Leviers d'optimisation

- En cas de surcharge, limiter le débit de la classe dans LiteLLM. Vérifier les GPU disponibles et le scénario avant de demander un réplica. [KEDA](../services/keda.md) ajuste le nombre de pods sur les nœuds existants.
- Pour la classe RAG, mesurer le prefill et tester des prompts plus courts ou un modèle plus petit.
- Avant de modifier le SLO, vérifier que l'objectif correspond encore à l'usage.
