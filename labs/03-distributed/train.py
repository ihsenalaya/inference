#!/usr/bin/env python3
"""Mini-entraînement reproductible sur un ou deux rangs. Lancement par torchrun."""
import argparse
from datetime import timedelta
import json
import os
from pathlib import Path
import statistics
import sys
import time


def parse(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--strategy", choices=["single", "ddp", "fsdp"], default="ddp")
    p.add_argument("--steps", type=int, default=4, help="Nombre total de pas, reprise incluse")
    p.add_argument("--batch", type=int, default=16, help="Nombre d'exemples par rang")
    p.add_argument("--checkpoint", type=Path, help="Nouveau dossier pour la sauvegarde, partagé si deux hôtes")
    p.add_argument("--resume", type=Path, help="Reprendre un dossier de confiance créé avec --checkpoint")
    p.add_argument("--report", type=Path, help="Nouveau fichier JSON écrit par le rang 0")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--slow-rank", type=int, choices=[0, 1], help="Attente artificielle de 250 ms, rang local CPU")
    group.add_argument("--interrupt-once", action="store_true", help="Un départ de worker contrôlé à mi-parcours sur CPU")
    a = p.parse_args(argv)
    if not (1 <= a.steps <= 200 and 1 <= a.batch <= 128):
        p.error("Bornes du lab : steps 1..200, batch local 1..128")
    if a.interrupt_once and (not a.checkpoint or a.resume or a.steps < 2):
        p.error("--interrupt-once exige --checkpoint neuf, au moins 2 pas et pas de --resume")
    if a.strategy == "fsdp" and a.device != "cuda":
        p.error("Le profil FSDP2 de ce lab demande deux GPU")
    return a


def topology(a):
    world = int(os.getenv("WORLD_SIZE", "0"))
    local_world = int(os.getenv("LOCAL_WORLD_SIZE", "0"))
    local = int(os.getenv("LOCAL_RANK", "-1"))
    rank = int(os.getenv("RANK", "-1"))
    if (world not in (1, 2) or not 1 <= local_world <= world or
            not 0 <= local < local_world or not 0 <= rank < world):
        raise ValueError("Utiliser torchrun avec 1 ou 2 processus au total")
    if (a.strategy == "single") != (world == 1):
        raise ValueError("Un rang exige --strategy single. DDP et FSDP utilisent exactement deux rangs")
    if a.slow_rank is not None or a.interrupt_once:
        if not (world == local_world == 2 and a.device == "cpu"):
            raise ValueError("Incident réservé à deux rangs CPU sur le même hôte")
    if a.interrupt_once and os.getenv("TORCHELASTIC_MAX_RESTARTS") != "1":
        raise ValueError("Donner --max-restarts=1 à torchrun")
    return rank, world, local


def sync(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def barrier(device):
    dist.barrier()
    sync(device)


def collectives(rank, world, device):
    # Le test numérique et l'échauffement précèdent les cinq chronométrages.
    payload = torch.full((256 * 1024,), float(rank + 1), device=device)
    gathered = torch.empty(world * payload.numel(), device=device)
    out = torch.empty_like(payload)
    tests = {
        "all_reduce": (lambda: dist.all_reduce(out), out, world * (world + 1) / 2),
        "broadcast": (lambda: dist.broadcast(out, 0), out, 1),
        "reduce_scatter": (lambda: dist.reduce_scatter_tensor(out, gathered), out, world * (world + 1) / 2),
        "all_gather": (lambda: dist.all_gather_into_tensor(gathered, payload), gathered, None),
    }
    durations = {}
    for name, (op, target, expected) in tests.items():
        durations[name] = []
        for iteration in range(6):
            out.copy_(payload)
            if name == "reduce_scatter":
                gathered.fill_(rank + 1)
            barrier(device)
            start = time.perf_counter()
            op()
            sync(device)
            elapsed = time.perf_counter() - start
            if iteration:
                durations[name].append(elapsed)
            elif expected is not None:
                if not torch.all(target == expected).item():
                    raise RuntimeError(f"Résultat incorrect pour {name}")
            else:
                for i, block in enumerate(gathered.chunk(world)):
                    if not torch.all(block == i + 1).item():
                        raise RuntimeError(f"AllGather incorrect au rang {i}")
    metrics = {}
    for name, samples in durations.items():
        # Rang le plus lent à chaque répétition, puis médiane des cinq.
        t = torch.tensor(samples, device=device, dtype=torch.float64)
        dist.all_reduce(t, op=dist.ReduceOp.MAX)
        elapsed = statistics.median(t.tolist())
        volume = payload.numel() * payload.element_size()
        if name in ("all_gather", "reduce_scatter"):
            volume *= world
        metrics[name] = {"median_ms": elapsed * 1e3, "logical_B": volume,
                         "logical_GB_s": volume / elapsed / 1e9}
    return metrics


def state(model, optimizer):
    weights, optim = get_state_dict(model, optimizer)
    return {"model": weights, "optimizer": optim}


def save(folder, model, optimizer, step, signature, device):
    barrier(device)
    start = time.perf_counter()
    if dist.get_rank() == 0:
        folder.mkdir(mode=0o700, exist_ok=False)
    barrier(device)
    dcp.save(state(model, optimizer), checkpoint_id=folder)
    barrier(device)
    if dist.get_rank() == 0:
        temp = folder / "pending.json"
        temp.write_text(json.dumps({"completed": step, "config": signature}), encoding="utf-8")
        temp.rename(folder / "complete.json")
    barrier(device)
    return (time.perf_counter() - start) * 1000


def load(folder, model, optimizer, signature, steps):
    meta = json.loads((folder / "complete.json").read_text(encoding="utf-8"))
    done = meta["completed"]
    if meta["config"] != signature or not 0 < done < steps:
        raise ValueError("Checkpoint incompatible ou pas final déjà atteint")
    buf = state(model, optimizer)
    dcp.load(buf, checkpoint_id=folder)
    set_state_dict(model, optimizer, model_state_dict=buf["model"], optim_state_dict=buf["optimizer"])
    return done


def train(a, rank, world, device):
    restart = int(os.getenv("TORCHELASTIC_RESTART_COUNT", "0"))
    if restart and not a.interrupt_once:
        raise ValueError("Reprise explicite requise avec --resume hors exercice élastique")
    if a.checkpoint and a.checkpoint.exists() and not restart:
        raise FileExistsError(f"Dossier de sauvegarde existant : {a.checkpoint}")
    signature = dict(torch_version=str(torch.__version__), strategy=a.strategy, world_size=world,
                     device=a.device, batch_per_rank=a.batch, model="linear512-v1", seed=73)
    metrics = collectives(rank, world, device) if world > 1 else {}
    torch.manual_seed(signature["seed"])
    model = torch.nn.Sequential(torch.nn.Linear(512, 512), torch.nn.GELU(),
                                torch.nn.Linear(512, 512)).to(device)
    if a.strategy == "ddp":
        model = torch.nn.parallel.DistributedDataParallel(
            model, device_ids=[device.index] if a.device == "cuda" else None)
    if a.strategy == "fsdp":
        from torch.distributed.fsdp import fully_shard
        fully_shard(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    resume = a.checkpoint if restart else a.resume
    done = load(resume, model, optimizer, signature, a.steps) if resume else 0
    data_ms = forward_ms = backward_ms = 0.0
    if a.device == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    barrier(device)
    start = time.perf_counter()
    for step in range(done, a.steps):
        tick = time.perf_counter()
        if rank == a.slow_rank and step == done:
            time.sleep(.25)
        # Même lot global pour 1 x 32 ou 2 x 16. Chaque rang utilise sa tranche.
        rng = torch.Generator().manual_seed(signature["seed"] + 1 + step)
        x, y = [torch.randn(world * a.batch, 512, generator=rng)
                .chunk(world)[rank].to(device) for _ in range(2)]
        optimizer.zero_grad(set_to_none=True)
        sync(device)
        ready = time.perf_counter()
        loss = torch.nn.functional.mse_loss(model(x), y)
        sync(device)
        forward = time.perf_counter()
        loss.backward()
        optimizer.step()
        sync(device)
        end = time.perf_counter()
        data_ms += (ready - tick) * 1000
        forward_ms += (forward - ready) * 1000
        backward_ms += (end - forward) * 1000
        if a.interrupt_once and not restart and step + 1 == a.steps // 2:
            ms = save(a.checkpoint, model, optimizer, step + 1, signature, device)
            if rank == 1:
                print(json.dumps({"exercise": "worker_exit", "completed": step + 1,
                                  "checkpoint_ms": ms}), file=sys.stderr, flush=True)
                raise SystemExit(75)  # seul ce processus du lab quitte en erreur
            return
    duration = time.perf_counter() - start
    avg_loss = loss.detach().clone()
    dist.all_reduce(avg_loss)
    avg_loss /= world
    if not torch.isfinite(avg_loss).item():
        raise RuntimeError("Perte non finie")
    peak = torch.cuda.max_memory_allocated() if a.device == "cuda" else -1
    row = torch.tensor([duration, data_ms, forward_ms, backward_ms, peak],
                       dtype=torch.float64, device=device)
    rows = [torch.empty_like(row) for _ in range(world)]
    dist.all_gather(rows, row)
    keys = ["train_s", "input_ms", "forward_ms", "backward_step_ms", "peak_allocated_B"]
    ranks = [dict(zip(keys, row.tolist())) for row in rows]
    if a.device == "cpu":
        for info in ranks:
            info["peak_allocated_B"] = None
    ms = None
    if a.checkpoint and not a.interrupt_once:
        ms = save(a.checkpoint, model, optimizer, a.steps, signature, device)
    if rank == 0:
        report = dict(signature, status="PASSED", backend=dist.get_backend(),
                      gpu=torch.cuda.get_device_name(device) if a.device == "cuda" else None,
                      global_batch=world * a.batch, steps=a.steps, resumed_from=done, restarts=restart,
                      simulated_slow_rank=a.slow_rank, checkpoint_ms=ms,
                      examples_s=(a.steps - done) * world * a.batch / max(r["train_s"] for r in ranks),
                      loss=avg_loss.item(), collectives=metrics, ranks=ranks)
        data = json.dumps(report, indent=2)
        if a.report:
            with a.report.open("x", encoding="utf-8") as out:
                out.write(data + "\n")
        print(data, flush=True)


def main(a):
    rank, world, local = topology(a)
    torch.set_num_threads(1)
    if a.device == "cuda":
        if not dist.is_nccl_available() or torch.version.cuda is None:
            raise RuntimeError("BLOCKED BY ENVIRONMENT : build PyTorch sans CUDA ou NCCL")
        if not torch.cuda.is_available() or local >= torch.cuda.device_count():
            raise RuntimeError("BLOCKED BY HARDWARE : vérifier carte, pilote et rang local")
        if torch.cuda.device_count() != int(os.environ["LOCAL_WORLD_SIZE"]):
            raise RuntimeError("Exposer exactement un GPU dédié par rang local")
        torch.cuda.set_device(local)
        device = torch.device("cuda", local)
        if torch.cuda.mem_get_info()[0] < 1024 ** 3:
            raise RuntimeError("Moins de 1 GiB libre sur la carte du rang")
    else:
        device = torch.device("cpu")
        if not dist.is_gloo_available():
            raise RuntimeError("BLOCKED BY ENVIRONMENT : Gloo absent")
    dist.init_process_group("nccl" if a.device == "cuda" else "gloo",
                            timeout=timedelta(seconds=90), device_id=device if a.device == "cuda" else None)
    try:
        if a.device == "cuda" and world > 1:
            capability = torch.tensor(torch.cuda.get_device_capability(device), device=device)
            peers = [torch.empty_like(capability) for _ in range(world)]
            dist.all_gather(peers, capability)
            if any(not torch.equal(p, capability) for p in peers):
                raise RuntimeError("Architectures CUDA différentes, comparaison refusée")
        train(a, rank, world, device)
    finally:
        dist.destroy_process_group()


if __name__ == "__main__":
    args = parse()
    try:
        import torch
        import torch.distributed as dist
        import torch.distributed.checkpoint as dcp
        from torch.distributed.checkpoint.state_dict import get_state_dict, set_state_dict
    except ImportError as error:
        sys.exit(f"BLOCKED BY ENVIRONMENT : {error}")
    main(args)
