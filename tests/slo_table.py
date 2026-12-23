#!/usr/bin/env python3
"""Tableau Markdown des mesures client et GPU d'une classe, sans verdict sur les SLO serveur.

Usage : python3 tests/slo_table.py <scénario> [tag]
Le RAG nominal du 7B porte le tag « nominal ». Les autres essais de classe sont sans tag.
"""
import json
import pathlib
import sys


def nombre(value, precision=3):
    return "n/d" if value is None else f"{value:.{precision}g}"


def ligne(d):
    g = json.loads((d / "goodput.json").read_text(encoding="utf-8"))
    server = d / "server_window.json"
    s = json.loads(server.read_text(encoding="utf-8")) if server.exists() else {}
    ratio = g["good_ratio"]
    part = f"{ratio * 100:.1f} %" if ratio is not None else "n/d"
    # Une requête peut dépasser les deux seuils. Seul good_ratio mesure leur respect conjoint.
    ttft = g["bad_ttft"] if g["slo"]["ttft_le"] is not None else "—"
    return (
        f"| {g['class']} | `{d.name}` | {g['requests']} | {g['errors']} | {ttft} / {g['bad_e2e']} | "
        f"{part} | {g['goodput_req_s']} | {g['goodput_tok_s']} | "
        f"{nombre(g['ttft_p50'])} / {nombre(g['ttft_p95'])} s | {nombre(g['tpot_p50'])} s | "
        f"{nombre(g['e2e_p95'], 4)} s | {s.get('gpu_util', 'n/d')} | {s.get('kv_usage', 'n/d')} |"
    )


scen = sys.argv[1]
tag = f"-{sys.argv[2]}" if len(sys.argv) > 2 else ""
print("| Classe | Run | Envois | Échecs | Hors délai TTFT / durée | Conformes côté client | Goodput req/s | Goodput tok/s | TTFT p50 / p95 | TPOT p50 | Durée p95 | GPU util (%) | KV max (fraction) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for prof in ("interactive", "long-prompt", "multi-turn", "batch"):
    for path in sorted(pathlib.Path("results").glob(f"*-{scen}-{prof}-class{tag}/goodput.json")):
        print(ligne(path.parent))
