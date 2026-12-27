# Complément S05 · un profil CPU PyTorch

[Revenir au cahier](../../../labs/S05/README.md) · [Code du modèle](../../../../labs/02-cuda/memory.py)

**Question.** Le temps d’un pas change-t-il quand on découpe les 16 exemples en quatre micro-lots de 4 ? Le témoin exécute le lot entier. Le second bras change uniquement le découpage. Hypothèse réfutable : les pertes et les normes de gradient restent voisines à 0,00001 près, même si les durées diffèrent. Si le test échoue, vérifier mise à l’échelle de la perte et ordre des exemples avant toute recommandation.

**Protocole avant lancement.** Trois processus indépendants sur CPU, même modèle à six couches linéaires de 512, graine 17, FP32, même version de PyTorch et un fil de calcul. Par processus, un pas d’échauffement exclu puis un pas chronométré par variante, y compris un troisième bras distinct avec recalcul des activations. Une trace CPU supplémentaire hors chronomètre. L’ordre fixe peut favoriser un essai. Les temps sont les médianes de trois observations, insuffisantes pour une estimation de queue. Ne rien conclure sur la VRAM.

**Exécution facultative.** Sur Linux dans un environnement existant équipé de PyTorch CPU 2.8, depuis `nvidia-devops-labs/`, exécuter `python labs/S05/profil_cpu.py`. Une durée limite de 90 s par processus, aucun accès CUDA. Les traces détaillées peuvent contenir des chemins. Le programme extrait les temps agrégés par type d’opération et les mesures de chaque pas, puis élimine uniquement son dossier temporaire. Afficher l’analyse via `python lab.py report --lab S05 --run-id ID` en utilisant le dossier imprimé. Un profil de pas complet ne mesure pas directement le chargement d’un checkpoint.

**Travail à rendre.** Comparer `elapsed_ms`, `loss` et `last_grad_norm` par couple de pas. Les durées `operateurs_us` sont les temps cumulés des appels CPU par nom. Ils peuvent se recouvrir, notamment entre parents et enfants. Ne pas les sommer pour en déduire une durée murale. Proposer une répétition en inversant l’ordre des variantes. [Documentation du profileur PyTorch 2.8](https://docs.pytorch.org/docs/2.8/profiler.html).
