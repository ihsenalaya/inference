#!/usr/bin/env python3
"""Recalcul hors ligne : python3 tests/analyse_rejeu.py results/<dossier>

Le bilan.json contient les essais (runs) de A, B et C et leur dispersion entre
essais valides (summary, écart-type d'échantillon et CV en %). Les temps sont
en secondes. Le débit envoyé couvre le premier au dernier départ réel. Les
débits servis couvrent le premier départ à la dernière fin, erreurs comprises
dans la durée mais exclues des réponses et tokens comptés. Les percentiles
portent sur les réussites de la phase measure, jamais sur les échauffements.

paired.blocks compare les p95 de deux essais du même numéro, C moins B.
Un delta négatif favorise C. L'intervalle de Student porte sur la moyenne des
dix différences, pas sur les requêtes individuelles. L'ordre est celui prévu
au protocole, non vérifiable avec les seuls temps relatifs des CSV.
La validité exige le respect du plan d'entrée et des réponses exploitables.
On compte séparément les changements de longueur et d'empreinte en sortie.
Ces deux compteurs peuvent concerner une même réponse. Une empreinte
différente ne mesure ni la qualité du texte ni sa justesse.
Une séance écourtée doit être déclarée explicitement dans seance.json.
Sortie 0 si tous les passages déclarés sont exploitables. Seules dix paires
valides permettent de calculer l'intervalle prévu.
"""
import argparse
import csv
import json
import math
import re
import statistics as stats
from collections import Counter
from pathlib import Path
from rejeu.pilote import PLAN as ORDER


ROOT = Path(__file__).resolve().parents[1]
PLAN = "id phase sha256 input_tokens max_tokens offset_s".split()
RESULT = "lag_s ttft_s total_s status error prompt_tokens output_tokens output_sha256".split()
METRICS = ("ttft_p50_s", "ttft_p95_s", "total_p95_s", "errors", "input_mean",
           "output_mean", "sent_req_s", "served_req_s", "output_tok_s", "lag_max_s")


def percentile(values, p):
    """Interpolation linéaire entre les deux délais encadrant (n - 1) × p."""
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * p
    low, high = math.floor(index), math.ceil(index)
    return ordered[low] + (index - low) * (ordered[high] - ordered[low])


def ratio(n, d):
    return n / d if d else None


def summary(runs):
    result = {}
    for metric in METRICS:
        values = [run[metric] for run in runs.values() if run["valid"] and run.get(metric) is not None]
        if values:
            mean = stats.mean(values)
            sd = stats.stdev(values) if len(values) > 1 else None
            # La dernière décimale de stdev peut dépendre de la version de Python.
            # Arrondir uniquement les deux statistiques dérivées, après le calcul du CV.
            result[metric] = dict(n=len(values), mean=mean, median=stats.median(values),
                                  sample_sd=round(sd, 12) if sd is not None else None,
                                  cv_pct=round(100 * sd / mean, 12) if mean and sd is not None else None)
    return result


def history():
    """A ne fournit que des agrégats. Aucun appariement avec les CSV de B et C."""
    runs = {}
    for i in range(1, 4):
        source = f"results/2026-11-17-baseline-7b-steady-noise-r{i}/stage_1_lifecycle_metrics.json"
        try:
            data = json.loads((ROOT / source).read_text(encoding="utf-8"))
            load, ok = data["load_summary"], data["successes"]
            times, rates = ok["latency"], ok["throughput"]
            first = times["time_to_first_token"]
            runs[f"r{i}"] = dict(
                source=source, valid=True, requests=load["count"], successes=ok["count"],
                errors=data["failures"]["count"], lag_max_s=load["schedule_delay"]["max"],
                send_duration_s=load["send_duration"], duration_s=data["benchmark_time_seconds"],
                ttft_p50_s=first["median"], ttft_p95_s=first["p95"],
                total_p95_s=times["request_latency"]["p95"],
                input_mean=ok["prompt_tokens"]["mean"], output_mean=ok["output_len"]["mean"],
                sent_req_s=load["achieved_rate"], served_req_s=rates["requests_per_sec"],
                output_tok_s=rates["output_tokens_per_sec"])
        except (OSError, ValueError, KeyError, TypeError):
            runs[f"r{i}"] = dict(source=source, valid=False, issues=["rapport absent ou illisible"])
    return dict(note="Historique via LiteLLM, descriptif uniquement. Aucun appariement avec B ou C.",
                runs=runs, summary=summary(runs))


def load_csv(path, is_grid=False):
    """Indexer par id et normaliser les nombres, sans supposer un ordre des lignes."""
    rows, issues = {}, Counter()
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            fields = reader.fieldnames or []
            expected = PLAN if is_grid else PLAN + RESULT
            if not set(expected).issubset(fields) or len(fields) != len(set(fields)):
                return {}, ["colonnes manquantes ou répétées"]
            for row in reader:
                try:
                    if None in row or any(row[k] is None for k in expected):
                        raise ValueError
                    key = row["id"]
                    if not key.strip() or row["phase"] not in ("warmup", "measure"):
                        raise ValueError
                    if not re.fullmatch(r"[a-fA-F0-9]{64}", row["sha256"]):
                        raise ValueError
                    row["sha256"] = row["sha256"].lower()
                    row["offset_s"] = float(row["offset_s"])
                    if not math.isfinite(row["offset_s"]):
                        raise ValueError
                    for field in ("input_tokens", "max_tokens"):
                        row[field] = int(row[field])
                        if row[field] < 1:
                            raise ValueError
                    if key in rows:
                        issues["identifiants dupliqués"] += 1
                    else:
                        rows[key] = row
                except ValueError:
                    issues["lignes de plan invalides"] += 1
    except (OSError, UnicodeError, csv.Error):
        return {}, ["fichier absent ou illisible"]
    if Counter(r["phase"] for r in rows.values()) != {"warmup": 60, "measure": 300}:
        issues["couverture différente de 60 échauffements et 300 mesures"] += 1
    if {r["offset_s"] for r in rows.values() if r["phase"] == "measure"} != set(range(300)):
        issues["départs prévus différents de 0 à 299 secondes"] += 1
    return rows, [f"{msg} ({n})" for msg, n in issues.items()]


def parse_result(row):
    """Les champs de génération peuvent rester vides en cas d'erreur HTTP."""
    lag, total = float(row["lag_s"]), float(row["total_s"])
    start = row["offset_s"] + lag
    if not (math.isfinite(start) and math.isfinite(start + total) and total >= 0):
        raise ValueError
    row.update(lag_s=lag, start=start, end=start + total, total_s=total)
    if row["status"] != "200" or row["error"].strip():
        return False
    first = float(row["ttft_s"])
    prompt, output = int(row["prompt_tokens"]), int(row["output_tokens"])
    if not (0 <= first <= total and prompt > 0 and 0 < output <= row["max_tokens"]):
        raise ValueError
    if not re.fullmatch(r"[a-fA-F0-9]{64}", row["output_sha256"]):
        raise ValueError
    row.update(ttft_s=first, prompt_tokens=prompt, output_tokens=output,
               output_sha256=row["output_sha256"].lower())
    return True


def replay(path, grid, grid_issues):
    rows, issues = load_csv(path)
    if grid_issues:
        issues.append("grille invalide")
    elif rows:
        for label, keys in (("absents", grid.keys() - rows.keys()), ("inattendus", rows.keys() - grid.keys())):
            if keys:
                issues.append(f"{len(keys)} identifiants {label}")
        changed = sum(any(row[k] != grid[key][k] for k in PLAN) for key, row in rows.items() if key in grid)
        if changed:
            issues.append(f"{changed} plans différents de la grille")
    successful = {}
    invalid = 0
    for key, row in rows.items():
        try:
            if parse_result(row):
                successful[key] = row
        except ValueError:
            invalid += 1
    measured = [r for r in rows.values() if r["phase"] == "measure"]
    ok = [r for r in successful.values() if r["phase"] == "measure"]
    errors = len(measured) - len(ok)
    warmup_errors = len(rows) - len(successful) - errors
    if invalid:
        issues.append(f"{invalid} lignes de résultats invalides")
    if any(r["input_tokens"] != r["prompt_tokens"] or r["output_tokens"] != r["max_tokens"]
           for r in successful.values()):
        issues.append("longueur reçue ou produite différente du plan")
    if errors or warmup_errors:
        issues.append(f"{errors} mesures et {warmup_errors} échauffements sans succès exploitable")
    send = duration = lag = None
    if measured and all("start" in r for r in measured):
        first = min(r["start"] for r in measured)
        send = max(r["start"] for r in measured) - first
        duration = max(r["end"] for r in measured) - first
        lag = max(r["lag_s"] for r in measured)
        if send <= 0 or duration <= 0:
            issues.append("durée nulle")
    ttfts = [r["ttft_s"] for r in ok]
    tokens = sum(r["output_tokens"] for r in ok)
    report = dict(
        valid=not issues, issues=issues, requests=len(measured), successes=len(ok), errors=errors,
        warmup_requests=len(rows) - len(measured), warmup_errors=warmup_errors,
        send_duration_s=send, duration_s=duration, lag_max_s=lag,
        sent_req_s=ratio(len(measured), send), served_req_s=ratio(len(ok), duration),
        output_tok_s=ratio(tokens, duration), input_mean=ratio(sum(r["prompt_tokens"] for r in ok), len(ok)),
        input_length_mismatches=sum(r["prompt_tokens"] != r["input_tokens"] for r in ok),
        output_tokens=tokens, output_mean=ratio(tokens, len(ok)),
        max_tokens_mean=ratio(sum(r["max_tokens"] for r in ok), len(ok)),
        below_max_tokens=sum(r["output_tokens"] < r["max_tokens"] for r in ok),
        ttft_p50_s=percentile(ttfts, .5), ttft_p95_s=percentile(ttfts, .95),
        ttft_over_1s=sum(t > 1 for t in ttfts) if ttfts else None,
        total_p95_s=percentile([r["total_s"] for r in ok], .95))
    return report, successful


def compare_outputs(b, c, phase):
    ids = sorted(key for key in b.keys() & c.keys() if b[key]["phase"] == c[key]["phase"] == phase)

    def changes(field):
        return sum(b[key][field] != c[key][field] for key in ids)

    return dict(compared=len(ids), prompt_length_changes=changes("prompt_tokens"),
                output_length_changes=changes("output_tokens"), output_content_changes=changes("output_sha256"),
                content_changes_at_equal_length=sum(
                    b[k]["output_tokens"] == c[k]["output_tokens"] and b[k]["output_sha256"] != c[k]["output_sha256"]
                    for k in ids))


def analyse(directory):
    session = directory / "seance.json"
    order = json.loads(session.read_text(encoding="utf-8"))["passages"] if session.exists() else ORDER
    if not order or order != ORDER[:len(order)]:
        raise ValueError("La séance doit suivre le début du plan, sans saut ni permutation.")
    extra = [key for key in ORDER[len(order):]
             if any((directory / (key + suffix)).exists() for suffix in (".csv", "-serveur.csv", ".json"))]
    if extra:
        raise ValueError(f"Passages non déclarés dans la séance : {extra}")
    grid, issues = load_csv(directory / "grille.csv", is_grid=True)
    runs = {"B": {}, "C": {}}
    successes = {}
    for key in order:
        variant = key[0].upper()
        runs[variant][key], successes[key] = replay(directory / f"{key}.csv", grid, issues)
    verified = not issues and all(r["valid"] for group in runs.values() for r in group.values())
    pairs, deltas = [], []
    count = len(order) // 2
    for i in range(1, count + 1):
        left, right = f"b{i:02d}", f"c{i:02d}"
        b, c = runs["B"][left], runs["C"][right]
        differences = {p: compare_outputs(successes[left], successes[right], p) for p in ("warmup", "measure")}
        valid = b["valid"] and c["valid"]
        delta = c["ttft_p95_s"] - b["ttft_p95_s"] if valid else None
        if valid:
            deltas.append(delta)
        pairs.append(dict(block=i, planned_order="BC" if i % 2 else "CB", valid=valid, delta_s=delta,
                          **differences))
    mean = stats.mean(deltas) if verified and deltas else None
    complete = verified and len(deltas) == 10
    interval = None
    if complete:
        # Quantile de Student à 97,5 %, 10 différences indépendantes, 9 degrés de liberté.
        margin = 2.2621571628540993 * stats.stdev(deltas) / math.sqrt(10)
        interval = [mean - margin, mean + margin]
    return {
        "grid": dict(valid=not issues, rows=len(grid), issues=issues),
        "session": dict(valid=verified, ordered_runs=order, unpaired=order[2*count:]),
        "A": history(),
        **{v: dict(runs=r, summary=summary(r)) for v, r in runs.items()},
        "paired": dict(valid=complete, valid_blocks=len(deltas), blocks=pairs,
                       note="Écarts C − B sur les p95 du premier texte, par paire complète. "
                            "valid indique si les dix paires prévues sont valides. Résumé descriptif uniquement si plan écourté.",
                       summary={v: summary({k: r for k, r in group.items() if k in order[:2*count]})
                                for v, group in runs.items()} if verified else None,
                       mean_delta_s=mean, c_wins=sum(d < 0 for d in deltas), ci95_s=interval),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error("dossier introuvable")
    result = analyse(args.directory)
    target = args.directory / "bilan.json"
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    print(f"{target} — {result['paired']['valid_blocks']}/10 paires du protocole initial")
    if result["session"]["unpaired"]:
        print("Hors comparaison :", *result["session"]["unpaired"])
    return 0 if result["session"]["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
