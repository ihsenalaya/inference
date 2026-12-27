"""Profil CPU supplémentaire isolé, sans dépendance PyTorch pour la relecture."""
from collections import Counter
import json
import math
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
import lab


def analyser(observations, parametres):
    if len(observations)!=3:
        raise ValueError("Trois processus attendus")
    for r in observations:
        if len(r["runs"])!=3 or not r["operateurs_us"]:
            raise ValueError("Trace incomplète")
        if [(s["micro"],s["checkpoint"]) for s in r["runs"]] != [(16,False),(4,False),(16,True)]:
            raise ValueError("Variantes modifiées")
        for s in r["runs"]:
            if not all(math.isfinite(s[k]) for k in ("elapsed_ms","loss","last_grad_norm")) or s["elapsed_ms"]<=0:
                raise ValueError("Mesure invalide")
    def med(j, key):
        return median(r["runs"][j][key] for r in observations)
    delta=max(abs(r["runs"][0][k]-r["runs"][1][k]) for r in observations for k in ("loss","last_grad_norm"))
    comps=[]
    for j,title in ((1,"Micro-lot de 16 puis de 4"), (2,"Pas sans puis avec recalcul")):
        a,b=med(0,"elapsed_ms"),med(j,"elapsed_ms")
        comps.append(dict(nom=title,avant=a,apres=b,unite="ms",
             source=f"observations[*].runs[0 et {j}].elapsed_ms, médianes de trois processus après chauffe",
             interpretation="Le second bras prend "+("plus" if b>a else "moins" if b<a else "autant")+" de temps sur ce poste.",
             alternative="Ordre fixe, caches et charge de WSL peuvent déplacer la médiane.",
             test="Alterner les ordres à nombre de fils égal, puis comparer les paires par processus."))
    ok=delta<=1e-5
    return dict(observations=observations,parametres=parametres,type="Profil PyTorch CPU sous Linux, modèle synthétique",
                comparaisons=comps, conclusion=f"Écart absolu maximal de perte ou de norme de gradient, bras micro-lot : {delta:.8g}. Tolérance de 0,00001 "+("respectée." if ok else "dépassée."),
                limites="Trois processus et un seul pas mesuré par bras. Le profil indépendant est hors fenêtre. Aucun résultat de performance GPU.")


def run():
    model=HERE.parents[2]/"labs"/"02-cuda"/"memory.py"
    d,m=lab.begin("S05","python labs/S05/profil_cpu.py")
    (d/"protocole.md").write_text((HERE/"profil_cpu.md").read_text(encoding="utf-8").replace("](README.md)","](../../../labs/S05/README.md)").replace("](../../../labs/02-cuda/","](../../../../labs/02-cuda/"),encoding="utf-8")
    print(d.name,flush=True)
    t0=time.monotonic()
    obs=[]
    try:
        for i in range(3):
            start=lab.utc().isoformat()
            with tempfile.TemporaryDirectory(prefix="profil-s05-") as work:
                art=Path(work)/"profil"
                p=subprocess.run([sys.executable,"-B",str(model),"--device","cpu","--batch","16","--artifacts",str(art)],
                      timeout=90,capture_output=True,env={**os.environ,"CUDA_VISIBLE_DEVICES":"","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1"})
                if p.returncode:
                    raise RuntimeError(f"Profil CPU interrompu, code {p.returncode}")
                summary=json.loads((art/"report.json").read_text(encoding="utf-8"))
                if summary["device"]!="cpu" or summary["status"]!="PASSED":
                    raise RuntimeError("Profil CPU à vérifier")
                trace=json.loads((art/"trace.json").read_text(encoding="utf-8"))
                ops=Counter()
                for e in trace["traceEvents"]:
                    if e.get("cat")=="cpu_op" and e.get("ph")=="X" and e["name"].startswith("aten::"):
                        ops[e["name"]]+=e["dur"]
                obs.append(dict(essai=i+1,debut_utc=start,fin_utc=lab.utc().isoformat(),torch=summary["torch_version"],
                                runs=summary["runs"],operateurs_us=dict(ops),code=p.returncode))
                lab.dump(d/"profil_intermediaire.json",obs)
        result=analyser(obs,dict(profil="pytorch_cpu_s05",chauffe_par_bras=1,processus=3,threads=1,graine=17,
            commande="python ../labs/02-cuda/memory.py --device cpu --batch 16 --artifacts DOSSIER_TEMPORAIRE"))
        print(lab.finish(d,m,result,t0).relative_to(lab.ROOT))
    except BaseException as e:
        m.update(fin_utc=lab.utc().isoformat(),erreurs=[type(e).__name__],duree_s=time.monotonic()-t0)
        lab.dump(d/"meta.json",m)
        raise


if __name__=="__main__":
    run()
