# S10 · Q13 · Deux copies de Qwen peuvent-elles se relayer au milieu d’une réponse ?

[Retour au cours](../../README.md) · [Suivre une requête](../../cas-aks.html#routage) · [Parcours](../../PARCOURS.md) · [Plan de la panne](plan.md) · [Vocabulaire](vocab.csv)

Le 27 décembre 2026 au matin, nous avons envoyé cinq questions à Qwen sur AKS. Chaque fois, le client a reçu du texte puis le marqueur de fin `[DONE]`. Pourquoi conserver ce dernier détail ? Parce que le client peut recevoir le début d’une réponse et perdre la connexion avant la fin. Pour juger la reprise, il faut savoir à quoi ressemble une réponse complète.

## 1. Ce que montrent les cinq appels sur AKS

Un **réplica** est une copie du serveur de modèle. Ici, chaque copie de Qwen s’exécute dans un Pod avec sa propre T4. **LiteLLM** est une passerelle. Le client lui demande le modèle par un nom court, et elle transmet la demande au service configuré. Le matin de l’essai, nous avons d’abord interrogé chaque copie directement pour savoir si elle fonctionnait indépendamment de la passerelle.

```mermaid
flowchart LR
    C["Client du lab"] -->|"2 appels directs"| A["Qwen A • T4"]
    C -->|"2 appels directs"| B["Qwen B • T4"]
    C -->|"5e appel"| L["LiteLLM"]
    L --> S["Passerelle Istio"]
    S -->|"demande une destination"| E["llm-d"]
    E -->|"indique une copie"| S
    S -. "destination possible" .-> A
    S -. "destination possible" .-> B
```

Dans le [trajet configuré](../../../docs/formation/aks-t4/01-architecture.md), LiteLLM résout le nom du modèle, Istio transmet la demande et llm-d indique à Istio quelle copie choisir. Les traits pointillés sont les destinations possibles d’une seule requête. Lis les [observations du matin](../../../results/2026-12-27-aks-t4/mesures.json) avec le [protocole des cinq flux](../../../results/2026-12-27-aks-t4/README.md).

| Observation | Déduction | Limite |
|---|---|---|
| Après les appels directs, les compteurs indiquent 2 succès sur A et 2 sur B. | Chaque copie a déjà produit du texte. | Ces appels ont contourné la passerelle. |
| Après l’appel LiteLLM, les compteurs indiquent 3 sur A et 2 sur B. | A gagne un succès et B zéro. Le passage par A est vraisemblable. | Un autre appel pourrait aussi faire monter le compteur. Il faudrait retrouver le même identifiant de requête dans les deux journaux. |
| Via LiteLLM, premier texte à 0,935 s et fin à 2,391 s. | La connexion a encore transporté la réponse pendant environ **1,456 s** après le premier texte. | Aucun flux n’a été coupé dans cette séance. |

Imagine une coupure une seconde après l’envoi de ce dernier appel. Le premier texte aurait déjà été visible. La dernière partie aurait manqué. Un code HTTP 200 en début de flux aurait laissé passer cet échec dans un tableau de bord limité aux codes HTTP.

Les deux copies étaient dans **un même cluster**. La perte de ce cluster pourrait donc les rendre indisponibles ensemble. Le [TP llm-d](../../../docs/formation/tp-llmd-2t4.md) étudie lui aussi le choix entre deux Pods, en contournant LiteLLM pendant ses deux séries de mesures. Aucune de ces séances n’a provoqué une panne régionale.

## 2. Au tableau, ajoute une seconde région

Voici une **architecture proposée**. Le **DNS** associe au préalable le nom public du chat à Azure Front Door. Chaque **origine** est une destination à laquelle Front Door peut transmettre une nouvelle requête. Dans cette proposition, chaque origine mène à une passerelle et à un cluster distinct, avec la même version du modèle. La mise en cache des réponses de chat est désactivée.

```mermaid
flowchart TD
    C["Client • même nom public"] --> F["Azure Front Door"]
    F -->|"Priorité 1 si disponible"| A["Région principale • passerelle puis AKS"]
    F -->|"Secours pour un nouvel appel"| B["Région de secours • passerelle puis AKS"]
    A --> R["Registre partagé des opérations métier"]
    B --> R
```

Le nom public reste stable pendant l’incident. C’est la destination d’un **nouvel appel** qui peut changer. Le GPU de secours n’a pas reçu automatiquement le texte déjà produit, l’état de génération du modèle ni la connexion ouverte par l’autre serveur.

Une **sonde de vie** demande si le processus répond. Une **sonde de disponibilité** doit renseigner sur sa capacité à servir le bon modèle. Une option consiste à réaliser périodiquement une génération courte et à exposer son résultat horodaté à la sonde. Cela évite de lancer du travail GPU à chaque contrôle. Fixe un délai d’expiration pour qu’un vieux succès ne masque pas une panne.

## 3. Reprendre le texte et éviter de compter deux fois

Supposons que le service ait enregistré une opération facturable juste avant la coupure. Le client ignore si elle a été validée. La seconde région peut terminer une nouvelle réponse et facturer une seconde fois la même demande. C’est un problème différent de celui du texte incomplet.

L’**idempotence** signifie ici que répéter la même opération métier produit un seul effet. Pour la mettre en œuvre, le client conserve une clé stable pour cette opération, et chaque tentative garde sa propre trace. Les deux régions doivent pouvoir vérifier la clé et enregistrer l’effet de façon atomique. Un registre partagé ajoute un délai et peut tomber en panne lui aussi. Même si la facturation est unique, les deux appels ont pu consommer du calcul GPU.

## À toi · Une réponse s’interrompt

**Incident simulé sur ton poste.** « Mon écran affiche le début de la réponse, puis plus rien. Je vois deux opérations pour la même demande. La région de secours répond pourtant à nos sondes. » Formule deux hypothèses et annonce la première observation qui les départagera. Dessine ce que verra le client après sa relance.

Il faut Python 3.10+ et deux ports temporaires utilisables sur la boucle locale (`127.0.0.1`). Aucun certificat, abonnement ou cluster requis. Ne change ni pare-feu ni réseau si l’environnement bloque la maquette.

### Ce que fait réellement la maquette

Depuis `nvidia-devops-labs`, le client Python appelle une fonction de routage stable puis l'une des deux origines HTTP de test. L'origine A envoie volontairement moins d'octets que prévu et devient indisponible. Le contenu constant ne provient d'aucun modèle. Le registre est partagé en mémoire pour ces appels séquentiels.

| Étape | Commande ou action | Ce qu'il faut interpréter |
|---|---|---|
| Dessiner | `python lab.py plan --lab S10`. Dessine une tentative, une intention métier et une nouvelle requête. | Définis l'instant de panne, l'instant de détection et la preuve de rétablissement du point de vue du client. |
| Basculer | `python lab.py run --lab S10`. Relis les observations. | `vie_b` et les paires de sondes A/B sont des codes HTTP. `tronque` indique si des octets manquent. `effets` compte les écritures simulées. `reprise_ms` finit à la réponse complète. Une ligne en erreur interdit de conclure à une bascule réussie. |
| Enquêter | `python lab.py test --lab S10`. Examine le cas où les deux modèles sont indisponibles. | Compare la politique du routeur pédagogique à celle décrite par Microsoft. Où installer une protection additionnelle ? |
| Restituer | Après ta conclusion, `python lab.py report --lab S10`. Propose un test de retour sur A. | Interprète trois durées par bras, l'intégrité de la réponse et le nombre d'effets. Un résultat local ne fixe aucun délai régional. |

**Diagnostic inédit.** A et B répondent 200 à la sonde de vie, mais les deux répondent 503 pour le modèle attendu. Des clients reçoivent encore des erreurs depuis les deux origines. L'exploitation soupçonne un ancien enregistrement DNS. Propose un test qui départage les hypothèses, un mode dégradé et une condition de retour.

## Code et prise de décision

**Code.** Complète [exercice.py](exercice.py), lance `python labs/S10/exercice.py` et ajoute un cas d'origine lente. Explique à quel endroit remplacer l'état « inconnu » par une réponse explicite. Dessine ensuite un registre qui survit à la perte d'une région. Choisis une clé métier, une durée de rétention et une règle de réponse pour un doublon en cours.

**Oral.** Prépare une note « impact utilisateur, action immédiate, correction durable, prévention, validation du retour ». *Can we guarantee that an interrupted response continues on the backup?* À 100 puis 1 000 GPU, explique comment limiter une vague de reprises, vérifier la capacité régionale et éviter une nouvelle saturation.

**Procédure.** Vérifier les sondes par version, tester une demande de bout en bout, contrôler les effets par intention puis la reprise du trafic. Les serveurs locaux se ferment automatiquement même en cas d'erreur. Garde les observations. En cas d'échec, relance uniquement les tests locaux. Toute expérience Azure exige une autorisation séparée.

**Nettoyage local facultatif.** Depuis `nvidia-devops-labs`, remplace `ID_COMPLET` par le nom exact du dossier de ta campagne sous `mesures/S10`, puis lance `python lab.py clean --lab S10 --run-id ID_COMPLET`. Vérifie que le répertoire de travail a disparu et que le rapport reste lisible.

## Rappels

1. Quelle décision reste possible sans changer le DNS ?
2. Qu'est-ce qu'une sonde HTTP ne prouve pas sur un flux déjà ouvert ?
3. Qu'est-ce qui doit rester stable si le client relance ?

J+1, dessine les deux origines. J+7, simule une défaillance du registre. J+21, présente un plan de test régional et précise ce qu'il reste à autoriser.

[Suite · S11, faut-il laisser la capacité de secours allumée ?](../S11/README.md)

Sources · [Routage par priorité](https://learn.microsoft.com/en-us/azure/frontdoor/routing-methods) · [Sondes et échec complet](https://learn.microsoft.com/en-us/azure/frontdoor/health-probes) · [Serveur HTTP local Python 3.13](https://docs.python.org/3.13/library/http.server.html).
