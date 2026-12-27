"""Lecture d'un instantané DCGM. Émet en option un PrometheusRule à examiner hors GitOps."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import re

ARCHIVE = Path(__file__).resolve().parents[2] / 'results/session-gpu-2026-11-17/prometheus/dcgm-exporter-raw.prom'
ID = ('hostname', 'UUID', 'gpu')
ATTR = ('namespace', 'pod', 'container', 'app_kubernetes_io_name')
SAMPLE = re.compile(r'^(DCGM_\w+)\{([^}]*)\}\s+(\S+)')
LABEL = re.compile(r'(\w+)=("(?:\\.|[^"\\])*")')
KEYS = {'DEV_GPU_UTIL': 'util_pct', 'DEV_FB_USED': 'used_MiB', 'DEV_FB_FREE': 'free_MiB',
        'DEV_GPU_TEMP': 'temp_C', 'DEV_POWER_USAGE': 'W', 'PROF_SM_ACTIVE': 'sm_ratio',
        'DEV_XID_ERRORS': 'last_xid', 'DEV_ECC_DBE_VOL_TOTAL': 'double_ecc',
        'PROF_PCIE_TX_BYTES': 'pcie_tx_Bps', 'PROF_PCIE_RX_BYTES': 'pcie_rx_Bps',
        'PROF_NVLINK_TX_BYTES': 'nvlink_tx_Bps', 'PROF_NVLINK_RX_BYTES': 'nvlink_rx_Bps'}


def read(text):
    cards = defaultdict(lambda: {'processes': set(), 'values': {}})
    for line in text.splitlines():
        match = SAMPLE.match(line)
        if not match:
            continue
        name, labels, raw = match.groups()
        key = KEYS.get(name.removeprefix('DCGM_FI_'))
        tags = {k: json.loads(v) for k, v in LABEL.findall(labels)}
        if not key or not all(tags.get(k) for k in ID):
            continue
        card = cards[tuple(tags[k] for k in ID)]
        if tags.get('pod'):
            card['processes'].add(tuple(tags.get(k, '') for k in ATTR))
        value = float(raw)
        if math.isfinite(value) and 0 <= value < 2**60:  # Blancs et sentinelles DCGM
            card['values'][key] = max(card['values'].get(key, value), value)
    return [{**dict(zip(ID, ident)), 'workloads': [dict(zip(ATTR, row)) for row in sorted(c['processes'])],
             'metrics': c['values'], 'absent': sorted(set(KEYS.values()) - c['values'].keys())}
            for ident, c in sorted(cards.items())]


def rule(cards):
    # La série de température était disponible pour cette carte lors de la référence saine.
    rules = []
    for c in cards:
        if 'temp_C' not in c['metrics']:
            continue
        selector = ','.join(k + '=' + json.dumps(c[k]) for k in ID)
        rules.append({'alert': 'LabGPUReferenceLost',
                      'expr': 'absent_over_time(DCGM_FI_DEV_GPU_TEMP{' + selector + '}[5m])',
                      'for': '2m', 'labels': {'severity': 'warning'},
                      'annotations': {'summary': 'Température absente pour {{ $labels.UUID }}. Vérifier remplacement et collecte.'}})
    if not rules:
        raise ValueError('Aucune carte de référence avec température exploitable')
    return {'apiVersion': 'monitoring.coreos.com/v1', 'kind': 'PrometheusRule',
            'metadata': {'namespace': 'monitoring', 'name': 'interview-gpu-reference',
                         'labels': {'release': 'kps'}},
            'spec': {'groups': [{'name': 'interview.gpu', 'rules': rules}]}}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', type=Path, default=ARCHIVE)
    p.add_argument('--rule', action='store_true', help='Sortie JSON compatible YAML, sans application')
    args = p.parse_args()
    cards = read(args.snapshot.read_text(encoding='utf-8'))
    if not cards:
        p.error('BLOCKED BY ENVIRONMENT : aucune série avec hostname, UUID et gpu')
    try:
        print(json.dumps(rule(cards) if args.rule else cards, indent=2, ensure_ascii=False))
    except ValueError as exc:
        p.error(str(exc))
