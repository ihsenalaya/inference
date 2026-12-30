#!/usr/bin/env python3
"""Orchestre exclusivement les deux pods de mesure du lab. N'allume ni n'arrête Azure."""
import argparse
import csv
import json
import hashlib
from pathlib import Path
import subprocess as sp
import time
from datetime import datetime, timezone

HERE = Path(__file__).parent
PLAN = [f"{letter}{i:02}" for i in range(1, 11)
        for letter in ("bc" if i % 2 else "cb")]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(*args):
    print(now(), *args, flush=True)


def k(*args, data=None):
    cmd = ["kubectl", "--context=inflab-aks", "-n", "inference", "--request-timeout=25s", *args]
    for i in range(4):
        try:
            return sp.check_output(cmd, timeout=35, stderr=sp.PIPE, input=data)
        except (sp.CalledProcessError, sp.TimeoutExpired):
            if i == 3:
                raise
            time.sleep(4)


def read(role, file):
    return k("exec", "rejeu-"+role, "--", "cat", "/tmp/"+file)


def save(role, file, content):
    return k("exec", "-i", "rejeu-"+role, "--", "sh", "-ec",
             'cat > "/tmp/$1.tmp" && mv "/tmp/$1.tmp" "/tmp/$1"', "sh", file, data=content)


def get_state():
    return json.loads(read("gpu", "engine.json"))


def wait_ready(letter):
    state = get_state()
    if state["variant"] != letter:
        log("changement", letter)
        save("gpu", "variant", letter.encode())
    start = time.time()
    while time.time()-start < 650:
        state = get_state()
        if state["status"] == "failed":
            raise RuntimeError(state)
        if state["variant"] == letter and state["status"] == "ready":
            return state
        time.sleep(10)
    raise RuntimeError("démarrage vLLM trop long")


def run(folder, label, addr, state):
    path = folder / (label+".json")
    if path.exists():
        raise FileExistsError(path)
    body = json.dumps(dict(run=label, addr=addr)).encode()
    log("début", label)
    save("cpu", "ordre.json", body)
    start = time.time()
    while time.time()-start < 700:
        status = k("exec", "rejeu-cpu", "--", "sh", "-c",
                   'if test -s "/tmp/$1.json"; then cat "/tmp/$1.json"; else echo null; fi', "sh", label)
        status = json.loads(status)
        if status:
            break
        time.sleep(3 if label.startswith("pilot") else 12)
    if not status or status["exit"] != 0:
        raise RuntimeError(f"échec du client {label} {status}")
    status.pop("addr")
    status["engine"] = state
    for suffix in [".csv", "-serveur.csv"]:
        filename = label + suffix
        blob = read("cpu", filename)
        (folder/filename).write_bytes(blob)
        status["sha256"+suffix] = hashlib.sha256(blob).hexdigest()
    path.write_text(json.dumps(status, indent=2)+"\n")
    with (folder/(label+".csv")).open() as fp:
        rows = list(csv.DictReader(fp))
    wrong = [r for r in rows if r["error"] or r["input_tokens"] != r["prompt_tokens"]
             or r["max_tokens"] != r["output_tokens"]]
    measured = [float(r["ttft_s"]) for r in rows if r["phase"] == "measure" and not r["error"]]
    log("fin", label, len(rows), "anomalies", len(wrong), "ttft_min_max",
        (min(measured), max(measured)) if measured else None)
    if len(rows) != (3 if label.startswith("pilot") else 360) or wrong:
        raise RuntimeError(str(wrong[:1]) or "envois manquants")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--pilot", type=int)
    parser.add_argument("--deadline", type=int, required=True, help="horodatage UTC limite du lab")
    args = parser.parse_args()
    folder = args.folder
    if (folder/"seance.json").exists():
        parser.error("Séance clôturée. Choisissez un autre dossier pour un nouveau test.")
    pods = [json.loads(k("get", "pod", "rejeu-"+role, "-o", "json")) for role in ("cpu", "gpu")]
    assert all(p["metadata"]["labels"]["lab-rejeu"] == "bct4-3012" and
               p["status"]["phase"] == "Running" for p in pods)
    assert pods[0]["spec"]["nodeName"] != pods[1]["spec"]["nodeName"]
    addr = pods[1]["status"]["podIP"] + ":8000"
    save("cpu", "client.py", (HERE/"client.py").read_bytes())
    save("cpu", "grille.csv", (folder/"grille.csv").read_bytes())
    if args.pilot:
        run(folder, f"pilot{args.pilot}", addr, wait_ready("b"))
        return
    for label in PLAN:
        if (folder/(label+".json")).exists():
            if not (folder/(label+".csv")).exists():
                raise RuntimeError(label)
            continue
        if time.time()+570 >= args.deadline:
            raise TimeoutError("durée restante insuffisante")
        state = wait_ready(label[0])
        if time.time()+455 >= args.deadline:
            raise TimeoutError("durée restante insuffisante")
        run(folder, label, addr, state)


if __name__ == "__main__":
    main()
