"""Exercice en centimes entiers. Aucune connexion au cloud."""


def occurrences(surcout, perte, fraction_evitee_pct):
    """Nombre entier minimal pour couvrir le surcoût, None si impossible.
    Centimes entiers non négatifs et pourcentage entier dans [0,100].
    """
    raise NotImplementedError


def verifier(f):
    assert f(0,0,0) == 0
    assert f(200,100,100) == 2
    assert f(201,100,100) == 3
    assert f(201,100,50) == 5
    assert f(200,100,0) is None
    assert f(200,0,10) is None
    for cas in ((-1,2,1),(1,2,101),(True,2,1)):
        try:
            f(*cas)
        except ValueError:
            continue
        raise AssertionError("Entrée invalide acceptée")
    print("Contrat vérifié")


if __name__ == "__main__":
    verifier(occurrences)
