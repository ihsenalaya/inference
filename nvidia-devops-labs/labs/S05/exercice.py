"""Écrire les règles, puis lancer python labs/S05/exercice.py depuis nvidia-devops-labs."""
def reprise_possible(checkpoint_step, cursor, micro, global_batch=16):
    # Refuser une position incompatible ou un micro-lot qui ne divise pas le lot global.
    # Les entrées doivent être des entiers, sans accepter True ou False.
    raise NotImplementedError


if __name__ == "__main__":
    assert reprise_possible(6, 96, 4)
    assert not reprise_possible(6, 80, 4)
    assert not reprise_possible(6, 96, 3)
    assert not reprise_possible(6, 96, 0)
    assert not reprise_possible(6, 96, True)
    print("Contrats de base vérifiés. Ajouter deux cas limites.")
