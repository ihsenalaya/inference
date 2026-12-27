# Atelier · Interpréter une mesure que tu n’as pas encore vue

[S01 · Calcul](README.md) · [S03 · Démarrage](../S03/README.md) · [S06 · Échanges](../S06/README.md)

## S01 · Une autre exécution sur la même carte

On a fermé le premier Pod et relancé le même programme sur la même T4. Le client voit maintenant 12 % pendant la chauffe, contre 0 % dans [l’exemple guidé](README.md). Il conclut que le deuxième programme est plus rapide. Qu’est-ce qui pourrait confirmer ou contredire cette phrase ?

Voici un extrait du [relevé du deuxième Pod](../../mesures/S01/20261227T193129Z-5637d0b2746a/rapport.md) du 27 décembre 2026 à 19 h 31 UTC. Le PID vu par le pilote pendant les phases actives est 45 317. Les valeurs sont arrondies comme dans le rapport. Un Mio vaut 1 048 576 octets.

| Cycle | Phase | Produits terminés | Durée en s | Activité lue | Mémoire utilisée |
|---|---|---:|---:|---:|---:|
| 1 | Repos | 0 | 2,07492 | 0 % | 0 Mio |
| 1 | Chauffe | 3 | 0,0225143 | 12 % | 183 Mio |
| 1 | Calcul | 1 328 | 4,01175 | 100 % | 183 Mio |
| 1 | Retour | 0 | 2,07185 | 0 % | 183 Mio |
| 2 | Calcul | 1 312 | 4,01852 | 100 % | 199 Mio |
| 3 | Calcul | 1 296 | 4,00343 | 100 % | 199 Mio |
| 3 | Retour | 0 | 2,07074 | 0 % | 199 Mio |

**Sur papier, sans commande.** Dessine les quatre phases du premier cycle. Choisis ensuite les trois lignes qui te permettent d’établir le débit habituel. Pour chaque ligne, écris les nombres que tu divises, l’unité du résultat et le sens de ce résultat.

1. Quel chiffre présenterais-tu au client pour comparer les deux Pods sur la même base ?
2. En quoi la lecture de 12 % change-t-elle ta conclusion sur les trois produits de chauffe ?
3. Pourrais-tu justifier un redémarrage à partir du dernier relevé à 199 Mio ? Quelle observation demanderais-tu avant de décider ?

Fais une première réponse en anglais. Conserve une phrase sur ce que tu as vu et une autre sur ce que tu ignores. Pour une nouvelle variante, utilise [le troisième Pod](../../mesures/S01/20261227T193215Z-a47a4629bebd/rapport.md).

## Retrouver les lignes avec Python, si tu veux pratiquer

Depuis `nvidia-devops-labs/`, ouvre une console avec `python`. Les extraits suivants utilisent les fichiers locaux de la séance et ne contactent aucun service. Exécute d’abord le bloc qui définit `lire`, même si tu viens du cours S03 ou S06. Les fichiers `gpu.json` sont ignorés par Git. Si tu ne les as pas, reste sur le tableau ci-dessus et les [rapports de la séance](../../formateur/SEANCE-AZURE.md).

```python
from pathlib import Path
import json
def lire(chemin):
    return json.loads(Path(chemin).read_text(encoding="utf-8"))

x = lire("mesures/S01/20261227T193129Z-5637d0b2746a/gpu.json")
for ligne in x[:4]:
    print(*(ligne[k] for k in ("cycle", "phase", "gpu_pct", "mem_mio", "operations", "duree_s")))
```

Quels champs changent ensemble ? Que pourrait masquer la première fenêtre ? Écris toi-même le calcul d’un débit. Explique à voix haute l’unité. Recommence pour les cycles suivants. Examine ensuite les champs `pid`, `pids`, `uuid_cuda_verifie` et `intervalle_cuda_ms`. Quelle observation supplémentaire demanderais-tu à l’équipe Linux ?

## S03 · Le premier client attend après un redémarrage

Le client veut publier le service dès que le nœud passe à Ready. Dessine les autres événements que tu chercherais. Dans la même console :

```python
t = lire("formateur/chronologie.json")
print(t["demande_utc"])
print(t["etat_gpu"]["nodes"])
print(t["releves"])
```

Encadre l’instant de disponibilité par deux observations. Distingue l’heure de l’événement de celle de la lecture. Demande ensuite `t["pilote"]` et `t["etat_gpu"]["gpu"]`. Explique si un redémarrage manuel était justifié. La durée d’un téléchargement est-elle identifiable ?

## S06 · Le second processus annonce une erreur réseau

Le client propose un autre réseau. Note d’abord quelle observation te ferait changer d’avis. Sur le poste, sans accès Azure, affiche un seul rang.

```python
r = lire("mesures/S06/20261227T193310Z-b6fb81050a81/gpu.json")
for e in r:
    if e["kind"] == "status" and e["rank"] == 1:
        print(e["case"], e["code"], e["signaux"])
```

Avant d’ouvrir le rang 0, prédis sa dernière opération réussie et la suivante. Demande ensuite les champs `local`, `output`, `interfaces` et `signaux` pour les deux rangs. Compare les mesures du témoin et du retour pour une taille. Définis ton critère de rétablissement avant de calculer les médianes.

Variante autonome, refaire l’analyse avec le premier dossier `20261227T193037Z-1a9a3cdf345d` en utilisant `e.get("signaux")`. Que peux-tu encore garantir si un message est mal classé ? Présente ta recommandation en anglais en 90 secondes.

Les fichiers bruts sont présents localement et exclus du suivi Git. Ne pas les remplacer par une simulation en cas d’absence.
