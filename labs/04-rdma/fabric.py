#!/usr/bin/env python3
"""Inventaire local, lecture de traces NCCL et essais réseau à déclenchement explicite."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

TOOLS = {
    "ibstat": ["ibstat"], "verbs": ["ibv_devinfo"],
    "liens": ["rdma", "link", "show"], "compteurs": ["rdma", "statistic", "show"],
    "gpu": ["nvidia-smi", "topo", "-m"], "pci": ["lspci", "-nn"],
    "numa": ["numactl", "--hardware"], "gds": ["gdscheck", "-p"],
}
BENCH = {"tcp": "iperf3", "write": "ib_write_bw", "read": "ib_read_bw",
         "nccl": "all_reduce_perf"}


def probe(argv):
    if not shutil.which(argv[0]):
        return {"status": "BLOCKED BY ENVIRONMENT", "motif": argv[0] + " absent"}
    try:
        p = subprocess.run(argv, capture_output=True, timeout=6, text=True, errors="replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"status": "FAILED", "motif": str(e)}
    return {"status": "PASSED" if p.returncode == 0 else "FAILED",
            "code": p.returncode, "sortie": (p.stdout + p.stderr).strip()[:8192]}


def ports(base=Path("/sys/class/infiniband")):
    found = []
    for path in sorted(base.glob("*/ports/[0-9]*")):
        row = {"hca": path.parents[1].name, "port": int(path.name)}
        for key in ("state", "rate", "link_layer", "phys_state"):
            try:
                row[key] = (path / key).read_text().strip()
            except OSError:
                row[key] = None
        row["actif"] = row["state"] == "4: ACTIVE"
        found.append(row)
    return found


def inspect():
    inventory = ports()
    verbs = any(Path("/dev/infiniband").glob("uverbs*"))
    if not inventory:
        blocker = "BLOCKED BY HARDWARE"
    elif not verbs or not any(p["actif"] for p in inventory):
        blocker = "BLOCKED BY ENVIRONMENT"
    else:
        blocker = "NOT TESTED"
    return {"inventaire": "PASSED", "mesure_rdma": blocker,
            "ports_visibles": inventory, "uverbs_visible": verbs,
            "outils": {tool: bool(shutil.which(tool)) for tool in BENCH.values()},
            "diagnostics": {k: probe(cmd) for k, cmd in TOOLS.items()}}


def analyse(lines):
    # Une annonce d'interface au bootstrap ne prouve pas le trajet des données.
    counts = {"socket": 0, "ib": 0, "gdrdma": 0}
    for line in lines:
        match = re.search(r"\bvia\s+NET/(Socket|IB)(?=[/\s]|$)", line, re.I)
        if match:
            route = match[1].lower()
            counts[route] += 1
            if route == "ib" and re.search(r"\bGDRDMA\b", line[match.end():], re.I):
                counts["gdrdma"] += 1
    if counts["socket"] and counts["ib"]:
        label = "MIXTE"
    elif counts["socket"]:
        label = "SOCKET"
    elif counts["ib"]:
        label = "VERBS"
    else:
        label = "INDÉTERMINÉ"
    return {"indices": counts, "transport_observé": label, "débit_rdma": "NOT TESTED"}


def private_ip(value):
    addr = ipaddress.IPv4Address(value)
    if not any(addr in ipaddress.ip_network(net) for net in
               ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8"]):
        raise argparse.ArgumentTypeError("IP privée ou locale du lab attendue")
    return str(addr)


def prepare(args):
    tool = BENCH[args.kind]
    if not args.execute:
        raise ValueError("ajouter --execute uniquement pour un essai isolé autorisé")
    if args.cuda_index is not None and args.kind not in ("write", "read"):
        raise ValueError("--cuda-index ne concerne que les tests verbs")
    if not shutil.which(tool):
        raise ValueError(tool + " absent du PATH")
    if args.kind == "nccl":
        if args.peer or args.bind or args.server:
            raise ValueError("nccl local uniquement, voir la procédure MPI pour deux hôtes")
        gpu = probe(["nvidia-smi", "-L"])
        if gpu["status"] != "PASSED" or len(re.findall(r"^GPU \d+:", gpu["sortie"], re.M)) < 2:
            raise ValueError("deux GPU locaux visibles requis pour ce test")
        return [tool, "-b", "8K", "-e", "16M", "-f", "2", "-g", "2", "-w", "2", "-n", "5"]
    if not (args.server or args.peer):
        raise ValueError("indiquer --server ou --peer IP")
    if args.kind == "tcp":
        if args.server and not args.bind:
            raise ValueError("--bind IP privée requis sur le serveur TCP")
        bind = ["-B", args.bind] if args.bind else []
        return [tool, "-J"] + bind + (["-s", "-1"] if args.server else
                                      ["-c", args.peer, "-t", "3", "-b", "100M"])
    if args.bind:
        raise ValueError("--bind concerne seulement iperf3")
    port = next((p for p in ports() if p["hca"] == args.hca and p["port"] == args.port), None)
    if not port or not port["actif"] or not any(Path("/dev/infiniband").glob("uverbs*")):
        raise ValueError("HCA et port actifs avec accès à uverbs requis, vérifier inspect")
    cmd = [tool, "-d", args.hca, "-i", str(args.port), "-s", "65536", "-n", "256", "--report_gbits"]
    if port["link_layer"] == "Ethernet":
        if args.gid is None or not 0 <= args.gid <= 255:
            raise ValueError("choisir --gid INDEX après vérification RoCE v2")
        gid_type = (Path("/sys/class/infiniband") / args.hca / "ports" / str(args.port)
                    / "gid_attrs/types" / str(args.gid))
        if gid_type.read_text().strip() != "RoCE v2":
            raise ValueError("type de GID incompatible avec RoCE v2")
        cmd.extend(["-x", str(args.gid)])
    elif port["link_layer"] != "InfiniBand":
        raise ValueError("type de lien inconnu")
    if args.cuda_index is not None:
        # Le pilote peut voir des cartes que le runtime CUDA masque.
        index = args.cuda_index
        if index < 0 or "--use_cuda=" not in probe([tool, "--help"]).get("sortie", ""):
            raise ValueError("vérifier l’index et le support CUDA du binaire perftest")
        runtime = probe([sys.executable, "-B", "-c",
                         "import torch; print(torch.cuda.device_count())"])
        if (runtime["status"] != "PASSED" or not runtime["sortie"].isdecimal()
                or index >= int(runtime["sortie"])):
            raise ValueError("index CUDA non confirmé dans cet environnement PyTorch")
        cmd.append(f"--use_cuda={index}")
    return cmd + ([args.peer] if args.peer else [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("inspect")
    replay = actions.add_parser("replay")
    replay.add_argument("log", nargs="?", type=Path)
    bench = actions.add_parser("bench")
    bench.add_argument("kind", choices=BENCH)
    side = bench.add_mutually_exclusive_group()
    side.add_argument("--server", action="store_true")
    side.add_argument("--peer", type=private_ip)
    bench.add_argument("--bind", type=private_ip)
    bench.add_argument("--hca")
    bench.add_argument("--port", type=int, default=1)
    bench.add_argument("--gid", type=int)
    bench.add_argument("--cuda-index", type=int, help="buffer GPU explicite pour perftest")
    bench.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.action == "inspect":
        result = inspect()
    elif args.action == "replay":
        if args.log:
            with args.log.open(errors="replace") as log:
                result = analyse(log)
        else:
            samples = {
                "amorçage": ["NCCL INFO Bootstrap : Using eth0", "NCCL INFO NET/IB : Using mlx5_0"],
                "tcp": ["NCCL INFO Channel 00 : 0 -> 1 via NET/Socket/0"],
                "verbs": ["NCCL INFO Channel 00 : 0 -> 1 via NET/IB/0"],
                "gpu": ["NCCL INFO Channel 00 : 0 -> 1 via NET/IB/0/GDRDMA"],
            }
            result = {"exemples_fictifs": {k: analyse(v) for k, v in samples.items()}}
    else:
        try:
            cmd = prepare(args)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        env = os.environ.copy()
        if args.kind == "nccl":
            env.update(NCCL_DEBUG="INFO", NCCL_DEBUG_SUBSYS="INIT,NET,GRAPH")
        print("Essai limité à 45 s", *cmd, file=sys.stderr, flush=True)
        try:
            return subprocess.run(cmd, env=env, timeout=45).returncode
        except subprocess.TimeoutExpired:
            print("FAILED — délai dépassé, vérifier le pair", file=sys.stderr)
            return 124
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as exc:
        sys.exit(f"FAILED — {exc}")
