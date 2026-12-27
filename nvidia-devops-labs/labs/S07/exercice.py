"""Calculer la part du lot passée à lire. Décider comment signaler une donnée absente."""
def fraction(lecture_ms, lot_ms):
    # Renvoie un pourcentage ou None si le rapport n'a pas de sens.
    raise NotImplementedError


if __name__ == "__main__":
    assert fraction(2, 250) == 0.8
    for pair in [(0,0), (12,11), (None,22), (-1,2), (float("nan"),4)]:
        assert fraction(*pair) is None
