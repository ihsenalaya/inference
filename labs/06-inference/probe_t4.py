#!/usr/bin/env python3
"""Cinq petits appels sur le lab déjà actif. Aucun provisionnement ni changement Kubernetes."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import re
import selectors
import subprocess
import sys
import time
import urllib.request
from urllib.error import URLError

MODEL = "Qwen/Qwen2.5-7B-Instruct-AWQ"
ALIAS = "qwen-7b-awq"
PROMPT = "Explique en deux phrases simples le rôle du GPU dans un serveur d’inférence. Réponds en français."


def targets(pods, nodes):
    cards = {n["metadata"]["name"] for n in nodes
             if n["metadata"]["labels"].get("nvidia.com/gpu.product") == "Tesla-T4"
             and n["metadata"]["labels"].get("nvidia.com/gpu.sharing-strategy") == "none"
             and n["status"]["allocatable"].get("nvidia.com/gpu") == "1"
             and any(c["type"] == "Ready" and c["status"] == "True" for c in n["status"]["conditions"])}
    found = []
    for p in pods:
        name = p["metadata"]["name"]
        if not name.startswith(ALIAS + "-kserve-") or p["metadata"].get("deletionTimestamp"):
            continue
        if not any(c.get("resources", {}).get("limits", {}).get("nvidia.com/gpu") == "1"
                   for c in p["spec"]["containers"]):
            continue
        if not any(c["type"] == "Ready" and c["status"] == "True"
                   for c in p["status"].get("conditions", [])):
            continue
        found.append((name, p["spec"]["nodeName"]))
    machines = {host for _, host in found}
    if len(found) != 2 or len(machines) != 2 or not machines <= cards:
        raise ValueError("Il faut deux pods Qwen prêts sur deux T4 distinctes sans partage.")
    return sorted(found)


def measure(lines, start, clock=time.perf_counter):
    first, count = None, None
    for line in lines:
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            if first is None:
                raise ValueError("Flux sans texte")
            return dict(done=True, has_text=True, tokens=count,
                        ttft_s=round(first-start, 3), total_s=round(clock()-start, 3))
        event = json.loads(data)
        if event.get("usage"):
            count = event["usage"].get("completion_tokens")
        for choice in event.get("choices", []):
            if first is None and (choice.get("delta", {}).get("content") or "").strip():
                first = clock()
    raise ValueError("Flux incomplet, marqueur [DONE] absent")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Redirection hors du tunnel refusée")


class Probe:
    def __init__(self, context):
        self.kubectl = ["kubectl", "--context", context]
        # Le trafic de ce test reste sur le tunnel local, même en présence d'un proxy.
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def get(self, *args):
        return subprocess.check_output(self.kubectl + ["--request-timeout=15s", *args], timeout=25)

    @contextmanager
    def tunnel(self, ns, resource, port):
        command = self.kubectl + ["-n", ns, "port-forward", "--address", "127.0.0.1",
                                  resource, f":{port}"]
        with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as proc:
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(proc.stdout, selectors.EVENT_READ)
                    if not selector.select(20):
                        raise TimeoutError("Ouverture du tunnel trop longue")
                    match = re.match(r"Forwarding from 127\.0\.0\.1:(\d+) ->", proc.stdout.readline())
                    if not match:
                        raise ValueError("Tunnel indisponible")
                yield "http://127.0.0.1:" + match[1]
            finally:
                proc.terminate()
                try:
                    proc.wait(3)
                except subprocess.TimeoutExpired:
                    proc.kill()

    def send(self, url, model, key=None):
        body = dict(model=model, temperature=0, stream=True, stream_options={"include_usage": True},
                    max_tokens=96, messages=[{"role": "user", "content": PROMPT}])
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        request = urllib.request.Request(url + "/v1/chat/completions", json.dumps(body).encode(), headers)
        start = time.perf_counter()
        with self.http.open(request, timeout=50) as stream:
            return dict(model=model, **measure(stream, start))

    def counter(self, url):
        with self.http.open(url + "/metrics", timeout=10) as response:
            values = [float(line.split(b"}", 1)[1].split()[0]) for line in response
                      if line.startswith(b"vllm:request_success_total{")]
        if not values:
            raise ValueError("Compteur vLLM indisponible. Ne pas le remplacer par zéro.")
        return sum(values)

    def direct(self, target):
        name, node = target
        with self.tunnel("inference", "pod/" + name, 8000) as base:
            with self.http.open(base + "/v1/models", timeout=10) as response:
                if MODEL not in [r["id"] for r in json.load(response)["data"]]:
                    raise ValueError("Le modèle attendu est absent")
            before = self.counter(base)
            replies = [self.send(base, MODEL) for _ in range(2)]
            after = self.counter(base)
        return dict(node=node, pod=name, before=before, after=after, requests=replies)

    def run(self):
        nodes = json.loads(self.get("get", "nodes", "-o", "json"))["items"]
        pods = json.loads(self.get("-n", "inference", "get", "pods", "-o", "json"))["items"]
        pairs = targets(pods, nodes)
        with ThreadPoolExecutor(max_workers=2) as pool:
            direct = list(pool.map(self.direct, pairs))
        # La clé reste en mémoire. Aucun argument du processus ne contient sa valeur.
        with self.tunnel("gateway", "svc/litellm", 4000) as base:
            key = base64.b64decode(self.get("-n", "gateway", "get", "secret", "litellm-keys",
                                            "-o", "jsonpath={.data.lab-bench}"), validate=True).decode()
            if not key:
                raise ValueError("Clé lab-bench absente")
            gateway = self.send(base, ALIAS, key)
        return {"direct": direct, "gateway": gateway,
                "direct_counters_match": all(p["after"]-p["before"] == 2 for p in direct)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True, help="Contexte Kubernetes du lab autorisé")
    parser.add_argument("--send-five", action="store_true", required=True,
                        help="Quatre appels directs puis un par LiteLLM avec la clé lab-bench")
    args = parser.parse_args()
    if not args.context.strip():
        parser.error("Contexte explicite nécessaire")
    try:
        result = Probe(args.context).run()
    except (OSError, URLError, ValueError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f"Test interrompu ({type(error).__name__}). Vérifier les prérequis du chapitre 05.")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if not result["direct_counters_match"]:
        sys.exit("Compteurs inattendus. Vérifier les requêtes concurrentes et les redémarrages.")
