"""Deux Pods temporaires, sans service ni modification réseau. Exécution uniquement sur accord."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import ipaddress
import json
from pathlib import Path
import runpy
import sys
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"S01"))
import campagne as single
import lab
T=(4,10)
PREFIX="preuve-s06"


def pod(a,suffix,rank,addr):
    if not any(ipaddress.IPv4Address(addr) in ipaddress.ip_network(cidr) for cidr in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
        raise ValueError("IP privée attendue")
    m=single.manifest(a.namespace,a.node,suffix,aks=True)
    m["metadata"].update(name=PREFIX+"-"+suffix,labels={PREFIX:suffix})
    spec=m["spec"]
    spec["activeDeadlineSeconds"]=360
    c=spec["containers"][0]
    c["command"]=["python3","-Bu","-c",(HERE/"torch_pair.py").read_text(encoding="utf-8")]
    c["env"]=[{"name":k,"value":v} for k,v in (("RANK",str(rank)),("MASTER_ADDR",addr),("MASTER_PORT","29500"),
             ("HOME","/tmp"),("OMP_NUM_THREADS","1"),("PYTHONDONTWRITEBYTECODE","1"))]
    spec["volumes"].append({"name":"shm","emptyDir":{"medium":"Memory","sizeLimit":"128Mi"}})
    c["volumeMounts"].append({"name":"shm","mountPath":"/dev/shm"})
    return m


def campaign(api,targets):
    if (len(targets)!=2 or len({a.node_uid for a in targets})!=2 or len({a.node for a in targets})!=2
            or len({(a.context,a.namespace,a.ns_uid) for a in targets})!=1):
        raise ValueError("Deux nœuds distincts dans le même lab sont requis")
    for a in targets:
        single.guard(api,a,True)
    analyse=runpy.run_path(str(HERE/"paire.py"))["analyser"]
    d,meta=lab.begin("S06","python labs/S06/campagne_paire.py [deux cibles vérifiées et masquées]","plan_paire.md")
    print("Exécution",d.name,flush=True)
    start=time.monotonic()
    statuses={}
    records=[]
    addr=None
    def remove(a,uid,suffix):
        single.withdraw(api,a,uid,suffix,PREFIX)
        statuses[suffix]["retrait"]="absence vérifiée, 404"
        lab.dump(d/"etat.json",statuses)
    def read(record):
        a,uid,suffix=record
        p=api.read_namespaced_pod(PREFIX+"-"+suffix,a.namespace,_request_timeout=T)
        single.owned(p,uid,suffix,PREFIX)
        if p.spec.node_name and p.spec.node_name!=a.node:
            raise ValueError("Placement modifié")
        if len(p.spec.containers)!=1 or p.spec.containers[0].image!=single.IMAGE_AKS:
            raise ValueError("Image ou conteneurs inattendus")
        statuses[suffix]["phase"]=p.status.phase
        for c in p.status.container_statuses or []:
            if c.state.terminated:
                statuses[suffix]["code_sortie"]=c.state.terminated.exit_code
        return p
    with ExitStack() as cleanup:
        try:
            for rank,a in enumerate(targets):
                suffix=d.name.split("-")[-1]+"-"+str(rank)
                statuses[suffix]=dict(rang=rank,creation="indéterminée",retrait="non confirmé")
                lab.dump(d/"etat.json",statuses)
                body=pod(a,suffix,rank,addr or "10.0.0.1")
                if not rank:
                    body["spec"]["containers"][0]["env"][1]={"name":"MASTER_ADDR","valueFrom":{"fieldRef":{"fieldPath":"status.podIP"}}}
                single.guard(api,a,True)
                created=api.create_namespaced_pod(a.namespace,body,_request_timeout=T)
                uid=created.metadata.uid
                if not uid:
                    raise ValueError("UID absent")
                records.append((a,uid,suffix))
                cleanup.callback(remove,a,uid,suffix)
                single.owned(created,uid,suffix,PREFIX)
                statuses[suffix]["creation"]="confirmée"
                if not rank:
                    while time.monotonic()-start<115:
                        first=read(records[0])
                        addr=first.status.pod_ip
                        if addr:
                            break
                        time.sleep(2)
                    if not addr:
                        raise TimeoutError("Adresse privée du premier Pod absente")
            previous=[]
            while time.monotonic()-start<365:
                states=[read(x).status.phase for x in records]
                if states!=previous:
                    print("Phases des deux rangs",states,flush=True)
                    previous=states
                    lab.dump(d/"etat.json",statuses)
                if all(v in ("Succeeded","Failed") for v in states):
                    break
                time.sleep(2)
            else:
                raise TimeoutError("Arrêt au délai prévu")
            if read(records[0]).status.pod_ip!=addr:
                raise ValueError("Adresse du témoin modifiée")
        finally:
            rows=[]
            for rank,record in enumerate(records):
                a,_,suffix=record
                try:
                    read(record)
                    logs=api.read_namespaced_pod_log(PREFIX+"-"+suffix,a.namespace,container="preuve",
                                                     limit_bytes=80000,_request_timeout=T)
                    for line in logs.splitlines():
                        if line.startswith("OBS "):
                            r=json.loads(line[4:])
                            if r.get("rank")!=rank:
                                raise ValueError("Rang différent")
                            rows.append(r)
                except Exception as e:
                    meta["erreurs"].append(type(e).__name__)
            lab.dump(d/"gpu.json",rows)
            lab.dump(d/"etat.json",statuses)
            meta.update(fin_utc=datetime.now(timezone.utc).isoformat(),duree_s=time.monotonic()-start)
            if sys.exc_info()[0]:
                meta["erreurs"].append(sys.exc_info()[0].__name__)
            lab.dump(d/"meta.json",meta)
        try:
            if meta["erreurs"] or states!=["Succeeded","Succeeded"]:
                raise RuntimeError("Échec des processus ou de la collecte")
            params=dict(profil="paire_nccl",image=single.IMAGE_AKS,noeuds_distincts=True,rangs=2,
                        repetitions=15,chauffe=3,transport="Socket",tailles_octets=[8192,1048576,16777216])
            result=analyse(rows,params)
            result["parametres"].update(params)
            lab.finish(d,meta,result,start)
        except Exception as err:
            meta["erreurs"].append(type(err).__name__)
            lab.dump(d/"meta.json",meta)
            raise
    print("Retrait des deux Pods vérifié",flush=True)


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for k in ("context","namespace","ns-uid","autorisation"):
        parser.add_argument("--"+k,required=True)
    parser.add_argument("--nodes",nargs=2,required=True)
    parser.add_argument("--uids",nargs=2,required=True)
    a=parser.parse_args()
    if a.autorisation!="/".join([a.context,a.namespace,*a.nodes]):
        raise ValueError("Cibles à confirmer")
    targets=[SimpleNamespace(context=a.context,namespace=a.namespace,ns_uid=a.ns_uid,node=n,node_uid=u,
              autorisation="/".join([a.context,a.namespace,n])) for n,u in zip(a.nodes,a.uids)]
    for target in targets:
        single.target(target)
    from kubernetes import config,client
    with config.new_client_from_config(context=a.context,persist_config=False) as c:
        if not c.configuration.verify_ssl or not c.configuration.host.startswith("https://"):
            raise ValueError("Cible TLS non vérifiée")
        campaign(client.CoreV1Api(c),targets)


if __name__=="__main__":
    try:
        main()
    except Exception as e:
        sys.exit(f"Campagne interrompue ({type(e).__name__}). Contrôler etat.json et l’absence des deux Pods.")
