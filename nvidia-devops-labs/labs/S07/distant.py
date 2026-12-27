"""Lecture seule sur deux fixtures existantes autorisées, réelles, de 256 Kio."""
import argparse
import datetime
import json
from pathlib import Path
import runpy
import stat
from statistics import median
from zlib import crc32

exp = runpy.run_path(str(Path(__file__).with_name("experience.py")))


def compare(local, remote):
    if any(not p.is_absolute() or p.is_symlink() or not stat.S_ISREG(p.stat().st_mode)
           or p.stat().st_size != exp["SIZE"] for p in (local,remote)) or local.samefile(remote):
        raise ValueError("Deux fichiers ordinaires distincts de 256 Kio avec chemins absolus requis")
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    # La vérification préalable échauffe les caches. Ne jamais afficher le contenu ni les chemins.
    with local.open("rb") as a, remote.open("rb") as b:
        first, second = a.read(exp["SIZE"]+1), b.read(exp["SIZE"]+1)
    if first != second or len(first) != exp["SIZE"]:
        raise ValueError("Fixtures différentes")
    samples = []
    for i in range(7):
        pair = [("local",local), ("montage",remote)]
        for label, p in (pair if i%2 else pair[::-1]):
            samples.append(exp["measure"](p,label,i,crc32(first)))
    times = {key: median(r["lecture_ms"] for r in samples if r["tour"] and r["cas"]==key)
             for key in ("local","montage")}
    delta = times["montage"]-times["local"]
    return dict(debut_utc=start, fin_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                tour_chauffe=0, observations=samples, medianes_lecture_ms=times, ecart_ms=delta,
                variation_pct=100*delta/times["local"] if times["local"] else None,
                limites="Les étiquettes de montage sont déclaratives. Les caches peuvent éviter un transfert.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, required=True)
    parser.add_argument("--montage-autorise", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.local,args.montage_autorise),ensure_ascii=False))
    except (OSError,ValueError) as err:
        print(json.dumps(dict(erreur=type(err).__name__, errno=getattr(err, "errno", None))))
        raise SystemExit(2)
