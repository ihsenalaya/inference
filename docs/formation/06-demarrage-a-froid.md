# Module 6 · Combien de temps avant de pouvoir servir une requête ?

[Formation](README.md) · [Carnet de pratique](CARNET.md#module-6) · [Glossaire](../sre/GLOSSAIRE.md)

**20 min · Lecture des relevés du lab, sans lancer de machine.**

Un pic de trafic durera quatre minutes. Votre équipe propose de démarrer une deuxième copie du modèle dès que le pic commence. Sera-t-elle prête à temps ?

Pour répondre, vous allez choisir deux événements à chronométrer, reconstituer une installation et comparer votre calcul à un ajout de capacité réellement observé.

## 1. Choisir le début et la fin

Un **démarrage à froid** (*cold start*) est le temps de préparation nécessaire quand le service demandé n’est pas encore prêt. « Le démarrage prend douze minutes » laisse plusieurs questions ouvertes.

| Ce que je veux savoir | Départ du chronomètre | Arrivée |
|---|---|---|
| Quand pourrai-je commencer le lab ? | Début de création de l’infrastructure par Terraform | Test de bout en bout réussi |
| Combien de temps faut-il pour préparer une nouvelle machine GPU ? | Création du nœud GPU dans Kubernetes | Pod vLLM déclaré `Ready` |
| Quand une copie supplémentaire sera-t-elle prête ? | Décision d’augmenter le nombre de copies | Deuxième pod `Ready` |
| Quand l’utilisateur voit-il du texte ? | Envoi de sa requête | Premier token reçu, le [TTFT](00-premiers-pas.md) |

Un **nœud** est une machine du cluster. Un **pod** est l’unité dans laquelle Kubernetes lance ici le moteur vLLM. L’état **`Ready`** indique que le pod a passé ses vérifications de préparation. Une requête de test qui traverse les passerelles apporte une preuve supplémentaire du fonctionnement du service complet.

## 2. Reconstruire une installation

Voici les heures UTC relevées pour l’installation B du 17 novembre 2026. **Terraform** crée l’infrastructure. **Argo CD** applique les configurations du dépôt au cluster. Des opérations se déroulent en parallèle.

| Heure UTC | Événement |
|---|---|
| 07:38:02 | Début de Terraform |
| 07:44:56 | Création du nœud GPU |
| 07:46:52 | Fin de Terraform, 530 s après le départ |
| 07:55:59 | Fin de la dernière opération de synchronisation Argo CD parmi les 21 applications |
| 07:56:57 | Pod vLLM prêt |

**Arrêtez-vous ici.** Quel délai annonciez-vous en partant du début de Terraform ? En partant du nœud ? Pourquoi ne peut-on pas additionner les 530 s de Terraform et toute la préparation du nœud ?

<details>
<summary>Corrigé · Deux chronomètres pour une installation</summary>

- De 07:38:02 à 07:56:57, il s’écoule **18 min 55 s**, soit 1 135 s.
- De 07:44:56 à 07:56:57, il s’écoule **12 min 01 s**, soit 721 s.
- Le nœud existe déjà **116 s** avant la fin de Terraform. L’addition 530 + 721 compterait ces 116 s deux fois. On peut additionner les 414 s avant la création du nœud et les 721 s suivantes.
- Le pod est prêt **58 s après** la fin de la dernière synchronisation. La synchronisation seule ne suffit donc pas pour annoncer que le modèle est prêt.

</details>

**Limite du relevé.** La commande d’installation s’est interrompue pendant l’attente, car le lien vers `kubectl` dépendait d’un Docker Desktop arrêté. Les heures de B sont reconstituées à partir des événements. Une relance de 51 s a permis de valider les neuf contrôles du test de bout en bout (*smoke test*). Les **28 min 46 s** de l’installation A vont jusqu’à ce test. Les **18 min 55 s** de B s’arrêtent au pod prêt. Les soustraire mélangerait deux fins différentes.

## 3. Trouver où partent les minutes

Sur chaque nœud, un logiciel appelé **pilote** (*driver*) permet au système d’utiliser le GPU. Kubernetes affecte ensuite le pod à une machine, ce qu’on appelle la **planification**. Le pod prépare les fichiers du modèle. Le conteneur principal démarre avec une **image** qui contient le logiciel vLLM. Enfin, vLLM charge le modèle et prépare les calculs.

Comparez maintenant deux installations depuis un environnement vide. A sert le **7B AWQ** et B le **1,5B FP16**. La taille du modèle et la représentation de ses paramètres changent toutes les deux.

Les lignes 1 à 6 sont des intervalles **successifs**. Elles s’additionnent. Les durées proviennent du [compte rendu des installations](../BASELINE.md#3-cold-start-déploiement-depuis-zéro) et des relevés détaillés de cette séance. La ligne 3 est calculée par différence.

| Intervalle mesuré | A · 16–17 novembre | B · 17 novembre | B − A |
|---|---:|---:|---:|
| 1. Nœud créé → démarrage du pod du pilote | 590 s | 317 s | −273 s |
| 2. Démarrage du pod du pilote → pilote prêt | 191 s | 221 s | +30 s |
| 3. Pilote prêt → planification du pod vLLM (calcul) | 37 s | 43 s | +6 s |
| 4. Planification → fin de l’initialisation, modèle récupéré | 41 s | 24 s | −17 s |
| 5. Fin de l’initialisation → démarrage du conteneur principal | 215 s | 1 s | −214 s |
| 6. Démarrage du conteneur → pod prêt | 154 s | 115 s | −39 s |
| **Nœud créé → pod prêt** | **1 228 s** | **721 s** | **−507 s** |

**À vous.** Cachez la ligne 3. Retrouvez ses 43 s sur B. Le relevé du script indique aussi « GPU annoncé » après 564 s en B et 804 s en A. Où placer ces valeurs ?

<details>
<summary>Corrigé · Tracer les événements sur une même horloge</summary>

Sur B, la planification se situe à 721 − (24 + 1 + 115) = **581 s** après la création du nœud. Le pilote est prêt après 317 + 221 = **538 s**. L’écart vaut 581 − 538 = **43 s**. Il rassemble tout ce qui s’est produit entre les deux événements. Il ne prouve pas que le planificateur a travaillé pendant 43 s.

```text
Secondes écoulées depuis la création du nœud B

0 → 317 → 538 → 564 → 581 → 605 → 606 → 721
          pilote       pod              pod
          prêt         affecté          prêt
```

Les 564 s partent déjà de zéro. Elles sont incluses dans les 721 s. Même raisonnement pour les 804 s de A. Le [script de mesure](../../tests/coldstart.py) utilise le démarrage du validateur CUDA comme **approximation** de la disponibilité du GPU, ou à défaut l’heure où le pilote est prêt. L’heure exacte de la mise à disposition de `nvidia.com/gpu` reste inconnue.

</details>

## 4. Expliquer le changement sans lui attribuer trop de mérite

Le délai du nœud au pod prêt diminue de **507 s**, soit **8 min 27 s** ou environ **41 %** de 1 228 s. Les deux plus grandes baisses correspondent à des changements documentés dans la [décision D-27](../DECISIONS.md).

| Changement dans le dépôt | Effet attendu | Observation compatible |
|---|---|---|
| [GPU Operator en vague 1](../../gitops/root/values.yaml). Argo CD peut lancer plus tôt le composant qui installe le pilote. | Réduire l’attente **avant** le démarrage du pilote | 590 → 317 s. La phase suivante, elle, augmente de 30 s. |
| [Téléchargement anticipé de l’image](../../gitops/platform/image-prepull/prepull.yaml). Un programme par nœud GPU prépare la même image vLLM pendant d’autres travaux. | Avoir déjà l’image sur la machine lorsque le conteneur doit démarrer | 215 → 1 s après l’initialisation. Cela ne veut pas dire que le transfert de 9 Go a duré une seconde. |

Chaque installation a été mesurée une fois. Pour isoler le bénéfice du téléchargement anticipé, gardez le même modèle, le même type de machine et le même ordre de déploiement. Comparez plusieurs démarrages sur des nœuds neufs avec et sans cette option. Mesurez à la fois l’intervalle 5 et le total. Un travail plus rapide en parallèle peut laisser le délai final inchangé.

<details>
<summary>Calcul facultatif · Combien représentent les 273 secondes ?</summary>

Avec l’hypothèse du lab de 0,526 dollar par heure, 273 s d’occupation de la machine représentent 273 / 3 600 × 0,526 ≈ **0,04 dollar**. Une économie sur la facture suppose que le temps facturé diminue effectivement. Un nœud qui reste allumé aussi longtemps peut servir plus tôt tout en coûtant autant.

</details>

## 5. Décider si un pic de quatre minutes peut attendre

Le cluster fonctionne déjà. **KEDA** et le contrôleur d’autoscaling de Kubernetes ajustent le nombre de copies, ou **réplicas**, selon la charge. L’équipe veut attendre le début du pic pour demander une copie supplémentaire.

Dans [l’essai distinct du 7B sur deux nœuds T4](../BASELINE.md#7-keda-baseline-7b-keda-1-à-2-réplicas-2-nœuds-t4), les deux machines existaient déjà.

| Heure UTC | Événement |
|---|---|
| 00:59:29 | Décision de passer à deux copies |
| 01:00:13 | Modèle téléchargé sur le deuxième nœud |
| 01:03:44 | Image disponible sur ce nœud |
| 01:06:20 | Deuxième pod prêt |

1. Combien de temps après la décision le deuxième pod est-il prêt ?
2. Même avec une décision immédiate au début d’un pic de quatre minutes, quelle partie du pic couvrirait-il à ce rythme ?
3. Pour un pic prévu à midi, que testeriez-vous ? Quelle preuve demanderiez-vous avant midi ?

<details>
<summary>Corrigé · Préparer la capacité assez tôt</summary>

1. **6 min 51 s**, soit 411 s. Le téléchargement de l’image occupe ici 211 s de cet intervalle.
2. Quatre minutes valent 240 s. La deuxième copie serait prête **171 s après la fin** du pic. Elle pourrait aider à résorber la file restante. Dans la réalité, la détection du pic ajoute aussi du délai.
3. Testez une préparation anticipée. Sur la base de cet unique essai, une décision à 11:53:09 laisserait exactement 411 s. Prévoyez une marge fondée sur plusieurs essais et vérifiez les deux pods, la répartition des requêtes et les délais côté client avant le pic. Comparez le coût du temps d’attente au bénéfice pour les utilisateurs.

On ignore le délai de ce même scénario avec l’image déjà présente. Soustraire les 214 s de l’installation B donnerait une prédiction sans mesure comparable.

</details>

<details>
<summary>Facultatif · Retrouver les étapes sur une installation existante</summary>

Le cours se termine sans accès à Azure. Si vous avez déjà un cluster de lab actif, vérifiez la cible de `kubectl`. Ces commandes lisent les objets et les journaux depuis la racine du dépôt.

```bash
kubectl config current-context
kubectl get nodes -l workload=inference
kubectl -n inference get pods -l kserve.io/component=workload -o wide
```

Sur un lab avec **un seul** nœud GPU et **un seul** pod du modèle, tous deux prêts, vous pouvez alors lire les durées.

```bash
python3 tests/coldstart.py
```

Le script choisit le premier nœud et le premier pod de la liste, et prend le plus récent démarrage des validateurs. Avec plusieurs machines, des pods recréés ou des transitions répétées de l’état `Ready`, les dates peuvent mélanger des démarrages différents. Vérifiez le nom du nœud et les événements de la même installation avant d’exploiter le total.

</details>

## Dans votre carnet

Dans la [fiche du module 6](CARNET.md#module-6), notez les deux bornes du délai qui baisse de 507 s, les changements qui empêchent d’isoler une cause et votre décision pour le pic de quatre minutes. Ajoutez la mesure à refaire avant de fixer une heure de démarrage.

[Réviser ce module dans l’atelier](atelier.html#module-6) · [Suivant · Vérifier la santé du GPU et choisir un réglage](07-sante-et-efficacite-du-gpu.md)
