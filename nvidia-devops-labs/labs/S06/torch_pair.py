"""Deux Pods préalloués. Fichier autonome injectable comme argument de python3 -c."""
import datetime as dt
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import time

CASES = ("temoin", "defaut", "retour")
MISSING = "lababsent987"

CHILD = r'''
import datetime as dt
import json
import os
import time
import torch
import torch.distributed as dist

def send(kind, **values):
    print("PAIR_JSON " + json.dumps(dict(kind=kind, at=dt.datetime.now(dt.timezone.utc).isoformat(),
                                         **values)), flush=True)

r = int(os.environ["RANK"])
if torch.cuda.device_count() != 1 or not dist.is_nccl_available():
    raise RuntimeError("gpu_or_nccl")
dev = torch.device("cuda", 0)
torch.cuda.set_device(dev)
name = torch.cuda.get_device_name(0)
if name not in ("Tesla T4", "NVIDIA T4"):
    raise RuntimeError("t4_required")
v = torch.tensor([2.+r], device=dev) * torch.tensor([4.+r], device=dev)
local = v.item()
if local != (8.,15.)[r]:
    raise RuntimeError("cuda_local")
send("local", gpu=name, visible=1, torch=str(torch.__version__), cuda=torch.version.cuda,
     nccl=list(torch.cuda.nccl.version()), result=local)
dist.init_process_group("nccl", init_method="env://", rank=r, world_size=2,
                        timeout=dt.timedelta(seconds=110 if os.environ["PAIR_CASE"]=="temoin" else 45), device_id=dev)
try:
    dist.all_reduce(v, op=dist.ReduceOp.SUM)
    torch.cuda.synchronize()
    if v.item() != 23.:
        raise RuntimeError("bad_sum")
    send("sum", output=v.item())
    if os.environ["PAIR_CASE"] != "defaut":
        for size in (8192, 1048576, 16777216):
            arr = torch.empty(size//4, dtype=torch.float32, device=dev)
            samples = []
            for _ in range(18):
                arr.fill_(r + 1)
                dist.barrier(device_ids=[0])
                torch.cuda.synchronize()
                start = time.perf_counter_ns()
                dist.all_reduce(arr, op=dist.ReduceOp.SUM)
                torch.cuda.synchronize()
                samples.append(time.perf_counter_ns()-start)
                if not torch.all(arr == 3.).item():
                    raise RuntimeError("bad_sum")
            send("measurement", op="all_reduce", block_B=size, ns=samples[3:],
                 warmup_ns=samples[:3], checks=18, dtype="float32", value=3)
    dist.barrier(device_ids=[0])
    torch.cuda.synchronize()
finally:
    dist.destroy_process_group()
'''


def send(rank, case, kind, **kw):
    kw.setdefault("at", dt.datetime.now(dt.timezone.utc).isoformat())
    print("OBS " + json.dumps(dict(rank=rank, case=case, kind=kind, **kw)), flush=True)


def config():
    rank = int(os.environ["RANK"])
    port = int(os.getenv("MASTER_PORT", "29500"))
    ip = ipaddress.IPv4Address(os.environ["MASTER_ADDR"])
    if rank not in (0, 1) or not 1024 <= port <= 65533:
        raise ValueError()
    if not any(ip in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
        raise ValueError()
    if MISSING in {name for _, name in socket.if_nameindex()}:
        raise ValueError()
    return rank, port


def classify(log):
    if re.search(r"no socket interface|no usable listening interface|no usable.*interface|"
                 r"no suitable interface|no network interface|no interfaces? found", log, re.I):
        return "interface_absente"
    if re.search(r"connection (closed|reset)|peer closed|remote process exited|remote error|"
                 r"connection was (?:likely )?closed|failed to recv, got 0 bytes|"
                 r"socket got closed|connection aborted by peer|broken pipe",log,re.I):
        return "pair_interrompu"
    if re.search(r"timed out|timeout expired", log, re.I):
        return "expiration"
    if "bad_sum" in log:
        return "somme_invalide"
    return "non_classe"


def main():
    try:
        rank, port = config()
    except Exception:
        print("OBS " + json.dumps(dict(kind="finish", case="session", status="CONFIG_ERROR")))
        return 2
    success = True
    for i, case in enumerate(CASES):
        env = {k:v for k,v in os.environ.items() if not k.startswith(("NCCL_", "TORCH_NCCL_"))}
        env.update(MASTER_PORT=str(port+i), WORLD_SIZE="2", PAIR_CASE=case,
                   NCCL_IB_DISABLE="1", NCCL_NET="Socket", NCCL_DEBUG="INFO",
                   PYTHONUNBUFFERED="1", NCCL_DEBUG_SUBSYS="INIT,NET,GRAPH")
        if case == "defaut":
            env["NCCL_SOCKET_IFNAME"] = "=" + MISSING
        t0 = time.monotonic()
        try:
            p = subprocess.run([sys.executable, "-c", CHILD], env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, timeout=140 if case=='temoin' else 75)
            code, out = p.returncode, p.stdout
        except subprocess.TimeoutExpired as e:
            code, out = 124, e.stdout or b""
        log = out.decode("utf-8", errors="replace")
        result = local = None
        measurements = 0
        for line in log.splitlines():
            if not line.startswith("PAIR_JSON "):
                continue
            data = json.loads(line[10:])
            kind = data.pop("kind")
            if kind == "local":
                local = data["result"]
                if i == 0:
                    send(rank, "session", kind, **data)
            if kind == "sum":
                result = data["output"]
            if kind == "measurement":
                send(rank, case, kind, **data)
                measurements += 1
        error = "expiration" if code == 124 else classify(log) if code else None
        socket_seen = "NET/Socket" in log
        nics = sorted(set(re.findall(r"(?:Bootstrap\s*:\s*Using\s+|NET/Socket\s*:\s*Using\s+\[\d+\])([a-zA-Z][a-zA-Z0-9_-]{0,14}):", log)))
        if case == "defaut":
            ok = (code != 0 and error in ("interface_absente", "pair_interrompu")
                  and local is not None and result is None)
        else:
            ok = code == 0 and result == 23 and measurements == 3 and socket_seen
        success &= ok
        signals=[word for word in ("DistNetworkError","DistBackendError","DistStoreError","ncclSystemError",
                 "TCPStore","ncclUniqueId","NCCL unique ID","got 0 bytes","Connection reset",
                 "connection was likely closed","Broken pipe","no socket interface","connection closed")
                 if word.lower() in log.lower()]
        send(rank, case, "status", code=code, ok=ok, error=error, local=local, signaux=signals,
             output=result, socket=socket_seen, interfaces=nics, forced_missing=case=="defaut",
             elapsed_s=round(time.monotonic()-t0, 6))
    send(rank, "session", "finish", status="PASSED" if success else "INCOMPLETE")
    return 0 if success else 2


if __name__ == "__main__":
    raise SystemExit(main())
