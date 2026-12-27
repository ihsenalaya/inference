"""Inventaire local par défaut. Ne contacte un cluster que sur demande explicite."""
import argparse
import csv
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys


def run(cmd):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=True)
        return proc.stdout
    except (OSError, subprocess.SubprocessError):
        return None


def inspect_nodes(doc):
    nodes = []
    for n in doc['items']:
        s = n['status']
        labels = n['metadata'].get('labels', {})
        nodes.append({
            'name': n['metadata']['name'],
            'ready': any(c['type'] == 'Ready' and c['status'] == 'True' for c in s.get('conditions', [])),
            'cordon': n['spec'].get('unschedulable', False),
            'zone': labels.get('topology.kubernetes.io/zone'),
            'product': labels.get('nvidia.com/gpu.product'),
            'sharing': labels.get('nvidia.com/gpu.sharing-strategy'),
            'allocatable': {k: v for k, v in s.get('allocatable', {}).items() if k.startswith('nvidia.com/')},
            'taints': [t['key'] for t in n['spec'].get('taints', [])],
        })
    return nodes


def inventory(context=None):
    tools = {name: shutil.which(name) is not None for name in
             ('helm', 'kubectl', 'promtool', 'nvidia-smi', 'torchrun', 'ibv_devinfo', 'rdma', 'fio', 'iperf3', 'az')}
    raw = run(['nvidia-smi', '--query-gpu=name,driver_version,memory.total,memory.free,compute_cap',
               '--format=csv,noheader,nounits']) if tools['nvidia-smi'] else None
    gpu = [dict(zip(('name', 'driver', 'total_MiB', 'free_MiB', 'cc'), row))
           for row in csv.reader((raw or '').splitlines(), skipinitialspace=True) if len(row) == 5]
    torch_info = run([sys.executable, '-B', '-c',
                      'import json,torch; print(json.dumps(dict(version=torch.__version__,'
                      'cuda=torch.cuda.is_available(),gloo=torch.distributed.is_gloo_available(),'
                      'nccl=torch.distributed.is_nccl_available())))'])
    cards = Path('/sys/class/infiniband')
    ports = [p for p in cards.glob('*/ports/*/state') if 'ACTIVE' in p.read_text()]
    info = {'system': platform.system(), 'python': platform.python_version(),
            'tools': tools, 'torch': json.loads(torch_info) if torch_info else None,
            'local_gpu': gpu, 'rdma_ports_active': len(ports),
            'status': {'cpu': 'PASSED' if sys.version_info >= (3, 10) else 'BLOCKED BY ENVIRONMENT',
                       'local_gpu_inventory': 'PASSED' if gpu else 'BLOCKED BY ENVIRONMENT' if raw is None else 'BLOCKED BY HARDWARE',
                       'rdma_transport': 'NOT TESTED', 'h100_attestation': 'NOT TESTED',
                       'cluster_inventory': 'NOT TESTED', 'two_host_nccl': 'NOT TESTED'}}
    if context:
        data = run(['kubectl', '--context', context, '--request-timeout=10s', 'get', 'nodes', '-o', 'json'])
        info['status']['cluster_inventory'] = 'PASSED' if data else 'BLOCKED BY ENVIRONMENT'
        info['context'] = context
        info['nodes'] = inspect_nodes(json.loads(data)) if data else []
    return info


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', help='Lecture seule des nœuds du contexte explicitement nommé')
    result = inventory(parser.parse_args().context)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result['status']['cluster_inventory'].startswith('BLOCKED'):
        raise SystemExit(2)
