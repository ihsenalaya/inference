# S04 · Guide de revue technique et de retour arrière

[Cahier](../../labs/S04/README.md) · [Contrôles Python](../../labs/S04/experience.py)

**Indice 1.** Demander qui pourrait réinstaller le pilote après un remplacement du nœud. **Indice 2 après tentative.** Demander combien de réponses complètes un seul réplica peut encore servir à la pointe.

## Qualifier le risque

[Terraform](../../../infra/terraform/main.tf) déclare `gpu_driver = "None"`, pas d’autoscaling et au plus un nœud indisponible pour les mises à niveau de ce pool. Les [valeurs GPU Operator](../../../gitops/platform/gpu-operator/values.yaml) confient le pilote propriétaire 580.95.05 à l’opérateur et activent son greffon. [La version de chart déclarée](../../../gitops/root/versions.yaml) est v26.7.2. Vérifier son schéma installé avant toute procédure. La documentation NVIDIA liée au cahier est évolutive. Le réglage Terraform du pool ne borne pas les opérations du contrôleur NVIDIA.

Le [relevé du 27 décembre](../../../results/2026-12-27-aks-t4/README.md) documente deux T4, pilote 580.95.05, kubelet v1.34.13. Dans le JSON associé, `cluster.nodes` indique le noyau 5.15.0-1130-azure. L’ancien commentaire GitOps portant sur un autre noyau explique un choix historique. Sur kubeadm, vérifier d’abord si le module vient de l’image, du gestionnaire de paquets ou d’un opérateur. Identifier le pilote chargé avec nvidia-smi et vérifier le runtime réellement utilisé dans le conteneur. Le numéro CUDA affiché par le pilote ne remplace pas l’inspection de l’image. Examiner les restrictions de fonctionnalités et l’architecture de la carte, puis tester le calcul et le vrai modèle.

## Corriger l’exercice

Dans le bloc `output` du fragment, insérer la précondition suivante.

```hcl
precondition {
  condition = length(var.gestionnaires) == 1 && alltrue([
    for g in var.gestionnaires : contains(["operator", "aks", "image"], g)
  ])
  error_message = "Un seul gestionnaire connu doit être déclaré."
}
```

Un ensemble vide, deux valeurs ou un propriétaire inconnu doivent échouer. Un seul nom reconnu autorise la revue. Un plan sans fournisseur vérifie uniquement la logique. Pour une évolution AKS, faire examiner séparément le plan du pool et la différence GitOps du pilote. Le plan Azure reste hors autorisation.

Dans le JSON, consulter `témoin` et `pointe`. La capacité restante descend de 6 à 5 req/s, soit −1 req/s ou −16,7 %. La marge de 20 % disparaît. Pour `latence`, la deuxième fenêtre passe de 99 à 96 bonnes réponses sur 100, −3 points ou environ −3,03 %. Le seuil de 95 tient mais la baisse dépasse 2 points. Vérifier en fixant prompts et longueur des sorties. Une valeur absente dans `trou` impose une nouvelle mesure. Ces scénarios sont synthétiques. Trois fenêtres ne permettent pas d’estimer un risque rare.

## Procédure à faire défendre

1. **Avant.** Identifier le responsable du changement, la version stable et sa disponibilité hors ligne. Classer chaque famille par GPU, noyau, OS et gestionnaire. Vérifier l’image CUDA, les versions du greffon et du runtime. Répéter une restauration sur environnement isolé. Si la capacité de secours mesurée ne couvre pas la pointe + 20 %, reporter ou négocier un créneau. Aucun quota pour une troisième carte ne peut être présumé.
2. **Préparer le témoin.** Choisir un nœud représentatif avec une politique dont la portée a été démontrée. Si seule une politique globale est disponible, déplacer l’essai sur une maquette séparée ou reporter. Pour le chat, diriger les nouvelles requêtes vers les copies stables et laisser finir les flux. Pour le batch, suspendre les nouvelles admissions et attendre un point de reprise cohérent sur tous les rangs. Un budget de perturbation ne conserve pas l’état du travail.
3. **Après accord, sous conduite de l’opérateur.** Changer un seul domaine, vérifier noyau, module chargé, santé, ressources annoncées, test S01, modèle, erreur et délais de bout en bout. Sur trois fenêtres appariées après chauffe, appliquer toutes les règles du [protocole](../../labs/S04/plan.md). Sur batch, restaurer poids, optimiseur, progression et état des données, puis contrôler une étape supplémentaire.
4. **Arrêt et retour.** Au premier seuil franchi, suspendre les vagues, maintenir le trafic sur les copies éprouvées, conserver les journaux et rétablir l’image ou la version stable par son gestionnaire. Si le pilote chargé reste différent, traiter le nœud comme indisponible jusqu’à sa remise en état autorisée. Rejouer les contrôles avant réintégration. Réserver du temps de maintenance au repli. À 100 cartes, couvrir chaque famille. À 1 000, décaler les vagues par zone et limiter les téléchargements simultanés selon des mesures réelles.

**Diagnostic inédit.** Le premier texte est insuffisant. Avec huit flux tronqués sur cent, au plus 92 réponses sont complètes. Examiner fin du flux, fermeture des connexions et bascule du routage. Comparer les journaux de restauration de l’entraînement avec la dernière sauvegarde exploitable. Stopper l’extension, préserver les réplicas stables puis corriger la gestion du drainage et tester automatiquement la reprise. Variante sans aide, après changement le binaire du pilote paraît sain mais la capacité publiée vaut zéro. Vérifier greffon, événements kubelet et compatibilité du runtime avant de toucher au pilote.

**Compte rendu.** *We paused the rollout because several responses were cut short. We will verify complete responses and restore a training checkpoint before resuming.* Distinguer exercice et incident vécu. Rappels J+1, comparer dépôt et pilote chargé. J+7, mesurer la capacité restante sous demande réaliste. J+21, terminer une réponse et reprendre une étape sont deux preuves différentes. Un point par hypothèses, mesure discriminante, vérification après correction et compromis client. Évaluer l’anglais séparément.
