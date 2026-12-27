# 05 · Reproduire le test et défendre la décision

[Parcours](README.md) · [Fiche d’incident](04-incidents.md) · [Atelier interactif](atelier.html)

**Épreuve de 35 minutes.** Votre responsable veut ouvrir le service à 10 h. Le tableau de bord affiche deux T4 et les machines sont prêtes. Vous devez proposer une heure de démarrage, choisir les contrôles de réouverture et justifier ce que vous pouvez promettre. Toutes les réponses se trouvent dans [l’archive](../../../results/2026-12-27-aks-t4/mesures.json).

## Ce que le client doit entendre

**« Est-ce que cela marche ? »** Demandez quel usage il compte ouvrir. Les observations du lab permettent trois réponses différentes.

| Attente du client | Fait vérifiable | Réponse à donner |
|---|---|---|
| Ouvrir la démonstration du matin | Chaque copie a terminé deux appels et LiteLLM en a terminé un | « Nous avons vérifié ces chemins pendant cette séance. » |
| Garantir le délai à tous les utilisateurs | Le matin du 27, un seul appel traverse LiteLLM | « Il nous faut une série représentative de vos questions et de vos pics. » |
| Confirmer la reprise après les calculs du soir | La configuration est restaurée, puis AKS est arrêté | « Je peux confirmer la configuration et l’arrêt. Nous n’avons pas envoyé de nouvelle question après restauration. » |

Retrouvez les [cinq flux du matin](../../../results/2026-12-27-aks-t4/README.md) et les [derniers événements du soir](../../../nvidia-devops-labs/formateur/chronologie.json). Pour l’entretien, commencez par une seule phrase fondée sur le besoin du client. Gardez les horaires, le rôle de chaque composant et l’incertitude pour sa relance. [Travailler la version anglaise](../../../nvidia-devops-labs/labs/S12/README.md).

## 1. Calculer le temps de préparation · 8 min

Une **sonde** est un petit test qui vérifie un comportement. Un pod prêt a passé les contrôles de préparation configurés. Un utilisateur peut encore attendre si une passerelle, le routage ou une autre dépendance échoue. Prenez une feuille et écrivez quatre heures pour la carte B, puis calculez les écarts.

| Événement | Heure UTC |
|---|---|
| Demande de démarrage | 09 h 13 min 23 s |
| Nœud B prêt | 09 h 17 min 06 s |
| Placement du pod B | 09 h 23 min 35 s |
| Pod B prêt | 09 h 26 min 45 s |

**Questions.** Combien de temps s’écoule avant que la machine soit prête, avant que le pod soit placé, puis avant que le modèle soit prêt ? À quelle heure faudrait-il lancer la même séquence si les délais se répétaient exactement ?

<details>
<summary>Vérifier le calcul et les hypothèses</summary>

- Du départ au nœud prêt, 223 s. Puis 389 s pour parvenir au placement. Puis 190 s jusqu’au pod prêt.
- La somme vaut 802 s, soit 13 min 22 s. L’autre copie est prête sept secondes plus tôt. Les deux cartes se préparent en parallèle. Le dernier réplica fixe l’heure à laquelle les deux sont prêts.
- En soustrayant 13 min 22 s de 10 h, on obtient **09 h 46 min 38 s**. Cette projection arrive juste à la préparation des pods. Il manque le temps pour valider la passerelle, corriger une panne éventuelle et absorber la variabilité.
- Pour choisir un horaire opérationnel, relevez plusieurs démarrages à froid et à chaud, avec le même périmètre et les mêmes critères. Mesurez jusqu’à une réponse complète sur le chemin client. Convenez avec l’équipe du risque de retard acceptable et du coût d’un démarrage plus tôt.

</details>

## 2. Comprendre ce que le code vérifie · 8 min

Lancez les commandes depuis la racine du dépôt. Elles lisent les fichiers locaux.

```bash
make replay-t4
python3 -B labs/replay_t4.py --json
python3 -B -m unittest discover -s labs -p 'test_replay_t4.py' -v
```

Dans [le programme de rejeu](../../../labs/replay_t4.py), cherchez `analyze`. Retrouvez la ligne qui calcule chaque durée. Le programme rapproche les noms complets de nœuds et de pods. Il vérifie que les deux réplicas ont réellement des hôtes différents, que DCGM les associe aux mêmes machines et que les flux contiennent du texte.

**Contre-épreuve.** Que doit faire le contrôle si le client a reçu une réponse incomplète ? Lancez cette expérience. Elle modifie uniquement une copie en mémoire.

```bash
python3 -B - <<'PY'
from labs.replay_t4 import load, analyze
session = load()
session["gateway"]["done"] = False
try:
    analyze(session)
except ValueError as erreur:
    print("Incohérence détectée", erreur)
else:
    raise SystemExit("Une réponse incomplète a été acceptée")
PY
```

Le test doit signaler un flux incomplet. Remplacez la ligne de modification par `session["shutdown"]["gpu_instances"] = 1`. Expliquez pourquoi un bon résultat d’inférence ne suffit pas à clôturer la séance du lab.

## 3. Définir un critère de réouverture · 9 min

Un **indicateur de service** ou SLI mesure ce que le service fait pour l’utilisateur. Un **objectif de service** ou SLO fixe une cible et une période. Commencez par un calcul élémentaire avant de parler de pourcentages sur un mois.

**Exercice fictif.** Sur les quatre appels directs, une réponse compte si le premier fragment arrive en 1 seconde au plus, si le flux se termine en 3 secondes au plus et si le client reçoit du texte. Appliquez séparément la même règle à la question via LiteLLM. Ces seuils sont choisis pour l’exercice.

| Chemin | Premier texte | Fin du flux |
|---|---:|---:|
| A1 | 1,366 s | 2,630 s |
| A2 | 0,482 s | 1,814 s |
| B1 | 1,369 s | 2,648 s |
| B2 | 0,467 s | 1,811 s |
| LiteLLM | 0,935 s | 2,391 s |

<details>
<summary>Comparer succès technique et délai utile</summary>

Les quatre appels directs ont produit du texte jusqu’à la fin du flux. Deux seulement sur quatre respectent les deux délais. A1 et B1 dépassent une seconde au premier texte. L’unique appel LiteLLM respecte les deux seuils. Gardez les deux populations séparées, car les appels directs contournent des composants que traverse l’utilisateur.

Pour rouvrir le lab de démonstration, je vérifie le placement des deux copies, les réponses directes, le flux via LiteLLM et la disponibilité des mesures. Pour un lancement à grande échelle, il resterait à tester des questions variées, des utilisateurs simultanés et les erreurs sous charge. L’[exercice sur les 810 requêtes](../../../labs/06-inference/README.md) permet de préparer cette deuxième décision.

</details>

## 4. Entretien blanc · 10 min

**Question.** « À 09 h 19, votre collègue voit deux cartes dans Azure et deux pods en attente. Il veut commander un troisième GPU. Que faites-vous ? » Prenez 90 secondes. Votre binôme choisit une relance.

- « Pourquoi le pilote peut-il fonctionner alors que Kubernetes refuse le placement ? »
- « Votre GPU affiche 0 % après l’essai. Comment démontrez-vous qu’il a servi ? »
- « Le second appel est plus rapide. Comment isoler l’effet du cache ? »
- « Comment montrez-vous que les coûts de calcul ont cessé ? »

<details>
<summary>Exemple de réponse orale</summary>

« À 09 h 19, le modèle attend son placement. Je vérifie d’abord ce que Kubernetes annonce pour chacun des nœuds et ce que demandent les pods. Je regarde ensuite le pilote NVIDIA, les tests CUDA et le device plugin. Ce dernier annonce la ressource GPU à Kubernetes. Sur les deux machines, ces étapes étaient encore en cours. Les calculs CUDA ont réussi et chaque copie a ensuite obtenu une carte. Ajouter une machine aurait aussi demandé d’y installer le pilote.

J’ai vérifié que DCGM associe chaque carte à son pod et que chaque serveur termine deux réponses. Puis le chemin via LiteLLM a fourni du texte en 0,935 seconde. Les deux copies étaient prêtes en 13 minutes et 22 secondes. Pour décider du temps de préchauffage à garantir, je répéterais l’essai. Après la démonstration, j’ai contrôlé l’arrêt d’AKS et les deux groupes de machines à zéro. »

</details>

| Barème | 2 points si vous… |
|---|---|
| Impact | distinguez un service en préparation d’une panne constatée par un utilisateur |
| Hypothèse | citez une autre explication possible et la mesure qui la départage |
| Diagnostic | reliez pilote, plugin, placement et préparation du modèle avec deux horaires |
| Validation | expliquez ce que prouvent les appels par copie et le contrôle de bout en bout |
| Limites | nommez une donnée manquante, le prochain test et la vérification des coûts |

Attribuez 1 point si la notion est présente sans preuve et 0 si elle est absente. Reprenez l’oral avec la [question 7 du simulateur](../../../labs/07-interview/entretien.html#q7). Pour un entretien en anglais, essayez ensuite « Both nodes are Ready, yet the inference pods are Pending. Which evidence would you collect before adding capacity? »

## Annexe · Refaire les cinq appels sur un lab déjà autorisé et actif

Cette partie est facultative. Le cluster de la séance a été arrêté. Le [code de la sonde](../../../labs/06-inference/probe_t4.py) fonctionne sous Linux ou WSL sur une plateforme de test déjà disponible. Il n’effectue aucune création d’infrastructure. Pour découvrir ses options hors ligne, lancez `python3 -B labs/06-inference/probe_t4.py --help`.

1. Vérifiez le contexte de test, la disponibilité des deux T4 dédiées et le scénario `baseline-7b`. Choisissez une fenêtre sans trafic concurrent pour interpréter les compteurs. Le nom du cluster peut être différent sur un autre poste.
2. La sonde a besoin des droits de lister les nœuds et les pods, d’ouvrir les tunnels locaux et de lire le secret `gateway/litellm-keys`. Elle utilise la clé `lab-bench` en mémoire. Si ces droits manquent, restez sur le rejeu hors ligne. Ne copiez aucune clé dans le support.
3. **La dernière commande envoie cinq requêtes réelles.** Confirmez d’abord que le contexte affiché désigne votre lab actif et que ce test est autorisé.

```bash
kubectl config get-contexts -o name
CTX=inflab-aks
python3 -B labs/preflight.py --context "$CTX"
```

```bash
python3 -B labs/06-inference/probe_t4.py --context "${CTX:?}" --send-five
```

Le programme envoie la même question publique deux fois par copie, puis une fois via LiteLLM. Il affiche les valeurs des compteurs avant et après les requêtes (`before` et `after`), le temps jusqu’au premier texte et la durée totale. Si la hausse d’un compteur est différente de deux, vérifiez le trafic concurrent, les redémarrages et les étiquettes. En cas d’échec en cours de route, des demandes peuvent déjà avoir été servies. Lisez les résultats disponibles avant de relancer. Comparez au relevé Prometheus du [chapitre 03](03-observer.md), après le prochain prélèvement.

**Clôture.** Fermez les tunnels manuels éventuels. La sonde ferme les siens. Si vous avez démarré le lab pour cet essai, suivez la procédure d’arrêt convenue du [guide d’exploitation](../../RUNBOOK.md) et contrôlez l’état final et les instances. Sur un environnement partagé, coordonnez l’arrêt avec son responsable. [Microsoft décrit le contrôle de l’état AKS et les limites des clusters arrêtés](https://learn.microsoft.com/en-us/azure/aks/start-stop-cluster).
