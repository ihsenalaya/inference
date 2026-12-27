"""Exercice local. Le routeur pédagogique refuse toutes les origines indisponibles."""


def choisir(sondes):
    """Entrée, deux couples (code_vie, code_modele), A puis B.
    Renvoyer 'A', 'B' ou None. A est prioritaire. Les deux contrôles doivent valoir 200.
    """
    raise NotImplementedError


def verifier(f):
    bon, froid, ko = (200,200), (200,503), (503,503)
    assert f([bon,bon]) == "A"
    assert f([froid,bon]) == "B"
    assert f([ko,froid]) is None
    assert f([(503,200),bon]) == "B"
    print("Contrat local vérifié")


if __name__ == "__main__":
    verifier(choisir)
