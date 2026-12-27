"""Partage les cas du terminal avec le simulateur hors ligne."""
import argparse
import json
from pathlib import Path
import re
import drills

OUT = Path(__file__).with_name('scenarios.js')


def plain(s):
    return re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s).replace('`', '').strip()


def data(q):
    intro, solution = drills.card(q)
    title, prompt, context, _ = intro.strip().split('\n\n')
    content = solution.split('</summary>')[1].split('</details>')[0]
    code = content.split('```bash\n')[1].split('```')[0].strip()
    parts = re.findall(r'^\*\*([^*]+)\.\*\* (.+)$', content, re.M)
    if len(parts) != 5:
        raise ValueError(f'Rubriques du cas {q} incomplètes')
    return dict(n=q, tour=int(re.search(r'Tour (\d+)', prompt).group(1)), title=title, prompt=plain(prompt.split('**')[-1]),
                context=plain(context.split('**')[-1]), before=drills.display(q),
                after=drills.display(q, True), commands=code,
                sections=[[title, plain(s)] for title, s in parts],
                answer=plain(content.split('> «')[-1].strip().rstrip('»')))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true')
    val = json.dumps([data(i) for i in range(1, 15)], indent=2, ensure_ascii=False, allow_nan=False)
    js = '// Produit par export_cases.py depuis CASES.md et drills.py.\nconst bank = ' + val + ';\n'
    if p.parse_args().check:
        if js != OUT.read_text(encoding='utf-8'):
            raise SystemExit('Relancer python3 -B labs/07-interview/export_cases.py')
        print('14 questions et corrigés synchronisés')
    else:
        OUT.write_text(js, encoding='utf-8')
