#!/usr/bin/env python3
"""python3 tests/rejeu/graphique.py results/<dossier>

Dessine les paires complètes de la séance vérifiée. Le passage isolé est exclu.
"""
import argparse
import json
import math
import statistics
from pathlib import Path
from xml.sax.saxutils import escape

import verifier


def differences(report):
    paired = report["paired"]
    blocks = paired["blocks"]
    count = len(report["session"]["ordered_runs"]) // 2
    if not report["session"]["valid"] or not count or paired["valid_blocks"] != count or len(blocks) != count:
        raise ValueError("séance invalide ou sans paire complète")
    values = {}
    for row in blocks:
        i, delta = row["block"], row["delta_s"]
        if type(i) is not int or not 1 <= i <= count or i in values:
            raise ValueError("numérotation des paires incohérente")
        if row["valid"] is not True or type(delta) not in (int, float) or not math.isfinite(delta):
            raise ValueError(f"paire {i} invalide ou écart manquant")
        values[i] = delta
    return [values[i] for i in range(1, count+1)]


def signed(value):
    sign = "−" if value < 0 else "+" if value > 0 else ""
    # Un petit écart non nul doit conserver son signe et sa valeur.
    ms = abs(value) * 1000
    fmt = ".3g" if 0 < ms < 0.001 or ms >= 10000 else ".3f"
    return sign + format(ms, fmt).replace(".", ",") + " ms"


def svg(values):
    ink, muted, teal, purple = "#152e42", "#445b70", "#00665c", "#643e92"
    mid, half = 520, 356
    limit = max(map(abs, values)) or .001
    bottom = 212 + len(values) * 54
    height = bottom + 112
    average = signed(statistics.mean(values))
    title = "Attente du premier texte au p95"
    description = (
        "Différences en millisecondes entre le p95 de C et celui de B. "
        "Une valeur négative indique un délai plus court avec C, max-num-seqs 16. "
        "Une valeur positive indique un délai plus court avec B, le réglage par défaut de vLLM. "
        + " ".join(f"Paire {i}, {signed(v)}." for i, v in enumerate(values, 1))
        + f" Moyenne des différences, {average}."
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xml:lang="fr" width="1100" height="{height}" '
        f'viewBox="0 0 1100 {height}" role="img" aria-labelledby="titre" aria-describedby="description">',
        f'<title id="titre">{title}</title><desc id="description">{description}</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<g font-family="DejaVu Sans, Arial, sans-serif" aria-hidden="true">',
    ]

    def label(x, y, text, size=18, color=ink, weight=400, anchor="middle"):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(text)}</text>')

    label(38, 48, title, 32, ink, 700, "start")
    label(38, 82, "Pour chaque paire, on soustrait le p95 de B à celui de C. Le centre indique un délai égal.",
          18, muted, 400, "start")
    label(330, 125, "−  Délai plus court avec C", 20, teal, 700)
    label(710, 125, "+  Délai plus court avec B", 20, purple, 700)
    label(330, 152, "vLLM avec --max-num-seqs 16", 16, muted)
    label(710, 152, "Réglage par défaut de vLLM", 16, muted)
    label(78, 188, "Paire", 17, muted, 700)
    label(986, 188, "C − B", 17, muted, 700)
    for offset in (-1, 0, 1):
        x = mid + offset * half
        label(x, 188, signed(offset * limit) if offset else "0 ms", 16, muted)
        out.append(f'<path d="M{x} 198V{bottom-10}" stroke="{muted if not offset else "#cfdce3"}" stroke-width="2"/>')
    for i, delta in enumerate(values, 1):
        y = 228 + (i - 1) * 54
        x = mid + delta / limit * half
        color = teal if delta < 0 else purple if delta > 0 else muted
        label(78, y + 6, f"{i:02}", 18, muted)
        out.append(f'<path d="M{mid} {y}H{x:.3f}" stroke="{color}" stroke-width="14"/>')
        out.append(f'<circle cx="{x:.3f}" cy="{y}" r="5" fill="{color}"/>')
        label(986, y + 6, signed(delta), 18, color, 700)
    out.append(f'<path d="M38 {bottom}H1062" stroke="#cfdce3"/>')
    label(38, bottom+40, "Écart moyen sur les paires complètes", 20, ink, 700, "start")
    label(986, bottom+40, average, 20, ink, 700)
    label(38, bottom+80, "Chaque ligne compare deux passages de 300 demandes. Un passage sans partenaire reste hors du calcul.",
          16, muted, 400, "start")
    return "\n".join(out + ["</g></svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dossier", type=Path)
    folder = parser.parse_args().dossier
    target = folder / "ecarts-p95.svg"
    try:
        report = json.loads((folder / "bilan.json").read_text(encoding="utf-8"))
        verifier.verify(folder)
        target.write_text(svg(differences(report)), encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as error:
        parser.error(f"impossible de produire le graphique ({error})")
    print(target)


if __name__ == "__main__":
    main()
