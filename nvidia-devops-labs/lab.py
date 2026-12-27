"""Point d'entrée local. Aucun appel de gestion Azure ou Kubernetes."""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
from html import escape
import json
import math
import os
from pathlib import Path
import platform
import re
import runpy
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
LABS = tuple(f"S{x:02}" for x in range(1, 13))
IDS = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{12}")
sys.dont_write_bytecode = True


def utc():
    return datetime.now(timezone.utc)


def dump(path, obj):
    data = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)
    if path.is_symlink() or path.resolve().parent != path.parent:
        raise ValueError("Écriture indirecte refusée")
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False, prefix=".tmp") as f:
        f.write(data + "\n")
    os.replace(f.name, path)


def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16_000_000:
        raise ValueError("Fichier absent, indirect ou trop volumineux")
    return json.loads(path.read_text(encoding="utf-8"))


def subdir(base, name, create=False):
    if not name or Path(name).name != name or name in (".", ".."):
        raise ValueError("Nom ambigu")
    d = base / name
    if d.is_symlink() or d.resolve() != d or (hasattr(d, "is_junction") and d.is_junction()):
        raise ValueError("Lien ou jonction refusé")
    if create:
        d.mkdir(exist_ok=True)
    return d


def source(lab):
    if lab not in LABS:
        raise ValueError("Module inconnu")
    return subdir(subdir(ROOT, "labs"), lab)


def data_dir(lab, create=False):
    source(lab)
    return subdir(subdir(ROOT, "mesures", create), lab, create)


def locate(lab, rid=None):
    base = data_dir(lab)
    if rid is None:
        ids = sorted(d.name for d in base.glob("*") if IDS.fullmatch(d.name) and (d / "brut.json").is_file())
        if not ids:
            raise ValueError("Aucune campagne complète")
        rid = ids[-1]
    if not IDS.fullmatch(rid):
        raise ValueError("Identifiant d’exécution invalide")
    path = subdir(base, rid)
    if load(path / "identite.json") != {"lab": lab, "id": rid, "version": 1}:
        raise ValueError("Marqueur de campagne incohérent")
    return path


def clean(lab, rid):
    if not rid:
        raise ValueError("Indiquer --run-id en entier")
    path = locate(lab, rid)
    if not (path / "rapport.md").is_file():
        raise ValueError("Conserver les preuves avant nettoyage")
    scratch = subdir(path, "travail")
    if scratch.exists():
        # Jamais de suppression récursive d'un répertoire fourni par l'utilisateur.
        # Seul le fichier de préparation créé par cette exécution est autorisé.
        files = list(scratch.iterdir())
        marker = scratch / "preparation.json"
        if files and (files != [marker] or load(marker) != {"id": rid}):
            raise ValueError("Contenu inconnu, nettoyage refusé")
        if files:
            marker.unlink()
        scratch.rmdir()
    return "Préparation locale absente. Mesures et rapports conservés."


def begin(lab, command, protocol="plan.md"):
    now = utc()
    rid = now.strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(6)
    d = subdir(data_dir(lab, True), rid)
    d.mkdir()
    dump(d / "identite.json", {"lab": lab, "id": rid, "version": 1})
    if protocol not in ("plan.md","plan_paire.md"):
        raise ValueError("Protocole inconnu")
    plan = (source(lab) / protocol).read_text(encoding="utf-8")
    (d / "protocole.md").write_text(plan, encoding="utf-8")
    dump(subdir(d, "travail", True) / "preparation.json", {"id": rid})
    meta = {"debut_utc": now.isoformat(), "commande": command, "erreurs": [],
            "plateforme_collecteur": platform.system() + " " + platform.release(),
            "architecture": platform.machine(), "cpu_logiques": os.cpu_count(),
            "python": platform.python_version(), "module": lab, "id": rid}
    dump(d / "meta.json", meta)
    return d, meta


def ecart(item):
    a, b = item["avant"], item["apres"]
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in (a, b)):
        raise ValueError("Valeur manquante ou non finie")
    for field in ("nom", "unite", "source", "interpretation", "alternative", "test"):
        if not str(item.get(field) or "").strip():
            raise ValueError("Champ incomplet " + field)
    return dict(item, delta=b-a, ecart_absolu=abs(b-a), relatif_pct=None if a == 0 else (b-a)*100/a)


def fmt(v):
    return "non défini" if v is None else format(v, ".6g").replace(".", ",")


def code(lab):
    directory = source(lab)
    sys.path.insert(0, str(directory))
    try:
        return runpy.run_path(str(directory / "experience.py"), run_name="campagne_" + lab)
    finally:
        sys.path.pop(0)


def report(lab, rid=None):
    d = locate(lab, rid)
    meta, raw = load(d / "meta.json"), load(d / "brut.json")
    rows = raw["observations"]
    if not rows or len(rows) != meta["n"] or any(not isinstance(x, dict) for x in rows):
        raise ValueError("Observations absentes ou compte incohérent")
    if lab=="S05" and raw["parametres"].get("profil")=="pytorch_cpu_s05":
        analyse = runpy.run_path(str(source(lab)/"profil_cpu.py"))["analyser"]
    elif lab=="S06" and raw["parametres"].get("profil")=="paire_nccl":
        analyse = runpy.run_path(str(source(lab)/"paire.py"))["analyser"]
    else:
        analyse = code(lab).get("analyser")
    result = analyse(rows, raw["parametres"]) if analyse else raw
    comps = [ecart(x) for x in (result if isinstance(result, list) else result["comparaisons"])]
    if not comps:
        raise ValueError("Aucune comparaison")
    analysis = result if isinstance(result, dict) else raw
    summary = {"type": raw["type"], "observations": len(rows), "comparaisons": comps,
               "conclusion": analysis["conclusion"], "limites": analysis["limites"]}
    dump(d / "indicateurs.json", summary)
    note = [f"# {lab} · {raw['type']}", "", f"Campagne {d.name}. Du {meta['debut_utc']} au {meta['fin_utc']}.",
            f"Durée de collecte locale ou de rejeu : {fmt(meta['duree_s'])} s. {len(rows)} lignes brutes, échauffements éventuels compris.",
            "La fenêtre de collecte locale ne date pas les événements rejoués. Les lignes ne sont pas forcément des essais indépendants.",
            "", "[Protocole](protocole.md) · [Environnement](meta.json) · [Indicateurs](indicateurs.json)",
            "", "Le fichier local `brut.json` conserve les observations, les paramètres et les comparaisons de référence. Le graphique utilise une échelle par ligne. Lire les unités avant de comparer.",
            "", "Écart signé = après moins avant. Pour un taux en %, l’écart se lit en points. La variation relative divise cet écart par la valeur de départ.",
            "", "| Indicateur | Avant | Après | Écart signé | Écart absolu | Variation relative | Unité |",
            "|---|---:|---:|---:|---:|---:|---|"]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{110+112*len(comps)}" role="img">',
           '<rect width="100%" height="100%" fill="#fffdf7"/>',
           '<g font-family="Arial,sans-serif" fill="#123548" font-size="17">',
           f'<text x="24" y="30" font-weight="bold">{lab} · {escape(str(raw["type"])[:92])}</text>',
           '<text x="24" y="60">Avant (bleu) et après (vert) · échelle propre à chaque indicateur</text>']
    for i, c in enumerate(comps):
        rel = fmt(c["relatif_pct"]) + (" %" if c["relatif_pct"] is not None else " (base nulle)")
        note.append(f"| {c['nom']} | {fmt(c['avant'])} | {fmt(c['apres'])} | {fmt(c['delta'])} | {fmt(c['ecart_absolu'])} | {rel} | {c['unite']} |")
        y = 100 + 112*i
        svg.append(f'<text x="24" y="{y}" font-weight="bold">{escape(c["nom"][:92])}</text>')
        lo, hi = min(0, c["avant"], c["apres"]), max(0, c["avant"], c["apres"])
        scale = 580 / (hi-lo or 1)
        for label, color in (("avant", "#15465f"), ("apres", "#087365")):
            v = c[label]
            y += 28
            x = 106 + (min(0, v) - lo) * scale
            svg.extend([f'<text x="24" y="{y}">{("Avant" if label=="avant" else "Après")}</text>',
                        f'<rect x="{x}" y="{y-15}" width="{abs(v)*scale}" height="16" fill="{color}"/>',
                        f'<text x="702" y="{y}">{fmt(v)} {escape(c["unite"])}</text>'])
    svg.append("</g></svg>")
    note.extend(["", "![Comparaisons](comparaisons.svg)", ""])
    if lab=="S01":
        note.extend(["## Chaque relevé du même Pod", "",
                     "Les PID visibles appartiennent à la vue du pilote. Un nombre égal au PID du conteneur ne prouve pas une identité commune. Les opérations de chauffe sont exclues des comparaisons.",
                     "", "| Cycle | Phase | Durée (s) | Opérations | Activité (%) | Mémoire (Mio) | PID visibles | Contrôle |",
                     "|---|---|---:|---:|---:|---:|---|---:|"])
        for r in rows:
            pids = "inconnu" if r.get("pids") is None else ", ".join(str(x) for x in r["pids"]) or "aucun"
            note.append(f"| {r['cycle']} | {r['phase']} | {fmt(r['duree_s'])} | {r['operations']} | {r['gpu_pct']} | {r['mem_mio']} | {pids} | {r['controle'] if r['controle'] is not None else '—'} |")
        note.append("")
        if not raw["parametres"]["synthetique"]:
            r=rows[0]
            note.extend([f"Matériel : {r['modele']}. Pilote {r['pilote']}, PyTorch {r['torch']}, CUDA {r['cuda']}. CPU et GPU sont observés depuis le même Pod. PID interne {r['pid']}.",
                         "Les identités du Pod et du nœud ont été vérifiées à la collecte, puis remplacées par des alias. L’UUID du GPU est représenté par une empreinte stable sur les douze relevés.", ""])
    for c in comps:
        note.extend([f"## {c['nom']}", "", f"Source : `brut.json`, {c['source']}", "", c["interpretation"],
                     "", "**Autre explication.** " + c["alternative"], "", "**Pour trancher.** " + c["test"], ""])
    note += ["## Portée de la décision", "", summary["conclusion"], "", summary["limites"]]
    for name, body in (("comparaisons.svg", "\n".join(svg)), ("rapport.md", "\n".join(note))):
        f = d / name
        if f.is_symlink() or (f.exists() and f.stat().st_nlink != 1):
            raise ValueError("Lien refusé")
        f.write_text(body + "\n", encoding="utf-8")
    return d / "rapport.md"


def finish(d, meta, raw, start):
    meta.update(fin_utc=utc().isoformat(), duree_s=time.monotonic()-start, n=len(raw["observations"]),
                type=raw["type"], parametres=raw["parametres"])
    dump(d / "meta.json", meta)
    dump(d / "brut.json", raw)
    return report(meta["module"], d.name)


def run(lab):
    d, meta = begin(lab, "python lab.py run --lab " + lab)
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(dir=d / "travail", prefix="calcul-") as work:
            result = code(lab)["run"](Path(work))
        return finish(d, meta, result, start)
    except BaseException as e:
        meta.update(fin_utc=utc().isoformat(), erreurs=[type(e).__name__], duree_s=time.monotonic()-start)
        dump(d / "meta.json", meta)
        raise


def doctor():
    print(platform.system(), platform.release(), platform.machine(), "Python", platform.python_version())
    for name in ("bash", "make", "kubectl", "helm", "az", "terraform", "nvidia-smi", "nvcc", "mpirun"):
        print(name, "détecté" if shutil.which(name) else "absent du PATH")
    print("Détection locale seule. Ni connexion au cluster, ni contrôle des droits distants.")


def vocab():
    out = subdir(ROOT, "vocabulaire", True)
    fields = ["terme", "definition", "distinction", "exemple", "phrase"]
    all_rows = []
    for lab in LABS:
        with (source(lab)/"vocab.csv").open(encoding="utf-8-sig", newline="") as f:
            words = list(csv.DictReader(f, delimiter=";"))
        if not 6 <= len(words) <= 10 or any(list(w)!=fields or not all(w.values()) for w in words):
            raise ValueError("Cartes à vérifier " + lab)
        all_rows.extend((lab, w) for w in words)
    lines = ["# Vocabulaire anglais pour parler du lab", "", "[Parcours](../PARCOURS.md) · [Cartes CSV](cartes.csv)",
             "", "Importer en UTF-8 avec le séparateur point-virgule. Masquer le verso et dire une phrase avant de vérifier. Revoir les cartes aux trois dates de la semaine.", ""]
    if (out/"cartes.csv").is_symlink() or (out/"README.md").is_symlink():
        raise ValueError("Lien refusé")
    with (out/"cartes.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";", lineterminator="\n")
        writer.writerow(["module", "recto", "verso"])
        for lab, w in all_rows:
            back = " · ".join(w[k] for k in fields[1:])
            writer.writerow([lab, w["terme"], back])
            lines.extend([f"### {lab} · {w['terme']}", "", w["definition"], "",
                          f"À distinguer de : {w['distinction']}", "", f"Observation : {w['exemple']}", "", f"*{w['phrase']}*", ""])
    (out/"README.md").write_text("\n".join(lines), encoding="utf-8")
    return f"{len(all_rows)} cartes"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=["doctor", "plan", "test", "run", "report", "clean", "vocab"])
    parser.add_argument("--lab", choices=LABS)
    parser.add_argument("--run-id")
    a = parser.parse_args()
    if a.run_id is not None and a.action not in ("report", "clean"):
        parser.error("Identifiant réservé à report et clean")
    if a.action == "doctor":
        return doctor()
    if a.action == "test":
        folders = [source(a.lab)] if a.lab else [ROOT / "tests"] + [source(l) for l in LABS]
        status = 0
        for folder in folders:
            if not any(folder.glob("test*.py")):
                print(folder.name, "sans test")
                status = 1
                continue
            print(folder.name, flush=True)
            r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(folder), "-p", "test*.py"],
                               cwd=ROOT, timeout=100, check=False)
            status |= r.returncode
        return status
    if a.action == "vocab":
        print(vocab())
        return
    if not a.lab:
        parser.error("Préciser --lab S01 à S12")
    if a.action == "plan":
        print((source(a.lab)/"plan.md").read_text(encoding="utf-8"))
    elif a.action == "clean":
        print(clean(a.lab, a.run_id))
    else:
        path = run(a.lab) if a.action == "run" else report(a.lab, a.run_id)
        print(path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (ValueError, FileNotFoundError) as err:
        sys.exit(str(err))
