"""Exécutée dans un unique Pod. Une ligne JSON par phase, sans environnement ni journal applicatif."""
from datetime import datetime, timezone
import json
import os
import subprocess
import threading
import shutil
import time
import uuid as uuidlib


def same_card(cuda_uuid, smi_uuid):
    a, b = [uuidlib.UUID(str(x).lower().removeprefix("gpu-")) for x in (cuda_uuid, smi_uuid)]
    if a != b:
        raise ValueError("CUDA et nvidia-smi ne voient pas la même carte")
    return True


def query(fields, group="gpu"):
    result = subprocess.run(["nvidia-smi", "--query-"+group+"="+fields, "--format=csv,noheader,nounits"],
                            text=True, capture_output=True, check=True, timeout=4)
    return [[x.strip() for x in line.split(",")] for line in result.stdout.splitlines() if line.strip()]


def capture():
    rows = query("uuid,name,driver_version,memory.used,utilization.gpu")
    stamp = datetime.now(timezone.utc).isoformat()
    if len(rows) != 1 or rows[0][1] not in ("Tesla T4", "NVIDIA T4", "T4"):
        raise ValueError("Une T4 visible exigée")
    uuid, model, driver, used, pct = rows[0]
    try:
        pids = [int(p) for g,p in query("gpu_uuid,pid", "compute-apps") if g == uuid]
    except (ValueError, subprocess.SubprocessError):
        pids = None
    return dict(uuid=uuid, modele=model, pilote=driver, mem_mio=int(used), gpu_pct=int(pct),
                pids=pids, echantillon_utc=stamp)


def main():
    import torch
    if torch.cuda.device_count() != 1:
        raise RuntimeError("Une seule carte CUDA requise")
    for cycle in range(1, 4):
        for phase in ("repos","chauffe","calcul","retour"):
            if phase == "retour":
                time.sleep(2)
            result = {}
            n, check = 0, None
            if phase == "chauffe":
                a = torch.ones((2048,2048), device="cuda", dtype=torch.float32)
                out = torch.empty_like(a)
                torch.cuda.synchronize()
            def sample():
                result.update(capture())
            if phase == "calcul":
                sample_timer = threading.Timer(1.5, sample)
                sample_timer.start()
                torch.cuda.synchronize()
            gpu_ms = None
            allocated = None
            if phase in ("calcul","chauffe"):
                begin = torch.cuda.Event(enable_timing=True)
                end = torch.cuda.Event(enable_timing=True)
                begin.record()
            utc = datetime.now(timezone.utc).isoformat()
            start = time.perf_counter()
            if phase in ("calcul","chauffe"):
                while True:
                    for _ in range(3 if phase=="chauffe" else 8):
                        torch.mm(a, a, out=out)
                        n += 1
                    torch.cuda.synchronize()
                    if phase=="chauffe" or time.perf_counter()-start >= 4:
                        break
                end.record()
                end.synchronize()
                duration = time.perf_counter()-start
                gpu_ms = begin.elapsed_time(end)
                allocated = torch.cuda.memory_allocated(0)
                check = out[0,0].item()
                if check != 2048 or out[-1,-1].item() != 2048:
                    raise ValueError("Contrôle numérique")
                if phase=="calcul":
                    sample_timer.join()
                else:
                    sample()
            else:
                time.sleep(1)
                sample()
                time.sleep(1)
                duration = time.perf_counter()-start
            if not result:
                raise RuntimeError("Sonde manquante")
            verified = None
            if n:
                verified = same_card(torch.cuda.get_device_properties(0).uuid, result["uuid"])
            if phase == "calcul":
                offset = (datetime.fromisoformat(result["echantillon_utc"]) - datetime.fromisoformat(utc)).total_seconds()
                if not 0 <= offset <= duration:
                    raise ValueError("Activité hors de la fenêtre de calcul")
            print("LAB1 "+json.dumps(dict(result, debut_utc=utc, phase=phase, cycle=cycle,
                  operations=n, duree_s=duration, controle=check, sync=bool(n), pid=os.getpid(), uuid_cuda_verifie=verified,
                  intervalle_cuda_ms=gpu_ms, tenseurs_octets=allocated,
                  pod_uid=os.environ["POD_UID"], noeud=os.environ["NODE_NAME"],
                  nccl_tests=bool(shutil.which("all_reduce_perf") or os.access("/opt/nccl-tests/build/all_reduce_perf",os.X_OK)),
                  torch=str(torch.__version__), cuda=torch.version.cuda)), flush=True)


if __name__ == "__main__":
    main()
