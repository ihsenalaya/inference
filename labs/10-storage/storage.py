#!/usr/bin/env python3
"""Mesures applicatives sur données synthétiques dans un répertoire temporaire privé."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

BLOCK = 256 * 1024
MIB = 1024 ** 2
clock = time.perf_counter


def describe(root):
    if not root.is_dir():
        raise ValueError("monter ou créer le répertoire de travail avant le test")
    usage = shutil.disk_usage(root)
    fs = None
    if shutil.which("findmnt"):
        p = subprocess.run(["findmnt", "-n", "-o", "FSTYPE", "--target", str(root)],
                           text=True, capture_output=True, timeout=5)
        if p.returncode == 0:
            fs = p.stdout.strip()
    return {"type_fs": fs, "libre_mio": usage.free // MIB, "device": root.stat().st_dev,
            "outils": {tool: bool(shutil.which(tool)) for tool in
                       ("fio", "ior", "mdtest", "nfsstat", "nfsiostat", "iostat", "lfs", "ss")}}


def percentile(samples, ratio):
    return sorted(samples)[math.ceil(len(samples) * ratio) - 1]


def consume_cuda():
    import torch
    if not torch.cuda.is_available():
        raise ValueError("BLOCKED BY HARDWARE — CUDA indisponible")
    if torch.cuda.mem_get_info()[0] < 512 * MIB:
        raise ValueError("marge de mémoire GPU insuffisante")
    weight = torch.eye(512, device="cuda")

    def consume(block):
        x = torch.frombuffer(bytearray(block), dtype=torch.uint8).reshape(512, 512)
        torch.mm(x.to(device="cuda", dtype=torch.float32), weight)
        torch.cuda.synchronize()

    consume(bytes(BLOCK))
    return consume


def consume_cpu(block):
    # La pause représente du calcul, elle n'est pas une mesure de GPU.
    time.sleep(0.003)


def pipeline(files, consume, delay_ms, prefetch):
    costs, waits = [], []

    def load(file):
        start = clock()
        if delay_ms:
            time.sleep(delay_ms / 1000)
        data = file.read_bytes()
        if len(data) != BLOCK:
            raise OSError("bloc incomplet")
        costs.append(clock() - start)
        return data

    t0 = clock()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(load, files[0]) if prefetch else None
        for i, file in enumerate(files):
            begin = clock()
            data = future.result() if prefetch else load(file)
            waits.append(clock() - begin)
            if prefetch and i + 1 < len(files):
                future = pool.submit(load, files[i + 1])
            consume(data)
    duration = clock() - t0
    return {"blocs": len(files), "durée_ms": duration * 1000,
            "chargement_p50_ms": 1000 * percentile(costs, 0.50),
            "chargement_p95_ms": 1000 * percentile(costs, 0.95),
            "attente_consommateur_pct": sum(waits) * 100 / duration,
            "débit_pipeline_mio_s": len(files) * BLOCK / MIB / duration}


def metadata(directory):
    tiny = [directory / f"part-{i}" for i in range(128)]
    for file in tiny:
        file.write_bytes(os.urandom(4096))
    packed = directory / "packed"
    packed.write_bytes(b"".join(p.read_bytes() for p in tiny))
    stats = {}
    for layout, items in [("petits_fichiers", tiny), ("archive", [packed])]:
        start = clock()
        total = sum(p.stat().st_size for p in items)
        stat_time = clock() - start
        start = clock()
        n = sum(len(p.read_bytes()) for p in items)
        duration = clock() - start
        if n != total or n != 128 * 4096:
            raise OSError("taille inattendue pendant la comparaison des métadonnées")
        stats[layout] = {"octets": n, "stat_s": len(items) / stat_time,
                         "ouvertures": len(items), "lecture_ms": duration * 1000,
                         "lectures_logiques_s": len(items) / duration}
    return stats


def sync_dir(root):
    fd = os.open(root, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_checkpoint(root, step, payload, interrupt=False):
    """Le dernier renommage du manifeste publie une génération immuable."""
    binary = root / f"{step}.bin"
    marker = root / f"{step}.json"
    start = clock()
    tmp = binary.with_suffix(".part")
    with tmp.open("xb") as f:
        f.write(payload[:len(payload) // 2] if interrupt else payload)
        f.flush()
        os.fsync(f.fileno())
    if interrupt:
        return None
    tmp.rename(binary)
    sync_dir(root)
    meta = {"step": step, "size": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
    pending = marker.with_suffix(".pending")
    with pending.open("x") as f:
        json.dump(meta, f)
        f.flush()
        os.fsync(f.fileno())
    pending.rename(marker)
    sync_dir(root)
    duration = clock() - start
    return {"étape": step, "durée_ms": duration * 1000,
            "débit_checkpoint_mio_s": len(payload) / MIB / duration}


def recover(root):
    start = clock()
    rejected = []
    for marker in sorted(root.glob("*.json"), key=lambda f: int(f.stem), reverse=True):
        step = int(marker.stem)
        try:
            meta = json.loads(marker.read_text())
            data = marker.with_suffix(".bin").read_bytes()
            if (meta["step"] == step and len(data) == meta["size"]
                    and hashlib.sha256(data).hexdigest() == meta["sha256"]):
                return {"étape_reprise": step, "générations_rejetées": rejected,
                        "restauration_ms": (clock() - start) * 1000}
        except (FileNotFoundError, TypeError, KeyError, ValueError):
            pass
        rejected.append(step)
    raise ValueError("FAILED — aucune génération complète et intègre")


def experiment(root, mib, delay_ms, interruption, cuda, cache):
    consume = consume_cuda() if cuda else consume_cpu
    files = [root / f"batch-{i}" for i in range(mib * 4)]
    for f in files:
        f.write_bytes(os.urandom(BLOCK))
    start = clock()
    size = sum(len(f.read_bytes()) for f in files)
    duration = clock() - start
    if size != mib * MIB:
        raise OSError("jeu incomplet")
    result = {
        "taille_mio": mib, "bloc_kio": BLOCK // 1024,
        "consommateur": "CUDA" if cuda else "CPU simulé, 3 ms par bloc",
        "délai_injecté_ms": delay_ms,
        "lecture_dataset_mio_s": mib / duration,
        "lectures_logiques_s": len(files) / duration,
        "métadonnées": metadata(root),
        "témoin": pipeline(files, consume, 0, False),
        "séquentiel": pipeline(files, consume, delay_ms, False),
        "prélecture": pipeline(files, consume, delay_ms, True),
    }
    if cache:
        with tempfile.TemporaryDirectory(dir=cache, prefix="cache-hpc-") as work:
            start = clock()
            copies = [shutil.copyfile(f, Path(work) / f.name) for f in files]
            result["copie_ms"] = 1000 * (clock() - start)
            if any(a.read_bytes() != b.read_bytes() for a, b in zip(files, copies)):
                raise OSError("copie invalide")
            result["cache_sans_délai"] = pipeline(copies, consume, 0, False)
    payload = os.urandom(size)
    result["checkpoints"] = [write_checkpoint(root, 1, payload),
                             write_checkpoint(root, 2, os.urandom(size), interruption)]
    result["interruption_simulée"] = interruption
    result.update(recover(root))
    if result["étape_reprise"] != (1 if interruption else 2):
        raise ValueError("FAILED — reprise inattendue")
    return result


def external(tool, work):
    if not shutil.which(tool):
        raise ValueError(f"BLOCKED BY ENVIRONMENT — {tool} absent")
    if tool == "fio":
        version = subprocess.check_output(["fio", "--version"], text=True, timeout=5)
        if not version.startswith("fio-"):
            raise ValueError("fio de Jens Axboe requis, vérifier la collision avec Fiona")
        # Fichier privé neuf, taille et nombre de tâches fixes.
        cmd = ["fio", "--name=lab", "--filename=private.bin", "--ioengine=psync",
               "--numjobs=1", "--iodepth=1", "--size=8M", "--bs=4k", "--direct=1",
               "--rw=randread", "--output-format=json"]
    elif tool == "ior":
        cmd = ["ior", "-a", "POSIX", "-w", "-r", "-e", "-b", "8m", "-t", "1m",
               "-i", "1", "-o", "private.ior"]
    else:
        cmd = ["mdtest", "-i", "1", "-n", "128", "-d", str(work)]
    subprocess.run(cmd, check=True, timeout=60, cwd=work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["inspect", "run", "external"])
    parser.add_argument("--root", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--mib", type=int, default=4)
    parser.add_argument("--delay-ms", type=int, default=0)
    parser.add_argument("--simulate-interruption", action="store_true")
    parser.add_argument("--cuda", action="store_true")
    parser.add_argument("--tool", choices=["fio", "ior", "mdtest"])
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.mib <= 16 or not 0 <= args.delay_ms <= 50:
        parser.error("taille de 1 à 16 Mio et délai de 0 à 50 ms uniquement")
    if args.action == "external" and (not args.tool or not args.execute):
        parser.error("--tool et --execute requis")
    if args.cuda and not args.execute:
        parser.error("exécution GPU explicite uniquement, ajouter --execute")
    result = describe(args.root)
    if args.action != "inspect":
        if result["libre_mio"] < 128:
            raise ValueError("128 Mio libres requis pour cet exercice")
        if args.cache:
            result["cache"] = describe(args.cache)
            if result["cache"]["libre_mio"] < 128:
                raise ValueError("128 Mio libres requis dans le cache")
        with tempfile.TemporaryDirectory(dir=args.root.resolve(), prefix="lab-hpc-") as tmp:
            if args.action == "external":
                external(args.tool, Path(tmp))
                return
            result.update(experiment(Path(tmp), args.mib, args.delay_ms,
                                     args.simulate_interruption, args.cuda, args.cache))
    print(json.dumps({"status": "PASSED", **result}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError, RuntimeError, subprocess.SubprocessError) as exc:
        print(str(exc) if str(exc).startswith(("BLOCKED", "FAILED")) else f"FAILED — {exc}",
              file=sys.stderr)
        sys.exit(1)
