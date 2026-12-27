"""Rendu d'un seul Pod de test en JSON (également YAML). N'envoie rien."""
import argparse
import json
from uuid import uuid4

IMAGE = "pytorch/pytorch:2.8.0-cuda12.8-cudnn9-runtime@sha256:417bd75df6365104c283ea4c1651fb3530d9eb5a4c2fafa51943cff2a94e6385"


def pod(tolerance=False, affinite=False, gpu=False):
    nom = "s02-" + uuid4().hex[:12]
    ressources = {"cpu": "250m", "memory": "512Mi", "ephemeral-storage": "100Mi"}
    if gpu:
        ressources["nvidia.com/gpu"] = 1
    conteneur = dict(name="attente", image=IMAGE, command=["sleep", "30"],
                     resources=dict(requests=ressources, limits=ressources.copy()),
                     securityContext={"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True,
                                      "capabilities": {"drop": ["ALL"]}})
    spec = dict(containers=[conteneur], restartPolicy="Never", activeDeadlineSeconds=90,
                automountServiceAccountToken=False,
                securityContext={"runAsNonRoot": True, "runAsUser": 10001,
                                 "seccompProfile": {"type": "RuntimeDefault"}})
    if tolerance:
        spec["tolerations"] = [dict(key="sku", operator="Equal", value="gpu", effect="NoSchedule")]
    if affinite:
        condition = dict(key="workload", operator="In", values=["inference"])
        spec["affinity"] = {"nodeAffinity": {"requiredDuringSchedulingIgnoredDuringExecution":
                            {"nodeSelectorTerms": [{"matchExpressions": [condition]}]}}}
    return dict(apiVersion="v1", kind="Pod", metadata=dict(name=nom, labels={"lab-id": nom}), spec=spec)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for nom in ["tolerance", "affinite", "gpu"]:
        cli.add_argument("--" + nom, action="store_true")
    print(json.dumps(pod(**vars(cli.parse_args())), indent=2))
