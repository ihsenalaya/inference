#!/usr/bin/env python3
"""TP 05. Produit des objets en mémoire et simule un budget. Aucun accès cluster."""
import argparse
from pathlib import Path
import json
import runpy
import sys

import yaml


DIR = Path(__file__).resolve().parent
GPU = "nvidia.com/gpu"
QUEUE = "kueue.x-k8s.io/queue-name"
HOST = "kubernetes.io/hostname"
T4 = {"workload": "inference", "nvidia.com/gpu.product": "Tesla-T4"}


def queues():
    with (DIR / "queues.yaml").open(encoding="utf-8") as stream:
        return list(yaml.safe_load_all(stream))


def pod(team):
    # Le test KAI contient déjà une image par digest et un produit CUDA vérifié.
    # run_path charge les définitions sans exécuter le bloc __main__ ni kubectl.
    kai = runpy.run_path(str(DIR.parents[1] / "tests/kai/essai.py"))
    resources = {"cpu": "250m", "memory": "1Gi", GPU: "1"}
    return {
        "metadata": {"labels": {"gpu05": team}},
        "spec": {
            "automountServiceAccountToken": False, "restartPolicy": "Never",
            "priorityClassName": "gpu05-batch" if team == "alpha" else "gpu05-urgent",
            "securityContext": {"runAsNonRoot": True, "runAsUser": 1000,
                                "seccompProfile": {"type": "RuntimeDefault"}},
            "tolerations": [{"key": "sku", "operator": "Equal", "value": "gpu", "effect": "NoSchedule"}],
            "affinity": {
                "nodeAffinity": {
                    "requiredDuringSchedulingIgnoredDuringExecution": {
                        "nodeSelectorTerms": [{"matchExpressions": [
                            {"key": k, "operator": "In", "values": [v]} for k, v in T4.items()
                        ]}]
                    }
                },
                "podAntiAffinity": {"requiredDuringSchedulingIgnoredDuringExecution": [
                    {"labelSelector": {"matchLabels": {"gpu05": team}}, "topologyKey": HOST}
                ]},
                "podAffinity": {"preferredDuringSchedulingIgnoredDuringExecution": [
                    {"weight": 20, "podAffinityTerm": {
                        "labelSelector": {"matchLabels": {"gpu05-cache": "local"}}, "topologyKey": HOST
                    }}
                ]}
            },
            "containers": [{
                "name": "calcul", "image": kai["IMAGE"],
                "command": ["python3", "-u", "-c", kai["CALCUL"], "45" if team == "alpha" else "7"],
                "resources": {"requests": resources, "limits": {**resources, "cpu": "1", "memory": "4Gi"}},
                "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
            }]
        }
    }


def render(case):
    if case in ("alpha", "beta"):
        # suspend empêche l'exécution si le contrôleur Kueue est absent.
        return [{"apiVersion": "batch/v1", "kind": "Job",
                 "metadata": {"name": "produit", "namespace": "gpu05-" + case, "labels": {QUEUE: "calcul"}},
                 "spec": {"suspend": True, "backoffLimit": 0, "activeDeadlineSeconds": 180,
                          "ttlSecondsAfterFinished": 600, "template": pod(case)}}]
    template = pod("alpha")
    spec = template["spec"]
    del spec["priorityClassName"]
    spec["activeDeadlineSeconds"] = 180
    # Les variantes utilisent un autre espace, jamais les quotas du cas Kueue.
    metadata = {"name": "gpu05-" + case, "namespace": "gpu05-options"}
    if case == "volcano":
        return [{"apiVersion": "batch.volcano.sh/v1alpha1", "kind": "Job", "metadata": metadata,
                 "spec": {"schedulerName": "volcano", "queue": "default", "minAvailable": 2,
                          "maxRetry": 0, "tasks": [{"name": "worker", "replicas": 2, "template": template}]}}]
    if case != "dra":
        raise ValueError(case)
    # DRA n'utilise ni le device plugin ni ses labels de découverte.
    del spec["affinity"]
    device = {"name": "carte", "exactly": {"deviceClassName": "gpu.nvidia.com", "count": 1}}
    claim = {"apiVersion": "resource.k8s.io/v1", "kind": "ResourceClaimTemplate", "metadata": metadata,
             "spec": {"spec": {"devices": {"requests": [device]}}}}
    spec["resourceClaims"] = [{"name": "accel", "resourceClaimTemplateName": metadata["name"]}]
    resources = spec["containers"][0]["resources"]
    for key in ["requests", "limits"]:
        del resources[key][GPU]
    resources["claims"] = [{"name": "accel"}]
    return [claim, {"apiVersion": "v1", "kind": "Pod", "metadata": dict(metadata), "spec": spec}]


def diagnose(nodes):
    """Filtrer les candidats de ce TP. Allocatable n'implique pas libre."""
    out = []
    for node in nodes["items"]:
        labels = node["metadata"].get("labels", {})
        spec, status = node.get("spec", {}), node.get("status", {})
        reasons = []
        if spec.get("unschedulable") or not any(c["type"] == "Ready" and c["status"] == "True"
                                               for c in status.get("conditions", [])):
            reasons.append("nœud non disponible")
        for key, value in T4.items():
            if labels.get(key) != value:
                reasons.append("affinité " + key)
        if int(status.get("allocatable", {}).get(GPU, "0")) != 1:
            reasons.append("attendu une ressource GPU par nœud")
        if labels.get("nvidia.com/gpu.replicas", "1") != "1":
            reasons.append("partage actif")
        for taint in spec.get("taints", []):
            if taint["effect"] in ("NoSchedule", "NoExecute") and (
                taint["key"], taint.get("value"), taint["effect"]
            ) != ("sku", "gpu", "NoSchedule"):
                reasons.append("taint non toléré " + taint["key"])
        out.append({"node": node["metadata"]["name"], "exclusions": reasons})
    return out


def demo():
    """Simulation limitée au GPU, soumissions séquentielles, aucune éviction."""
    config = queues()
    cq = next(x["spec"] for x in config if x["kind"] == "ClusterQueue")
    group = cq["resourceGroups"][0]["flavors"][0]["resources"]
    budget = next(int(r["nominalQuota"]) for r in group if r["name"] == GPU)
    namespace_cap = {x["metadata"]["namespace"]: int(x["spec"]["hard"]["requests." + GPU])
                     for x in config if x["kind"] == "ResourceQuota"}
    def needs(team):
        job = render(team)[0]
        container = job["spec"]["template"]["spec"]["containers"][0]
        return int(container["resources"]["requests"][GPU])
    a, b = needs("alpha"), needs("beta")
    if not (a <= budget < a + b and b <= budget and a <= namespace_cap["gpu05-alpha"] < a * 2
            and b <= namespace_cap["gpu05-beta"] and cq["preemption"]["withinClusterQueue"] == "Never"):
        raise ValueError("Le scénario exige un seul créneau partagé et un GPU au plus par équipe.")
    return {"simulation": True, "status": "PASSED", "cluster": "NOT TESTED",
            "quota_GPU": budget, "chronologie": [
                "Alpha démarre, il reste " + str(budget - a) + " créneau.",
                "Bêta attend malgré sa priorité, sans évincer Alpha.",
                "Alpha termine, Bêta peut obtenir le créneau."],
            "contre_exemple": "Un 2e pod GPU Alpha simultané dépasserait le ResourceQuota."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["demo", "nodes", "render"])
    parser.add_argument("case", nargs="?", choices=["alpha", "beta", "volcano", "dra"])
    args = parser.parse_args()
    if args.action == "render":
        if not args.case:
            parser.error("Choisir alpha, beta, volcano ou dra.")
        print(yaml.safe_dump_all(render(args.case), sort_keys=False, allow_unicode=True))
        return 0
    if args.action == "nodes":
        rows = diagnose(json.load(sys.stdin))
        ok = any(not row["exclusions"] for row in rows)
        print(json.dumps({"nodes": rows, "status": "PASSED" if ok else "BLOCKED BY ENVIRONMENT",
                          "availability": "NOT TESTED"}, ensure_ascii=False, indent=2))
        return 0 if ok else 2
    print(json.dumps(demo(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit("FAILED — entrée non conforme : " + str(exc))
