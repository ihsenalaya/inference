# Atelier A · Envoyer chaque question à la bonne carte

[Sommaire](README.md) · [Formulaire](FORMULAIRE.md) · [Atelier B : partager les GPU](tp-kai-2t4.md)

> **La question de l’atelier.** « Avec le routeur, le chat commence presque deux fois plus vite. On l’active pour tout le monde ? »

| Fiche de l’atelier | |
|---|---|
| Niveau | Avancé, après les modules 1 et 5 |
| Durée | Environ 30 min |
| Vous saurez | Vérifier qu’un routeur travaille vraiment, comparer deux trajets, mesurer la réutilisation du cache |
| Vous y gagnez | Vous repérez une amélioration qui profite à la majorité et pénalise les autres |

## 1. Pourquoi cet atelier

Avec une seule carte, toutes les questions vont au même endroit. Avec deux cartes, une nouvelle décision apparaît à chaque question : **laquelle va répondre ?**

- Envoyer au hasard peut charger une carte pendant que l’autre se repose.
- Envoyer à la carte qui a **déjà lu le même texte** évite de refaire le travail.

Un routeur comme llm-d prend cette décision. Reste à savoir s’il aide vraiment les utilisateurs.

## 2. Les mots de l’atelier

| Mot | Définition simple | Exemple |
|---|---|---|
| **Routeur** | Composant qui choisit la copie du modèle pour chaque question. | llm-d, avec son sélecteur appelé EPP. |
| **Préfixe** | Début de texte commun à plusieurs questions. | La même consigne de 1 024 tokens au début de chaque question. |
| **Cache de préfixes** | Mémoire où vLLM garde le travail déjà fait sur un préfixe. | La deuxième question identique démarre plus vite. |
| **Accès direct** | Le trafic va aux deux copies sans passer par le routeur. | Kubernetes répartit les connexions. |

## 3. L’essai du lab

**Pourquoi cet essai ?** Comparer deux trajets avec la même charge : par la passerelle et llm-d, puis en accès direct.

**Ce qu’on a fait.** Le 23 décembre 2026, deux copies du modèle 7B tournaient chacune sur une T4. On a envoyé 240 questions par trajet, à 2 questions par seconde. Les questions partageaient quatre longues consignes communes.

### Première vérification : le routeur a-t-il vraiment travaillé ?

Avant de comparer des délais, on vérifie que l’essai a mesuré ce qu’on croit. On lit les compteurs avant et après.

| Compteur | Essai par la passerelle | Essai en direct |
|---|---:|---:|
| Réponses de la carte A | 118 | 123 |
| Réponses de la carte B | 122 | 117 |
| **Décisions prises par llm-d** | **240** | **0** |

La répartition entre les deux cartes se ressemble dans les deux cas. Seule la dernière ligne prouve que le routeur était utilisé dans le premier essai, et pas dans le second.

**Ce qu’on y gagne.** Une vérification d’une minute évite de comparer deux essais identiques sans le savoir.

## 4. Qui gagne ?

| Attente | Passerelle et llm-d | Accès direct | Gagnant |
|---|---:|---:|---|
| Premier mot, médiane | 0,126 s | 0,233 s | Passerelle |
| Premier mot, p95 | 1,93 s | 0,82 s | **Direct** |
| Réponse complète, médiane | 4,26 s | 4,65 s | Passerelle |
| Réponse complète, p95 | 11,5 s | 7,6 s | **Direct** |

![Deux courbes d’attente du premier mot. La passerelle est meilleure pour la majorité des requêtes, l’accès direct est meilleur pour les plus lentes.](img/A-deux-trajets.png)

*Figure A.1 · Plus une courbe monte tôt, mieux c’est. Les deux courbes se croisent.*

**Comment lire le résultat.** Le collègue a lu la médiane : 0,126 contre 0,233 seconde. Il a raison pour une personne ordinaire. Mais les personnes les plus mal servies attendent plus du double. Une question a même attendu 5,5 secondes, au-delà de la limite de 5.

## 5. Regarder quand cela se passe

Le p95 résume deux minutes entières. Découpons l’essai.

| Moment de l’envoi | Trajet | Questions | Réponses de plus de 10 s | Premier mot, p95 |
|---|---|---:|---:|---:|
| 20 premières secondes | Passerelle | 38 | **19** | 3,01 s |
| 20 premières secondes | Direct | 34 | 0 | 2,01 s |
| Ensuite | Passerelle | 202 | 0 | **0,25 s** |
| Ensuite | Direct | 206 | 0 | 0,41 s |

**Tout change.** La passerelle est mauvaise pendant 20 secondes, puis meilleure sur tous les plans. Les attentes longues se concentrent au démarrage.

> **En production.** Un résultat global peut mélanger deux régimes. Avant de conclure, découpez toujours la période. La question devient alors : que se passe-t-il au début, et cela revient-il à chaque redémarrage ?

## 6. Le cache explique-t-il la différence ?

#### Équation A.1 · Le taux de réutilisation du cache

**À quoi elle sert.** Savoir quelle part de la lecture a été évitée.

```math
\text{taux} = \frac{\text{tokens retrouvés dans le cache}}{\text{tokens recherchés dans le cache}} \times 100
```

**Avec les chiffres du lab.** On additionne d’abord les deux cartes, puis on divise.

- Passerelle : (128 416 + 132 960) ÷ (135 936 + 140 544) = **94,5 %**.
- Direct : (129 024 + 122 208) ÷ (141 696 + 134 784) = **90,9 %**.

**Comment lire le résultat.** Les deux taux sont très élevés. Avec quatre consignes seulement, chaque carte finit par toutes les connaître, même sans routeur. L’avantage du routage par préfixe serait plus visible avec beaucoup de consignes différentes.

**Ce qu’on y gagne.** Vous distinguez un routeur utile d’un routeur qui n’a rien à apporter, parce que toutes les cartes connaissent déjà les mêmes textes.

## 7. Ce que l’essai ne prouve pas

- **L’ordre compte.** La passerelle est passée en premier, avec des caches vides. L’accès direct est passé ensuite et a pu profiter du travail déjà fait.
- **Un seul passage** par trajet. Le bruit du module 1, partie B, s’applique.
- **Deux choses changent à la fois** : le routeur et la passerelle Istio.

**L’essai qui trancherait.** Garder la même passerelle dans les deux cas. Vider les caches avant chaque passage. Alterner l’ordre plusieurs fois. Ne changer que la règle de choix du routeur.

## 8. S’entraîner

### Exercice 1 · Répondre au collègue

Rédigez en trois phrases votre réponse à : « On l’active pour tout le monde ? »

<details>
<summary>Corrigé de l’exercice 1</summary>

« La médiane s’améliore de 107 millisecondes, mais le p95 passe de 0,8 à 1,9 seconde, et la moitié des questions des 20 premières secondes dépassent 10 secondes au total. Après ce début, la passerelle est meilleure. Je propose de répéter l’essai en alternant l’ordre des trajets, avec des caches vidés, et d’étudier séparément le démarrage avant de généraliser. »

</details>

### Exercice 2 · Repérer un essai raté

Dans un essai du routeur, les deux cartes répondent à 120 questions chacune. Le compteur de décisions de llm-d n’a pas bougé. Que concluez-vous ?

<details>
<summary>Corrigé de l’exercice 2</summary>

Le trafic n’est pas passé par le routeur. La répartition égale vient de Kubernetes. Les délais mesurés ne disent rien de llm-d. On corrige le trajet et on recommence.

</details>

## 9. À retenir

- Vérifiez par un compteur que le composant testé a vraiment servi.
- Une amélioration de la médiane peut cacher une dégradation du p95.
- Découpez la période : le démarrage et le régime normal sont deux situations différentes.
- L’ordre des essais peut fausser une comparaison quand un cache garde la mémoire du premier.

## 10. Où vérifier les chiffres

- Requêtes : [passerelle](../../results/2026-12-23-baseline-7b-shared-prefix-gateway-tp-llmd-154340/requests.csv) et [direct](../../results/2026-12-23-baseline-7b-shared-prefix-direct-tp-llmd-154746/requests.csv).
- Compteurs des cartes et du routeur : [passerelle](../../results/2026-12-23-tp-llmd-2t4/gateway.json) et [direct](../../results/2026-12-23-tp-llmd-2t4/direct.json).
- Tout recalculer sans Azure : `python3 results/2026-12-23-tp-llmd-2t4/verifier.py`.

[Réviser dans l’atelier interactif](atelier.html#tp-llmd) · [Atelier B : partager les GPU](tp-kai-2t4.md)
