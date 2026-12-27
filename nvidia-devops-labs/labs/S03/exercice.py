"""Compléter en local. Pour chaque tâche, retourner deux durées en secondes."""


def ventiler(ligne):
    # TODO vérifier l’ordre arrivée, admission, placement, début de calcul.
    # TODO retourner (attente avant admission, attente après admission avant placement).
    raise NotImplementedError


if __name__ == "__main__":
    print(ventiler(dict(arrivee_s=5, admission_s=21, placement_s=25, debut_calcul_s=40)))
