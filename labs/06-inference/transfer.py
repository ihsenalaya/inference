"""Dimensionnement analytique du transfert de cache. Ne lance ni modèle ni connecteur."""
import argparse
import json
import math


def estimate(tokens, layers, kv_heads, dim, nbytes, gbps, extra_ms):
    if min(tokens, layers, kv_heads, dim, nbytes) <= 0 or not 0 < gbps < math.inf or not 0 <= extra_ms < math.inf:
        raise ValueError('Toutes les dimensions et le débit utile doivent être positifs')
    size = 2 * tokens * layers * kv_heads * dim * nbytes
    return {'status': 'NOT TESTED', 'kv_bytes': size,
            'serial_transfer_ms': size * 8 / (gbps * 1e6),
            'serial_with_setup_ms': size * 8 / (gbps * 1e6) + extra_ms}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('tokens', 'layers', 'kv_heads', 'dim', 'nbytes'):
        p.add_argument('--' + name.replace('_', '-'), type=int, required=True)
    p.add_argument('--gbps', type=float, required=True)
    p.add_argument('--extra-ms', type=float, default=0)
    print(json.dumps(estimate(**vars(p.parse_args())), indent=2))
