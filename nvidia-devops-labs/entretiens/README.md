# Trois entretiens en anglais

[Retour au parcours](../PARCOURS.md) · [Grille de travail](grille.csv) · [Cas personnel à compléter](RuntimeGuard.md) · [Brief client](client.md)

Les questions sont un entraînement privé inspiré du programme que tu as fourni. Les durées et les thèmes ne prédisent pas le processus de sélection de NVIDIA. [Informations générales de NVIDIA](https://www.nvidia.com/en-us/about-nvidia/careers/how-we-hire/).

## Choisir une séance

Depuis `nvidia-devops-labs/`, lancer une commande. Dire sa réponse à voix haute, puis taper une phrase fidèle à son raisonnement. La relance locale dépend des mots employés. Elle ne juge pas la justesse du propos. Le programme ne persiste ni transcription ni score. Quitter avec Ctrl+C. Reprendre par exemple avec `python entretiens/oral.py 2 --debut 9`. Ajouter `--variante b` au second passage.

| Commande | Cadre de la séance |
|---|---|
| `python entretiens/oral.py 1` | 45 min. Q1 à Q6. Découverte du besoin, dessin de la plateforme, capacité et changement Linux |
| `python entretiens/oral.py 2` | 45 min. Q7 à Q11. Les observations arrivent par étapes. Ouvrir [exercice.py](exercice.py) seulement quand demandé |
| `python entretiens/oral.py 3` | 30 min. Q12 à Q14. SLO, panne régionale et arbitrage. Prévoir une réponse de 90 s et une autre de 5 min |

Les durées sont des repères. Le minuteur ne coupe pas la parole. Les indices du deuxième passage peuvent décrire un autre aspect du problème. Ne pas lire le CSV de cas à l’avance.

**Avec un interlocuteur humain ou dans ce chat**, demander « Lance le round 2 en anglais, variante A ». L’interlocuteur garde le guide fermé côté candidat. Il ne montre qu’une question, attend la réponse puis reprend un élément précis du raisonnement pour la relance. Il révèle une observation à la fois sur demande. Il laisse écrire et tester le code. Il corrige en français à la fin du round et demande une reformulation B2. Le mode conversationnel sert à la correction personnalisée.

## Noter après le dernier échange

Dupliquer la ligne de la grille pour chaque tentative indépendante. Pour chaque critère technique, indiquer 1 si un extrait précis le démontre, 0 s’il manque dans une réponse donnée. Une case vide signifie non évaluée. La note sur quatre est utilisable seulement lorsque les quatre critères ont été examinés.

- Hypothèses. Le candidat explicite au moins deux explications possibles et les contraintes.
- Mesure. Il prévoit deux résultats différents, donne l’unité et maîtrise le périmètre.
- Vérification. Il propose une action limitée et contrôle le résultat sur le même trajet utilisateur ou un test d’acceptation chiffré.
- Compromis. Il expose au client une conséquence, un coût et un motif de révision.

Pour l’anglais, noter séparément chaque dimension de 0 à 2. Vocabulaire : mot trompeur, terme acceptable, terme précis en contexte. Clarté : décision absente, décision tardive, décision immédiatement compréhensible. Précision : affirmation gratuite, limite partielle, mesure avec unité et incertitude. Ne jamais convertir l’accent en pénalité technique.

Après la restitution, enregistrer une erreur observable, sa correction proposée et la date de la prochaine variante dans [PROGRESSION](../PROGRESSION.md). Garder les éléments personnels hors Git, par exemple dans `entretiens/prive/`. Ne pas copier de transcription client, nom de compte, identifiant d’accès ou jeton.
