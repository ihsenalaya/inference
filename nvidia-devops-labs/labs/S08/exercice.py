"""À compléter avant d'ouvrir le guide. Rien n'est écrit sur disque."""


def temps_par_livraison(tentatives):
    """Entrée, tuples (job, nombre_gpu, secondes, état ok/echec).
    Renvoyer les GPU-heures de toutes les tentatives par job distinct livré.
    Renvoyer None si aucun succès. Lever ValueError sur donnée invalide.
    """
    raise NotImplementedError("Écris ta fonction ici")


def verifier(f):
    exemple = [("a",2,900,"echec"), ("a",1,1800,"ok"), ("a",1,3600,"ok")]
    assert f(exemple) == 2
    assert f(exemple[:1]) is None and f([]) is None
    for entree in [("",1,1,"ok"), ("b",0,5,"ok"), ("b",1,-1,"ok"),
                   ("c",1,float("nan"),"ok"), ("c",True,1,"ok"), ("c",1,1,"?")]:
        try:
            f([entree])
        except ValueError:
            continue
        raise AssertionError(f"Accepte une entrée invalide, {entree}")
    print("Contrat vérifié")


if __name__ == "__main__":
    verifier(temps_par_livraison)
