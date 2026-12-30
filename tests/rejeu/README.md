# Rejouer les mêmes demandes sur une T4

[Module 1, partie C](../../docs/formation/01-comparer-deux-reglages.md) · [Dossier de la séance](../../results/2026-12-30-aks-t4-rejeu-bc/)

## Vérifier les chiffres sans machine Azure

Utilisez Python 3.10 ou plus récent depuis la racine du dépôt. Les commandes lisent les fichiers du lab et régénèrent les trois fichiers dérivés. Les CSV d’origine restent intacts.

```bash
D=results/2026-12-30-aks-t4-rejeu-bc
python3 tests/test_rejeu.py
python3 tests/analyse_rejeu.py "$D"
python3 tests/rejeu/verifier.py "$D"
python3 tests/rejeu/graphique.py "$D"
```

[Le test local](../test_rejeu.py) utilise des données fictives temporaires. Il vérifie notamment qu’une demande modifiée rend la paire invalide. [L’analyse](../analyse_rejeu.py) charge les trois rapports historiques A et les mesures de B et C. Elle calcule le p95 par interpolation entre les deux délais entourant le rang recherché. Pour 300 réponses classées de la plus rapide à la plus lente, on avance de 95 % sur les 299 intervalles. On prend le délai de rang 285, puis 5 % de l’écart jusqu’au rang 286.

[Le contrôle](verifier.py) régénère les demandes, compare les empreintes des CSV, vérifie les arguments du moteur et contrôle la chronologie. [Le graphique](graphique.py) représente les paires complètes après vérification de toute la séance. Un passage annoncé qui manque ou dont les données ont changé fait échouer le contrôle.

[La lecture du cours](lecture.py) recalcule les chiffres utilisés dans la [formation](../../docs/formation/README.md) : température de la carte, comparaison de C01 et C02 minute par minute, questions les plus longues, vitesse de lecture et relances de vLLM. Elle n’écrit aucun fichier. Lancez `python3 tests/rejeu/lecture.py results/2026-12-30-aks-t4-rejeu-bc`.

Sur Windows, vous pouvez aussi utiliser PowerShell.

```powershell
$D = "results/2026-12-30-aks-t4-rejeu-bc"
python tests/test_rejeu.py
python tests/analyse_rejeu.py $D
python tests/rejeu/verifier.py $D
python tests/rejeu/graphique.py $D
```

## Quelles sont les 300 questions ?

Ce sont des **entrées synthétiques pour chronométrer le service**. On envoie des listes d’identifiants de tokens au point d’accès `/v1/completions`. La longueur est ainsi fixée avant l’envoi. Ces demandes n’évaluent ni la pertinence ni la justesse des textes produits.

Dans [`client.py`](client.py), `workload` utilise une graine fixe pour choisir les longueurs dans les bornes du profil [`steady.yaml`](../../gitops/bench/profiles/steady.yaml). Un autre tirage déterministe crée le contenu de chaque entrée. Pour afficher la première demande mesurée sur votre poste, placez-vous à la racine du dépôt et exécutez cet extrait dans Python.

```python
import sys
sys.path.insert(0, "tests/rejeu")
from client import workload

ligne, corps = next(workload("measure", 300))
print(ligne)
print(corps.decode())
```

Le client vérifie les empreintes SHA-256 des corps générés avant de démarrer. Les 60 entrées d’échauffement utilisent une autre graine. Le client attend que toutes leurs réponses soient terminées, puis démarre un nouveau chronomètre pour les 300 entrées de mesure. Les départs sont espacés d’une seconde, indépendamment de la fin des réponses précédentes.

Chaque connexion reçoit le texte par fragments. Le client mesure le temps avant le premier fragment de texte non vide, puis le temps jusqu’au marqueur de fin `[DONE]`. Le nombre de tokens provient de la rubrique `usage` renvoyée par vLLM. L’empreinte de sortie porte sur le texte assemblé. La forme exacte du texte peut varier même à température zéro. Une égalité de longueur ne garantit pas une égalité de contenu.

## Comment le lab a produit les fichiers

```text
Poste du lab   pilote.py envoie le nom de l’essai au Pod CPU
                         ↓
Pod CPU        superviseur.py lance client.py et lit les compteurs vLLM
                         ↓   une demande par seconde
Pod GPU        service.py gère vLLM, qui génère les réponses
                         ↓
Poste du lab   pilote.py récupère les deux CSV et le compte rendu du passage
```

- [`pods.py`](pods.py) décrit deux Pods temporaires dans `inference`. Le premier fonctionne sur le nœud CPU. Le second demande une T4 et utilise l’image du [lab](../../gitops/serving/chart/values.yaml). Ils ne publient aucun port externe.
- [`service.py`](service.py) démarre Qwen 7B AWQ et vérifie que le modèle attendu figure dans `/v1/models`. Il relance le moteur au changement de réglage. Deux passages consécutifs du même réglage réutilisent le moteur. Le cache de préfixes est désactivé dans les deux cas pour empêcher le rejeu de bénéficier d’un préfixe déjà traité.
- [`pilote.py`](pilote.py) orchestre les passages B et C. B laisse vLLM choisir la limite de séquences. C ajoute uniquement `--max-num-seqs 16`. La limite concerne les séquences que le moteur peut traiter ensemble. Une demande supplémentaire peut attendre. On ne fixe pas le nombre de clients à seize.
- [`superviseur.py`](superviseur.py) lit les compteurs `/metrics` côté serveur environ toutes les trois secondes. Ces relevés incluent l’échauffement. Une file très courte entre deux relevés peut passer inaperçue.
- Le lancement et l’arrêt d’AKS sont gérés séparément. Ces scripts ne provisionnent aucune VM. Les Pods exigent un cluster de test avec une carte libre et les labels du lab. Les mesures d’une nouvelle séance doivent être enregistrées dans un dossier distinct.

## Pourquoi comparer par paire ?

Dans une paire, on mesure le délai p95 de B et celui de C, puis on calcule **C − B**. L’ordre prévu alterne B puis C et C puis B. Les 300 demandes servent à calculer un p95 par passage. On dispose donc d’une différence par paire.

Le [journal de la séance terminée](../../results/2026-12-30-aks-t4-rejeu-bc/seance.json) indique les sept passages réalisés. Le programme vérifie qu’ils suivent le début exact du plan. Les résultats décrivent les trois paires complètes. On conserve C04 dans le résumé de C. Il est absent du tableau comparatif `paired.summary`. Pour éviter de mélanger deux séances, le pilote refuse de relancer des mesures dans ce dossier.

Le [protocole initial](../../results/2026-12-30-aks-t4-rejeu-bc/protocole.json) prévoyait un intervalle de confiance exploratoire à 95 % avec dix différences et la loi de Student. Sa marge aurait été `2,262 × écart-type des dix différences ÷ √10`. Le facteur 2,262 correspond à neuf degrés de liberté. Ce calcul reste désactivé pour la séance écourtée. Les essais partagent un GPU, parfois le même processus, et peuvent être liés dans le temps.

Les p95 de A proviennent directement d’inference-perf. Son chemin passe par LiteLLM et les demandes individuelles ont disparu. A sert à décrire une séance antérieure. Le seul contraste contrôlé ici est celui de B et C.
