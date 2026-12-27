# S07 · Qwen met 190 secondes à démarrer. Combien sont dues au stockage ?

[Retour au cours](../../README.md) · [Situer les 190 s](../../cas-aks.html#demarrage) · [Q9](../../PARCOURS.md) · [Vocabulaire](vocab.csv) · [Suite](../S08/README.md)

Le 27 décembre au matin, sur AKS, les deux Pods de Qwen ont chacun attendu **3 min 10 s** entre leur placement et l’instant où Kubernetes les a déclarés prêts. Le modèle vient de Hugging Face. L’équipe envisage d’accélérer son téléchargement. Combien de secondes pourrait-elle vraiment gagner ?

## 1. Séparer le téléchargement du démarrage de vLLM

Le [scénario Qwen](../../../gitops/scenarios/baseline-7b.yaml) donne l’adresse du modèle, qui commence par `hf://`. Le serveur a besoin de deux choses différentes. L’**image du conteneur** fournit le programme vLLM et ses bibliothèques. Les **poids** sont les fichiers de données appris par le modèle. Précharger l’image ne garantit donc pas que les poids sont déjà disponibles.

Dans le Pod, le conteneur d’initialisation `storage-initializer` prépare les fichiers avant le démarrage du serveur. Le conteneur principal peut ensuite lire les poids, préparer le GPU et démarrer son service. Kubernetes attend que les contrôles de disponibilité réussissent avant de déclarer le Pod **Ready**.

```mermaid
flowchart TD
  A["09 h 23 min 28 s · Pod A placé"] -->|"4 s"| B["Début de la préparation des fichiers"]
  B -->|"43 s"| C["Fin du conteneur d’initialisation"]
  C -->|"1 s"| D["Démarrage de vLLM"]
  D -->|"142 s"| E["09 h 26 min 38 s · Pod A prêt"]
  E --> F["Vérifier ensuite une réponse complète"]
```

Ouvre [les événements AKS](../../../results/2026-12-27-aks-t4/mesures.json), section `timing`, et cherche les deux noms qui commencent par `qwen-7b-awq`. Le schéma suit le nœud A, terminé par `000004`. Chaque durée correspond à la différence entre deux heures UTC consécutives.

| Début → fin | Pod A | Pod B | Ce que couvre le chronomètre |
|---|---:|---:|---|
| `PodScheduled` → `storage-initializer_start` | 4 s | 6 s | Attente avant le début de l’initialisation |
| `storage-initializer_start` → `storage-initializer_end` | 43 s | 41 s | Ensemble du travail du conteneur de préparation |
| `storage-initializer_end` → `main_start` | 1 s | 1 s | Transition entre les deux conteneurs |
| `main_start` → `Ready` | 142 s | 142 s | Démarrage du serveur jusqu’au contrôle réussi |
| **Placement → prêt** | **190 s** | **190 s** | Durée propre à chaque Pod |

Les Pods travaillent en parallèle. Ils terminent à sept secondes d’intervalle. Additionner leurs deux durées donnerait 380 secondes de travail cumulé, une valeur qui ne décrit pas l’attente du premier utilisateur. Le [compte rendu de remise en service](../../../results/2026-12-27-aks-t4/README.md) reprend aussi le temps écoulé avant le placement.

**Estimation avant tout achat.** Supposons que l’on puisse diviser par deux l’intégralité des 43 secondes de préparation sur A. Si les autres étapes restent identiques, le gain serait de 21,5 s, soit **11,3 %** des 190 s. Le Pod mettrait encore 168,5 s à devenir prêt. Il s’agit d’un scénario calculé. Aucun téléchargement accéléré n’a été mesuré.

**Où regarder ensuite ?** Sur A comme sur B, `142 ÷ 190 ≈ 74,7 %` du délai se trouve après le lancement de vLLM. Cette étape peut encore inclure de la lecture de fichiers. Le relevé ne sépare ni la lecture des poids, ni leur copie vers la T4, ni l’initialisation du moteur, ni l’attente de la sonde. Il faut dater ces étapes dans les journaux applicatifs et les rapprocher des contrôles de disponibilité avant de choisir une correction. Le seul nom `storage-initializer` ne donne pas une mesure du débit du disque.

## 2. Le même piège sur un lot de données

En entraînement, un **lot** est un groupe d’exemples que le modèle va traiter ensemble. Si la prochaine série n’est pas prête au moment où le GPU a fini la précédente, le GPU attend. Comme au démarrage de Qwen, plusieurs opérations peuvent expliquer le délai. Cette fois l’échelle est la milliseconde.

```mermaid
flowchart LR
  A["Demande de lecture"] --> B{"Données en cache ?"}
  B -->|Oui| C["Octets en mémoire"]
  B -->|Non| D["Disque ou serveur distant"]
  D --> C
  C --> E["Préparation CPU"]
  E --> F["File des lots prêts"]
  F --> G["Copie vers le GPU"]
```

Le **cache** conserve des données en mémoire pour éviter de les relire sur le support. La **file** contient des lots déjà préparés. Si elle reste pleine, une lecture lente peut passer inaperçue côté GPU. Si elle se vide, le GPU peut attendre même lorsque le disque répond vite. Pour départager ces situations, observe ensemble les durées de lecture, la préparation, la profondeur de file et le début du calcul.

### Démonstration sur le poste, indépendante d’AKS

Nous avons lu un fichier de 256 Kio puis introduit une pause volontaire de 220 ms **après la fermeture du fichier**. Sur le premier tour mesuré avec pause, les quatre champs du relevé donnent exactement ceci.

| Lecture | Attente | Préparation CPU, temps écoulé | Lot complet |
|---:|---:|---:|---:|
| 0,1489 ms | 220,2458 ms | 0,1576 ms | 220,5523 ms |

Retrouve cette ligne dans `mesures/S07/20261227T185726Z-df987d8543c6/brut.json`, observation `cas=pause`, `tour=1`. Ici les phases sont successives. Leur somme vaut 220,5523 ms. La lecture représente **0,068 %** du temps de ce lot. Même une lecture instantanée laisserait plus de 220 ms d’attente et de préparation.

Le [rapport local](../../mesures/S07/20261227T185726Z-df987d8543c6/rapport.md) résume les trois tours après chauffe. Avec la pause, la durée médiane du lot passe de 0,3557 à 220,734 ms. La lecture médiane change de seulement 0,0009 ms. Une fois la perturbation retirée, le lot revient à 0,7701 ms. L’expérience établit qu’une attente ailleurs dans le programme suffit à déclencher une alerte « lot supérieur à 200 ms ». Elle ne démontre aucun ralentissement d’Azure Files.

**Décision à prendre selon la mesure.**

| Si tu observes… | Hypothèse à vérifier | Comment la départager |
|---|---|---|
| Seule la relecture est rapide | Les données sont déjà en mémoire | Varier les fichiers à volume égal, sans purger les caches d’un nœud partagé |
| Lecture courte, préparation longue, CPU très actif | Décodage ou transformation coûteux | Garder les mêmes octets et réduire uniquement les transformations |
| Lecture courte, préparation longue, peu de temps CPU | Le processus attend un verrou ou son tour sur le CPU | Rapprocher les périodes de limitation CPU du conteneur des attentes du processus |
| Lecture lente seulement sur un montage distant | Serveur de fichiers, réseau ou client | Comparer fichiers identiques, latences côté serveur et client, puis retransmissions réseau |

Le **temps CPU** mesure la durée pendant laquelle le processeur a travaillé pour ce fil d’exécution. Le **temps écoulé** inclut également les attentes. Additionner temps CPU et durée du lot compterait deux fois une partie du travail.

## 3. Retrouver les étapes soi-même

[Plan de mesure](plan.md) · Python 3.10+ et quelques Mio temporaires.

Sur le poste, depuis `nvidia-devops-labs/`, commence par retrouver les 41 secondes de préparation du Pod B. Ouvre une console Python et lis l’archive locale. La soustraction porte sur deux dates du même Pod.

```python
import json
from datetime import datetime
from pathlib import Path

archive = Path("../results/2026-12-27-aks-t4/mesures.json")
for pod in json.loads(archive.read_text(encoding="utf-8"))["timing"]:
    if pod["name"].startswith("qwen-7b-awq"):
        e = pod["events"]
        debut = datetime.fromisoformat(e["storage-initializer_start"].replace("Z", "+00:00"))
        fin = datetime.fromisoformat(e["storage-initializer_end"].replace("Z", "+00:00"))
        print(pod["node"][-6:], (fin - debut).total_seconds(), "s")
```

Adapte ce calcul pour mesurer la durée entre `main_start` et `Ready`. Quitte la console Python et lance ensuite la démonstration CPU dans ton terminal.

```bash
python lab.py plan --lab S07
python lab.py run --lab S07
python lab.py report --lab S07
```

Ouvre `brut.json` dans la campagne indiquée. Repère les cas `première`, `relecture`, `pause`, `préparation` et `retour`. Le tour 0 sert à chauffer. Fais une prédiction avant d’ouvrir les comparaisons.

| Champ | Unité | Comment l’utiliser |
|---|---|---|
| `taille_B`, `controles` | octets, nombre | Écarte un changement de volume. Identifie le travail CPU demandé. |
| `lecture_ms` | ms | De l’ouverture à la fermeture du fichier. Si cette durée augmente, sépare accès au système de fichiers et traitement du contenu. |
| `attente_ms` | ms | Intervalle entre la lecture et la préparation. Compare à `pause_demandee_ms`. |
| `preparation_ms` | ms | Temps écoulé pendant les contrôles d’intégrité. |
| `lot_ms` | ms | Mesure complète. Vérifie que les trois intervalles la reconstituent. |
| `cpu_ms` | ms | Temps CPU du thread sur toute l’opération. Il se superpose aux autres mesures. |

Une mesure à zéro peut venir de la résolution du compteur. Un écart relatif face à une base nulle reste indéfini. Le script lit réellement un bloc local, répète un contrôle CRC32 dans une condition et introduit une attente artificielle dans une autre.

**Bonne pratique.** Répète sur les mêmes octets, puis sur plusieurs fichiers distincts. La relecture est économique mais peut favoriser le cache. Évite de vider le cache d’un hôte partagé. Le préchargement peut masquer du délai au prix d’une consommation de RAM et d’une file à borner. Le [TP stockage du dépôt](../../../labs/10-storage/README.md) prolonge ce test.

<details>
<summary>Extension · comparer à un montage distant déjà autorisé</summary>

**Bloqué sans cible.** Dans un conteneur Linux du lab muni de deux fichiers de test identiques de 256 Kio déjà disponibles, renseigne `LOCAL` et `DISTANT` avec les deux chemins absolus approuvés. Vérifie les coûts et le montage avant ouverture. Conserve la sortie JSON sur le poste autorisé sans recopier de chemin ni de nom de serveur. Ce test n’installe ni montage ni agent.

```bash
findmnt -n -o FSTYPE --target "$LOCAL"
findmnt -n -o FSTYPE --target "$DISTANT"
cat /sys/fs/cgroup/cpu.stat
timeout 30s python labs/S07/distant.py --local "$LOCAL" --montage-autorise "$DISTANT"
cat /sys/fs/cgroup/cpu.stat
```

- Le type de système de fichiers est un indice. Demande à la plateforme de confirmer localité et adaptateur. Deux chemins peuvent partager le même stockage.
- Sur cgroup v2, observe les écarts de `nr_throttled` (nombre de périodes limitées) et `throttled_usec` (microsecondes de limitation). Si le fichier est absent relève ce manque. Ces valeurs couvrent le groupe, à corréler avec le processus actif.
- [distant.py](distant.py) vérifie que les contenus sont identiques, ce qui chauffe déjà les caches. Il alterne six paires après chauffe et imprime les mesures individuelles et les médianes de lecture en ms. Le code 124 de `timeout` signale une expiration. Signale les échecs et arrête les répétitions si le montage ne répond plus.
- Compare dans la même fenêtre l’attente disque et la file avec [iostat](https://man7.org/linux/man-pages/man1/iostat.1.html) en lançant `iostat -dx 1 4` si disponible et autorisé. Ignore le premier rapport cumulé, vérifie `r_await` en ms et `aqu-sz` en demandes. Sur le client, un volume réseau ne correspond pas nécessairement à un périphérique bloc local.
- Pour Azure Files, confronte les métriques de latence serveur et de bout en bout avec mêmes opération, agrégation et fenêtre. Contrôle les retransmissions TCP sur la liaison autorisée avec l’équipe réseau. Une mesure de lecture sur cache chaud ne valide pas cette liaison.

**Nettoyage.** Le moteur détruit uniquement les fichiers temporaires générés pour cette campagne. La sonde distante lit deux fichiers existants. Laisse les montages et les données du client en place.

</details>

## 4. Défi indépendant

Complète [exercice.py](exercice.py) puis lance `python labs/S07/exercice.py`. Ajoute trois cas de test. Explique pourquoi il est préférable de calculer une fraction par observation avant de résumer une distribution.

**Incident fictif.** Le lot prend 260 ms, dont 8 ms de lecture et 240 ms de préparation. Le thread consomme 35 ms de CPU. Le compteur de périodes limitées progresse sur le conteneur. Un collègue propose de doubler le nombre de lecteurs. Comment trancher sans toucher à la production ? Rédige une procédure en cinq lignes et un compte rendu client en anglais. Distingue mesure immédiate, correction durable et prévention. Présente un plan de test à 100 puis 1 000 GPU sans multiplier le débit observé du poste.

**Rappels.** J+1, quelles durées peux-tu additionner ? J+7, qu’apprends-tu d’une relecture rapide ? J+21, quelle preuve te ferait augmenter le budget de stockage ?

[Suivi](../../PROGRESSION.md) · [Compteurs de temps Python 3.13](https://docs.python.org/3.13/library/time.html) · [Cache du noyau Linux](https://docs.kernel.org/admin-guide/sysctl/vm.html) · [Compteurs cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) · [Métriques Azure Files](https://learn.microsoft.com/en-us/azure/storage/files/analyze-files-metrics)
