"""Produit du YAML sur stdout. Aucun accès au cluster ni choix du modèle H100."""
import argparse
from pathlib import Path
import subprocess
import sys
import yaml

GITOPS = Path(__file__).resolve().parents[2] / 'gitops'
PROFILES = ('reference', 'no-prefix', 'batch-8', 'batch-32', 'load-only', 'keda', 'quant-ab', 'dp', 'tp', 'pp')


def render(profile, topology):
    if profile in ('tp', 'pp') and topology != 'two-local':
        raise ValueError('BLOCKED BY HARDWARE : cette variante exige deux GPU sur le même nœud')
    if profile in ('dp', 'quant-ab', 'load-only', 'keda') and topology == 'single':
        raise ValueError('Deux GPU requis pour cette comparaison')
    source = {'keda': 'baseline-7b-keda', 'quant-ab': 'quant-ab'}.get(profile, 'small-fp16')
    spec = yaml.safe_load((GITOPS / 'scenarios' / (source + '.yaml')).read_text(encoding='utf-8'))
    if profile == 'keda':
        # Reprendre le profil 1,5B et garder le même modèle pour les tests de file.
        config = spec['models'][0]['scaling']
        spec = yaml.safe_load((GITOPS / 'scenarios/small-fp16.yaml').read_text(encoding='utf-8'))
        config['query'] = 'sum(vllm:num_requests_waiting{namespace="inference",pod=~"qwen-1-5b-kserve-.*"})'
        config.update(minReplicas=1, maxReplicas=2, threshold='2')
        spec['models'][0]['scaling'] = config
    spec['env'] = 'azure'
    spec['gpuNodes'] = 1 if topology == 'single' else 2
    spec['scenario'] = 'interview-' + profile
    if profile != 'quant-ab':
        spec['models'][0]['replicas'] = 2 if profile in ('load-only', 'dp') else 1
    v = spec.setdefault('vllm', {})
    if profile == 'no-prefix':
        v['prefixCaching'] = False
    if profile.startswith('batch-'):
        v['maxNumSeqs'] = int(profile.split('-')[1])
    if profile == 'load-only':
        spec['epp'] = {'loadOnly': True}
    if profile in ('tp', 'pp'):
        opt = 'tensor' if profile == 'tp' else 'pipeline'
        v['extraArgs'] = ['--' + opt + '-parallel-size', '2']
        spec['resources'] = {'limits': {'nvidia.com/gpu': '2'}}
    return subprocess.check_output(['helm', 'template', 'interview', str(GITOPS / 'serving/chart'),
                                    '--show-only', 'templates/llmisvc.yaml', '-f', '-'],
                                   input=yaml.safe_dump(spec), text=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('profile', choices=PROFILES)
    p.add_argument('--topology', choices=['single', 'two-hosts', 'two-local'], default='single',
                   help='Hypothèse de rendu, à contrôler sur le terrain')
    a = p.parse_args()
    try:
        sys.stdout.write(render(a.profile, a.topology))
    except ValueError as exc:
        p.error(str(exc))
