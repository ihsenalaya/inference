"""Analyse locale de lignes OBS expurgées de torch_pair.py. Aucun accès réseau."""
import argparse
import datetime as dt
import json
from pathlib import Path
from statistics import median

SIZES = (8192, 1048576, 16777216)
LABELS = ("8 Kio", "1 Mio", "16 Mio")
CASES = ("temoin", "defaut", "retour")


def read_lines(lines):
    return [json.loads(line[4:]) for line in lines if line.startswith("OBS ")]


def analyse_series(rows):
    result = {}
    for case in ("temoin","retour"):
        for size in SIZES:
            pair = []
            for rank in (0,1):
                signal = rows[rank,case,"measurement",size]
                if (signal["op"] != "all_reduce" or signal["dtype"] != "float32"
                    or signal["value"] != 3 or signal["checks"] != 18
                    or len(signal["warmup_ns"]) != 3 or len(signal["ns"]) != 15
                    or any(type(ns) is not int or ns <= 0 for ns in signal["warmup_ns"] + signal["ns"])):
                    raise ValueError("Série NCCL non conforme au protocole")
                pair.append(signal["ns"])
            maxima = [max(a,b) for a,b in zip(*pair)]
            result[case,size] = median(maxima)
    return result


def validated(observations):
    data = {}
    for item in observations:
        key = (item["rank"], item["case"], item["kind"], item.get("block_B"))
        if key in data or dt.datetime.fromisoformat(item["at"]).utcoffset() != dt.timedelta(0):
            raise ValueError("Événement dupliqué ou heure non UTC")
        data[key] = item
    expected = {(r,"session",k,None) for r in (0,1) for k in ("local","finish")}
    expected |= {(r,c,"status",None) for r in (0,1) for c in CASES}
    expected |= {(r,c,"measurement",s) for r in (0,1) for c in ("temoin","retour") for s in SIZES}
    if set(data) != expected:
        raise ValueError("Rang ou événement manquant ou inconnu. Conserver les lignes partielles.")
    versions = []
    for rank in (0,1):
        local = data[rank,"session","local",None]
        if (local["gpu"] not in ("NVIDIA T4","Tesla T4") or local["visible"] != 1
                or local["result"] != (8,15)[rank]):
            raise ValueError("Inventaire GPU ou calcul local inattendu")
        versions.append((local["torch"], local["cuda"], local["nccl"]))
        for case in CASES:
            state = data[rank,case,"status",None]
            if state["local"] != (8,15)[rank] or state["forced_missing"] != (case == "defaut"):
                raise ValueError("Variable ou résultat CUDA local inattendu")
            if case != "defaut" and (state["code"] != 0 or state["output"] != 23
                                      or not state["socket"] or not state["ok"]):
                raise ValueError("Témoin ou retour incomplet. Vérifier les deux rangs et le transport.")
    if versions[0] != versions[1]:
        raise ValueError("Versions différentes entre rangs")
    return data


def analyser(observations, parametres):
    data = validated(observations)
    ns = analyse_series(data)
    failed = [data[rank,"defaut","status",None] for rank in (0,1)]
    evidence = [item["error"] for item in failed]
    observed = all(item["code"] != 0 and item["output"] is None for item in failed)
    clear = observed and "interface_absente" in evidence and all(
        reason in ("interface_absente","pair_interrompu") for reason in evidence)
    comparisons = []
    for size, name in zip(SIZES, LABELS):
        comparisons.append(dict(
            nom=f"AllReduce {name}, témoin et retour", avant=ns["temoin",size]/1e6,
            apres=ns["retour",size]/1e6, unite="ms",
            source=f"observations, kind=measurement, block_B={size}, ns, médiane des 15 maxima des deux rangs",
            interpretation="Les deux cartes reçoivent la même somme après réinitialisation du groupe. L’écart de délai reste descriptif.",
            alternative="Les processus, les ports de rendez-vous et le trafic ambiant ont changé entre les deux séries.",
            test="Répéter plusieurs groupes indépendants à configuration valide et alterner les tailles."))
    for case in ("temoin","retour"):
        comparisons.append(dict(
            nom=f"Durée de 1 à 16 Mio, {case}", avant=ns[case,1048576]/1e6,
            apres=ns[case,16777216]/1e6, unite="ms",
            source=f"observations, case={case}, block_B=1048576 puis 16777216, médiane des maxima de ns",
            interpretation="Comparer la variation du délai au facteur 16 du volume.",
            alternative="La taille peut faire changer l’algorithme de communication.",
            test="Mesurer des tailles intermédiaires et relever les algorithmes pour chaque rang."))
        comparisons.append(dict(
            nom=f"Débit logique de 1 à 16 Mio, {case}", avant=1048576/ns[case,1048576],
            apres=16777216/ns[case,16777216], unite="Go/s",
            source=f"observations, case={case}, block_B divisé par la médiane des maxima de ns",
            interpretation="Les octets utiles par nanoseconde donnent des Go/s décimaux.",
            alternative="Les octets effectivement transportés dépendent du protocole et de la topologie.",
            test="Comparer les compteurs d’interface et le volume logique sans supposer leur égalité."))
    if clear:
        verdict = ("La sélection de l’interface inexistante a empêché le groupe de terminer la somme. "
                   "Les rangs ont de nouveau calculé 23 après retrait de cette sélection.")
    else:
        verdict = ("Témoin et retour numériques vérifiés. L’échec attendu sur l’interface reste indéterminé. "
                   "Ne pas attribuer une expiration à cette cause sans trace explicite.")
    params = dict(parametres, profil="paire_nccl")
    return dict(type="Mesure GPU sur deux T4 par PyTorch et NCCL, défaut limité aux processus",
                parametres=params, observations=observations, comparaisons=comparisons,
                conclusion=verdict + " Observations des rangs 0 et 1 pendant le défaut : " +
                           ", ".join(str(item) for item in evidence) + ".",
                limites="Transport Socket, une paire de machines et deux groupes sains. Les quinze tours sont internes à chaque taille. Aucun test de nccl-tests, de RDMA ni du chat.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs=2)
    args = parser.parse_args()
    records = []
    for path in args.logs:
        records.extend(read_lines(path.read_text(encoding="utf-8-sig").splitlines()))
    print(json.dumps(analyser(records, {}), ensure_ascii=False, indent=2, allow_nan=False))
