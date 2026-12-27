"""Recalcul par requête sur trois paliers strictement identiques sauf le débit demandé."""
import argparse
import csv
from datetime import datetime
from statistics import mean
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREFIX = '2026-11-17-gpu-health-steady-direct-escalier-r'


def align(folder, span):
    # Même retrait de 15 s que tests/run_window.py. Ne jamais emprunter une autre séance.
    meta = json.loads((folder / 'meta.json').read_text(encoding='utf-8'))
    end = datetime.fromisoformat(meta['date']).timestamp() - 15
    with (ROOT / 'results/session-gpu-2026-11-17/prometheus/series-gpu.csv').open(encoding='utf-8', newline='') as f:
        samples = [r for r in csv.DictReader(f) if 0 <= end - datetime.fromisoformat(
            r['time_utc'].replace('Z', '+00:00')).timestamp() < span]
    if len(samples) != span // 15 or any(not r['fb_used_mib'] or not r['vllm_waiting'] for r in samples):
        raise ValueError('Trace incomplète. Ne pas remplacer un échantillon manquant par zéro')
    return mean(float(r['fb_used_mib']) for r in samples), [float(r['vllm_waiting']) for r in samples]


def summarize(folder, price=None):
    with (folder / 'requests.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    lifecycle = json.loads((folder / 'summary_lifecycle_metrics.json').read_text(encoding='utf-8'))
    server = json.loads((folder / 'server_window.json').read_text(encoding='utf-8'))
    if server['run'] != folder.name:
        raise ValueError('Mauvais dossier de mesures')
    server['fb_used_mib'], server['queue_samples'] = align(folder, server['window_s'])
    # La série CSV instantanée et la recording rule du résumé ne sont pas interchangeables.
    server['trace_mean'] = mean(server['queue_samples'])
    server['trace_agrees'] = abs(server['trace_mean'] - server['waiting']) < .0001
    elapsed = lifecycle['benchmark_time_seconds']
    success = [r for r in rows if int(r['error']) == 0]
    if not rows or lifecycle['load_summary']['count'] != len(rows) or lifecycle['successes']['count'] != len(success):
        raise ValueError('Les fenêtres des fichiers ne concordent pas')
    if not math.isfinite(elapsed) or elapsed <= 0 or not success:
        raise ValueError('Durée ou population de succès inexploitable')
    ttft = lambda r: float(r['ttft'])
    duration = lambda r: float(r['end']) - float(r['start'])
    if any(not (0 <= ttft(r) <= duration(r) < math.inf) for r in success):
        raise ValueError('Délai incohérent')
    good = sum(ttft(r) <= 5 and duration(r) <= 30 for r in success)
    tokens = sum(int(r['output_tokens']) for r in success)
    rate = lambda n: round(n / elapsed, 5)
    lat = lifecycle['successes']['latency']
    perc = {alias: {p: lat[key][k] for p, k in zip(('p50', 'p95', 'p99'), ('median', 'p95', 'p99'))}
            for key, alias in [('request_latency', 'e2e'), ('time_to_first_token', 'ttft'),
                               ('time_per_output_token', 'tpot'), ('inter_token_latency', 'itl')]}
    return dict(archive=folder.name, client_s=elapsed, sent=len(rows), successes=len(success),
                good=good, good_ratio=good / len(rows), goodput_rps=rate(good), success_rps=rate(len(success)),
                output_tok_s=rate(tokens), latency_s=perc,
                usd_per_million_output_tokens=(price * elapsed / 3600 * 1e6 / tokens
                                               if price is not None and tokens else None),
                server={k: server.get(k) for k in ('window_s', 'waiting', 'kv_usage', 'gpu_util', 'fb_used_mib', 'queue_samples', 'trace_mean', 'trace_agrees')})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--gpu-usd-hour', type=float, help='Prix fourni pour la VM T4, hors autres coûts')
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    if a.gpu_usd_hour is not None and not 0 <= a.gpu_usd_hour < math.inf:
        p.error('Prix horaire invalide')
    runs = [summarize(ROOT / 'results' / (PREFIX + load), a.gpu_usd_hour) for load in ('0.5', '1.5', '2.5')]
    if a.json:
        print(json.dumps(runs, indent=2, allow_nan=False))
    else:
        print('Essai complet, échauffement inclus. File et cache sur la fenêtre serveur de 120 s.')
        for r in runs:
            print(f"{r['archive'][-3:]} req/s ciblées | {r['good']}/{r['sent']} à temps | "
                  f"{r['success_rps']:.2f} succès/s | {r['goodput_rps']:.2f} utiles/s | "
                  f"{r['output_tok_s']:.1f} tokens/s | file {r['server']['waiting']:.1f} | "
                  f"pic KV {r['server']['kv_usage']:.1%} | VRAM {r['server']['fb_used_mib']:.1f} Mio")
            print('  File, un point toutes les 15 s', r['server']['queue_samples'])
            if not r['server']['trace_agrees']:
                print('  Attention, moyenne CSV distincte du résumé Prometheus :', r['server']['trace_mean'])
            print('  p95 en secondes', {k: round(v['p95'], 4) for k, v in r['latency_s'].items()})
            if a.gpu_usd_hour is not None:
                print('  USD par million de tokens sortants', r['usd_per_million_output_tokens'])
