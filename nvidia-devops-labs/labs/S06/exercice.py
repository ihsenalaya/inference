"""Calculer la médiane des maxima des paires, en ns."""
def slowest_median(rank0, rank1):
    # Refuser une série vide, des tailles incompatibles ou une durée invalide.
    raise NotImplementedError


if __name__ == "__main__":
    assert slowest_median([10, 4, 3], [2, 9, 8]) == 9
    for a,b in [([], []), ([1], [1,2]), ([0], [1])]:
        try:
            slowest_median(a,b)
        except ValueError:
            continue
        raise AssertionError("Une série invalide a été acceptée")
