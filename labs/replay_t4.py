#!/usr/bin/env python3
"""Rapproche les observations archivées de la séance AKS. Aucun accès au réseau."""
import argparse
from datetime import datetime
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/2026-12-27-aks-t4/mesures.json"
BROWSER = ROOT / "docs/formation/aks-t4/mesures.js"


def load():
    return json.loads(ARCHIVE.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stamp(text):
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    require(value.tzinfo is not None, "Horodatage sans fuseau")
    return value


def unique(rows, key, value):
    found = [row for row in rows if row[key] == value]
    require(len(found) == 1, f"Correspondance absente ou ambiguë pour {value}")
    return found[0]


def check_stream(response):
    first, end = response["ttft_s"], response["total_s"]
    require(response["done"] and response["has_text"] and response["tokens"] > 0,
            "Réponse vide ou flux incomplet")
    require(math.isfinite(end) and 0 < first <= end, "Temps de réponse incohérent")


def analyze(data):
    t0, stop, stopped = (stamp(data[k]) for k in ("start", "stop_requested", "stopped"))
    cluster, prom = data["cluster"], data["prom"]
    seen = stamp(prom["observed"])
    require(t0 < seen < stop <= stopped, "Ordre de la séance incohérent")
    require(data["shutdown"] == dict(power="Stopped", state="Succeeded",
                                     gpu_instances=0, cpu_instances=0),
            "Arrêt ou désallocation à vérifier")
    gpu_nodes = {n["node"] for n in cluster["nodes"] if n["product"] == "Tesla-T4" and n["gpu"] == "1"}
    require(len(gpu_nodes) == len(data["direct"]) == 2 and
            gpu_nodes == {r["node"] for r in data["direct"]}, "Deux hôtes T4 distincts requis")
    check_stream(data["gateway"])
    observations = []
    for direct in sorted(data["direct"], key=lambda r: r["node"]):
        node, pod = direct["node"], direct["pod"]
        workload = unique(cluster["workloads"], "name", pod)
        require(workload["node"] == node and workload["gpu_limit"] == 1 and
                workload["restarts"] == 0, "Placement, limite ou redémarrage du pod à vérifier")
        nready = stamp(unique(cluster["nodes"], "node", node)["ready"])
        trace = unique(data["timing"], "name", pod)
        events = trace["events"]
        scheduled, main, ready = (stamp(events[k]) for k in ("PodScheduled", "main_start", "Ready"))
        require(trace["node"] == node and stamp(workload["ready"]) == ready and
                t0 <= nready <= scheduled <= main <= ready <= stamp(direct["begin"]) <
                stamp(direct["end"]) <= seen, "Chronologie du pod incohérente")
        cuda = unique(data["cuda"], "node", node)
        require("Test PASSED" in cuda["log"] and
                unique(cluster["workloads"], "name", cuda["pod"])["state"] == "Succeeded",
                "Validation CUDA manquante")
        dcgm = unique(data["dcgm"], "node", node)
        require(dcgm["pods"] == [pod], "Attribution DCGM incompatible avec Kubernetes")
        series = unique(prom["dcgm_vram"], "labels", {"hostname": node, "pod": pod})
        require(series["v"] > 0 and dcgm["metrics"]["used_MiB"] > 0, "VRAM à vérifier")
        for r in direct["requests"]:
            check_stream(r)
        require(len(direct["requests"]) == 2 and direct["after"] - direct["before"] == 2,
                "Les compteurs directs ne confirment pas les deux réponses")
        final = unique(prom["requests"], "labels", {"pod": pod})["v"]
        require(final - direct["after"] in (0, 1), "Écart du compteur après le test direct")
        observations.append(dict(node=node, pod=pod, ready_s=int((ready-t0).total_seconds()),
                                 node_to_placement_s=int((scheduled-nready).total_seconds()),
                                 placement_to_ready_s=int((ready-scheduled).total_seconds()),
                                 engine_s=int((ready-main).total_seconds()),
                                 ttft_s=[r["ttft_s"] for r in direct["requests"]],
                                 final_counter=int(final), extra=int(final-direct["after"])))
    require(sum(o["extra"] for o in observations) == 1, "Écart final incompatible avec le test via LiteLLM")
    return dict(pods=observations, ready_both_s=max(o["ready_s"] for o in observations),
                streams=sum(len(row["requests"]) for row in data["direct"]) + 1,
                gateway_ttft_s=data["gateway"]["ttft_s"], xid=prom["xid"] or None,
                stop_check_s=int((stopped-stop).total_seconds()))


def javascript(data):
    return "window.MESURES_T4 = " + json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + ";\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true", help="Résultats calculés, format JSON")
    group.add_argument("--export-js", action="store_true", help="Régénère uniquement les données du lecteur")
    args = parser.parse_args()
    data = load()
    report = analyze(data)
    if args.export_js:
        BROWSER.write_text(javascript(data), encoding="utf-8")
    elif args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("Rejeu hors ligne du 27 décembre 2026 · mesures archivées")
        for row in report["pods"]:
            print(f"{row['pod']} sur {row['node']}")
            print(f"  Nœud prêt → placement {row['node_to_placement_s']} s"
                  f" · placement → modèle prêt {row['placement_to_ready_s']} s")
            print(f"  Premier texte en {row['ttft_s']} s · compteur final {row['final_counter']}")
        minutes, seconds = divmod(report["ready_both_s"], 60)
        print(f"Deux réplicas prêts après {minutes} min {seconds:02d} s.")
        print(f"{report['streams']} flux complets dont un via LiteLLM"
              f" (premier texte en {report['gateway_ttft_s']} s).")
        if report["xid"] is None:
            print("Aucune série XID dans le relevé. On ne peut pas conclure à zéro erreur.")
        print("Arrêt vérifié dans l’archive. Aucune interrogation d’Azure.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise SystemExit(f"Échec du rejeu — {exc}") from exc
