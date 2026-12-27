"""Entraînement réel CPU, données synthétiques, arrêt contrôlé et restauration JSON."""
import json
import math
import random
from pathlib import Path
from statistics import median
from time import perf_counter_ns

BATCH = 16
STEPS = 12


def load_state(path, seed):
    state = json.loads(path.read_text(encoding="utf-8"))
    if (set(state) != {"seed", "step", "cursor", "weight", "velocity", "schema"}
            or state["schema"] != "linear-v1" or state["seed"] != seed
            or type(state["step"]) is not int or state["step"] != 6
            or type(state["cursor"]) is not int or state["cursor"] != BATCH * state["step"]
            or not all(type(state[k]) is float and math.isfinite(state[k])
                       for k in ("weight", "velocity"))):
        raise ValueError("État incompatible avec cette expérience")
    return state


def step(state, data, micro):
    if type(micro) is not int or micro < 1 or BATCH % micro:
        raise ValueError("Le micro-lot doit diviser le lot global")
    first = state["cursor"]
    if first + BATCH > len(data):
        raise ValueError("Lot incomplet")
    gradient = 0.0
    loss = 0.0
    peak = 0
    for i in range(first, first + BATCH, micro):
        examples = data[i:i+micro]
        peak = max(peak, len(examples))
        errors = [(x, state["weight"]*x - y) for x, y in examples]
        gradient += sum(x * e for x, e in errors) / BATCH
        loss += sum(e*e for _, e in errors) / BATCH
        del errors, examples
    state["velocity"] = 0.6 * state["velocity"] + gradient
    state["weight"] -= 0.1 * state["velocity"]
    state["cursor"] += BATCH
    state["step"] += 1
    return loss, peak


def train(work, seed, case):
    state = dict(seed=seed, step=0, cursor=0, weight=0.0, velocity=0.0, schema="linear-v1")
    gen = random.Random(seed)
    data = [(x, 2*x) for x in (gen.uniform(-1, 1) for _ in range(STEPS*BATCH))]
    checkpoint = work / f"{seed}-{case}.json"
    trace = []
    restored = False
    while state["step"] < STEPS:
        micro = 4 if case == "reprise4" and restored else BATCH
        t = perf_counter_ns()
        loss, peak = step(state, data, micro)
        row = dict(step=state["step"], cursor=state["cursor"], micro=micro, peak=peak,
                   compute_ns=perf_counter_ns()-t, mse=loss, weight=state["weight"],
                   velocity=state["velocity"], event="calcul")
        if state["step"] == 6 and case != "continu":
            t = perf_counter_ns()
            with checkpoint.open("x", encoding="utf-8") as file:
                json.dump(state, file, allow_nan=False)
            row.update(save_ns=perf_counter_ns()-t, event="checkpoint", saved=dict(state))
        if state["step"] == 7 and case != "continu" and not restored:
            t = perf_counter_ns()
            del state
            state = load_state(checkpoint, seed)
            row.update(load_ns=perf_counter_ns()-t, event="arrêt simulé après pas perdu",
                       restart_cursor=state["cursor"])
            restored = True
        trace.append(row)
    return dict(seed=seed, case=case, final=state, trace=trace, final_mse=trace[-1]["mse"],
                computed_examples=len(trace)*BATCH, repeated_examples=len(trace)*BATCH-state["cursor"],
                post_restart_peak=max(x["peak"] for x in trace[-6:]))


def verify(a, b):
    return (a["final"]["cursor"] == b["final"]["cursor"] == STEPS*BATCH
            and a["final"]["step"] == b["final"]["step"] == STEPS
            and all(abs(a["final"][k]-b["final"][k]) < 1e-12 for k in ("weight", "velocity"))
            and [r["cursor"] for r in b["trace"] if "restart_cursor" not in r]
            == list(range(BATCH, (STEPS+1)*BATCH, BATCH)))


def run(work: Path):
    rows = []
    for seed in [11, 12, 13, 14]:
        group = [train(work, seed, key) for key in ("continu", "reprise16", "reprise4")]
        for row in group:
            row.update(phase="chauffe" if seed == 11 else "mesure", equivalent=verify(group[0], row))
        rows.extend(group)
    return analyser(rows, dict(graines=[12,13,14], chauffe=11, lot=16, pas=12, lr=0.1,
                               momentum=0.6, reprise_depuis_pas=6, arret_apres_pas=7))


def analyser(observations, parametres):
    rows = observations
    measured = [r for r in rows if r["phase"] == "mesure"]
    for key in ("continu", "reprise16", "reprise4"):
        if sorted(r["seed"] for r in measured if r["case"] == key) != [12, 13, 14]:
            raise ValueError("Séries incomplètes")
    if len(measured) != 9 or any(not math.isfinite(r["final_mse"]) for r in measured):
        raise ValueError("Mesures incohérentes")

    def compare(key, left, right, name, unit, why, alt, test):
        def value(case):
            return median(row[key] for row in measured if row["case"] == case)
        return dict(nom=name, unite=unit, avant=value(left), apres=value(right),
                    source=f"observations.{key}, médiane des trois graines, {left} puis {right}",
                    interpretation=why, alternative=alt, test=test)

    comparisons = [
        compare("computed_examples", "continu", "reprise16", "Travail avec interruption", "exemples",
                "Le travail perdu est exécuté une seconde fois après relecture du fichier.",
                "Une répétition pourrait aussi venir du chargeur de données.",
                "Aligner trace.cursor et restart_cursor avec les identifiants des exemples."),
        compare("post_restart_peak", "reprise16", "reprise4", "Exemples par calcul après reprise", "exemples",
                "Chaque calcul conserve moins de résidus intermédiaires à la fois.",
                "Sur GPU le modèle et son optimiseur peuvent dominer le pic.",
                "Relever max_memory_allocated sur le même pas, puis profiler les opérateurs."),
        compare("final_mse", "continu", "reprise4", "Erreur quadratique au dernier pas", "unité²",
                "Comparer aussi les poids et la vitesse graine par graine.",
                "Une médiane stable peut cacher deux trajectoires divergentes.",
                "Vérifier trace.weight et trace.velocity à chaque curseur validé.")
    ]
    baselines = {r["seed"]:r for r in measured if r["case"] == "continu"}
    match = all(verify(baselines[row["seed"]], row) for row in measured)
    return dict(type="Mesure CPU sur données synthétiques, interruption simulée",
                parametres=parametres,
                observations=rows, comparaisons=comparisons,
                conclusion=("Toutes les trajectoires finales respectent la tolérance CPU."
                            if match else "Divergence CPU. Suspendre la reprise."),
                limites="Arrêt contrôlé en mémoire, stockage temporaire local. Aucun pic VRAM, crash machine ou délai de réplication mesuré.")
