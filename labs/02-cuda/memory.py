#!/usr/bin/env python3
"""Compare des pas d'entraînement équivalents, sans téléchargement de modèle."""
import argparse
from contextlib import nullcontext
import gc
import json
import math
from pathlib import Path
import sys
import time

MiB = 2 ** 20


def parse(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--batch", type=int, choices=[8, 16, 32, 64, 128], default=32)
    p.add_argument("--artifacts", type=Path, help="Nouveau dossier privé pour profil, résumé et plan mémoire")
    p.add_argument("--allocator-demo", action="store_true", help="Rétention et blocs libres, 12 MiB de tenseurs maximum")
    p.add_argument("--isolated-oom", action="store_true", help="Processus dédié uniquement, plafond de 32 MiB")
    a = p.parse_args(argv)
    if a.isolated_oom or a.allocator_demo:
        if a.device != "cuda":
            p.error("Les exercices d'allocateur demandent explicitement --device cuda")
        if a.isolated_oom and (a.allocator_demo or a.artifacts):
            p.error("Exécuter --isolated-oom seul dans un nouveau processus")
    return a


def memory():
    stats = torch.cuda.memory_stats()
    return dict(allocated_B=torch.cuda.memory_allocated(), reserved_B=torch.cuda.memory_reserved(),
                inactive_split_B=stats.get("inactive_split_bytes.all.current"),
                peak_B=torch.cuda.max_memory_allocated(), retries=stats.get("num_alloc_retries"),
                oom=stats.get("num_ooms"))


def dump(path, stage):
    if path:
        # Pas d'adresses, de piles d'appels ni de contenu des tenseurs dans l'export.
        segments = [{"bytes": s["total_size"], "active_B": s["active_size"],
                     "blocks": [[b["state"], b["size"]] for b in s["blocks"]]}
                    for s in torch.cuda.memory_snapshot()]
        (path / (stage + ".json")).write_text(json.dumps(segments), encoding="utf-8")
        (path / (stage + ".txt")).write_text(torch.cuda.memory_summary(), encoding="utf-8")


def allocator_demo(path):
    if torch.cuda.get_allocator_backend() != "native":
        raise RuntimeError("Cet exercice exige l'allocateur natif de PyTorch")
    rows = {}
    keep = []
    torch.cuda.reset_peak_memory_stats()
    rows["start"] = memory()
    for i in range(16):
        keep.append(torch.empty(768 * 1024, dtype=torch.uint8, device="cuda"))
        if i in (3, 7, 15):
            rows["live_" + str(i + 1)] = memory()
    del keep[::2]
    rows["holes"] = memory()
    dump(path, "holes")
    torch.cuda.empty_cache()
    rows["still_live"] = memory()
    keep.clear()
    rows["released"] = memory()
    torch.cuda.empty_cache()
    rows["after_empty_cache"] = memory()
    return rows


def isolated_oom():
    if torch.cuda.get_allocator_backend() != "native":
        raise RuntimeError("Plafond pédagogique réservé à l'allocateur natif")
    total = torch.cuda.get_device_properties(0).total_memory
    torch.cuda.set_per_process_memory_fraction(32 * MiB / total, 0)
    try:
        # Une seule tentative. Aucun remplissage itératif de la carte.
        trial = torch.empty(64 * MiB, dtype=torch.uint8, device="cuda:0")
        del trial
    except torch.cuda.OutOfMemoryError:
        return {"expected_allocator_oom": True, "limit_MiB": 32, "requested_MiB": 64,
                "after": memory()}
    raise RuntimeError("Limite non observée, arrêter sans augmenter la taille")


def experiment(device, batch, micro, precision, recompute=False, trace=None):
    from torch.utils.checkpoint import checkpoint_sequential
    from torch.profiler import ProfilerActivity, profile
    torch.manual_seed(17)
    model = torch.nn.Sequential(*[layer for _ in range(6)
                                  for layer in (torch.nn.Linear(512, 512), torch.nn.GELU())]).to(device)
    x = torch.randn(batch, 512).to(device)
    y = torch.randn(batch, 512).to(device)
    cuda = device == "cuda"
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
    scale = torch.amp.GradScaler("cuda", enabled=precision == "float16", init_scale=1024)
    if cuda:
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
    activities = [ProfilerActivity.CPU]
    if cuda:
        activities.append(ProfilerActivity.CUDA)
    capture = (profile(activities=activities, profile_memory=True, record_shapes=True)
               if trace else nullcontext())
    with capture as prof:
        start = time.perf_counter()
        loss_total = torch.zeros((), device=device)
        for part, target in zip(x.split(micro), y.split(micro)):
            with torch.autocast(device, dtype=getattr(torch, precision), enabled=precision != "float32"):
                pred = (checkpoint_sequential(model, 3, part, use_reentrant=False)
                        if recompute else model(part))
                loss = torch.nn.functional.mse_loss(pred, target) / (batch // micro)
            loss_total.add_(loss.detach())
            scale.scale(loss).backward()
            del loss, pred
        scale.unscale_(optimizer)
        grad = torch.linalg.vector_norm(model[-2].weight.grad)
        scale.step(optimizer)
        scale.update()
        if cuda:
            torch.cuda.synchronize()
        elapsed = (time.perf_counter() - start) * 1000
    if trace:
        prof.export_chrome_trace(str(trace / "trace.json"))
    if cuda:
        dump(trace, "trained")
    if not (math.isfinite(grad.item()) and math.isfinite(loss_total.item())):
        raise RuntimeError("Gradient ou perte non fini")
    return dict(batch=batch, micro=micro, precision=precision, checkpoint=recompute,
                elapsed_ms=elapsed, loss=loss_total.item(), last_grad_norm=grad.item(),
                memory=memory() if cuda else None)


def run(a):
    device = a.device
    torch.set_num_threads(1)
    result = dict(torch_version=str(torch.__version__), device=device)
    if device == "cuda":
        if not torch.cuda.is_available():
            return dict(result, status="BLOCKED BY HARDWARE" if torch.version.cuda else "BLOCKED BY ENVIRONMENT",
                        reason="CUDA indisponible dans ce processus, vérifier build, pilote et carte")
        if torch.cuda.device_count() != 1:
            raise RuntimeError("Exposez exactement une carte dédiée avec CUDA_VISIBLE_DEVICES")
        torch.cuda.set_device(0)
        free, _ = torch.cuda.mem_get_info()
        result.update(gpu=torch.cuda.get_device_name(), free_before_B=free,
                      allocator=torch.cuda.get_allocator_backend())
        if free < 1024 * MiB:
            raise RuntimeError("Moins de 1 GiB libre, essai annulé")
        if a.isolated_oom:
            return dict(result, status="PASSED", oom_demo=isolated_oom())
    if a.artifacts:
        a.artifacts.mkdir(mode=0o700, parents=True, exist_ok=False)
    if a.allocator_demo:
        result["allocator_demo"] = allocator_demo(a.artifacts)

    variants = [(a.batch, "float32", False), (a.batch // 4, "float32", False),
                (a.batch, "float32", True)]
    if device == "cuda":
        if torch.cuda.get_device_capability() >= (7, 0):
            variants.append((a.batch, "float16", False))
        if torch.cuda.is_bf16_supported(including_emulation=False):
            variants.append((a.batch, "bfloat16", False))
    rows = []
    for micro, precision, recompute in variants:
        experiment(device, a.batch, micro, precision, recompute)  # échauffement, poids ensuite réinitialisés
        gc.collect()
        row = experiment(device, a.batch, micro, precision, recompute)
        if rows and device == "cuda":
            row["peak_delta_vs_fp32_B"] = row["memory"]["peak_B"] - rows[0]["memory"]["peak_B"]
        rows.append(row)
    if a.artifacts:  # ne pas biaiser une seule mesure par le coût du profileur
        experiment(device, a.batch, a.batch, "float32", False, a.artifacts)
    result.update(status="PASSED", runs=rows, cuda_metrics="PASSED" if device == "cuda" else "NOT TESTED")
    if a.artifacts:
        (a.artifacts / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    args = parse()
    try:
        import torch
        report = run(args)
    except ImportError as error:
        report = dict(status="BLOCKED BY ENVIRONMENT", reason=str(error))
    except (RuntimeError, ValueError, OSError) as error:
        report = dict(status="FAILED", reason=str(error))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    sys.exit(0 if report["status"] == "PASSED" else 1)
