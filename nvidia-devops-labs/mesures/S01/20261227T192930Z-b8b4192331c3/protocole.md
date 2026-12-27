# S01 · Protocole avant exécution

**Question.** L’application du Pod produit-elle du travail sur la T4 qui lui est attribuée ?

**Hypothèse réfutable.** À identité constante, les opérations terminées et vérifiées passent de zéro à une valeur positive, puis reviennent à zéro. L’activité de la carte devrait suivre. Un résultat incorrect ou un changement d’identité invalide l’essai. L’absence de PID visible laisse l’attribution par le système non confirmée.

**Témoin et variable.** Même Pod, nœud, carte et processus Python. Seule la boucle de multiplication change. Sur le matériel, une phase de repos de 2 s, trois multiplications de chauffe exclues, environ 4 s de calcul en lots de 8 multiplications de matrices 2 048² en float32, puis 2 s de stabilisation et 2 s de repos. Trois cycles dans un Pod. Les cycles partagent le contexte CUDA et ne sont donc pas des redémarrages indépendants. Pour obtenir trois démarrages, il faut autoriser trois Pods successifs.

**Mesures.** Heure UTC, durée murale monotone en secondes, matrices terminées par seconde après synchronisation, valeur de deux cellules vérifiées, UUID de carte, PID dans le conteneur et liste des PID visibles, mémoire utilisée en Mio, activité en %. Un relevé nvidia-smi par phase au cours de la fenêtre. La mémoire peut rester réservée. Si plusieurs processus partagent la carte, le pourcentage global ne donne pas leur part individuelle. Mesures présentées par médianes de trois cycles. Aucun p95.

**Risque et arrêt.** Hors ligne, la trace est synthétique. Sur un lab isolé déjà alimenté, une carte pendant au plus 240 s de vie active du Pod, deux CPU, 4 Gio de mémoire, un délai côté client et un nettoyage vérifié par UID. Arrêt si l’image, la cible, la carte ou les résultats divergent. Pas de modification du pilote, de la machine ou d’un objet partagé. Un délai de téléchargement ou une indisponibilité de l’API peuvent retarder le retrait. Le propriétaire du lab garde la responsabilité d’arrêter les VM.

**Succès.** La trace respecte les trois phases à identité constante, la synchronisation et le résultat sont vérifiés et les limites d’attribution sont rapportées. Un essai synthétique valide uniquement le traitement des données. Une campagne réelle requiert en plus la confirmation du retrait du Pod.

**Complément matériel.** Pour chaque phase de chauffe et de calcul, comparer l’UUID CUDA et celui de nvidia-smi. Relever les octets des tenseurs PyTorch du seul processus et l’intervalle en ms entre deux événements sur son flux CUDA. Ces deux champs ne sont pas simulés dans le fichier de cours. Un intervalle n’est pas un temps exclusif d’exécution des noyaux. L’allocateur de l’application et la mémoire globale de la carte n’ont pas le même périmètre.
