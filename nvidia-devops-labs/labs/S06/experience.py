"""Relecture de l’archive des T4 et défaut de participation sur deux sockets CPU."""
import json
import socket
from pathlib import Path
from statistics import median
from time import perf_counter_ns

SIZES = (8192, 1048576, 16777216)
SOURCE = "aks-allreduce-20261227.json"


def replay(data):
    if (data["distinct_hosts"] is not True or data["success"] is not True or
            len(data["detail"]) != 2 or len(data["transport"]) != 2):
        raise ValueError("Vérifier les deux hôtes")
    observations = []
    config = []
    for rank, group in enumerate(data["detail"]):
        local, total, *measures, end = group
        transport = data["transport"][rank]
        if (transport["rank"] != rank or transport["net_channels"] != ["NET/Socket"]
                or transport["channel_socket"] < 1 or any(row["rank"] != rank for row in group)
                or local["gpu"] != "Tesla T4" or local["visible"] != 1
                or total["world"] != 2 or total["backend"] != "nccl" or total["output"] != 23
                or total["input"] != (8, 15)[rank] or local["result"] != [total["input"]]
                or end["status"] != "PASSED" or len(measures) != len(SIZES)):
            raise ValueError("Rang, somme ou transport incohérent")
        config.append(dict(local=local, somme=total, fin=end, transport=transport))
        for size, m in zip(SIZES, measures):
            if (m["op"] != "all_reduce" or m["logical_B"] != size or m["block_B"] != size or
                    m["warmup"] != 3 or m["checks"] != 18 or len(m["ns"]) != 15):
                raise ValueError("Mesures AllReduce incomplètes")
            for turn, ns in enumerate(m["ns"], 1):
                observations.append(dict(orig="archive_T4", rank=rank, block_B=size, tour=turn,
                                         ns=ns, fin_serie_utc=m["at"]))
    return observations, config


def probe(case, iteration):
    # Le test ne crée ni serveur distant, ni règle réseau.
    left, right = socket.socketpair()
    with left, right:
        left.settimeout(0.030)
        if case != "silence":
            right.sendall(bytes([15]))
        start = perf_counter_ns()
        try:
            result = 8 + int.from_bytes(left.recv(1), "big")
            status = "reçu"
        except TimeoutError:
            status = "délai dépassé"
            result = None
        return dict(orig="maquette_CPU", cas=case, tour=iteration, statut=status,
                    total=result, attente_ns=perf_counter_ns()-start)


def series(rows):
    by_key = {}
    for r in rows:
        key = (r["block_B"], r["tour"], r["rank"])
        ns = r["ns"]
        if key in by_key or type(ns) is not int or ns <= 0:
            raise ValueError("Durée non positive ou doublon")
        by_key[key] = ns
    required = {(n, i, r) for n in SIZES for i in range(1,16) for r in (0,1)}
    if set(by_key) != required:
        raise ValueError("Un rang ou un tour manque")
    return {n: [max(by_key[n, i, 0], by_key[n, i, 1]) for i in range(1,16)] for n in SIZES}


def analyser(observations, parametres):
    maxima = series([r for r in observations if r["orig"] == "archive_T4"])
    demo = [r for r in observations if r["orig"] == "maquette_CPU" and r["tour"] > 0]
    if sorted((r["cas"], r["tour"]) for r in demo) != sorted(
            (k,i) for i in range(1,4) for k in ("référence","silence","retour")):
        raise ValueError("Maquette incomplète")
    demo_ok = all((r["total"], r["statut"]) == ((None,"délai dépassé") if r["cas"] == "silence"
                    else (23,"reçu")) for r in demo)
    comparisons = []
    for a, b, label in [(8192,1048576,"8 Kio à 1 Mio"), (1048576,16777216,"1 à 16 Mio")]:
        before, after = median(maxima[a]), median(maxima[b])
        comparisons.append(dict(nom=f"AllReduce de {label}", avant=before/1e6,
            apres=after/1e6, unite="ms",
            source=f"{SOURCE}, detail[].ns → observations.ns, médiane de 15 maxima par tour, {a} puis {b} octets",
            interpretation="Le délai croît avec le volume sur cette paire." if after > before else "Hausse non observée.",
            alternative="Les tailles ont été essayées dans un ordre fixe, un voisin bruyant peut intervenir.",
            test="Alterner les tailles sur trois lancements et comparer les durées des deux rangs."))
    a, b = SIZES[1:]
    comparisons.append(dict(nom="Débit logique de 1 à 16 Mio", avant=a/median(maxima[a]),
        apres=b/median(maxima[b]), unite="Go/s",
        source=f"{SOURCE}, observations.block_B / médiane des maxima de observations.ns",
        interpretation="Le volume utile par seconde inclut les frais de synchronisation.",
        alternative="Le protocole de communication peut changer avec la taille.",
        test="Relever les traces de sélection NCCL et les octets transmis sur chaque interface."))
    return dict(type="Réanalyse d’une archive GPU et maquette locale CPU séparée",
                parametres=parametres, observations=observations, comparaisons=comparisons,
                conclusion="Archive des deux T4 vérifiée. Maquette de non-participation " +
                           ("conforme." if demo_ok else "incohérente, examiner les traces."),
                limites="Une session PyTorch archivée. Les sockets locales ne testent ni NCCL ni la liaison Azure. Nouveau test nccl-tests et RDMA en attente.")


def run(work: Path):
    rows, config = replay(json.loads(Path(__file__).with_name(SOURCE).read_text(encoding="utf-8")))
    for idx in range(4):
        rows.extend(probe(name, idx) for name in ("référence","silence","retour"))
    return analyser(rows, dict(source=SOURCE, archive=config, chauffe_gpu=3, tours_gpu=15,
                               chauffe_cpu_tour=0, repetitions_cpu=3, timeout_cpu_ms=30))
