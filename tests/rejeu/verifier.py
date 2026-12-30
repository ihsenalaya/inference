#!/usr/bin/env python3
"""Contrôle les originaux et l'ordre réel avant d'interpréter bilan.json. Strictement hors ligne."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

import client
import service

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import analyse_rejeu


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def fmt(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def observe(path):
    rows = read_csv(path)
    require(len(rows) > 2, f"{path.name} : aucun relevé")
    columns = ("num_requests_running", "num_requests_waiting", "num_preemptions_total",
               "request_success_total", "prefix_cache_hits_total", "prompt_tokens_total",
               "generation_tokens_total", "kv_cache_usage_perc")
    complete = [r for r in rows if all(r.get(k) for k in columns)]
    require(complete, f"{path.name} : compteurs indisponibles")
    def series(k):
        return [float(r[k]) for r in complete]
    def delta(k):
        s = series(k)
        return s[-1] - s[0]
    return dict(samples=len(rows), missing=len(rows)-len(complete),
                max_running=max(series("num_requests_running")),
                max_waiting=max(series("num_requests_waiting")),
                samples_waiting=sum(x > 0 for x in series("num_requests_waiting")),
                max_kv_ratio=max(series("kv_cache_usage_perc")),
                preemptions=delta("num_preemptions_total"), cache_hits=delta("prefix_cache_hits_total"),
                completions=delta("request_success_total"), input=delta("prompt_tokens_total"),
                output=delta("generation_tokens_total"))


def verify(folder):
    protocol = json.loads((folder/"protocole.json").read_text(encoding="utf-8"))
    require(digest(folder/"grille.csv") == protocol["commun"]["grille_sha256"], "Grille modifiée")
    grid = read_csv(folder/"grille.csv")
    samples = [row for phase, n in [("warmup", 60), ("measure", 300)]
               for row, body in client.workload(phase, n)]
    require([{k: str(v) for k, v in row.items()} for row in samples] == grid, "Générateur différent")
    summary = json.loads((folder/"bilan.json").read_text(encoding="utf-8"))
    require(summary == analyse_rejeu.analyse(folder), "Bilan à recalculer")
    require(summary["session"]["valid"], "Passage déclaré absent ou invalide")
    require(all(run["valid"] for run in summary["A"]["runs"].values()), "Historique A incomplet")
    gpu = []
    if (folder/"carte.csv").exists():
        for r in read_csv(folder/"carte.csv"):
            when = datetime.strptime(r["timestamp"], "%Y/%m/%d %H:%M:%S.%f").replace(tzinfo=timezone.utc)
            gpu.append((when.timestamp(), int(r[" utilization.gpu [%]"]), int(r[" temperature.gpu"])))
    audit = {}
    previous_end = 0
    hashes = {"b": {}, "c": {}}
    for key in summary["session"]["ordered_runs"]:
        meta = json.loads((folder/(key+".json")).read_text())
        engine = meta["engine"]
        expected = service.BASE + (["--max-num-seqs", "16"] if key[0] == "c" else [])
        require(meta["run"] == key and meta["exit"] == 0 and engine["args"] == expected
                and engine["variant"] == key[0] and engine["status"] == "ready", f"{key} : configuration")
        require(previous_end <= meta["start"] < meta["end"] and
                engine["start"] <= engine["ready"] <= meta["start"]+1, f"{key} : chronologie")
        previous_end = meta["end"]
        for suffix in [".csv", "-serveur.csv"]:
            require(meta["sha256"+suffix] == digest(folder/(key+suffix)), f"Empreinte invalide {key+suffix}")
        rows = read_csv(folder/(key+".csv"))
        require([{k: row[k] for k in client.PARAMS} for row in rows] == grid, f"{key} : plan")
        require(all(r["input_tokens"] == r["prompt_tokens"] and r["output_tokens"] == r["max_tokens"]
                    and r["status"] == "200" and not r["error"] for r in rows), f"{key} : taille ou erreur")
        for r in rows:
            if r["phase"] == "measure":
                hashes[key[0]].setdefault(r["id"], set()).add(r["output_sha256"])
        counters = observe(folder/(key+"-serveur.csv"))
        counters["input_difference"] = counters["input"] - sum(int(r["prompt_tokens"]) for r in rows)
        counters["output_difference"] = counters["output"] - sum(int(r["output_tokens"]) for r in rows)
        require(counters["missing"] == 0 and counters["completions"] == len(rows)
                and counters["input_difference"] == counters["output_difference"] == 0,
                f"{key} : compteurs serveur incomplets ou en désaccord avec le client")
        audit[key] = dict(start=fmt(meta["start"]), end=fmt(meta["end"]), engine_start=fmt(engine["start"]),
                          lag_max_s=max(float(r["lag_s"]) for r in rows), engine=counters)
        if gpu:
            samples_gpu = [(util, temp) for t, util, temp in gpu if meta["start"] <= t <= meta["end"]]
            require(samples_gpu, f"{key} : aucun relevé GPU pendant le passage")
            audit[key]["gpu"] = dict(samples=len(samples_gpu), max_temp_c=max(t for _, t in samples_gpu),
                                     max_util_pct=max(u for u, _ in samples_gpu))
    result = dict(ordered_runs=list(audit), rows=len(audit)*len(grid), measured=300*len(audit),
                  late_starts_over_100ms=[k for k, a in audit.items() if a["lag_max_s"] > .100],
                  inputs_with_multiple_answers={v: sum(len(s) > 1 for s in h.values()) for v, h in hashes.items()},
                  runs=audit)
    for v in ("b", "c"):
        sample = [a["engine"] for k, a in audit.items() if k.startswith(v)]
        if not sample:
            continue
        result[v] = dict(samples=sum(s["samples"] for s in sample),
                         missing=sum(s["missing"] for s in sample),
                         samples_waiting=sum(s["samples_waiting"] for s in sample),
                         max_waiting=max(s["max_waiting"] for s in sample),
                         max_running=max(s["max_running"] for s in sample),
                         max_kv_ratio=max(s["max_kv_ratio"] for s in sample),
                         preemptions=sum(s["preemptions"] for s in sample),
                         cache_hits=sum(s["cache_hits"] for s in sample),
                         completions=sum(s["completions"] for s in sample))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    audit = verify(folder)
    (folder/"controles.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(audit["measured"], "mesures vérifiées")
    print("Départs décalés de plus de 100 ms dans", audit["late_starts_over_100ms"])
    for v in ("b", "c"):
        print(v, audit[v])
