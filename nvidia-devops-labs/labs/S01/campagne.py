"""Le rendu est hors ligne. Le seul chemin d'écriture distante nécessite une cible explicite."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import lab
from experience import analyser

IMAGE = "pytorch/pytorch:2.8.0-cuda12.8-cudnn9-runtime@sha256:417bd75df6365104c283ea4c1651fb3530d9eb5a4c2fafa51943cff2a94e6385"
IMAGE_AKS = "vllm/vllm-openai@sha256:befccf0e7e4089aa23926bb6f887a85c0d46c2a99e6de5c5ffdf5cb7957c5b34"
TIMEOUT = (4, 10)


def manifest(namespace, node, suffix, aks=False):
    return {"apiVersion":"v1", "kind":"Pod",
        "metadata":{"name":"preuve-s01-"+suffix, "namespace":namespace, "labels":{"preuve-s01":suffix}},
        "spec":{"activeDeadlineSeconds":240, "terminationGracePeriodSeconds":5,
        "automountServiceAccountToken":False, "restartPolicy":"Never", "enableServiceLinks":False,
        "nodeSelector":{"kubernetes.io/hostname":node},
        "tolerations":[{"key":"sku","operator":"Equal","value":"gpu","effect":"NoSchedule"}],
        "securityContext":{"runAsNonRoot":True, "runAsUser":10001, "runAsGroup":10001,
                           "fsGroup":10001, "seccompProfile":{"type":"RuntimeDefault"}},
        "containers":[{"name":"preuve", "image":IMAGE_AKS if aks else IMAGE, "workingDir":"/tmp",
            "command":["python3" if aks else "python","-Bu","-c",(HERE/"sonde_cuda.py").read_text(encoding="utf-8")],
            "resources":{"requests":{"cpu":"1","memory":"2Gi","nvidia.com/gpu":"1","ephemeral-storage":"128Mi"},
                         "limits":{"cpu":"2","memory":"4Gi","nvidia.com/gpu":"1","ephemeral-storage":"256Mi"}},
            "env":[{"name":"HOME","value":"/tmp"},{"name":"OMP_NUM_THREADS","value":"1"},
                   {"name":"NODE_NAME","valueFrom":{"fieldRef":{"fieldPath":"spec.nodeName"}}},
                   {"name":"POD_UID","valueFrom":{"fieldRef":{"fieldPath":"metadata.uid"}}}],
            "securityContext":{"allowPrivilegeEscalation":False,"readOnlyRootFilesystem":True,
                               "capabilities":{"drop":["ALL"]}},
            "volumeMounts":[{"name":"tmp","mountPath":"/tmp"}]}],
        "volumes":[{"name":"tmp","emptyDir":{"sizeLimit":"128Mi"}}]}}


def target(a):
    values = (a.context, a.namespace, a.node, a.ns_uid, a.node_uid)
    if any(not v or v.strip()!=v or "*" in v for v in values):
        raise ValueError("Cible incomplète")
    if a.namespace in ("default","kube-system","kube-public","kube-node-lease") or any(
            re.search(r"(^|[-_.:/])(prod|production)([-_.:/]|$)", v, re.I) for v in values[:3]):
        raise ValueError("Cible refusée")
    if a.autorisation != "/".join(values[:3]):
        raise ValueError("Confirmation de cible absente")


def guard(api, a, create):
    target(a)
    ns = api.read_namespace(a.namespace, _request_timeout=TIMEOUT)
    if ns.metadata.uid != a.ns_uid:
        raise ValueError("Namespace remplacé")
    if not create:
        return
    n = api.read_node(a.node, _request_timeout=TIMEOUT)
    labels = n.metadata.labels
    if n.metadata.uid != a.node_uid or labels.get("kubernetes.io/hostname")!=a.node or n.spec.unschedulable:
        raise ValueError("Nœud ou étiquette différents")
    if not any(c.type=="Ready" and c.status=="True" for c in n.status.conditions):
        raise ValueError("Nœud non prêt")
    if str(n.status.allocatable.get("nvidia.com/gpu"))!="1" or labels.get("nvidia.com/gpu.product") not in ("Tesla-T4","NVIDIA-T4","T4"):
        raise ValueError("Inventaire T4 non confirmé")
    if labels.get("nvidia.com/gpu.sharing-strategy","none")!="none":
        raise ValueError("Partage explicite, demander un protocole dédié")


def owned(pod, uid, suffix, prefix="preuve-s01"):
    if (pod.metadata.uid!=uid or pod.metadata.labels.get(prefix)!=suffix or
            pod.metadata.name!=prefix+"-"+suffix):
        raise ValueError("Le Pod ne correspond plus à la création")


def decode(lines, uid, node):
    rows = []
    keys = ("cycle","phase","debut_utc","echantillon_utc","operations","duree_s","controle","sync",
            "pid","pids","mem_mio","gpu_pct","modele","pilote","torch","cuda","uuid_cuda_verifie",
            "intervalle_cuda_ms","tenseurs_octets")
    for line in lines.splitlines():
        if not line.startswith("LAB1 "):
            continue
        row = json.loads(line[5:])
        if row["pod_uid"]!=uid or row["noeud"]!=node or not re.fullmatch(r"GPU-[0-9a-fA-F-]+",row["uuid"]):
            raise ValueError("Identité du journal incorrecte")
        data = {k:row[k] for k in keys}
        data["nccl_tests"]=row.get("nccl_tests")
        data.update(pod_uid="pod-A", noeud="noeud-A", uuid="GPU-"+hashlib.sha256(row["uuid"].encode()).hexdigest()[:16])
        rows.append(data)
    return rows


def withdraw(api, a, uid, suffix, prefix="preuve-s01"):
    name = prefix+"-"+suffix
    guard(api,a,False)
    try:
        owned(api.read_namespaced_pod(name,a.namespace,_request_timeout=TIMEOUT), uid, suffix,prefix)
        api.delete_namespaced_pod(name,a.namespace,body={"apiVersion":"v1","kind":"DeleteOptions",
            "preconditions":{"uid":uid}},_request_timeout=TIMEOUT)
        for _ in range(12):
            time.sleep(1)
            owned(api.read_namespaced_pod(name,a.namespace,_request_timeout=TIMEOUT), uid, suffix,prefix)
    except Exception as exc:
        if getattr(exc,"status",0)==404:
            return
        raise
    raise TimeoutError("Retrait non confirmé")


def campaign(api, a):
    guard(api,a,True)
    d, meta = lab.begin("S01", "python labs/S01/campagne.py execute [cible vérifiée et masquée]")
    start = time.monotonic()
    suffix = d.name.split("-")[-1]
    body = manifest(a.namespace, a.node, suffix, getattr(a,"image_aks",False))
    expected_image=body["spec"]["containers"][0]["image"]
    name = body["metadata"]["name"]
    print("Exécution", d.name, "Pod", name, flush=True)
    state = {"creation":"en attente", "retrait":"non confirmé"}
    lab.dump(d/"etat.json",state)
    uid = None
    try:
        guard(api,a,True)
        try:
            pod = api.create_namespaced_pod(a.namespace, body, _request_timeout=TIMEOUT)
        except BaseException as exc:
            state["creation"]="conflit" if getattr(exc,"status",0)==409 else "indéterminée"
            if state["creation"]=="indéterminée":
                try:
                    seen = api.read_namespaced_pod(name,a.namespace,_request_timeout=TIMEOUT)
                    owned(seen,seen.metadata.uid,suffix)
                    state["uid_a_verifier"]=hashlib.sha256(seen.metadata.uid.encode()).hexdigest()
                except Exception:
                    state["lecture"]="non concluante"
            raise
        uid = pod.metadata.uid
        if not uid:
            raise ValueError("UID absent")
        owned(pod,uid,suffix)
        state.update(creation="confirmée",uid_digest=hashlib.sha256(uid.encode()).hexdigest())
        lab.dump(d/"etat.json",state)
        while time.monotonic()-start < 255:
            pod = api.read_namespaced_pod(name,a.namespace,_request_timeout=TIMEOUT)
            owned(pod,uid,suffix)
            if pod.spec.node_name and pod.spec.node_name!=a.node:
                raise ValueError("Placement inattendu")
            if len(pod.spec.containers)!=1 or pod.spec.containers[0].image!=expected_image:
                raise ValueError("Admission modifiée")
            state.update(phase=pod.status.phase)
            for cs in getattr(pod.status,"container_statuses",None) or []:
                status=cs.state.terminated or cs.state.waiting
                if status and status.reason and re.fullmatch(r"[a-zA-Z0-9_-]+",status.reason):
                    state["etat_conteneur"]=status.reason
                if cs.state.terminated:
                    state["code_sortie"]=cs.state.terminated.exit_code
            if pod.status.phase in ("Succeeded","Failed"):
                break
            time.sleep(2)
        if state.get("phase")!="Succeeded":
            raise RuntimeError("Pod non réussi")
        logs = api.read_namespaced_pod_log(name,a.namespace,container="preuve",limit_bytes=64000,_request_timeout=TIMEOUT)
        rows = decode(logs, uid, a.node)
        lab.dump(d/"gpu.json", rows)
        result = analyser(rows, dict(synthetique=False, dimension=2048, cycles=3, image=expected_image,
                                      dtype="float32", lot=8, chauffe="3 opérations exclues par cycle"))
        lab.finish(d,meta,result,start)
    except BaseException as e:
        meta.update(fin_utc=lab.utc().isoformat(), erreurs=[type(e).__name__], duree_s=time.monotonic()-start)
        if uid:
            try:
                owned(api.read_namespaced_pod(name,a.namespace,_request_timeout=TIMEOUT),uid,suffix)
                logs = api.read_namespaced_pod_log(name,a.namespace,container="preuve",limit_bytes=64000,_request_timeout=TIMEOUT)
                lab.dump(d/"gpu-partiel.json",decode(logs,uid,a.node))
            except Exception as log_error:
                meta["erreurs"].append(type(log_error).__name__)
        lab.dump(d/"meta.json",meta)
        raise
    finally:
        try:
            lab.dump(d/"etat.json",state)
        finally:
            if uid:
                withdraw(api,a,uid,suffix)
                state.update(retrait="absence vérifiée, 404")
                lab.dump(d/"etat.json",state)
                print("Retrait du Pod vérifié", flush=True)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("action", choices=["render","execute"])
    parser.add_argument("--image-aks", action="store_true",help="Image du service AKS sans lancer de modèle")
    for key in ("context","namespace","node","ns-uid","node-uid","autorisation"):
        parser.add_argument("--"+key)
    a = parser.parse_args()
    if a.action=="render":
        print(json.dumps(manifest("lab-exemple","t4-exemple","exemple",a.image_aks), indent=2))
        return
    target(a)
    from kubernetes import config, client
    with config.new_client_from_config(context=a.context, persist_config=False) as c:
        if not c.configuration.verify_ssl or not c.configuration.host.startswith("https://"):
            raise ValueError("Cible TLS non vérifiée")
        campaign(client.CoreV1Api(c),a)


if __name__=="__main__":
    try:
        main()
    except Exception as e:
        sys.exit(f"Campagne interrompue ({type(e).__name__}). Contrôler etat.json et l’absence du Pod nommé avant une nouvelle tentative.")
