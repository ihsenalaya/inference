# S02 · Guide et correction après la tentative

[Cahier](../../labs/S02/README.md) · [Source de calcul](../../labs/S02/experience.py)

Présenter le symptôme puis attendre les deux hypothèses. Premier indice possible, distinguer un Pod créé d’un Pod placé. Second indice uniquement après essai, vérifier si deux séries désignent le même matériel.

## Ce que les faits permettent de dire

Notation T, A, G dans l’ordre tolérance, affinité, demande GPU. La simulation suppose un CPU et une T4 entièrement libres, aucun autre filtre.

| T | A | G | Candidats |
|---|---|---|---|
| 0 | 0 | 0 | CPU |
| 0 | 0 | 1 | aucun |
| 0 | 1 | 0 | aucun |
| 0 | 1 | 1 | aucun |
| 1 | 0 | 0 | CPU et T4 |
| 1 | 0 | 1 | T4 |
| 1 | 1 | 0 | T4, sans carte réservée |
| 1 | 1 | 1 | T4, une carte demandée |

Le rendu complet se lit avec `python labs/S02/manifestes.py --tolerance --affinite --gpu`. Appliquer au fragment une tolérance Equal sur la paire sku/gpu avec effet NoSchedule. Sous `requiredDuringSchedulingIgnoredDuringExecution.nodeSelectorTerms`, utiliser une expression `workload In [inference]`. Donner aux deux dictionnaires de ressources `nvidia.com/gpu: 1`. Une limite seule est également admise pour cette ressource. L’affinité protège ici le choix du pool si d’autres GPU apparaissent. Une tolérance de l’ensemble des taints serait trop permissive.

**Contrôle.** Passer la carte à occupée dans une copie de la simulation. La ligne 111 perd son candidat. Aucun changement de tolérance ne libère la carte. Vérifier les demandes des autres Pods et l’événement FailedScheduling avant d’envisager une capacité supplémentaire.

## Rejeu et diagnostic

Les [appels 7B](../../../results/2026-11-17-baseline-7b-interactive-class/requests.csv) et [1,5B](../../../results/2026-11-17-small-fp16-interactive-class/requests.csv) incluent 60 et 120 lignes hors fenêtre. Selon la [méthode du dépôt](../../../tests/goodput.py), prendre les 300 dernières secondes d’envoi, borne droite au dernier départ + 1 µs. Exclure les erreurs du numérateur et exiger premier texte ≤ 5 s et fin ≤ 30 s. Les 300 puis 600 demandes retenues arrivent à temps. Les 38 931 puis 85 089 tokens donnent 129,77 puis 283,63 tokens/s. Écart +153,86 tokens/s, environ +118,6 %. Les deux fichiers `server_window.json` indiquent 94,4444 et 100 % sur 270 s, soit +5,5556 points. Ce ne sont pas des fenêtres identiques. Les modèles et le trafic varient. Pour tester une causalité, garder le modèle, les prompts et l’image constants, aligner les horloges, répéter trois fois par rythme après chauffe.

Dans le cas inédit, contrôler les labels Pod et UUID de la métrique brute, le multiplexage du GPU et le compteur applicatif par Pod. Deux séries peuvent décrire la même activité physique. Les additionner donnerait 174 %, sans sens pour cette carte. Dédupliquer par UUID pour observer le matériel, garder le débit séparé par Pod pour le service. Si le Pod silencieux reçoit des entrées, contrôler la file et le calcul local suivant S01. Après correction, exiger un appel réussi adressé à chaque copie et une vue physique unique.

**Rejeu matériel conditionnel.** Un opérateur autorisé vérifierait contexte, namespace, label et taint attendus, absence d’autoscaling et de partage, absence de charge externe. Sur un environnement jetable il présenterait un seul JSON à la fois, enregistrerait l’UID attribué, PodScheduled, raisons et demande GPU, puis ferait retirer uniquement cet UID après sauvegarde. Un Pod non placé exige un arrêt extérieur à 60 s. Une limite d’exécution seule ne couvre pas toute l’attente. Le générateur dort pour tester le placement. Pour démontrer le calcul, reprendre S01. Aucun droit d’écriture fourni ici.

## Retour client et évaluation

*We found two views of one device. I would verify each replica directly before buying capacity.* Immédiat, vérifier la copie silencieuse. Durable, corriger la jointure et les règles de placement. Prévention, alerter sur les séries manquantes et l’attente client. À 100 GPU, valider par pool. À 1 000, agréger les séries de longue durée par pool et conserver les détails à court terme pendant l’enquête.

Rappels J+1, autorisation par tolérance et demande par ressource. J+7, vérifier la collecte puis tester directement la copie. J+21, mesurer à charge constante le débit dans les délais et la file. Variante sans aide, deux UUID différents mais une même étiquette Pod après redémarrage. Vérifier les intervalles et les identités successives avant d’attribuer les séries.

Un point par preuve fournie sur deux hypothèses, un test discriminant, une correction recontrôlée et un compromis client. Évaluer séparément anglais, clarté et précision. Aucun point automatique pour l’exécution du script.
