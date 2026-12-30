#!/usr/bin/env python3
"""Petite boucle locale du pod CPU. Les résultats restent lisibles si kubectl se déconnecte."""
import csv
import json
from pathlib import Path
import re
import subprocess
import time
import urllib.request

ROOT = Path("/tmp")
signal_file = ROOT/"ordre.json"
metrics = ("num_requests_running", "num_requests_waiting", "num_preemptions_total",
           "kv_cache_usage_perc", "prefix_cache_hits_total", "prefix_cache_queries_total",
           "request_success_total", "prompt_tokens_total", "generation_tokens_total")


def observe(addr):
    counters = {}
    try:
        with urllib.request.urlopen(f"http://{addr}/metrics", timeout=2) as res:
            for line in res.read().decode().splitlines():
                match = re.match(r'^vllm:(\w+)(?:\{.*\})?\s+([0-9.eE+-]+)', line)
                if match and match[1] in metrics:
                    counters[match[1]] = counters.get(match[1], 0) + float(match[2])
    except OSError:
        pass
    return counters


while True:
    if not signal_file.exists():
        time.sleep(1)
        continue
    info = json.loads(signal_file.read_text())
    label, addr = info["run"], info["addr"]
    assert re.fullmatch(r"[bc]\d\d|pilot\d+", label)
    assert re.fullmatch(r"[\d.]+:8000", addr)
    signal_file.unlink()
    csvpath = ROOT/f"{label}.csv"
    if csvpath.exists():
        continue
    info["start"] = time.time()
    print(info)
    args = ["python3", "/tmp/client.py", str(csvpath), "--addr", addr, "--check", "/tmp/grille.csv"]
    if label.startswith("pilot"):
        args.append("--pilot")
    with (ROOT/f"{label}-serveur.csv").open("x", newline="") as fp:
        out = csv.DictWriter(fp, ("utc_epoch", *metrics), lineterminator="\n")
        out.writeheader()
        out.writerow(dict(utc_epoch=time.time(), **observe(addr)))
        p = subprocess.Popen(args)
        while p.poll() is None:
            out.writerow(dict(utc_epoch=time.time(), **observe(addr)))
            fp.flush()
            if time.time() - info["start"] > 650:
                p.kill()
                p.wait()
            else:
                time.sleep(3)
        out.writerow(dict(utc_epoch=time.time(), **observe(addr)))
    info.update(end=time.time(), exit=p.returncode)
    (ROOT/f"{label}.json").write_text(json.dumps(info))
    print(info)
