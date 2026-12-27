"""Rendre trois Jobs suspendus sans accéder au cluster."""
import argparse
import json
import re
import runpy
from pathlib import Path
from uuid import uuid4

pod = runpy.run_path(str(Path(__file__).resolve().parents[1] / "S02" / "manifestes.py"))["pod"]
# Travail borné indépendant du simulateur de file.
CALCUL = """import json, time, torch
t0=time.perf_counter()
x=torch.ones((512,512), device='cuda')
torch.mm(x,x)
torch.cuda.synchronize()
t1=time.perf_counter()
n=0
while time.perf_counter()-t1 < 15:
    y=torch.mm(x,x)
    torch.cuda.synchronize()
    n+=1
elapsed=time.perf_counter()-t1
if not n or y[0,0].item()!=512:
    raise RuntimeError('Résultat CUDA invalide')
print(json.dumps(dict(preparation_s=t1-t0, calcul_s=elapsed, operations=n)))
"""


def jobs(queue):
    if not re.fullmatch(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?", queue):
        raise ValueError("Nom de LocalQueue invalide")
    serie = "s03-" + uuid4().hex[:12]
    for suffix in "abc":
        spec = pod(True, True, True)["spec"]
        c = spec["containers"][0]
        c.update(name="calcul", command=["python", "-B", "-c", CALCUL],
                 env=[{"name":"HOME", "value":"/tmp"}],
                 volumeMounts=[{"name":"tmp", "mountPath":"/tmp"}])
        spec["volumes"] = [{"name":"tmp", "emptyDir":{"sizeLimit":"100Mi"}}]
        for res in c["resources"].values():
            res.update(cpu="1", memory="2Gi")
        labels = {"lab-id":serie, "kueue.x-k8s.io/queue-name":queue}
        yield dict(apiVersion="batch/v1", kind="Job", metadata=dict(name=serie+"-"+suffix, labels=labels),
                   spec=dict(suspend=True, backoffLimit=0, activeDeadlineSeconds=120,
                             ttlSecondsAfterFinished=600,
                             template=dict(metadata={"labels":{"lab-id":serie}}, spec=spec)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--queue", required=True)
    print(json.dumps(dict(apiVersion="v1", kind="List", items=list(jobs(cli.parse_args().queue))), indent=2))
