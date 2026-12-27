#!/usr/bin/env python3
"""Inférence synthétique, entièrement locale, sans fichier de modèle ni données externes."""
import argparse
import json
import sys
import time


def run(device):
    import torch

    if device == "cuda":
        if (not torch.cuda.is_available() or torch.cuda.device_count() != 1
                or "H100 NVL" not in torch.cuda.get_device_name(0)):
            sys.exit("BLOCKED BY HARDWARE — une H100 NVL visible requise")
    torch.set_num_threads(1)
    with torch.inference_mode():
        # Classifieur factice, sans entraînement ni téléchargement.
        x = torch.tensor([[2., 1., 0.]], device=device)
        w = torch.tensor([[1., 0.], [1., 1.], [0., 1.]], device=device)
        for _ in range(3):
            logits = x @ w
        if device == "cuda":
            torch.cuda.synchronize()
        start = time.perf_counter()
        for _ in range(30):
            logits = x @ w
        if device == "cuda":
            torch.cuda.synchronize()
        ms = (time.perf_counter() - start) * 1000
        if logits.tolist() != [[3., 1.]]:
            sys.exit("FAILED — calcul inattendu")
    return {"status": "PASSED", "scope": "calcul public uniquement", "device": device,
            "class": int(logits.argmax(dim=1).item()), "ms_30": ms}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--h100-after-external-approval", action="store_true")
    group.add_argument("--pod-after-external-approval", action="store_true")
    args = p.parse_args()
    try:
        if args.h100_after_external_approval or args.pod_after_external_approval:
            from confidential import inspect
            report = inspect()
            # Un conteneur non privilégié ne lit pas les efivars de l'hôte.
            # Le contrôleur d'admission externe doit avoir vérifié l'hôte.
            if args.pod_after_external_approval:
                checks = report["checks"]
                if (checks["secure_boot"] == "inactif" or
                        not all(checks[k] for k in ("single_h100_nvl", "cc_on", "ready"))):
                    sys.exit("BLOCKED BY ENVIRONMENT — vérifier les indices GPU")
            elif report["status"] != "PASSED":
                sys.exit("BLOCKED BY ENVIRONMENT — vérifier le diagnostic local")
            print(json.dumps(run("cuda")))
        else:
            print(json.dumps(run("cpu")))
    except ImportError:
        sys.exit("BLOCKED BY ENVIRONMENT — PyTorch requis")
