#!/usr/bin/env python3
"""Rend les deux Pods jetables du test dans le namespace inference, sans port externe."""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).parent
IMAGE = re.search(r'(?m)^  image: (vllm/vllm-openai@sha256:\w+)',
                  (HERE.parents[1] / 'gitops/serving/chart/values.yaml').read_text())[1]


def pod(role):
    gpu = role == "gpu"
    spec = dict(restartPolicy="Never", automountServiceAccountToken=False,
                activeDeadlineSeconds=10800, terminationGracePeriodSeconds=10,
                nodeSelector={"workload": "inference" if gpu else "platform"})
    limits = {"memory": "22Gi", "nvidia.com/gpu": "1"} if gpu else {"memory": "512Mi"}
    requests = {"cpu": "2500m", "memory": "18Gi"} if gpu else {"cpu": "150m", "memory": "96Mi"}
    if gpu:
        spec["tolerations"] = [dict(key="sku", operator="Equal", value="gpu", effect="NoSchedule")]
    spec["volumes"] = [dict(name="home", emptyDir={}), dict(name="shm", emptyDir={"medium": "Memory", "sizeLimit": "1Gi"})]
    spec["securityContext"] = dict(runAsUser=1000, runAsNonRoot=True, fsGroup=1000)
    label = "rejeu-" + role
    code = (HERE / ('service.py' if gpu else 'superviseur.py')).read_text()
    spec["containers"] = [dict(
        name=label, image=IMAGE if gpu else "python:3.12-slim", imagePullPolicy="IfNotPresent",
        command=["python3", "-u", "-c", code],
        resources=dict(limits=limits, requests=requests),
        env=[dict(name="HOME", value="/home"), dict(name="HF_HOME", value="/home/hf"),
             dict(name="HF_HUB_DOWNLOAD_TIMEOUT", value="120"), dict(name="HF_HUB_DISABLE_XET", value="1")],
        volumeMounts=[dict(name="home", mountPath="/home"), dict(name="shm", mountPath="/dev/shm")])]
    return dict(apiVersion="v1", kind="Pod", metadata=dict(name=label, namespace="inference",
                labels={"lab-rejeu": "bct4-3012", "app": label}), spec=spec)


if __name__ == "__main__":
    assert sys.argv[1] in ("gpu", "cpu")
    print(json.dumps(pod(sys.argv[1])))
