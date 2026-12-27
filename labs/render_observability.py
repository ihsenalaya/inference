"""Aperçu Helm sans kubeconfig. Retirer uniquement le fichier créé et resté intact."""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.scratch' / 'interview-observability.yaml'


def render():
    return subprocess.check_output(['helm', 'template', 'interview', 'gitops/observability/config',
                                    '--set', 'env=azure,gpuNodes=2', '-f', 'gitops/scenarios/baseline-7b.yaml'],
                                   cwd=ROOT)


def main(cleanup):
    if OUT.parent.is_symlink() or OUT.is_symlink():
        raise SystemExit('Lien symbolique refusé')
    if cleanup:
        if OUT.exists():
            head, _, content = OUT.read_bytes().partition(b'\n')
            if head != b'# interview-render ' + hashlib.sha256(content).hexdigest().encode():
                raise SystemExit('Rendu modifié. Fichier conservé.')
            OUT.unlink()
        print('Aucun rendu à nettoyer. Aucune action sur le cluster.')
    else:
        body = render()
        OUT.parent.mkdir(exist_ok=True)
        if OUT.exists():
            raise SystemExit('Rendu existant. Vérifiez-le avant make cleanup.')
        with OUT.open('xb') as f:
            f.write(b'# interview-render ' + hashlib.sha256(body).hexdigest().encode() + b'\n' + body)
        print('Simulation uniquement. ConfigMaps et règles dans', OUT)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cleanup', action='store_true')
    main(parser.parse_args().cleanup)
