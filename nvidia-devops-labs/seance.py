"""Relecture locale de la séance AKS. Ne connecte aucun client distant."""
from datetime import datetime
import statistics
import lab


def verify():
    events=lab.load(lab.ROOT/"formateur"/"chronologie.json")
    stop=events["arret"]
    if (stop["power"]!="Stopped" or stop["phase"]!="Succeeded" or len(stop["vmss"])!=2 or
            not all(pair[1:]==[0,0] for pair in stop["vmss"])):
        raise ValueError("Arrêt non démontré")
    restore=events["restauration"]
    if not (restore["scenario_retabli"] and restore["replicas"]==2 and restore["sondes_absentes"] and
            all(state=="Synced" for _,state in restore["apps"])):
        raise ValueError("Restauration non démontrée")
    start=datetime.fromisoformat(events["demande_utc"])
    elapsed=(datetime.fromisoformat(stop["utc"])-start).total_seconds()
    if elapsed<=0:
        raise ValueError("Temps incohérent")
    rate=sum(events["tarif_public_usd_h"][k]*events["configuration"][k] for k in ("cpu","t4"))
    groups={"S01":[],"S06":[]}
    failed=[]
    cards=set()
    used=0
    for attempt in events["essais"]:
        s, rid=attempt["module"],attempt["essai"]
        d=lab.locate(s,rid)
        m,r=lab.load(d/"meta.json"),lab.load(d/"brut.json")
        if m["erreurs"]!=attempt["erreurs"] or m["n"]!=len(r["observations"]):
            raise ValueError("État ou effectif incohérent")
        if any("404" not in p["retrait"] for p in attempt["pods"]):
            raise ValueError("Retrait non prouvé")
        used+=len(attempt["pods"])
        if m["erreurs"]:
            failed.append(rid)
            continue
        if not all(p["code_sortie"]==0 and p["phase"]=="Succeeded" for p in attempt["pods"]):
            raise ValueError("Conteneur non réussi")
        if s=="S01":
            if r["parametres"]["synthetique"]:
                raise ValueError("Trace simulée")
            lab.code(s)["analyser"](r["observations"],r["parametres"])
            cards.add(r["observations"][0]["uuid"])
            rates=[x["operations"]/x["duree_s"] for x in r["observations"] if x["phase"]=="calcul"]
            groups[s].append((rid,statistics.median(rates)))
        else:
            import runpy
            result=runpy.run_path(str(lab.source(s)/"paire.py"))["analyser"](r["observations"],r["parametres"])
            signals=[x["error"] for x in r["observations"] if x["case"]=="defaut"]
            if "interface_absente" not in signals or any(x not in ("interface_absente","pair_interrompu") for x in signals):
                raise ValueError("Défaut ambigu")
            groups[s].append((rid,[(x["avant"],x["apres"]) for x in result["comparaisons"][:3]]))
    if len(cards)!=1 or any(len(v)!=3 for v in groups.values()) or len(failed)!=1 or used!=11:
        raise ValueError("Campagne incomplète ou dédoublée")
    return dict(observations=groups,essais_incomplets=failed,pods_retires=used,fenetre_s=elapsed,
                estimation_usd=rate*elapsed/3600,mediane_mat_s=statistics.median(x[1] for x in groups["S01"]),
                nccl_ms=[[statistics.median(s[1][k][i] for s in groups["S06"]) for i in range(2)] for k in range(3)])


if __name__=="__main__":
    result=verify()
    target=lab.ROOT/"formateur"/"synthese.json"
    lab.dump(target,result)
    print(target.relative_to(lab.ROOT))
