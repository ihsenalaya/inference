# 06 · Expliquer un diagnostic GPU à un collègue

[Accueil GPU](README.md) · [Premier diagnostic](PREMIER-DIAGNOSTIC.md) · [Glossaire](../sre/GLOSSAIRE.md)

Vous venez d’étudier un essai d’inférence. Un collègue vous demande « Comment savez-vous que le GPU était saturé ? » Pour lui répondre, commencez par **ce qui a changé pour les utilisateurs**, montrez les mesures qui soutiennent votre diagnostic et dites ce qu’il reste à vérifier.

Vous pouvez faire cet exercice en lisant les archives, sans préparer de certification.

## 1. À quoi sert le référentiel NCP-AIO ?

Le **NCP-AIO** est une certification NVIDIA sur l’exploitation de systèmes d’intelligence artificielle. Son [programme officiel](https://www.nvidia.com/en-us/learn/certification/ai-operations-professional/) donne des exemples d’activités professionnelles. Le lab permet de travailler quelques-unes d’entre elles, en particulier la surveillance d’une machine et le diagnostic d’un ralentissement.

<details>
<summary>Si vous préparez la certification · Situer le lab dans les quatre domaines</summary>

| Domaine du programme | Poids indiqué par NVIDIA | Ce que vous pouvez étudier ici |
|---|---:|---|
| Installation et déploiement | 31 % | Installation du pilote et lancement d’un service d’inférence sur Azure |
| Administration | 23 % | Attribution des GPU aux programmes et suivi de leur utilisation |
| Gestion des charges de travail | 23 % | Kubernetes, relevés avec `nvidia-smi` et diagnostics DCGM |
| Dépannage et optimisation | 23 % | Analyse des files d’attente, erreurs et limites de puissance |

Les pourcentages décrivent les domaines du programme. Ils ne mesurent pas la part de l’examen couverte par ce dépôt. Consultez le [référentiel NVIDIA](https://www.nvidia.com/en-us/learn/certification/ai-operations-professional/) pour le détail des compétences et des épreuves.

</details>

## 2. Quelles compétences pouvez-vous vérifier ?

Chaque ligne propose une tâche. Ouvrez la preuve et cherchez la réponse vous-même avant de lire la dernière colonne.

| Compétence à exercer | Preuve à ouvrir | Ce qu’il faut retrouver |
|---|---|---|
| Lire les limites de la carte | [Relevé de `nvidia-smi`](../../results/session-gpu-2026-11-17/nvidia-smi/q-par-section.txt), l’outil qui interroge le pilote NVIDIA | `Default Power Limit` vaut 70 W. La température maximale de fonctionnement et celle de ralentissement valent respectivement 85 et 93 °C. |
| Distinguer activité et saturation | [Premier diagnostic](PREMIER-DIAGNOSTIC.md) | La file atteint 38 requêtes en moyenne pendant l’essai chargé, et l’attente médiane du premier token monte à 8,65 s. |
| Vérifier que la surveillance fonctionne | [État des règles Prometheus](../../results/session-gpu-2026-11-17/prometheus/rules-state.tsv) | Cherchez `lab.gpu_health`. Les 14 règles de ce groupe indiquent `ok`. Ce statut concerne le calcul des indicateurs. |
| Analyser une alerte | [Rapport après la simulation](../../results/session-gpu-2026-11-17/dcgm/s9-health-apres.txt) et [fiche XID](../runbooks/LabGPUXidError.md) | Retrouvez le code 79 et vérifiez si un test était en cours avant de conclure à une panne. |
| Comparer deux réglages | [Essais de fréquence et de puissance](07-resultats-seance.md#6-limite-de-puissance-et-verrouillage-dhorloge) | À 900 MHz, la puissance moyenne baisse et l’attente du premier token augmente. Identifiez les périodes de mesure avant de chiffrer le gain. |
| Expliquer un démarrage lent | [Chronologie des deux démarrages](../formation/06-demarrage-a-froid.md) | De la création de la machine au modèle prêt, le délai passe de 1 228 à 721 s. Le pilote démarre plus tôt, le logiciel est téléchargé à l’avance et le modèle change aussi. |

**Comment décrire votre expérience ?** Si vous avez étudié un fichier, dites « J’ai analysé les mesures archivées ». Si vous avez lancé l’expérience, précisez votre configuration, votre action et le résultat que vous avez obtenu.

## 3. Quatre exemples à raconter

### A. La carte est occupée à 100 %. Faut-il en ajouter une ?

Sur le modèle 1,5B en chat, la carte était active à 100 %, la file moyenne était vide et les 600 requêtes de la période ont respecté les délais. En traitement par lot, la carte était active à 83 % avec **89 requêtes en attente en moyenne**.

Le client a mesuré environ **284 tokens utiles par seconde** en chat et **933 en lot**. Les réponses et les délais exigés diffèrent entre les deux usages. Pour décider s’il faut davantage de capacité, je comparerais les délais à l’objectif du même usage en augmentant progressivement la charge.

[Activité et file en chat](../../results/2026-11-17-small-fp16-interactive-class/server_window.json) · [Activité et file en lot](../../results/2026-11-17-small-fp16-batch-class/server_window.json) · [Calcul du débit utile](../sre/SLO.md#quatre-débits-pour-un-même-lot)

### B. Le message d’alerte prouve-t-il que la carte est tombée en panne ?

Le [pool GPU du lab](../../infra/terraform/main.tf) laisse le logiciel NVIDIA installer le pilote. Dans ce mode (`gpu_driver = "None"`), les [contrôles GPU du détecteur de problèmes d’AKS](https://learn.microsoft.com/en-us/azure/aks/gpu-health-monitoring) ne s’exécutent pas. Le lab a donc prévu sa propre surveillance.

La séance a [simulé le code XID 79](../../results/session-gpu-2026-11-17/dcgm/s9-injection.txt) dans DCGM, l’outil de suivi des GPU NVIDIA. Prometheus a vu la valeur en environ 5 s. L’alerte est devenue active en 1 min 9 s et le récepteur l’a reçue. Le test vérifie la transmission d’une alerte. Il reste à observer comment le service réagirait à une perte réelle du GPU.

[Chronologie de l’injection](07-resultats-seance.md#9-injection-dun-xid) · [Catalogue des codes XID](https://docs.nvidia.com/deploy/xid-errors/latest/analyzing-xid-catalog.html)

### C. Deux estimations de mémoire divergent. Laquelle croire ?

La **bande passante mémoire** est la quantité de données que la carte peut transférer par seconde. Pour estimer la part utilisée, le lab a fait une hypothèse simple sur le volume de données lu à chaque token.

Pendant [l’essai de décodage](07-resultats-seance.md#4-decode-pur-contre-prefill-pur), ce calcul donne environ **69 %** de la bande passante retenue, contre environ **10 %** estimés par le moteur. Je vérifierais les hypothèses des deux calculs avant de recommander un réglage. Affirmer que la mémoire est saturée avec ces seuls chiffres serait prématuré.

<details>
<summary>Refaire le calcul simplifié sur un autre essai</summary>

Lors du test court du 7B, la production d’un token prenait environ 21,5 ms. Supposons qu’il faille relire 5,68 Go de poids du modèle pour chacun de ces tokens.

1. Convertir 21,5 ms en 0,0215 s.
2. Calculer le débit supposé, soit 5,68 ÷ 0,0215 ≈ 264 Go/s.
3. Le rapporter aux 320 Go/s retenus dans le lab, soit 264 ÷ 320 ≈ **83 %**.

Ce calcul suppose une seule requête et ignore notamment la réutilisation des poids entre plusieurs requêtes. Le [chapitre 01](01-signaux-du-gpu.md) détaille les limites du calcul. Les [sources](SOURCES.md) expliquent le choix des 320 Go/s.

</details>

### D. Un meilleur rendement énergétique suffit-il pour choisir un réglage ?

À une cadence demandée de 1,5 req/s, le lab a comparé le réglage habituel à une fréquence fixée à 900 MHz. Le débit de sortie a baissé de 8 % et l’attente médiane du premier token est passée de **0,8 à 2,4 s**.

Le rapport entre tokens produits et énergie consommée semble augmenter de 21 %. Le débit inclut l’échauffement alors que la puissance moyenne porte sur 120 s. Je referais les mesures sur des périodes identiques et je vérifierais la part des réponses dans les délais avant de retenir ce réglage.

[Référence](../../results/2026-11-17-gpu-health-steady-direct-escalier-r1.5/summary_lifecycle_metrics.json) · [Essai à 900 MHz](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/summary_lifecycle_metrics.json) · [Puissance à 900 MHz](../../results/2026-11-17-gpu-health-steady-direct-s5-lgc900/server_window.json)

## 4. Jusqu’où va la démonstration ?

- **Vérifié sur le lab.** Des modèles ont tourné sur Azure. Le lab a recueilli les mesures de la carte et du moteur, exécuté des diagnostics et reçu les alertes d’inactivité et de code XID simulé.
- **Vérifié en partie.** Les [tableaux de bord 07 et 08](03-dashboards.md) sont définis dans le dépôt. La validation des requêtes et la lecture des données ne garantissent pas le rendu de tous les panneaux dans Grafana.
- **À pratiquer ailleurs.** Le lab ne démontre ni l’exploitation d’un grand parc en production, ni le remplacement d’un nœud défaillant, ni une mise à niveau du pilote. Le T4 ne permet pas de travailler le partitionnement matériel MIG.
- **Pour la certification.** L’administration de grappes avec Slurm ou NVIDIA Base Command Manager, les réseaux entre GPU et le stockage spécialisé demandent d’autres exercices.

## 5. Exercice · Présenter un résultat en 90 secondes

Choisissez l’exemple A. Sans notes, expliquez quelle mesure vous a surpris, ce que vous avez vérifié, les deux chiffres qui ont orienté votre jugement et la suite que vous proposez.

<details>
<summary>Comparer avec une réponse possible</summary>

> En analysant les archives du lab, j’ai remarqué que le chat occupait le GPU à 100 %. J’ai vérifié la file d’attente et les délais des utilisateurs. La file moyenne était vide et les 600 réponses respectaient les délais. Le lot, avec 83 % d’activité, avait 89 requêtes en attente en moyenne. Je suivrais d’abord la file et le délai du chat à mesure que sa charge augmente avant de demander une deuxième carte.

**Vérification.** Vous avez nommé l’usage, relié au moins deux mesures à une décision et proposé un essai qui permettrait de la vérifier. Vous avez distingué l’analyse d’archives de la conduite d’une expérience.

</details>

[Retour à l’accueil GPU](README.md) · [Consulter les preuves de la séance](07-resultats-seance.md)
