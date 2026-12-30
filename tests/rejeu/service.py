#!/usr/bin/env python3
"""Superviseur du pod GPU de test. Chaque changement de limite relance vLLM."""
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import urllib.request

MODEL = "Qwen/Qwen2.5-7B-Instruct-AWQ"
BASE = ["vllm", "serve", MODEL, "--host", "0.0.0.0", "--port", "8000",
        "--dtype", "float16", "--max-model-len", "4096", "--gpu-memory-utilization", "0.90",
        "--no-enable-prefix-caching"]
CONTROL = Path("/tmp/variant")
STATE = Path("/tmp/engine.json")


def write(data):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(STATE)


def stop(p):
    if p and p.poll() is None:
        os.killpg(p.pid, signal.SIGTERM)
        try:
            p.wait(timeout=45)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait(timeout=15)


def main():
    instance = None
    current = None
    ready = False
    try:
        while True:
            requested = CONTROL.read_text().strip() if CONTROL.exists() else "b"
            if current != requested:
                assert requested in ("b", "c")
                write({"status": "switching", "variant": requested})
                stop(instance)
                args = BASE + (["--max-num-seqs", "16"] if requested == "c" else [])
                info = dict(variant=requested, status="starting", args=args, start=time.time())
                print(json.dumps(info), flush=True)
                write(info)
                instance = subprocess.Popen(args, start_new_session=True)
                current = requested
                ready = False
            if instance.poll() is not None:
                write(dict(info, status="failed", exit=instance.returncode))
                return
            if not ready:
                try:
                    with urllib.request.urlopen("http://127.0.0.1:8000/v1/models", timeout=4) as res:
                        ready = any(m["id"] == MODEL for m in json.load(res)["data"])
                except OSError:
                    pass
                if ready:
                    info.update(status="ready", ready=time.time())
                    print(json.dumps(info), flush=True)
                    write(info)
            time.sleep(2)
    finally:
        stop(instance)


if __name__ == "__main__":
    main()
