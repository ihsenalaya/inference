"""Afficher les dates de révision sans écraser un suivi manuel."""
from datetime import date, timedelta
import sys


def calendrier(start):
    for i in range(12):
        yield (f"S{i+1:02}",*((start+timedelta(days=i*7+d)).isoformat() for d in (0,1,7,21)))


if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit("python calendrier.py AAAA-MM-JJ")
    print("Semaine | Début | J+1 | J+7 | J+21")
    for line in calendrier(date.fromisoformat(sys.argv[1])):
        print(" | ".join(line))
