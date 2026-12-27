# Lab 09 · Peut-on confier un modèle à cette H100 ?

[Accueil](../../README.md) · [Identités et sécurité](../../docs/guide/03-identites-et-securite.md)

**Premier exercice sans Azure, 15 minutes.** Un opérateur annonce « CC ON, je peux charger les poids ». Avant de répondre, nommez deux preuves qu’il lui manque. Vous pouvez faire toute la partie sur CPU sans clé ni abonnement.

## 1. Objectifs pédagogiques

Savoir distinguer une option activée, une plateforme attestée et une application autorisée. Détecter un dossier incomplet, expliquer le rôle de RuntimeGuard et éviter d’attribuer à la confidentialité l’écart de vitesse entre deux machines différentes.

## 2. Concepts et limites de confiance

Un **TEE** (*Trusted Execution Environment*) est un environnement dont le matériel protège l’exécution dans les limites d’un modèle de menace. Sur cette famille de VM, AMD SEV-SNP protège la mémoire privée de la VM et son intégrité vis-à-vis de l’hôte. NVIDIA Confidential Computing (CC) étend la protection aux traitements sur le GPU et aux échanges protégés entre l’invité et le GPU. Les logiciels et administrateurs privilégiés **dans** l’invité restent de confiance. Un administrateur de pod ou un collecteur de logs mal configuré peut exposer le contenu de la requête.

L’**attestation** produit des preuves matérielles. Un service indépendant vérifie leur origine, leur fraîcheur, les versions de sécurité des composants (le *TCB*) et les mesures de démarrage selon une politique approuvée. Un défi à usage unique, ou *nonce*, sert à lier la preuve à la session. Vérifier deux rapports valides séparément ne garantit pas qu’ils concernent le même travail. Le service doit aussi vérifier le lien entre invité, GPU, session et identité du workload.

Secure Boot contrôle la chaîne de démarrage. L’UKI (*Unified Kernel Image*) regroupe notamment le noyau et les données de démarrage. FDE protège le disque au repos. La surveillance d’exécution, dont **RuntimeGuard** fait partie dans votre environnement, traite les écarts après le démarrage. Une attestation initiale ne décrit pas toutes les actions futures d’un processus.

## 3. Architecture

```mermaid
flowchart LR
  subgraph VM["VM confidentielle indépendante du cluster T4"]
    CPU[Invité SEV-SNP] --- GPU[H100 NVL en mode CC]
    CPU --> App[Application approuvée]
    RG[RuntimeGuard] --> App
  end
  CPU -->|preuve invitée| V[Vérificateur externe]
  GPU -->|preuve GPU| V
  RG -->|état de conformité| V
  V -->|décision liée à la session| K[Service de clés]
  K -->|si autorisé| App
  V -.->|résumé expurgé| R[Exercice de revue hors ligne]
```

Le lab implémente la revue et un calcul public. Il ne distribue **jamais** de secrets, y compris si la revue ne trouve aucune incohérence. Le service de clés et les vérificateurs de confiance sont externes.

## 4. Prérequis et compatibilité

- **Hors ligne** : Python 3.10+ avec bibliothèque standard. PyTorch CPU suffit pour le mini-modèle.
- **Cible déclarée** : Azure `Standard_NCC40ads_H100_v5`, un GPU H100 NVL de 94 Go, CPU AMD SEV-SNP. Le pilote 595.91.07 précédemment installé, le noyau Azure-FDE avec UKI et le stockage SCSI sont des éléments à confirmer sur l’invité. MIG est indisponible sur cette configuration. Ne présumez ni InfiniBand ni un rattachement à AKS.
- **Pour une séance réelle** : une VM déjà disponible et autorisée, installée suivant les consignes de son propriétaire, des vérificateurs CPU et GPU approuvés et un rapport actuel de RuntimeGuard. N’installez pas le profil pilote T4 du dépôt sur cette VM.
- **État** : offre Azure documentée. Compatibilité de cette combinaison noyau, pilote, agent d’attestation et image PyTorch **NOT TESTED**. L’offre AKS d’inférence confidentielle dispose de ses propres prérequis. La disponibilité régionale et les droits se vérifient séparément.

## 5. Installation

1. Depuis la racine du dépôt, définissez `D=labs/09-confidential`. Aucun paquet système à ajouter pour le premier exercice.
2. Exécutez `python3 -B "$D/confidential.py" demo`. Le script examine un dossier volontairement incomplet.
3. Pour le calcul CPU, activez un environnement PyTorch existant ou utilisez le [sélecteur officiel PyTorch](https://pytorch.org/get-started/locally/) en sélectionnant CPU dans un environnement isolé. Vérifiez avec `python3 -c 'import torch; print(torch.__version__)'`.
4. Sur une cible autorisée, commencez par l’inventaire. Si le propriétaire de la VM n’a pas déjà configuré les clients d’attestation et la politique, arrêtez la partie réelle ici.

## 6. Commandes commentées

```bash
D=labs/09-confidential
# Local, sans réseau. Le refus fait partie de l'exercice.
python3 -B "$D/confidential.py" demo
python3 -B -m unittest discover -s "$D" -v
# Calcul public sur CPU, sans modèle à télécharger.
python3 -B "$D/public_inference.py"

# Sur la VM uniquement, lecture seule. Le retour 2 bloque la suite.
python3 -B "$D/confidential.py" inspect
# Si le pilote le permet, distinguer mode et état de disponibilité.
nvidia-smi conf-compute -f
nvidia-smi conf-compute -q
# Contrôler le noyau et les chemins de disque, sans afficher le contenu.
uname -r
lsblk -o NAME,TYPE,TRAN,HCTL
```

## 7. Scripts et contrat de revue

[`confidential.py`](confidential.py) ne lit ni jeton ni secret. `inspect` vérifie localement la présence d’une H100 NVL, la variable UEFI Secure Boot et les indicateurs `ON` et `Ready`. Le nom de version du noyau ne suffit pas pour prouver quelle UKI a démarré. Une commande inaccessible donne un blocage. Ne lancez pas en privilégié pour le contourner.

`review` examine un **résumé expurgé** fourni par l’équipe qui exploite les vérificateurs. Format JSON de l’exercice, propre au dépôt. Le contrat de RuntimeGuard reste à mapper avec son propriétaire, car son code et son API ne figurent pas dans ce dépôt. Aucun champ ci-dessous n’est censé reproduire une API de RuntimeGuard ou des claims natifs NVIDIA.

| Objet JSON de premier niveau | Champs attendus |
|---|---|
| Chacun des trois objets | `session` et `workload` (références opaques, sans secret), `issued` et `expires` (secondes Unix), `verified_by_service` et `session_binding` (booléens) |
| `cpu` | `sev_snp`, `secure_boot`, `uki_approved`, `fde_policy`, `tcb_approved` |
| `gpu` | `cc_production`, `h100_nvl`, `tcb_approved` |
| `runtimeguard` | `workload_approved`, `policy_enforced`, `no_open_alert` |

Le script exige des booléens vrais et une émission datant d’au plus 300 secondes (hypothèse pédagogique à ne pas confondre avec la politique de production). Une date future ou une expiration invalide bloque. **Toute revue retourne 2** pour ne jamais servir de barrière d’autorisation positive. Un champ qu’un outil ne sait pas établir doit rester absent.

```bash
# Exercice négatif, dossier vide.
printf '%s\n' '{}' | python3 -B "$D/confidential.py" review --session session1 --workload public
# Avec un vrai résumé local, utiliser les références connues indépendamment du document.
python3 -B "$D/confidential.py" review --session "$SESSION_REF" --workload "$WORKLOAD_REF" < "$RESUME_EXPURGE"
```

## 8. Manifest Kubernetes facultatif

Le [Job suspendu](public-job.yaml) cible un namespace de test `gpu09` **distinct**, jamais le pool T4 courant. [Dockerfile](Dockerfile) attend une base CUDA et PyTorch approuvée par digest. L’image réservée `example.invalid` empêche un déploiement accidentel. Pour préparer l’image sur une station autorisée, sans publication :

```bash
# BASE contient une référence complète, validée et épinglée par digest.
docker build --build-arg BASE="$BASE" -t gpu09-public:local "$D"
kubeconform -strict -summary -kubernetes-version 1.34.0 "$D/public-job.yaml"
```

Avant une éventuelle exécution, l’administrateur doit valider l’image et reporter son digest, vérifier les taints, le device plugin, les contrôles d’admission, NodeRestriction et la politique réseau du namespace. L’étiquette du nœud seule ne prouve rien. La cible Kubernetes doit vérifier l’hôte **en dehors du pod**, y compris Secure Boot et l’UKI, car le pod n’a pas accès aux variables UEFI. Aucun montage hôte, jeton Kubernetes ni poids privés. Si les commandes NVIDIA manquent à l’intérieur du pod, le calcul reste bloqué. Le Job reste suspendu tant que ces exigences et l’autorisation explicite ne sont pas réunies.

## 9. Expériences pratiques

**A. Expliquer un refus.** Relevez les trois familles de preuves manquantes dans l’essai sur dossier vide. Relisez le cas d’un statut GPU positif sans dossier CPU avec `demo`. Lequel des deux vous autorise à déchiffrer des poids ? Aucun.

**B. Réaliser la revue avec le responsable de plateforme.**

1. Sur l’invité déjà autorisé, faites déclencher par le vérificateur de confiance une nouvelle session. Utilisez la bibliothèque d’attestation invitée d’Azure et son vérificateur approuvé pour contrôler SEV-SNP, Secure Boot, conformité du TCB et politique de démarrage. Comparez les mesures de l’UKI à la référence approuvée. Vérifiez séparément le chiffrement des volumes.
2. Utilisez le flux d’attestation NVIDIA validé pour cette image, par exemple NVAT et son service de vérification approuvé. Vérifiez le mode production, les mesures du GPU, les versions de référence et le rattachement au même invité et au même travail. Suivez le processus d’activation **déjà géré par la plateforme**. Le TP ne change pas l’état Ready.
3. Rapprochez la politique active de RuntimeGuard, l’identité du processus et le digest de l’image du travail autorisé. En cas d’alerte, faites suspendre la délivrance de clés selon le processus établi et demandez une nouvelle décision. Conservez uniquement une référence d’audit expurgée.
4. Si l’un des liens reste inconnu, consignez **BLOCKED BY ENVIRONMENT** et abstenez-vous. Les flux réels ne s’exécutent jamais avec les données de test de ce dépôt.

**C. Vérifier l’inférence.** [Le mini-classifieur](public_inference.py) choisit une classe avec une multiplication de matrices, sans télécharger de poids. Après validation **indépendante** de la plateforme et autorisation explicite, sur la VM :

```bash
python3 -B "$D/public_inference.py" --h100-after-external-approval
```

L’option signale l’intention d’effectuer le test public. Elle n’autorise aucun usage sensible. Pour un modèle réel, exigez une politique de remise de clé liée à la session, des poids chiffrés, une identité restreinte et des entrées/sorties protégées. Ne journalisez ni texte, ni poids, ni jetons. Aucun modèle vLLM n’est imposé sur cette H100.

## 10. Résultats attendus

| Essai | Lecture attendue |
|---|---|
| `demo` | **PASSED** si le refus est correct. La revue interne reste bloquée. |
| `inspect` sur WSL sans pilote | **BLOCKED BY ENVIRONMENT**. Cela ne renseigne pas sur la VM distante. |
| `review` sans anomalie de format | **NOT TESTED** pour la confiance, `release_allowed=false` même si tous les booléens sont vrais. |
| Mini-modèle | Scores 3 et 1, classe 0. Une discordance donne **FAILED**. Un autre GPU que la H100 NVL attendue bloque le calcul GPU. |

## 11. Mesures et interprétation

Comparez deux **archives indépendantes** d’essais autorisés. Ne désactivez jamais le CC de la VM. Dans le JSON, placez deux objets `reference` (`cc: false`) et `confidentiel` (`cc: true`). Chacun contient les mêmes attributs `sku, gpu, driver, kernel, image, model, precision, batch, input_tokens, output_tokens, concurrency, power_limit, warmup_s, window_s`, puis deux listes numériques de même longueur, au moins trois répétitions, `ttft_p95_ms` et `tokens_s`. Conservez la même distribution de trafic et vérifiez les erreurs avant l’analyse.

```bash
python3 -B "$D/confidential.py" compare < "$MESURES_APPARIEES"
```

Utilisez des chaînes pour les identifiants, des entiers positifs pour les tailles et la concurrence, des nombres pour la puissance limite en watts et les durées en secondes. Seul l’échauffement peut valoir zéro. Le [test du comparateur](test_gpu09.py) fournit un exemple synthétique.

Le script calcule la médiane des p95 du délai initial par essai et celle du débit, puis `100 × (confidentiel / référence − 1)`. Un délai en hausse et un débit en baisse indiquent une dégradation. Ce calcul ne démontre pas à lui seul sa cause. Des SKU différents, une T4 face à la H100 ou l’absence de témoin comparable interdisent de chiffrer le surcoût. Les 30 petits produits de matrices du TP servent uniquement à vérifier le fonctionnement.

## 12. Dépannage

| Signal | Enquête |
|---|---|
| CC activé, GPU non prêt | Contrôler la session d’attestation et l’état géré par la plateforme. Aucun forçage manuel. |
| Pilote incompatible après mise à jour | Sauvegarder les versions et l’erreur expurgée, demander une combinaison image, UKI, module signé et pilote supportée. Maintenir CC et Secure Boot. |
| Mesures DCGM absentes | Vérifier les restrictions de télémétrie du mode protégé, puis les délais client. Ne passer ni en DevTools ni en mode non confidentiel. |
| Fichier de comparaison rejeté | Vérifier champs, durées et répétitions. Si les machines diffèrent, rapporter deux observations séparées. |

## 13. Exercices avancés

Dans une copie **locale et expurgée** du résumé, décalez `issued` au-delà de cinq minutes, puis remplacez l’identifiant de session GPU. Relevez chaque motif de refus. Dessinez le trajet d’une clé de modèle et identifiez les étapes où l’environnement d’exécution pourrait exposer le texte après déchiffrement.

## 14. Entretien

**« Pourquoi refuser le démarrage alors que la H100 est Ready ? »** Ready indique que le pilote permet le travail. Avant de délivrer la clé, j’exige une preuve CPU et une preuve GPU récentes, vérifiées pour le même travail, plus un état d’exécution conforme. Si la liaison des preuves manque, je bloque. Je peux tester la chaîne avec des données publiques après validation de la plateforme. Je préserve les protections et je remonte l’incompatibilité.

## 15. Nettoyage

Les exercices locaux n’enregistrent aucun rapport. Éliminez les résumés temporaires selon la politique de rétention interne. Si une équipe autorisée a créé le Job, contrôlez son UID et retirez seulement ce Job si la suppression automatique après terminaison n’a pas eu lieu. Ne touchez ni au pilote, ni au noyau, ni à RuntimeGuard, ni aux autres ressources. Faites confirmer la désallocation de la VM à la fin de la séance par son responsable.

## 16. Références officielles

- [Microsoft Learn, série NCCads_H100_v5](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nccadsh100v5-series) et [attestation de l’invité](https://learn.microsoft.com/en-us/azure/confidential-computing/guest-attestation-confidential-vms).
- [Microsoft Learn, limites de confiance en inférence sur AKS](https://learn.microsoft.com/en-us/azure/aks/confidential-inferencing-overview).
- [NVIDIA, vérification du mode et de l’état du GPU](https://docs.nvidia.com/confidential-computing/virtual-machines/v1.0.0/deployment-guide/attest) et [SDK d’attestation](https://docs.nvidia.com/attestation/attestation-client-tools-sdk/latest/gpu_and_switch_attestation.html).
- [Kubernetes, affinité et isolation des nœuds](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/).
