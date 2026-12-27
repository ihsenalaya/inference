"""Extrait le journal du Job inference-perf depuis stdin et vérifie les rapports client."""
import csv
import json
import os
from pathlib import Path
import sys


def extract(out):
    log = sys.stdin.buffer.read()
    key = os.environ.get("LAB_BENCH_KEY", "").encode()
    if key:
        log = log.replace(key, b"REDACTED")
    # Même si l'extraction échoue, seule la version masquée du journal est écrite.
    (out / "run.log").write_bytes(log)
    before, begin, rest = log.partition(b"===LAB-RESULTS-BEGIN===\n")
    body, end, after = rest.partition(b"===LAB-RESULTS-END===")
    if not begin or not end:
        raise ValueError("bloc de résultats absent ou tronqué")

    files = {}
    current = None
    for line in body.decode().splitlines(keepends=True):
        if line.startswith("=== FILE "):
            current = Path(line[9:].strip())
            if (current.is_absolute() or ".." in current.parts or current in files
                    or current.suffix not in (".json", ".yaml", ".csv") or current.name == "meta.json"):
                raise ValueError("nom de fichier inattendu ou dupliqué dans le journal")
            files[current] = []
        elif current is not None:
            files[current].append(line)
    for name, lines in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(lines), encoding="utf-8")
    if len(log) > 2_000_000:
        (out / "run.log").write_bytes(before + b"[resultats extraits dans ce dossier]" + after)


def report(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        counts = [data[k]["count"] for k in ("load_summary", "successes", "failures")]
        if any(type(n) is not int or n < 0 for n in counts) or counts[0] != counts[1] + counts[2]:
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"{path.name} absent, illisible ou incohérent") from exc
    return data


def summary(out, per_request):
    data = report(out / "summary_lifecycle_metrics.json")
    total = data["load_summary"]["count"]
    if not total:
        raise ValueError("aucune requête mesurée")
    # Un test de surcharge peut légitimement contenir des échecs, même sur tout un palier.
    stages = list(out.glob("stage_*_lifecycle_metrics.json"))
    sent = failed = 0
    for i in range(len(stages)):
        stage = report(out / f"stage_{i}_lifecycle_metrics.json")
        sent += stage["load_summary"]["count"]
        failed += stage["failures"]["count"]
    if sent != total or failed != data["failures"]["count"]:
        raise ValueError("rapports des paliers absents ou incomplets")
    if per_request:
        with (out / "requests.csv").open(newline="", encoding="utf-8") as stream:
            rows = csv.DictReader(stream, strict=True)
            if not {"start", "end", "ttft", "tpot", "output_tokens", "error"} <= set(rows.fieldnames or []):
                raise ValueError("colonnes manquantes dans requests.csv")
            count = errors = 0
            for row in rows:
                # Un token de sortie unique n'a pas de TPOT. Le champ peut donc être vide.
                if None in row or None in row.values() or row["error"] not in ("0", "1"):
                    raise ValueError("ligne invalide dans requests.csv")
                count += 1
                errors += int(row["error"])
            if count != total or errors != failed:
                raise ValueError("compteurs incohérents dans requests.csv")

    successes = data["successes"]
    print(f"résumé : envois={total}, succès={successes['count']}, erreurs={data['failures']['count']}")
    for label, key in (("TTFT", "time_to_first_token"), ("TPOT", "time_per_output_token"),
                       ("latence", "request_latency")):
        values = (successes.get("latency") or {}).get(key)
        if values:
            print(f"  {label} (s)", {p: values.get(p) for p in ("mean", "median", "p95", "p99")})
    rates = successes.get("throughput")
    if rates:
        print("  débit", {k: rates[k] for k in list(rates)[:4]})


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    try:
        extract(directory)
        summary(directory, sys.argv[2].lower() == "true")
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(f"Résultats du banc invalides : {error}")
