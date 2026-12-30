#!/usr/bin/env python3
"""Jeu synthétique reproductible et client en boucle ouverte, sans dépendance."""
import argparse
import concurrent.futures
import csv
import hashlib
import http.client
import json
from pathlib import Path
import random
import re
import time

MODEL = "Qwen/Qwen2.5-7B-Instruct-AWQ"
PARAMS = ("id", "phase", "sha256", "input_tokens", "max_tokens", "offset_s")
MEASURE = PARAMS + ("lag_s", "ttft_s", "total_s", "status", "error", "prompt_tokens",
                    "output_tokens", "output_sha256")
SEED = 71


def workload(phase, count):
    """IDs de tokens synthétiques ordinaires. Aucun texte utilisateur ou jeton spécial."""
    seed = SEED if phase == "measure" else SEED + 10000
    rng = random.Random(seed)
    sizes = [min(1024, max(128, round(rng.gauss(512, 200)))) for _ in range(count)]
    limits = [min(256, max(64, round(rng.gauss(128, 200)))) for _ in range(count)]
    for i, (n, limit) in enumerate(zip(sizes, limits)):
        words = random.Random(1000 * seed + i)
        # Input fourni en identifiants pour fixer la longueur, indépendamment du décodage.
        payload = {"model": MODEL, "prompt": [words.randrange(500, 30000) for _ in range(n)],
                   "temperature": 0, "max_tokens": limit, "ignore_eos": True, "seed": SEED,
                   "stream": True, "stream_options": {"include_usage": True}}
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        yield dict(id=f"{phase[0]}{i+1:03}", phase=phase, sha256=hashlib.sha256(body).hexdigest(),
                   input_tokens=n, max_tokens=limit, offset_s=i), body


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def request(addr, target, row, body):
    """Chronométrage côté client jusqu'au premier fragment de texte reçu et au [DONE]."""
    row = dict(row, error="", status=0)
    conn = http.client.HTTPConnection(addr, timeout=100)
    output = hashlib.sha256()
    started = time.monotonic()
    row["lag_s"] = round(started - target, 6)
    try:
        conn.request("POST", "/v1/completions", body,
                     {"Content-Type": "application/json", "Connection": "close"})
        res = conn.getresponse()
        row["status"] = res.status
        if res.status != 200:
            row["error"] = "http_" + str(res.status)
            return row
        done = False
        for line in res:
            now = time.monotonic()
            if now - started > 120:
                raise TimeoutError("deadline")
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if data == b"[DONE]":
                done = True
                row["total_s"] = round(now - started, 6)
                break
            msg = json.loads(data)
            if msg.get("error"):
                row["error"] = "server_stream_error"
                break
            usage = msg.get("usage")
            if usage:
                row["prompt_tokens"] = usage["prompt_tokens"]
                row["output_tokens"] = usage["completion_tokens"]
            for choice in msg.get("choices", []):
                val = choice.get("text") or ""
                if val:
                    row.setdefault("ttft_s", round(now - started, 6))
                    output.update(val.encode())
        if not done or "ttft_s" not in row:
            row["error"] = row["error"] or "incomplete"
        elif not row.get("output_tokens") or not row.get("prompt_tokens"):
            row["error"] = "missing_usage"
        else:
            row["output_sha256"] = output.hexdigest()
    except Exception as exc:
        row["error"] = type(exc).__name__
    finally:
        row.setdefault("total_s", round(time.monotonic() - started, 6))
        conn.close()
    return row


def phase(addr, items, writer, fp):
    # Le client ne réessaie pas les échecs. Les départs ne dépendent pas des fins.
    with concurrent.futures.ThreadPoolExecutor(max_workers=128) as pool:
        pending = []
        origin = time.monotonic() + 0.1
        for row, body in items:
            target = origin + row["offset_s"]
            time.sleep(max(target - time.monotonic(), 0))
            pending.append(pool.submit(request, addr, target, row, body))
            while pending and pending[0].done():
                writer.writerow(pending.pop(0).result())
                fp.flush()
        for job in pending:
            writer.writerow(job.result())
            fp.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--addr", help="adresse:port vLLM du lab")
    parser.add_argument("--check", type=Path, help="grille figée à vérifier avant tout envoi")
    parser.add_argument("--pilot", action="store_true", help="trois envois hors analyse")
    args = parser.parse_args()
    warm = list(workload("warmup", 60))
    measured = list(workload("measure", 300))
    if args.addr:
        if not re.fullmatch(r"[a-z0-9.-]+:8000", args.addr):
            parser.error("adresse de test invalide")
        with args.check.open(newline="") as src:
            expected = list(csv.DictReader(src))
        assert expected == [{k: str(v) for k, v in row.items()} for row, _ in warm+measured]
    with args.file.open("x", newline="") as out:
        writer = csv.DictWriter(out, MEASURE if args.addr else PARAMS, lineterminator="\n")
        writer.writeheader()
        if not args.addr:
            writer.writerows(row for row, _ in warm + measured)
        elif args.pilot:
            phase(args.addr, measured[:3], writer, out)
        else:
            phase(args.addr, warm, writer, out)
            phase(args.addr, measured, writer, out)
    print(args.file.name, sha(args.file), flush=True)


if __name__ == "__main__":
    main()
