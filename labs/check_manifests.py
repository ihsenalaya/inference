"""Rendus locaux, syntaxe et tests des règles. Pas de connexion Kubernetes."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import yaml

from render_observability import ROOT, render


def parse(payload):
    return [d for d in yaml.safe_load_all(payload) if d]


def check():
    rendered = parse(render())
    for directory in sorted((ROOT / 'labs').glob('*/kustomization.yaml')):
        rendered.extend(parse(subprocess.check_output(['kubectl', 'kustomize', str(directory.parent)])))
    generated = subprocess.check_output([sys.executable, 'labs/01-observability/signals.py', '--rule'], cwd=ROOT)
    rendered.append(json.loads(generated))
    for script, args in [('06-inference/pd.py', ['render']),
                         ('05-scheduling/scheduling.py', ['render', 'alpha']),
                         ('05-scheduling/scheduling.py', ['render', 'beta']),
                         ('05-scheduling/scheduling.py', ['render', 'dra']),
                         ('05-scheduling/scheduling.py', ['render', 'volcano'])]:
        rendered.extend(parse(subprocess.check_output([sys.executable, ROOT / 'labs' / script, *args])))

    for f in (ROOT / 'labs').glob('*/*.yaml'):
        if f.name != 'kustomization.yaml' and not f.with_name('kustomization.yaml').exists():
            rendered.extend(parse(f.read_text(encoding='utf-8')))
    for doc in rendered:
        if not (doc.get('apiVersion') and doc.get('kind') and doc.get('metadata', {}).get('name')):
            raise ValueError(f'Objet incomplet : {list(doc)}')
        if doc['apiVersion'].startswith('batch.volcano.sh/') or doc['kind'] == 'Pod':
            if doc['metadata'].get('namespace') != 'gpu05-options':
                raise ValueError('Exemple de placement hors espace réservé')
        if doc['apiVersion'] == 'batch/v1' and doc['kind'] == 'Job' and not doc['spec'].get('suspend'):
            raise ValueError('Job du cours non suspendu : ' + doc['metadata']['name'])
    print(len(rendered), 'objets rendus localement. Pas de validation des admissions du cluster.', flush=True)
    with tempfile.TemporaryDirectory() as work:
        paths = []
        for doc in rendered:
            if doc['kind'] != 'PrometheusRule':
                continue
            path = Path(work) / (doc['metadata']['name'] + '.rules.yml')
            path.write_text(yaml.safe_dump({'groups': doc['spec']['groups']}), encoding='utf-8')
            paths.append(path)
        subprocess.run(['promtool', 'check', 'rules', *paths], check=True)
        showback = Path(work) / 'showback.yml'
        showback.write_bytes((ROOT / 'labs/08-finops/showback_test.yml').read_bytes())
        subprocess.run(['promtool', 'test', 'rules', showback], cwd=work, check=True)
        ref = (ROOT / 'tests/promtool/lab_rules_test.yml').read_text(encoding='utf-8')
        regression = Path(work) / 'regression.yml'
        regression.write_text(ref.replace('/tmp/lab-', 'lab-'), encoding='utf-8')
        subprocess.run(['promtool', 'test', 'rules', regression], cwd=work, check=True)


if __name__ == '__main__':
    check()
