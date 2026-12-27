#!/usr/bin/env python3
"""Rend un Job suspendu, sans contacter Kubernetes ni charger vLLM localement."""
import argparse
import inspect
import json
import re

VERSION = "0.20.0"


def check_model(config):
    # Profil conservateur pour le connecteur de démonstration, pas une matrice vLLM.
    if config.get("model_type") not in {"llama", "qwen2"}:
        raise ValueError("attendu un petit décodeur texte dense Llama ou Qwen2")
    if (config.get("quantization_config") or config.get("auto_map")
            or config.get("use_sliding_window") or config.get("sliding_window")):
        raise ValueError("quantification, code distant ou fenêtre glissante hors profil")
    if (config.get("max_position_embeddings", 0) < 128 or config.get("vocab_size", 0) < 1024
            or not 1 <= config.get("num_hidden_layers", 0) <= 48
            or not 1 <= config.get("hidden_size", 0) <= 4096):
        raise ValueError("géométrie du modèle hors profil")


def verdict(outputs, size):
    base, first, rest = outputs
    if not (len(base["tokens"]) == 9 and len(first["tokens"]) == 1 and len(rest["tokens"]) == 8):
        raise ValueError("longueurs de sortie inattendues")
    if first["tokens"] + rest["tokens"] != base["tokens"]:
        raise ValueError("divergence des tokens, comparer précision et backend d'attention")
    if size <= 0 or first["cached"] != 0 or base["cached"] != 0 or rest["cached"] != 64:
        raise ValueError("réutilisation des 64 tokens externes non démontrée")
    return {"status": "PASSED", "scope": "réutilisation KV sur disque",
            "cached_tokens": rest["cached"], "file_bytes": size,
            "generate_ms": {name: row["ms"] for name, row in zip(("base", "prefill", "decode"), outputs)}}


def worker(role):
    # Cette fonction est embarquée dans le Job. Chaque étape recrée le moteur.
    import time
    from vllm import LLM, SamplingParams
    from vllm.config import KVTransferConfig

    extra = {}
    if role != "base":
        extra["kv_transfer_config"] = KVTransferConfig(
            kv_connector="ExampleConnector", kv_role="kv_both",
            kv_connector_extra_config={"shared_storage_path": "/work/kv"})
    engine = LLM(model="/model", load_format="safetensors", trust_remote_code=False,
                 dtype="float16", tensor_parallel_size=1, gpu_memory_utilization=0.5,
                 max_model_len=128, block_size=16, max_num_seqs=1, enforce_eager=True,
                 enable_prefix_caching=False, disable_log_stats=False,
                 disable_hybrid_kv_cache_manager=True, **extra)
    prompt = list(range(100, 165))  # 65 identifiants synthétiques, aucun texte privé.
    if role == "decode":
        prompt += json.loads(Path("/work/prefill.json").read_text())["tokens"]
    params = SamplingParams(temperature=0, ignore_eos=True,
                            max_tokens={"base": 9, "prefill": 1, "decode": 8}[role])
    t0 = time.perf_counter()
    result = engine.generate([{"prompt_token_ids": prompt}], params, use_tqdm=False)[0]
    row = {"tokens": list(result.outputs[0].token_ids), "cached": result.num_cached_tokens,
           "ms": round((time.perf_counter() - t0) * 1000, 3)}
    Path("/work/" + role + ".json").write_text(json.dumps(row))


def experiment():
    import os
    import subprocess
    import sys
    from importlib.metadata import version

    if version("vllm") != VERSION:
        sys.exit("BLOCKED BY ENVIRONMENT — version vLLM différente")
    if sys.argv[1:]:
        worker(sys.argv[1])
        return
    import torch

    if torch.cuda.device_count() != 2:
        sys.exit("BLOCKED BY HARDWARE — deux GPU sur un seul nœud requis")
    names = [torch.cuda.get_device_name(i) for i in range(2)]
    if (names[0] != names[1] or "MIG" in names[0] or not any(x in names[0] for x in ("A100", "H100"))
            or any(torch.cuda.get_device_properties(i).total_memory < 38 * 2**30 for i in range(2))):
        sys.exit("BLOCKED BY HARDWARE — deux cartes identiques du profil futur requises")
    visible = os.environ.get("CUDA_VISIBLE_DEVICES", "0,1").split(",")
    if len(visible) != 2 or len(set(visible)) != 2 or any(not x or x.startswith("MIG-") for x in visible):
        sys.exit("BLOCKED BY ENVIRONMENT — visibilité des cartes à contrôler")
    model = Path("/model")
    check_model(json.loads((model / "config.json").read_text()))
    weight_bytes = sum(p.stat().st_size for p in model.glob("*.safetensors"))
    if not 0 < weight_bytes <= 10 * 2**30:
        sys.exit("BLOCKED BY ENVIRONMENT — poids locaux voulus entre 1 octet et 10 Gio")
    cache = Path("/work/kv")
    cache.mkdir(mode=0o700, exist_ok=False)
    rows = []
    size = 0
    for stage, gpu in (("base", 1), ("prefill", 0), ("decode", 1)):
        subprocess.run([sys.executable, "-B", __file__, stage], check=True, timeout=360,
                       env={**os.environ, "CUDA_VISIBLE_DEVICES": visible[gpu]})
        rows.append(json.loads(Path("/work/" + stage + ".json").read_text()))
        if stage == "prefill":
            size = sum(f.stat().st_size for f in cache.rglob("*.safetensors"))
            if size == 0:
                sys.exit("FAILED — cache vide après le prefill")
    print(json.dumps(verdict(rows, size), ensure_ascii=False))


def render(pvc="gpu06-public", image="example.invalid/vllm:0.20.0"):
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", pvc):
        raise ValueError("Nom de PVC incorrect")
    if image != "example.invalid/vllm:0.20.0" and not re.fullmatch(
            r"[a-z0-9][a-z0-9./:_-]*@sha256:[0-9a-f]{64}", image):
        raise ValueError("Image par digest obligatoire")
    functions = [check_model, verdict, worker, experiment]
    code = "import json\nfrom pathlib import Path\nVERSION = " + repr(VERSION) + "\n"
    code += "\n".join(inspect.getsource(f) for f in functions)
    code += "\nif __name__ == '__main__':\n    experiment()\n"
    compile(code, "worker.py", "exec")
    # Un vrai fichier est nécessaire au démarrage des workers vLLM en mode spawn.
    setup = ("from pathlib import Path\nimport os,sys\n"
             "f=Path('/work/worker.py')\nf.write_text(" + repr(code) + ")\n"
             "os.execv(sys.executable,[sys.executable,'-B',str(f)])")
    env = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "VLLM_NO_USAGE_STATS": "1",
           "VLLM_WORKER_MULTIPROC_METHOD": "spawn", "HOME": "/work", "TMPDIR": "/work"}
    container = {
        "name": "split", "image": image,
        "command": ["python3", "-B", "-c", setup],
        "env": [{"name": k, "value": v} for k, v in env.items()],
        "resources": {
            "requests": {"cpu": "4", "memory": "20Gi", "nvidia.com/gpu": "2"},
            "limits": {"cpu": "8", "memory": "32Gi", "nvidia.com/gpu": "2"}
        },
        "volumeMounts": [{"name": "model", "mountPath": "/model", "readOnly": True},
                         {"name": "work", "mountPath": "/work"},
                         {"name": "shm", "mountPath": "/dev/shm"}],
        "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}}
    }
    spec = {
        "restartPolicy": "Never", "automountServiceAccountToken": False,
        "nodeSelector": {"lab.example.node-restriction.kubernetes.io/pd-dedicated": "true"},
        "securityContext": {"runAsNonRoot": True, "runAsUser": 1000, "fsGroup": 1000,
                            "seccompProfile": {"type": "RuntimeDefault"}},
        "containers": [container],
        "volumes": [{"name": "model", "persistentVolumeClaim": {"claimName": pvc, "readOnly": True}},
                    {"name": "work", "emptyDir": {"sizeLimit": "2Gi"}},
                    {"name": "shm", "emptyDir": {"medium": "Memory", "sizeLimit": "2Gi"}}],
    }
    return {"apiVersion": "batch/v1", "kind": "Job",
            "metadata": {"name": "gpu06-pd", "namespace": "gpu06"},
            "spec": {"suspend": True, "backoffLimit": 0, "activeDeadlineSeconds": 1200,
                     "ttlSecondsAfterFinished": 600, "template": {"spec": spec}}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["render"])
    p.add_argument("--pvc", default="gpu06-public")
    p.add_argument("--image", default="example.invalid/vllm:0.20.0")
    args = p.parse_args()
    try:
        print(json.dumps(render(args.pvc, args.image), ensure_ascii=False, indent=2))
    except ValueError as exc:
        p.error(str(exc))
