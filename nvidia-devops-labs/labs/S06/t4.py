"""Un processus par conteneur de lab réservé. N'alloue aucune ressource."""
import argparse
import datetime
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time

COMMAND = ["/opt/nccl-tests/build/all_reduce_perf", "-b", "8K", "-e", "16M", "-f", "2",
           "-g", "1", "-w", "3", "-n", "15", "-c", "1", "-d", "float", "-o", "sum"]
MISSING = "labnoif987"


def environment(host, leader, port, rank, nic, fault):
    if socket.gethostname() != host or not (1024 <= port <= 65535) or rank not in (0, 1):
        raise ValueError("Identité du conteneur, port ou rang invalide")
    addr = ipaddress.IPv4Address(leader)
    ranges = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    if not any(addr in ipaddress.ip_network(cidr) for cidr in ranges):
        raise ValueError("Adresse privée du rang zéro requise")
    names = {name for _, name in socket.if_nameindex()}
    if not re.fullmatch(r"[a-zA-Z0-9._-]{1,15}", nic) or nic not in names or MISSING in names:
        raise ValueError("Vérifier l’interface réseau du labo")
    env = {k:v for k,v in os.environ.items()
           if k in {"PATH","LD_LIBRARY_PATH","CUDA_VISIBLE_DEVICES","NVIDIA_VISIBLE_DEVICES"}}
    env.update(NCCL_COMM_ID=f"{addr}:{port}", NCCL_TESTS_COMM_NRANKS="2",
               NCCL_TESTS_COMM_RANK=str(rank), NCCL_TESTS_COMM_LOCAL_RANK="0",
               NCCL_DEBUG="INFO", NCCL_IB_DISABLE="1", NCCL_NET="Socket",
               NCCL_SOCKET_IFNAME="=" + (MISSING if fault else nic))
    return env


def sanitise(log):
    # Ne sortir ni les IP ni les lignes brutes potentiellement identifiantes.
    rows = [line.strip() for line in log.splitlines()
            if re.fullmatch(r"\s*\d+\s+\d+\s+float\s+sum\s+[-\d]+(?:\s+(?:[-+.eE\d]+|N/A)){8,}\s*",line)]
    checks = re.findall(r"Out of bounds values\s*:\s*(\d+)", log)
    return dict(rows=rows, network_socket="NET/Socket" in log,
                two_ranks=bool(re.search(r"\bnranks\s+2\b",log)),
                wrong=[int(x) for x in checks], socket_warning=bool(re.search(
                    r"no socket interface|no usable listening interface|no usable.*interface", log, re.I)),
                nccl_versions=sorted(set(re.findall(r"NCCL version ([\d.+-]+)",log))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-host", required=True)
    parser.add_argument("--leader", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--rank", type=int, choices=[0,1], required=True)
    parser.add_argument("--nic", required=True)
    parser.add_argument("--fault", action="store_true")
    args = parser.parse_args()
    env = environment(args.approved_host, args.leader, args.port, args.rank, args.nic, args.fault)
    if not Path(COMMAND[0]).is_file():
        raise SystemExit("Binaire non MPI manquant")
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
                         capture_output=True, text=True, timeout=5, check=True).stdout.strip()
    if not re.fullmatch(r"(?:Tesla|NVIDIA) T4,\s*[\d.]+", gpu):
        raise SystemExit("Une seule T4 dédiée est requise")
    start = time.monotonic()
    report = dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  rank=args.rank, nic=env["NCCL_SOCKET_IFNAME"], fault=args.fault, gpu=gpu,
                  command=COMMAND, timeout_s=75)
    try:
        proc = subprocess.run(COMMAND, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=75, text=True, errors="replace")
        report.update(code=proc.returncode, **sanitise(proc.stdout))
    except subprocess.TimeoutExpired as e:
        report.update(code=124, **sanitise((e.stdout or b"").decode(errors="replace")))
    report["duration_s"] = time.monotonic()-start
    print(json.dumps(report, ensure_ascii=False))
    if args.fault:
        return 0 if report["code"] not in (0,124) and report["socket_warning"] else 2
    valid = (report["code"] == 0 and report["network_socket"] and report["two_ranks"]
             and not any(report["wrong"]))
    if args.rank == 0:
        sizes = {int(row.split()[0]) for row in report["rows"]}
        valid = valid and report["wrong"] == [0] and {8192,1048576,16777216} <= sizes
    return 0 if valid else 2


if __name__ == "__main__":
    raise SystemExit(main())
