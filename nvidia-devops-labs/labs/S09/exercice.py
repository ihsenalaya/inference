"""Exercice local. Les champs sont définis dans le cahier."""


def indicateurs(rows):
    """Renvoyer (fraction conforme, retard maximal des succès en s).
    Si une population est vide, son indicateur vaut None.
    Chaque ligne vaut (erreur: bool, durée: float | None, budget: float).
    """
    raise NotImplementedError


def verifier(f):
    assert f([]) == (None,None)
    assert f([(True,None,10)]) == (0,None)
    assert f([(False,10,10),(False,12,10),(True,None,10),(False,4,10)]) == (0.5,2)
    assert f([(False,0,10)]) == (1,0)
    print("Contrat vérifié")


if __name__ == "__main__":
    verifier(indicateurs)
