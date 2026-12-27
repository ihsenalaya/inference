# Lab 06 · Deux moteurs vLLM peuvent-ils se transmettre le calcul ?

[Accueil](../../README.md) · [Estimation du coût théorique](transfer.py) · [Job à rendre](pd.py) · [Tests locaux](test_pd.py)

**NOT TESTED sur matériel.** Le test CPU vérifie le protocole et le rendu. L’expérience GPU vise un **futur nœud dédié** disposant de deux cartes entières identiques. Les deux T4 réparties entre deux machines et la H100 confidentielle isolée ne conviennent pas à ce scénario.

## Question d’entretien

« Les deux moteurs produisent exactement la même phrase. Le transfert de cache a-t-il fonctionné ? » Le second moteur pourrait avoir tout recalculé. Il faut mettre en évidence une lecture effective des blocs de cache et vérifier aussi que le résultat reste correct.

Pendant le **prefill**, le premier moteur lit les tokens de la question et calcule les clés et valeurs d’attention, le **cache KV**. Il produit un premier token. Le second moteur reprend le contexte et poursuit le **decode**. Dédier des machines à chaque phase peut protéger le temps entre tokens contre les longues questions. Le gain dépend aussi du temps de transfert et de l’attente dans chaque file.

## Banc de démonstration

```mermaid
flowchart LR
  Q[65 tokens synthétiques] --> B[Référence GPU 1]
  B -->|9 tokens| V[Comparaison]
  Q --> P[Prefill GPU 0]
  P -->|64 tokens en cache| S[emptyDir du pod]
  P -->|1 token| D[Decode GPU 1]
  Q --> D
  S -->|ExampleConnector| D
  D -->|8 tokens| V
```

Le Job exécute **trois processus successifs**, chacun avec un moteur neuf et un seul GPU visible. La référence et le decode utilisent la même carte à des moments distincts. Les processus séparés communiquent par le répertoire temporaire privé du pod. Ce protocole mesure la faisabilité du passage de relais par fichiers. Il ne reproduit ni deux serveurs concurrents, ni le routage llm-d, ni RDMA. Les deux cartes restent réservées pendant tout le Job.

### Pourquoi 65 tokens ?

Le connecteur de démonstration de **vLLM 0.20.0** conserve des blocs entiers. Avec des blocs de 16, les identifiants synthétiques 100 à 164 donnent quatre blocs de 16 sauvegardés. La seconde étape reçoit 66 identifiants en incluant le premier token généré. Cette version recherche le préfixe réutilisable en mettant le dernier token de côté puis en appliquant son alignement. Il reste 64 tokens en cache et deux tokens à traiter. La valeur de 64 dépend de cette géométrie et de ce connecteur.

## Travail local sans GPU

```bash
D=labs/06-inference
# Examiner le manifeste JSON sans modifier de cluster.
python3 -B "$D/pd.py" render
# Tester le code embarqué avec un moteur factice et quatre cas de contrôle.
python3 -B -m unittest discover -s "$D" -p test_pd.py -v
# Facultatif si les schémas Kubernetes sont accessibles.
python3 -B "$D/pd.py" render | kubeconform -strict -summary -kubernetes-version 1.34.0
```

Les tests couvrent les restrictions du modèle, l’image par digest, les séquences de tokens, le cas sans lecture du cache et une sortie divergente. `render` ne démarre aucun moteur. Il produit un Job suspendu, sans jeton de service ni port exposé. Le domaine réservé de l’image par défaut bloque tout démarrage fortuit.

## Expérience réelle à préparer

1. Sur un **banc explicitement autorisé**, confirmez deux A100 ou deux H100 hors environnement confidentiel, même modèle, au moins 38 Gio visibles par GPU, sans MIG ni partage temporel. Un administrateur doit vérifier l’exclusivité, le fonctionnement du device plugin, les affinités et le placement sur un seul nœud. Un seul label ne suffit pas à en apporter la preuve. Empêchez tout provisionnement automatique.
2. Préparez le namespace de test `gpu06` sans accès réseau extérieur, avec politique d’isolation vérifiée. Le sélecteur `lab.example.node-restriction.kubernetes.io/pd-dedicated=true` doit correspondre au banc. Vérifiez la disponibilité de 4 CPU, 20 Gio de RAM et du stockage temporaire. L’exercice ne suppose aucun taint spécifique.
3. Montez en lecture seule un PVC existant contenant à sa racine un petit modèle texte dense approuvé, son tokenizer, son `config.json` et ses poids locaux Safetensors, 10 Gio maximum. Le script accepte certains profils Llama ou Qwen2 non quantifiés, sans composant distant ni fenêtre glissante active. Le modèle et son vocabulaire doivent accepter les identifiants synthétiques. Le filtre réduit les risques d’incompatibilité sans garantir la compatibilité.
4. Utilisez une image approuvée par digest qui embarque **exactement vLLM 0.20.0**, ses dépendances et un runtime compatible avec les pilotes. Cette version sert de référence expérimentale figée. Vérifiez sa politique de sécurité avant toute utilisation. Si elle est refusée, bloquez l’essai et revalidez le connecteur sur une version admise. Aucune modification du vLLM déjà déployé.
5. Avec les variables locales `IMAGE` et `PVC` définies, rendez le Job pour revue. Les deux premières commandes ne le soumettent pas.

```bash
python3 -B "$D/pd.py" render --image "$IMAGE" --pvc "$PVC" > gpu06-pd.json
kubeconform -strict -summary -kubernetes-version 1.34.0 gpu06-pd.json
```

Sur le banc autorisé seulement, après revue et accord distinct pour une consommation GPU, vérifiez le contexte. Ne poursuivez jamais après un échec de création ou si l’UID ne correspond pas au Job créé pour votre séance.

```bash
: "${CTX:?Contexte du banc autorisé requis}"
JOB_UID=$(kubectl --context "$CTX" -n gpu06 create -f gpu06-pd.json -o jsonpath='{.metadata.uid}')
printf 'UID du Job créé : %s\n' "$JOB_UID"
# Vérifier le Job suspendu et comparer son UID avant de continuer.
kubectl --context "$CTX" -n gpu06 get job gpu06-pd -o yaml
# Cette étape déclenche le calcul seulement si l’UID est inchangé.
: "${JOB_UID:?Échec de création, ne pas lancer le Job}"
PATCH=$(printf '[{"op":"test","path":"/metadata/uid","value":"%s"},{"op":"replace","path":"/spec/suspend","value":false}]' "$JOB_UID")
kubectl --context "$CTX" -n gpu06 patch job gpu06-pd --type=json -p "$PATCH"
kubectl --context "$CTX" -n gpu06 logs -f job/gpu06-pd --pod-running-timeout=180s
```

## Décision et retour arrière

- **PASSED** sur matériel seulement si le calcul de référence et le résultat recomposé sont identiques, les fichiers de cache non vides et les compteurs de tokens réutilisés égaux à 0, 0 et 64. Avec un moteur vierge et le cache de préfixes interne désactivé, le dernier compteur permet d’identifier la réutilisation externe. Cherchez également `External Cache Hit!` et `Inject KV cache` dans les logs.
- **FAILED** en cas de recalcul complet, de résultat divergent ou d’échec d’une étape. Vérifiez l’alignement, le backend d’attention, la précision, les droits du volume et la version exacte du connecteur. Un écart numérique à lui seul ne désigne pas le stockage comme cause.
- **BLOCKED BY HARDWARE** si la paire requise manque. **BLOCKED BY ENVIRONMENT** si l’image, la politique, le modèle ou le placement sont incompatibles. Un Job suspendu reste **NOT TESTED**.
- `generate_ms` mesure la durée de chaque appel à `generate`, transferts associés compris. Le chargement du modèle reste hors chronomètre. `file_bytes` comprend les en-têtes des fichiers. Aucun de ces compteurs ne donne la bande passante réseau, le TTFT côté client ou le débit en régime établi.
- Le Job n’effectue aucune relance automatique et limite la période active à 1 200 secondes. Le TTL de 600 secondes débute uniquement après terminaison. Si le Job reste suspendu ou doit être interrompu, vérifiez l’UID puis faites retirer uniquement cet objet par l’opérateur autorisé. Vérifiez la disparition du pod, des réservations et des volumes temporaires. Conservez le PVC source. N’utilisez aucun prompt sensible.

**Pour aller plus loin.** Avant de choisir un connecteur réseau, comparez la distribution des tailles du cache, le temps de transfert réel et les p95 de TTFT et de temps entre tokens à charge et coût comparables. Sur deux serveurs, il faut aussi gérer la perte du producteur, le délai de reprise et la suppression du cache orphelin.

## Références officielles figées

- vLLM 0.20.0, [disaggregated prefilling expérimental](https://docs.vllm.ai/en/v0.20.0/features/disagg_prefill/) et [API ExampleConnector](https://docs.vllm.ai/en/v0.20.0/api/vllm/distributed/kv_transfer/kv_connector/v1/example_connector/).
- [Code du connecteur et alignement](https://github.com/vllm-project/vllm/blob/v0.20.0/vllm/distributed/kv_transfer/kv_connector/v1/example_connector.py), [configuration du transfert](https://github.com/vllm-project/vllm/blob/v0.20.0/vllm/config/kv_transfer.py) et [comptage des tokens externes](https://github.com/vllm-project/vllm/blob/v0.20.0/vllm/v1/metrics/stats.py).
