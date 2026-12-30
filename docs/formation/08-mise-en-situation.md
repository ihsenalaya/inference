# Module 8 · Prendre l’astreinte sur un chat qui ralentit

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-8) · [Glossaire](../sre/GLOSSAIRE.md)

**35 min · Étude de cas hors ligne.** Vous prenez l’astreinte, c’est-à-dire la responsabilité de traiter les incidents du service. L’équipe vous transmet ce message fictif.

> Quand la conversation s’allonge, le chat met parfois très longtemps à terminer. D’autres fois, il refuse ma question. On peut commander un deuxième GPU ou passer au petit modèle. Que fait-on ?

Votre livrable tient en **cinq lignes** pour la relève. Prenez la fiche finale du carnet. Notez votre hypothèse de départ avant de regarder les chiffres. Gardez les corrigés fermés jusqu’à votre décision.

Les deux essais et leurs mesures proviennent du dépôt. Le message, l’exercice d’alerte et les contraintes de décision sont inventés pour vous entraîner. Vous n’avez aucune commande à exécuter sur un cluster.

## 1. Qualifier la plainte · 5 min

Le banc simule des conversations où le texte des échanges précédents revient dans les questions suivantes. Les essais du 17 novembre 2026 utilisent la classe `multiturn`, un T4 et le trajet par LiteLLM. Le [profil du 7B](../../results/2026-11-17-baseline-7b-multi-turn-class/config.yaml) demande 0,5 requête/s, soit en moyenne une toutes les deux secondes, avec 60 s d’échauffement puis 300 s de mesure.

Pour cette classe, l’objectif du service porte sur **95 % des observations en 5 s ou moins pour le premier token**, et séparément **95 % en 30 s ou moins pour la fin**, sur 30 jours. Côté client, une réponse conforme doit réussir et respecter les deux délais.

Voici quatre lignes du [CSV du 7B](../../results/2026-11-17-baseline-7b-multi-turn-class/requests.csv), arrondies. Les numéros incluent l’en-tête du fichier. Les heures d’envoi et de fin sont deux repères du même chronomètre. Les lignes suivent un autre ordre que celui des départs. La 170 a été envoyée avant la 161.

| Ligne | Envoi (s) | Fin (s) | Tokens d’entrée enregistrés | TTFT (s) | Erreur |
|---:|---:|---:|---:|---:|---:|
| 66 | 22 398,888 | 22 405,832 | 1 220 | 0,727 | 0 |
| 140 | 22 544,374 | 22 574,506 | 3 010 | 2,328 | 0 |
| 161 | 22 617,993 | 22 618,137 | 0 | absent | 1 |
| 170 | 22 597,448 | 22 626,986 | 3 914 | 6,761 | 0 |

Pour chaque ligne, dites si elle est conforme, en retard au début, en retard à la fin ou en échec. La ligne qui se termine le plus vite est-elle une bonne expérience ?

<details>
<summary>Indice si vous hésitez</summary>

Commencez par `error`. Pour une requête réussie, comparez le TTFT à 5 s et la différence `end − start` à 30 s. Un TTFT absent ne vaut pas zéro.

</details>

## 2. Mesurer l’impact · 8 min

Voici les résultats client des deux modèles. Les temps sont les p95 des réussites. Les colonnes de retards comptent les réponses réussies qui dépassent le délai indiqué.

| Mesure | [7B AWQ](../../results/2026-11-17-baseline-7b-multi-turn-class/goodput.json) | [1,5B FP16](../../results/2026-11-17-small-fp16-multi-turn-class/goodput.json) |
|---|---:|---:|
| Envois sur 300 s | 150 | 150 |
| Échecs | 6 | 6 |
| Premier token en retard | 7 | 0 |
| Fin en retard | 9 | 0 |
| Réponses conformes aux deux délais, sans erreur | 128 | 144 |
| p95 du premier token | 4,26 s | 0,81 s |
| p95 de bout en bout | 30,13 s | 6,41 s |

1. Pour le 7B, quelle part des envois a obtenu une réponse conforme ? Combien de réponses conformes par seconde ?
2. Parmi les **seules réponses réussies** du 7B, quelle part respecte chaque délai ? Pourquoi le p95 du premier token peut-il sembler bon alors que de nombreux envois restent insatisfaisants ?
3. Combien de réponses 7B ont manqué **les deux** délais à la fois ? Montrez votre calcul.
4. Si vous remplaciez immédiatement le 7B par le 1,5B, quel problème resterait visible dans les mesures ?

<details>
<summary>Indice · Distinguer les deux populations</summary>

Pour une décision utilisateur, gardez tous les envois au dénominateur. Pour étudier les temps des réponses réussies, retirez les échecs. Une même réponse peut démarrer et finir en retard. Comparez la somme des retards au nombre de réponses réussies mais non conformes.

</details>

## 3. Chercher une cause et vérifier les limites · 9 min

**Pièce A · Les échecs.** Dans les rapports du [7B](../../results/2026-11-17-baseline-7b-multi-turn-class/stage_1_lifecycle_metrics.json) et du [1,5B](../../results/2026-11-17-small-fp16-multi-turn-class/stage_1_lifecycle_metrics.json), cherchez `400 - Context Window` sous `failures` puis `by_label`. Dans les deux cas, six échecs appartiennent à cette catégorie. Le message conservé signale une limite de **4 096 tokens** et une entrée d’au moins **4 097 tokens**, avant même de produire du texte.

La **fenêtre de contexte** est la quantité de texte que le modèle peut prendre en compte pendant la requête. Dans ce cas, le refus intervient dès la lecture de l’entrée. Le zéro enregistré sur la ligne 161 indique que le banc n’a pas comptabilisé de tokens pour cet échec.

**Pièce B · Les retards.** Voici un regroupement des 144 réponses réussies du 7B, calculé sur les envois sélectionnés. La coupure à 3 000 tokens sert à explorer cet essai. Elle ne constitue aucune limite officielle.

| Longueur de l’entrée | Réussies | Conformes | Début seul en retard | Fin seule en retard |
|---|---:|---:|---:|---:|
| Moins de 3 000 tokens | 96 | 96 | 0 | 0 |
| À partir de 3 000 tokens | 48 | 32 | 7 | 9 |

**Pièce C · Le serveur.** Sur [les 270 s estimées du relevé serveur du 7B](../../results/2026-11-17-baseline-7b-multi-turn-class/server_window.json), l’activité GPU moyenne vaut 77,8 %, la file moyenne `waiting` vaut 0 et le [maximum relevé](../../tests/run_window.py) d’occupation du cache KV atteint 43,37 %. Le p95 du premier token estimé par vLLM vaut 6,22 s.

1. Un deuxième GPU changerait-il à lui seul la limite d’entrée de chaque copie du modèle ? Si vous envisagiez une copie supplémentaire pour la file, quel intervalle de temps mesureriez-vous ?
2. Quelle part des réussites à entrée longue manque au moins un délai ? Donnez une hypothèse expliquant ces retards et un autre facteur qui pourrait fausser cette comparaison.
3. Le p95 serveur de 6,22 s et celui du client de 4,26 s permettent-ils de calculer le temps des passerelles ? Avez-vous une preuve de saturation durable ?

<details>
<summary>Manipulation facultative · Refaire le regroupement des deux CSV sans installer de bibliothèque</summary>

Avec Python 3, depuis la racine du dépôt dans Bash ou WSL, exécutez le bloc entier. Il lit les CSV et affiche les comptes. Le [calcul d’origine](../../tests/goodput.py) sélectionne les 300 dernières secondes **d’envoi**. Le bloc conserve aussi les erreurs à part pour éviter de les classer comme de petites entrées.

```bash
python3 - <<'PY'
from collections import Counter
import csv
from pathlib import Path

for modele in ("baseline-7b", "small-fp16"):
    dossier = Path("results") / f"2026-11-17-{modele}-multi-turn-class"
    with (dossier / "requests.csv").open(encoding="utf-8") as fichier:
        lignes = list(csv.DictReader(fichier))

    # Reprendre la sélection des envois de tests/goodput.py.
    fin = max(float(r["start"]) for r in lignes) + 1e-6
    bilan = Counter()
    for r in lignes:
        if not fin - 300 <= float(r["start"]) < fin:
            continue
        if r["error"] == "1":
            bilan["erreur"] += 1
            continue
        groupe = "long" if int(r["input_tokens"]) >= 3000 else "court"
        debut_tardif = not r["ttft"] or float(r["ttft"]) > 5
        fin_tardive = float(r["end"]) - float(r["start"]) > 30
        if debut_tardif and fin_tardive:
            motif = "deux retards"
        elif debut_tardif:
            motif = "début tardif seul"
        elif fin_tardive:
            motif = "fin tardive seule"
        else:
            motif = "conforme"
        bilan[groupe + " / " + motif] += 1

    print(modele, sum(bilan.values()), "envois")
    for cle, nombre in sorted(bilan.items()):
        print(" ", cle, nombre)
PY
```

Pour tester la solidité de votre hypothèse, remplacez `3000` par `3500` dans le bloc avant de le relancer. Si des retards changent de groupe, comment cela modifie-t-il votre confiance dans un seuil fixe ?

</details>

## 4. Décider sous contrainte · 5 min

**Simulation indépendante des deux essais.** À un autre moment, un collègue vous transmet les vitesses de consommation du budget d’erreur pour la même classe `multiturn` et le même indicateur `e2e`. Supposez les quatre séries présentes et le trafic suffisant.

| Règle | Période longue | Confirmation courte | Seuil à dépasser sur les deux |
|---|---:|---:|---:|
| Alerte rapide | 13 sur 1 h | 16 sur 5 min | 14,4 |
| Alerte lente | 6,5 sur 6 h | 7 sur 30 min | 6 |

Quelle condition est remplie ? Quelle procédure ouvrir ? Que faut-il encore vérifier pour savoir si l’équipe a reçu une notification ?

Vous avez maintenant le choix entre acheter une carte, changer de modèle ou préparer un essai ciblé. Indiquez une action immédiate qui aide les personnes bloquées et une expérience réversible. L’équipe veut conserver les informations importantes des conversations. Précisez comment vérifier cette contrainte et quand arrêter l’essai.

## 5. Rédiger la relève · 8 min

Écrivez les cinq lignes du [carnet](CARNET.md#module-8) en séparant les observations des hypothèses. Donnez au moins un nombre avec sa population, un point encore inconnu et un critère d’arrêt. Relisez votre première intuition. Qu’est-ce qui a changé ?

<details>
<summary>Corrigé 1 · Les comptes et les délais</summary>

- **66** finit en environ 6,94 s et commence à temps. Elle est conforme.
- **140** commence après 2,33 s mais finit après 30,13 s. Elle manque le délai de fin.
- **161** échoue après environ 0,14 s. Un refus rapide reste un échec.
- **170** commence après 6,76 s et finit après 29,54 s. Elle manque le délai initial seul.

Le 7B fournit **128 / 150 = 85,3 %** de réponses conformes et **128 / 300 ≈ 0,427 réponse conforme/s**. Sur les 144 réussites, **137 / 144 ≈ 95,14 %** commencent à temps et **135 / 144 = 93,75 %** finissent à temps. Le p95 du TTFT ignore les échecs et ne dit rien sur la fin.

Les réussites hors délai sont au nombre de 144 − 128 = **16**. Le chevauchement vaut 7 + 9 − 16 = **0** cette fois-ci. Le 1,5B atteint 144 / 150 = **96 %** et 0,48 réponse conforme/s, avec toujours six refus. La qualité du texte produit n’a pas été évaluée.

Ces proportions décrivent le client sur cinq minutes. Elles ne suffisent pas à juger les objectifs LiteLLM sur trente jours. Les codes 400 restent en dehors de la [règle de disponibilité du service](../sre/SLO.md), même si les utilisateurs subissent ces erreurs.

</details>

<details>
<summary>Corrigé 2 · Distinguer une cause établie d’une piste</summary>

**Refus.** Les rapports identifient un dépassement de contexte sur les deux modèles. Une deuxième copie avec la même limite refuserait la même entrée. Pour un besoin de capacité, chronométrez la décision d’ajout jusqu’au deuxième pod prêt, puis vérifiez qu’il traite effectivement du trafic. Pour les refus, il faut prendre en compte l’historique, les instructions, la question et la place à réserver à la réponse.

**Retards.** Dans le groupe long, 16 / 48, soit **un tiers**, manquent un délai. Une entrée plus longue peut demander davantage de calcul et occuper davantage de cache. Mais les conversations s’allongent au fil du test. La charge simultanée et le moment de l’envoi peuvent aussi changer. Les 16 envois concernés se situent tous dans les 84 dernières secondes de la fenêtre d’envoi. Avec la coupure à 3 500 tokens, 11 des 16 réussites du groupe long sont en retard et cinq fins tardives passent dans le groupe court. Un seul essai ne démontre aucun seuil causal à 3 000 tokens.

**Serveur.** Les deux p95 ne portent ni sur les mêmes fenêtres ni nécessairement sur les mêmes requêtes. Le serveur estime ses percentiles à partir de groupes de durées. Même à périodes égales, soustraire deux percentiles ne donne pas le percentile du trajet. Il faudrait suivre les mêmes requêtes. Les moyennes disponibles ne démontrent aucune file persistante et peuvent masquer un pic bref.

</details>

<details>
<summary>Corrigé 3 · Prendre une décision et la communiquer</summary>

**Alerte simulée.** Sur 1 h, 13 reste sous 14,4. L’alerte rapide ne passe pas ses deux seuils. Sur 6 h et 30 min, les deux valeurs dépassent 6. Ouvrez la [procédure d’alerte lente](../runbooks/LabSLOBurnSlow.md). Vérifiez ensuite l’état de l’alerte, son routage et la réception du message. La condition vraie ne prouve pas sa livraison.

**Une relève possible en cinq lignes**

1. En cinq minutes de test sur le 7B, 128 des 150 envois de conversation réussissent dans les deux délais. Six sont refusés et seize réussissent en retard.
2. Les six refus viennent de la limite de contexte. Le petit modèle en présente autant. Pour débloquer un échange, proposer de repartir avec les informations essentielles choisies par l’utilisateur.
3. Tous les retards concernent des entrées d’au moins 3 000 tokens. La cause reste à isoler. La file moyenne nulle ne justifie pas à elle seule une deuxième carte.
4. Dans la simulation, traiter l’alerte lente et vérifier sa réception. Comparer sur le 7B des conversations de test avec et sans réduction contrôlée de l’historique.
5. Comparer les refus, les deux délais et la restitution de faits importants. Revenir au comportement initial si un fait requis disparaît ou si les retards augmentent.

**Pour rendre l’essai concluant**, préparez de nouvelles conversations fixes. Le CSV contient des durées et des longueurs, sans le texte des questions. Conservez une copie complète de chaque échange et testez à débit et trajet identiques. Préparez des questions dont la réponse dépend d’un fait du début de la conversation. Alternez plusieurs passages et gardez les mêmes critères de réussite. Pour séparer longueur et instant d’envoi, répartissez les entrées courtes et longues sur toute la durée du test.

</details>

## 6. Évaluer votre diagnostic

Accordez-vous un point par preuve présente dans votre note ou vos calculs. Une autre décision est recevable si elle protège les utilisateurs et prévoit une vérification.

| Preuve à retrouver | En cas de doute |
|---|---|
| J’ai distingué un échec rapide, un début tardif et une fin tardive. | [Module 0](00-premiers-pas.md) |
| J’ai vérifié la durée et les conditions des essais avant de comparer. | [Module 1](01-mesurer-sans-se-tromper.md) |
| Je sais expliquer les dénominateurs 150 et 144 et calculer le débit utile. | [Fiche du module 2](02-approfondir-les-indicateurs.md#debit) |
| J’ai séparé les deux objectifs de délai du bilan client de cinq minutes. | [Module 3](03-slo-et-budget-derreur.md) |
| J’ai justifié les deux décisions d’alerte et distingué la simulation des archives. | [Module 4](04-burn-rate-et-alertes.md) |
| J’ai rapproché les retards, les longueurs et la file sans affirmer une cause non vérifiée. | [Module 5](05-lire-un-gpu.md) |
| Je peux expliquer ce qu’une nouvelle copie pourrait changer et quel délai de préparation vérifier. | [Module 6](06-demarrage-a-froid.md) |
| Mon essai protège la qualité des réponses et donne une condition de retour en arrière. | [Module 7](07-sante-et-efficacite-du-gpu.md) |

Reprenez les lignes manquantes puis refaites la relève sans ouvrir les corrigés. Pour changer de situation, passez à [l’enquête sur les longs documents](../sre/EXPERIENCE-V1.md) ou au [diagnostic d’une carte GPU](../gpu/README.md).

[Retour au parcours de formation](README.md)
