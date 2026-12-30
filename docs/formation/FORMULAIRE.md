# Formulaire · Toutes les équations et tous les mots

[Sommaire](README.md) · [Glossaire complet du dépôt](../sre/GLOSSAIRE.md)

Gardez cette page ouverte pendant les modules et pendant votre astreinte. Chaque ligne renvoie au module qui l’explique.

## 1. Quel chiffre pour quelle question ?

| Ma question | Je regarde | Module |
|---|---|---|
| L’écran reste-t-il vide longtemps ? | TTFT, médiane et p95 | [0](00-premiers-pas.md), [1A](01-mesurer-sans-se-tromper.md) |
| Le texte avance-t-il assez vite ? | TPOT | [0](00-premiers-pas.md) |
| Quand la réponse est-elle complète ? | E2E | [0](00-premiers-pas.md) |
| Combien de personnes sont mal servies ? | SLI par classe | [2A](02-classes-de-charge-et-sli.md) |
| Est-ce acceptable ? | SLO et budget consommé | [3](03-slo-et-budget-derreur.md) |
| Faut-il réveiller quelqu’un ? | Vitesse de consommation, sur deux fenêtres | [4](04-burn-rate-et-alertes.md) |
| Mon réglage a-t-il aidé ? | Écart entre A et B, avec sa marge | [1B](01-approfondir-mesures.md) |
| Mon essai peut-il montrer quelque chose ? | Requêtes présentes, comparées à la limite testée | [1C](01-comparer-deux-reglages.md) |
| La carte est-elle saturée ? | File d’attente, délais, cache KV | [5](05-lire-un-gpu.md) |
| Combien de temps pour lire cette question ? | Nombre de tokens ÷ vitesse de lecture | [5](05-lire-un-gpu.md) |
| Combien de cartes faut-il ? | Débit du pic ÷ capacité utile | [5](05-lire-un-gpu.md) |
| Le renfort arrivera-t-il à temps ? | Temps de préparation | [6](06-demarrage-a-froid.md) |
| La carte est-elle en panne ? | Code XID, journal, diagnostic | [7](07-sante-et-efficacite-du-gpu.md) |
| Combien coûte une réponse ? | Coût par million de tokens | [7](07-sante-et-efficacite-du-gpu.md) |

## 2. Toutes les équations

### [Module 0 · Les délais d’une réponse](00-premiers-pas.md)

**0.1 · La durée totale.** Savoir quand l’utilisateur a reçu toute la réponse.

```math
\text{E2E} = t_{\text{fin}} - t_{\text{envoi}}
```

**0.2 · Le temps par token.** Savoir si le texte avance assez vite, une fois la réponse commencée.

```math
\text{TPOT} = \frac{\text{E2E} - \text{TTFT}}{N - 1}
```

**0.3 · Prévoir la durée totale.** Estimer la durée d’une réponse plus longue ou plus courte, sans refaire un test.

```math
\text{E2E} \approx \text{TTFT} + (N - 1) \times \text{TPOT}
```


### [Module 1A · Résumer des mesures](01-mesurer-sans-se-tromper.md)

**1.1 · Le débit d’un test en boucle fermée.** Comprendre pourquoi un test en boucle fermée peut cacher une panne. On suppose que chaque client pose sa question suivante sans pause.

```math
\text{débit} = \frac{\text{nombre de clients}}{\text{durée d'une réponse}}
```

**1.2 · Le rang du percentile.** Trouver la place du p95 dans la liste triée.

```math
r = 1 + p \times (n - 1)
```

**1.3 · La valeur entre deux rangs.** Obtenir une valeur quand le rang tombe entre deux observations. Cela s’appelle une interpolation.

```math
v = v_{\text{bas}} + f \times (v_{\text{haut}} - v_{\text{bas}})
```

**1.4 · La chance de tomber sur une réponse lente.** Traduire un percentile en expérience vécue sur toute une conversation.

```math
P = 1 - p^{\,k}
```

**1.5 · Le débit.** Savoir si le service a suivi le rythme demandé.

```math
\text{débit} = \frac{\text{nombre d'éléments terminés}}{\text{durée}}
```


### [Module 1B · Bruit et comparaison](01-approfondir-mesures.md)

**1.6 · L’étendue.** Voir en une soustraction jusqu’où le résultat peut bouger.

```math
\text{étendue} = \text{maximum} - \text{minimum}
```

**1.7 · La moyenne.** Trouver le centre des mesures.

```math
\bar{x} = \frac{x_1 + x_2 + \dots + x_n}{n}
```

**1.8 · L’écart-type.** Dire de combien une mesure s’éloigne habituellement du centre, dans la même unité que la mesure.

```math
s = \sqrt{\frac{(x_1 - \bar{x})^2 + (x_2 - \bar{x})^2 + \dots + (x_n - \bar{x})^2}{n - 1}}
```

**1.9 · Le coefficient de variation.** Comparer le bruit de deux mesures qui n’ont ni la même taille ni la même unité.

```math
\text{CV} = \frac{s}{\bar{x}} \times 100
```

**1.10 · La variation en pourcentage.** Exprimer un changement par rapport au point de départ.

```math
\text{variation} = \frac{\text{nouvelle valeur} - \text{ancienne valeur}}{\text{ancienne valeur}} \times 100
```

**1.11 · De quoi est fait le débit de texte.** Savoir si le service répond à plus de monde, ou s’il écrit simplement des réponses plus longues.

```math
\text{débit de texte} = \text{réponses par seconde} \times \text{longueur moyenne d'une réponse}
```

**1.12 · La marge d’erreur d’une comparaison.** Savoir à partir de quel écart on peut croire à une vraie différence entre A et B.

```math
\text{marge} = t \times s \times \sqrt{\frac{2}{n}}
```

**1.13 · Covariance et corrélation.** Savoir si deux indicateurs évoluent dans le même sens. Cela aide à choisir ceux qui méritent chacun leur courbe.

```math
\text{cov}(x, y) = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{n - 1} \qquad r = \frac{\text{cov}(x, y)}{s_x \, s_y}
```


### [Module 1C · Comparaison par paires](01-comparer-deux-reglages.md)

**1.14 · L’écart d’une paire.** Mesurer l’effet d’un réglage en effaçant ce que les deux passages ont en commun.

```math
d = \text{p95}_{\text{C}} - \text{p95}_{\text{B}}
```

**1.15 · La marge d’une comparaison par paires.** Savoir si la moyenne des écarts peut venir du hasard. C’est la version « par paires » de l’équation 1.12.

```math
\text{marge} = t \times \frac{s_d}{\sqrt{n}}
```


### [Module 2A · Indicateurs](02-classes-de-charge-et-sli.md)

**2.1 · L’indicateur de service (SLI).** Transformer des centaines de réponses en un pourcentage que toute l’équipe comprend.

```math
\text{SLI} = \frac{\text{bons événements}}{\text{événements valides}} \times 100
```

**2.2 · Compter sans retirer deux fois.** Obtenir le nombre de réponses conformes sans compter deux fois une réponse en retard au début **et** à la fin.

```math
\text{conformes} = \text{réussies} - \text{débuts tardifs} - \text{fins tardives} + \text{réponses en retard des deux côtés}
```

**2.3 · Le débit utile (goodput).** Savoir combien de personnes **satisfaites** le service produit par seconde. C’est le chiffre qui sert à dimensionner et à calculer un coût.

```math
\text{débit utile} = \frac{\text{réponses conformes}}{\text{durée de la mesure}}
```


### [Module 2B · Prometheus](02-approfondir-les-indicateurs.md)

**2.4 · Le rythme d’un compteur.** Un compteur seul ne dit rien : « 121 réponses » depuis quand ? On regarde de combien il a augmenté.

```math
\text{rythme} = \frac{\text{valeur à la fin} - \text{valeur au début}}{\text{durée}}
```

**2.5 · Le percentile estimé dans un seau.** Comprendre d’où vient le chiffre affiché par Grafana, et pourquoi il peut être loin de la réalité.

```math
v = b_{\text{bas}} + \frac{\text{rang} - C_{\text{bas}}}{C_{\text{haut}} - C_{\text{bas}}} \times (b_{\text{haut}} - b_{\text{bas}})
```

**2.6 · Le SLI lu dans un histogramme.** Obtenir le pourcentage de réponses à temps sans aucune estimation.

```math
\text{SLI} = \frac{\text{réponses comptées dans le seau de la limite}}{\text{toutes les réponses comptées}} \times 100
```


### [Module 3 · Objectif et budget](03-slo-et-budget-derreur.md)

**3.1 · La part autorisée.** Transformer un objectif en droit à l’erreur.

```math
\text{budget} = 100\,\% - \text{SLO}
```

**3.2 · Le nombre de mauvaises réponses autorisées.** Passer d’un pourcentage abstrait à un nombre de personnes.

```math
\text{autorisées} = N \times (1 - \text{SLO})
```

**3.3 · La part de budget consommée.** Savoir où l’on en est, comme on regarde ce qu’il reste sur un compte.

```math
\text{budget consommé} = \frac{\text{mauvaises réponses}}{\text{mauvaises réponses autorisées}} \times 100
```

**3.4 · Le temps de panne autorisé.** Comparer votre objectif au temps qu’il vous faut pour réparer.

```math
\text{panne autorisée} = \text{durée de la période} \times (1 - \text{SLO})
```

**3.5 · Le poids d’une seule réponse.** Savoir si un résultat repose sur assez de réponses.

```math
\text{poids d'une réponse} = \frac{100}{N}
```


### [Module 4 · Alertes](04-burn-rate-et-alertes.md)

**4.1 · La vitesse de consommation.** Savoir si la situation actuelle est plus grave que ce que l’objectif autorise.

```math
\text{vitesse} = \frac{\text{part de mauvaises réponses observée}}{\text{part autorisée par le budget}}
```

**4.2 · Le temps avant l’épuisement.** Transformer une vitesse en urgence. C’est ce chiffre qui décide si l’on réveille quelqu’un.

```math
\text{temps restant} = \frac{\text{période de l'objectif}}{\text{vitesse}}
```

**4.3 · Le seuil d’alerte.** Calculer vos propres seuils si votre objectif porte sur 7, 14 ou 90 jours.

```math
\text{seuil} = \text{part du budget} \times \frac{\text{période de l'objectif}}{\text{durée de la fenêtre}}
```

**4.4 · La vitesse maximale.** Vérifier qu’un seuil peut réellement être atteint.

```math
\text{vitesse maximale} = \frac{1}{1 - \text{SLO}}
```

**4.5 · Le délai avant l’alerte.** Savoir combien de temps les utilisateurs souffriront avant que quelqu’un soit prévenu.

```math
\text{délai} = \text{fenêtre longue} \times \frac{\text{seuil}}{\text{vitesse réelle}}
```


### [Module 5 · Capacité d’un GPU](05-lire-un-gpu.md)

**5.1 · La loi de Little.** Calculer combien de requêtes sont présentes en même temps dans le service. Elle permet de vérifier vos mesures et de repérer une file cachée.

```math
L = \lambda \times W
```

**5.2 · Le taux de charge.** Savoir à quelle distance de la limite on se trouve.

```math
\rho = \frac{\lambda}{\mu}
```

**5.3 · Pourquoi garder de la marge.** Comprendre pourquoi les délais explosent **avant** 100 %.

```math
\text{durée multipliée par} \approx \frac{1}{1 - \rho}
```

**5.4 · Le retard qui s’accumule.** Prévoir ce qui se passe quand la demande dépasse la capacité.

```math
\text{retard} = (\lambda - \mu) \times \text{durée du pic}
```

**5.5 · Le nombre de copies.** Dimensionner un service à partir d’une mesure, au lieu de deviner.

```math
\text{copies} = \left\lceil \frac{\text{débit au moment du pic}}{\text{capacité utile d'une copie}} \right\rceil + \text{copies de secours}
```

**5.6 · La durée d’un lot.** Répondre à « ce sera prêt à quelle heure ? »

```math
\text{durée} = \frac{\text{nombre de requêtes}}{\text{débit terminé}}
```

**5.7 · La place d’un token dans le cache.** Savoir combien de conversations tiennent en même temps sur une carte.

```math
\text{octets par token} = 2 \times \text{couches} \times \text{têtes KV} \times \text{taille d'une tête} \times \text{octets par nombre}
```

**5.8 · Le temps de lecture d’une question.** Prévoir l’attente du premier mot avant même d’envoyer la question.

```math
\text{TTFT} \approx t_0 + \frac{\text{tokens lus}}{v}
```


### [Module 6 · Démarrage](06-demarrage-a-froid.md)

**6.1 · La durée totale d’un démarrage.** Reconstituer un délai et vérifier qu’aucune étape n’a été oubliée.

```math
T_{\text{total}} = t_1 + t_2 + \dots + t_k
```

**6.2 · Le gain relatif.** Dire ce que représente une économie de temps.

```math
\text{gain} = \frac{\text{avant} - \text{après}}{\text{avant}} \times 100
```

**6.3 · Le renfort arrive-t-il à temps ?** Décider si l’ajout automatique de copies protège vraiment le service.

```math
\text{retard} = T_{\text{préparation}} - T_{\text{pic}}
```

**6.4 · L’heure de la décision.** Savoir à quelle heure lancer la préparation d’un événement connu.

```math
\text{heure de décision} = \text{heure du pic} - T_{\text{préparation}} - \text{marge}
```

**6.5 · Le prix d’une réserve.** Comparer le coût d’une carte qui attend au coût d’un service qui ralentit.

```math
\text{coût} = \text{nombre de cartes} \times \text{prix par heure} \times \text{heures allumées}
```


### [Module 7 · Santé et rendement](07-sante-et-efficacite-du-gpu.md)

**7.1 · Des octets aux mébioctets.** Rendre lisible un nombre que les journaux donnent en octets.

```math
\text{Mio} = \frac{\text{octets}}{1\,024 \times 1\,024}
```

**7.2 · Le rendement énergétique.** Comparer deux réglages qui n’ont ni la même vitesse ni la même consommation.

```math
\text{tokens par joule} = \frac{\text{tokens par seconde}}{\text{watts}}
```

**7.3 · L’énergie d’un token.** Traduire un rendement en économie réelle.

```math
\text{joules par token} = \frac{1}{\text{tokens par joule}}
```

**7.4 · Le coût d’un million de tokens.** Parler d’argent avec des personnes qui ne parlent pas de tokens par seconde.

```math
\text{coût} = \frac{\text{prix par heure}}{\text{tokens par seconde} \times 3\,600} \times 1\,000\,000
```


### [Module 8 · Astreinte](08-mise-en-situation.md)

**8.1 · La place dans la fenêtre de contexte.** Prévoir à partir de quelle longueur une conversation sera refusée.

```math
\text{historique} + \text{question} + \text{réponse} \leq \text{fenêtre de contexte}
```

**8.2 · La durée d’une panne pour l’utilisateur.** Savoir quelle étape raccourcir en premier.

```math
T_{\text{panne}} = T_{\text{détecter}} + T_{\text{réagir}} + T_{\text{rétablir}}
```


### [Atelier A · Routage](tp-llmd-2t4.md)

**A.1 · Le taux de réutilisation du cache.** Savoir quelle part de la lecture a été évitée.

```math
\text{taux} = \frac{\text{tokens retrouvés dans le cache}}{\text{tokens recherchés dans le cache}} \times 100
```


### [Atelier B · Partage](tp-kai-2t4.md)

**B.1 · La part d’attente.** Savoir s’il faut accélérer le calcul ou obtenir une carte plus tôt.

```math
\text{part d'attente} = \frac{\text{temps d'attente}}{\text{temps d'attente} + \text{temps de calcul}} \times 100
```

## 3. Les limites et les seuils du lab

| Repère | Valeur |
|---|---|
| Chat et conversation : premier mot | 5 s |
| Documents : premier mot | 10 s |
| Chat, conversation, documents : réponse complète | 30 s |
| Lot : réponse complète | 300 s |
| Objectif de délai | 95 % sur 30 jours |
| Objectif de disponibilité | 99 % sur 30 jours |
| Alerte rapide | plus de 14,4 sur 1 h **et** 5 min |
| Alerte lente | plus de 6 sur 6 h **et** 30 min |
| Alerte sur la file | plus de 4 requêtes en attente pendant 5 min |
| Alerte sur le cache KV | plus de 90 % pendant 5 min |
| Fenêtre de contexte | 4 096 tokens |
| Capacité maximale du 7B sur une T4, profil de l’essai | 1,5 réponse/s |
| Capacité utile du même service | environ 1 réponse/s |
| Vitesse de lecture du 7B sur une T4, de 128 à 1 024 tokens | environ 1 050 tokens/s |
| Copie supplémentaire prête, machine déjà là | 6 min 51 s |
| Relance de vLLM seul, tout étant sur la machine | de 42 s à 3 min 12 s |
| Nouvelle machine GPU prête | 12 min 01 s |

## 4. Les mesures à connaître dans Prometheus

| Mesure | Ce qu’elle dit |
|---|---|
| `vllm:time_to_first_token_seconds` | Attente du premier mot |
| `vllm:inter_token_latency_seconds` | Temps entre deux tokens |
| `vllm:e2e_request_latency_seconds` | Durée totale |
| `vllm:num_requests_running` | Requêtes en cours |
| `vllm:num_requests_waiting` | Requêtes en attente |
| `vllm:kv_cache_usage_perc` | Part du cache KV occupée (de 0 à 1) |
| `vllm:num_preemptions_total` | Interruptions par manque de mémoire |
| `litellm_proxy_total_requests_metric_total` | Requêtes reçues, par classe |
| `litellm_proxy_failed_requests_metric_total` | Requêtes en échec, par classe |
| `DCGM_FI_DEV_GPU_UTIL` | Part du temps avec un calcul en cours |
| `DCGM_FI_DEV_POWER_USAGE` | Puissance, en watts |
| `DCGM_FI_DEV_XID_ERRORS` | Dernier code d’erreur NVIDIA |
| `slo:burn_rate:1h` | Vitesse de consommation du budget sur une heure |

## 5. Tous les mots, de A à Z

| Mot | Définition simple | Module |
|---|---|---|
| **Accès direct** | Le trafic va aux deux copies sans passer par le routeur. | [A](tp-llmd-2t4.md) |
| **Alertmanager** | Outil qui reçoit les alertes et les envoie à la bonne personne. | [4](04-burn-rate-et-alertes.md) |
| **Appel (page)** | Alerte urgente : on réveille la personne d’astreinte. | [4](04-burn-rate-et-alertes.md) |
| **Astreinte** | Période pendant laquelle une personne doit pouvoir intervenir. | [4](04-burn-rate-et-alertes.md) |
| **Atténuer** | Réduire la douleur tout de suite, sans forcément connaître la cause. | [8](08-mise-en-situation.md) |
| **Banc de charge** | Le programme qui envoie les questions et chronomètre les réponses. | [1A](01-mesurer-sans-se-tromper.md) |
| **Bridage** | La carte ralentit d’elle-même pour respecter une limite. | [7](07-sante-et-efficacite-du-gpu.md) |
| **Bruit de mesure** | La variation du résultat quand rien n’a changé. | [1B](01-approfondir-mesures.md) |
| **Budget d’erreur** | La part de mauvaises réponses que l’objectif autorise. | [3](03-slo-et-budget-derreur.md) |
| **Cache de préfixes** | Mémoire où vLLM garde le travail déjà fait sur un préfixe. | [A](tp-llmd-2t4.md) |
| **Cache KV** | Mémoire du GPU où le modèle garde ce qu’il a déjà lu de chaque conversation. | [5](05-lire-un-gpu.md) |
| **Capacité** | Débit maximal que le service peut tenir. | [5](05-lire-un-gpu.md) |
| **Classe de charge** | Groupe de requêtes qui ont le même usage et la même attente. | [2A](02-classes-de-charge-et-sli.md) |
| **Code HTTP** | Nombre qui résume le résultat d’une requête. | [2B](02-approfondir-les-indicateurs.md) |
| **Coefficient de variation (CV)** | L’écart-type exprimé en pourcentage de la moyenne. | [1B](01-approfondir-mesures.md) |
| **Compte rendu d’incident (post-mortem)** | Document écrit après coup, pour apprendre, sans chercher de coupable. | [8](08-mise-en-situation.md) |
| **Copie (réplica)** | Un exemplaire du modèle, sur sa propre carte. | [6](06-demarrage-a-froid.md) |
| **DCGM** | Outil NVIDIA qui publie les mesures de la carte. | [5](05-lire-un-gpu.md) |
| **Débit** | Quantité de travail terminée par seconde. | [0](00-premiers-pas.md) |
| **Débit de texte** | Nombre de tokens produits par seconde, toutes réponses confondues. | [1B](01-approfondir-mesures.md) |
| **Débit demandé** | Rythme d’envoi des questions, en requêtes par seconde (req/s). | [1A](01-mesurer-sans-se-tromper.md) |
| **Débit utile (goodput)** | Nombre de réponses conformes par seconde. | [2A](02-classes-de-charge-et-sli.md) |
| **Démarrage à froid** | Temps nécessaire quand rien n’est prêt. | [6](06-demarrage-a-froid.md) |
| **Diagnostic** | Une série de tests lancée à un moment donné. | [7](07-sante-et-efficacite-du-gpu.md) |
| **Disponibilité** | Part des requêtes sans échec du service. | [3](03-slo-et-budget-derreur.md) |
| **Écart-type** | Distance habituelle entre un résultat et la moyenne. | [1B](01-approfondir-mesures.md) |
| **Échauffement** | Première période du test, qu’on ne compte pas. | [1A](01-mesurer-sans-se-tromper.md) |
| **Empreinte (SHA-256)** | Suite de 64 caractères calculée à partir d’un contenu. Si le contenu change, elle change. | [1C](01-comparer-deux-reglages.md) |
| **Étendue** | Différence entre le plus grand et le plus petit résultat. | [1B](01-approfondir-mesures.md) |
| **Étiquette (label)** | Information attachée à une métrique pour la filtrer. | [2B](02-approfondir-les-indicateurs.md) |
| **Fenêtre** | Période sur laquelle on calcule. | [2B](02-approfondir-les-indicateurs.md) |
| **Fenêtre de contexte** | Quantité maximale de texte que le modèle peut prendre en compte. | [8](08-mise-en-situation.md) |
| **Fenêtre glissante** | Les 30 derniers jours, recalculés en permanence. Chaque jour, le plus ancien sort et le nouveau entre. | [3](03-slo-et-budget-derreur.md) |
| **Fenêtre longue, fenêtre courte** | Deux périodes regardées en même temps, terminées maintenant. | [4](04-burn-rate-et-alertes.md) |
| **Fiche d’intervention (runbook)** | Marche à suivre écrite à l’avance pour une alerte. | [4](04-burn-rate-et-alertes.md) |
| **File** | Groupe de travaux soumis aux mêmes règles de partage. | [B](tp-kai-2t4.md) |
| **Fréquence (MHz)** | Vitesse de travail des unités de calcul. | [7](07-sante-et-efficacite-du-gpu.md) |
| **Garde-fou** | Mesure qui ne doit pas se dégrader, même si l’indicateur principal s’améliore. | [1C](01-comparer-deux-reglages.md) |
| **GPU** | Processeur capable de faire énormément de calculs en parallèle. | [0](00-premiers-pas.md) |
| **Hypothèse** | Explication possible, qu’un essai peut confirmer ou contredire. | [8](08-mise-en-situation.md) |
| **Image** | Paquet qui contient le logiciel à lancer. | [6](06-demarrage-a-froid.md) |
| **Impact** | Combien de personnes sont touchées, et comment. | [8](08-mise-en-situation.md) |
| **Incident** | Événement qui dégrade le service pour des utilisateurs. | [8](08-mise-en-situation.md) |
| **Joule (J)** | Quantité d’énergie. Un watt vaut un joule par seconde. | [7](07-sante-et-efficacite-du-gpu.md) |
| **Latence** | Temps d’attente d’une requête. | [0](00-premiers-pas.md) |
| **Limite (seuil)** | Durée au-delà de laquelle une réponse est considérée comme tardive. | [2A](02-classes-de-charge-et-sli.md) |
| **Marge d’erreur** | Zone d’incertitude autour d’un écart mesuré. | [1B](01-approfondir-mesures.md) |
| **Médiane (p50)** | Valeur du milieu : la moitié des réponses fait mieux. | [1A](01-mesurer-sans-se-tromper.md) |
| **Métrique** | Une mesure qui porte un nom. | [2B](02-approfondir-les-indicateurs.md) |
| **Mise à l’échelle automatique** | Le cluster ajoute ou retire des copies selon la charge. | [6](06-demarrage-a-froid.md) |
| **Modèle (LLM)** | Programme qui a appris à produire du texte. | [0](00-premiers-pas.md) |
| **Moyenne** | Somme des valeurs divisée par leur nombre. | [1A](01-mesurer-sans-se-tromper.md) |
| **MTTD** | *Mean Time To Detect*, temps moyen pour détecter un incident. | [8](08-mise-en-situation.md) |
| **MTTR** | *Mean Time To Repair*, temps moyen pour rétablir le service. | [8](08-mise-en-situation.md) |
| **Nœud** | Une machine du cluster Kubernetes. | [6](06-demarrage-a-froid.md) |
| **Ordonnanceur** | Programme qui choisit quand et sur quelle machine un travail démarre. | [B](tp-kai-2t4.md) |
| **p95** | Valeur sous laquelle se trouvent environ 95 % des réponses. | [1A](01-mesurer-sans-se-tromper.md) |
| **p99** | Même idée avec 99 %. Il décrit les attentes très longues. | [1A](01-mesurer-sans-se-tromper.md) |
| **Paire** | Un passage de chaque réglage, faits l’un après l’autre avec les mêmes questions. | [1C](01-comparer-deux-reglages.md) |
| **PCIe** | Liaison qui relie la carte au reste de la machine. | [7](07-sante-et-efficacite-du-gpu.md) |
| **`Pending`** | État d’un pod créé, mais pas encore placé. | [B](tp-kai-2t4.md) |
| **Pilote (driver)** | Logiciel qui permet au système d’utiliser la carte. | [6](06-demarrage-a-froid.md) |
| **Plafond** | Nombre maximal de cartes qu’une file peut utiliser. | [B](tp-kai-2t4.md) |
| **Plafond de requêtes (`max-num-seqs`)** | Nombre maximal de requêtes que vLLM fait avancer ensemble. Les suivantes attendent. | [1C](01-comparer-deux-reglages.md) |
| **Pod** | Unité que Kubernetes place et démarre sur une machine. | [0](00-premiers-pas.md) |
| **Poids du modèle** | Les fichiers que le modèle doit charger pour répondre. | [6](06-demarrage-a-froid.md) |
| **Préemption** | Le moteur interrompt une requête pour libérer de la mémoire. | [5](05-lire-un-gpu.md) |
| **Préfixe** | Début de texte commun à plusieurs questions. | [A](tp-llmd-2t4.md) |
| **Prêt (`Ready`)** | Kubernetes a vérifié que le pod répond. | [6](06-demarrage-a-froid.md) |
| **Production** | L’environnement utilisé par les vrais utilisateurs. | [0](00-premiers-pas.md) |
| **Prometheus** | Outil qui relève les mesures du service à intervalles réguliers et les conserve. | [2B](02-approfondir-les-indicateurs.md) |
| **Prompt** | Tout le texte donné au modèle : la question, les consignes, l’historique, les documents. | [0](00-premiers-pas.md) |
| **PromQL** | Langage pour interroger Prometheus. | [2B](02-approfondir-les-indicateurs.md) |
| **Protocole** | Texte écrit avant l’essai : ce qu’on teste, comment, et ce qui fera décider. | [1C](01-comparer-deux-reglages.md) |
| **RAG** | Question accompagnée de documents que le modèle doit lire avant de répondre. | [2A](02-classes-de-charge-et-sli.md) |
| **Rapport de santé** | Un journal des événements passés de la carte. | [7](07-sante-et-efficacite-du-gpu.md) |
| **Réglage A** | La configuration actuelle. On l’appelle aussi la référence. | [1B](01-approfondir-mesures.md) |
| **Réglage B** | La même configuration avec un seul changement. | [1B](01-approfondir-mesures.md) |
| **Rejeu** | On renvoie les mêmes questions, dans le même ordre, au même rythme. | [1C](01-comparer-deux-reglages.md) |
| **Relève** | Message transmis à la personne qui prend la suite. | [8](08-mise-en-situation.md) |
| **Répétition** | Le même test, relancé sans rien changer. | [1B](01-approfondir-mesures.md) |
| **Réponse conforme** | Réponse sans erreur, qui respecte toutes les limites de sa classe. | [2A](02-classes-de-charge-et-sli.md) |
| **Requêtes en attente (waiting)** | Requêtes arrivées, mais pas encore commencées. | [5](05-lire-un-gpu.md) |
| **Requêtes en cours (running)** | Requêtes que le moteur calcule en ce moment. | [5](05-lire-un-gpu.md) |
| **Retour arrière** | Annuler un changement et retrouver l’état précédent. | [8](08-mise-en-situation.md) |
| **Routeur** | Composant qui choisit la copie du modèle pour chaque question. | [A](tp-llmd-2t4.md) |
| **`Running`** | État d’un pod en cours d’exécution. | [B](tp-kai-2t4.md) |
| **Saturation** | Le travail arrive plus vite qu’il ne sort. Il s’accumule. | [5](05-lire-un-gpu.md) |
| **SLA** | Ce que je **promets par contrat**, avec une pénalité. *Service Level Agreement*. | [3](03-slo-et-budget-derreur.md) |
| **SLI** | *Service Level Indicator*, indicateur de service. C’est une part de bonnes réponses, en pourcentage. | [2A](02-classes-de-charge-et-sli.md) |
| **SLO** | Ce que je **vise**. *Service Level Objective*, objectif de service. | [3](03-slo-et-budget-derreur.md) |
| **Streaming** | La réponse s’affiche au fur et à mesure qu’elle est produite. | [0](00-premiers-pas.md) |
| **Test de charge** | On envoie de fausses questions au service, à un rythme choisi, pour voir comment il se comporte. | [1A](01-mesurer-sans-se-tromper.md) |
| **Ticket** | Alerte non urgente : on traite pendant la journée. | [4](04-burn-rate-et-alertes.md) |
| **Token** | Morceau de texte que le modèle lit ou écrit. Un mot courant fait environ 1 à 2 tokens. | [0](00-premiers-pas.md) |
| **Traitement par groupe (batching)** | Le moteur fait avancer plusieurs requêtes ensemble, token par token. | [5](05-lire-un-gpu.md) |
| **Utilisation du GPU** | Part du temps pendant laquelle **au moins un** calcul tourne sur la carte. | [5](05-lire-un-gpu.md) |
| **Variable cachée** | Chose qui change pendant l’essai sans qu’on l’ait décidé, et qui modifie le résultat. | [1C](01-comparer-deux-reglages.md) |
| **Vitesse de consommation (burn rate)** | De combien de fois on dépasse le rythme d’erreurs autorisé. | [4](04-burn-rate-et-alertes.md) |
| **vLLM** | Le moteur : il charge le modèle sur le GPU et répond aux requêtes. | [0](00-premiers-pas.md) |
| **Watt (W)** | Puissance : l’énergie consommée chaque seconde. | [7](07-sante-et-efficacite-du-gpu.md) |
| **XID** | Numéro d’erreur NVIDIA. | [7](07-sante-et-efficacite-du-gpu.md) |

[Retour au sommaire](README.md)
