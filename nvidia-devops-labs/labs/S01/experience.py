"""Trace de cours, fabrication déterministe sans CUDA. Même analyse pour les deux voies."""
from statistics import median
import math

PHASES = ("repos", "chauffe", "calcul", "retour")


def fixture():
    rows = []
    for i in range(3):
        for j, phase in enumerate(PHASES):
            rows.append(dict(cycle=i+1, phase=phase, seconde_fictive=i*16+j*4,
                             pod_uid="pod-fictif", noeud="noeud-fictif", uuid="GPU-FICTIF-01", pid=17,
                             pids=[] if not i and j==0 else [17], gpu_pct=[0, 40, 84+i, 1][j],
                             mem_mio=[12 if i==0 else 520, 520, 524+i, 520][j],
                             operations=[0, 3, 400+8*i, 0][j], duree_s=[2, .5, 4, 2][j],
                             controle=2048 if j in (1, 2) else None, sync=j in (1, 2)))
    return rows


def analyser(observations, parametres):
    rows = observations
    if len(rows) != 12 or [(r["cycle"], r["phase"]) for r in rows] != [
            (i, phase) for i in range(1, 4) for phase in PHASES]:
        raise ValueError("Phase absente, dupliquée ou hors ordre")
    for key in ("pod_uid", "noeud", "uuid", "pid"):
        if not rows[0].get(key) or len({r.get(key) for r in rows}) != 1:
            raise ValueError("Identité instable " + key)
    for r in rows:
        for field in ("operations", "duree_s", "mem_mio", "gpu_pct"):
            value = r.get(field)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError("Mesure manquante ou invalide " + field)
        if r["gpu_pct"] > 100 or not r["duree_s"] or type(r["operations"]) is not int:
            raise ValueError("Fenêtre, activité ou compte invalide")
        if r["phase"] in ("calcul", "chauffe"):
            if not parametres["synthetique"] and r.get("uuid_cuda_verifie") is not True:
                raise ValueError("Attribution de la carte non vérifiée")
            if not parametres["synthetique"]:
                for k in ("intervalle_cuda_ms", "tenseurs_octets"):
                    if type(r.get(k)) not in (int,float) or not math.isfinite(r[k]) or r[k]<=0:
                        raise ValueError("Mesure du processus absente")
            if not r["operations"] or r.get("sync") is not True or r["controle"] != parametres["dimension"]:
                raise ValueError("Calcul inachevé ou résultat faux")
        elif r["operations"] != 0:
            raise ValueError("Témoin contaminé")
    def med(phase, field):
        return median((r["operations"]/r["duree_s"] if field=="debit" else r[field])
                      for r in rows if r["phase"]==phase)
    comps = []
    fields = [
        ("debit", "Multiplications terminées", "matrices/s", "Le compteur attend la fin du calcul et contrôle deux cellules.",
         "Un lot très petit ferait surtout apparaître le coût de lancement.", "Refaire avec une autre taille de lot, durée fixe."),
        ("gpu_pct", "Activité de la carte", "%", "Un échantillon indique une occupation dans la fenêtre du pilote.",
         "Un voisin peut avoir exécuté un noyau.", "Croiser PID, cgroup et UUID côté hôte sur une carte isolée."),
        ("mem_mio", "Mémoire occupée", "Mio", "La mémoire est observée sur la carte entière.",
         "Le contexte et le cache peuvent persister au repos.", "Observer après sortie du processus et contrôler les autres clients.")]
    for x, y in (("repos","calcul"), ("calcul","retour")):
        for field, name, unit, meaning, alternative, test in fields:
            measure = "operations / duree_s" if field=="debit" else field
            comps.append(dict(nom=f"{name} · {x} → {y}", avant=med(x,field), apres=med(y,field),
                              unite=unit, source=f"observations, médiane de {measure} par phase, cycles 1 à 3, hors chauffe",
                              interpretation=meaning, alternative=alternative, test=test))
    active = [r for r in rows if r["phase"]=="calcul"]
    match = sum(r.get("pids")==[r["pid"]] for r in active)
    result = f"Sur trois fenêtres de calcul, {match} présentent uniquement le même numéro de PID que l’application. "
    result += "Les opérations sont terminées et vérifiées durant la charge. "
    if med("calcul","gpu_pct") <= max(med("repos","gpu_pct"), med("retour","gpu_pct")):
        result += "L’activité globale ne suit pas la charge. Examiner les autres clients ou décaler l’échantillonnage. "
    limit = "Un PID numérique peut désigner autre chose dans un autre espace de noms. Pas de part individuelle déduite des compteurs globaux. Les cycles partagent le même processus."
    if parametres["synthetique"]:
        result = "Trace synthétique uniquement. " + result
        limit += " Aucun GPU mesuré."
    else:
        result += "Les UUID CUDA et NVIDIA concordent. Les tenseurs de ce processus occupent une médiane de "
        result += f"{median(r['tenseurs_octets'] for r in active)/1048576:.2f} Mio en calcul. "
        result += "L’intervalle médian entre événements CUDA est de "
        result += f"{median(r['intervalle_cuda_ms'] for r in active):.2f} ms. "
        limit += " Un intervalle entre événements CUDA inclut les éventuels temps morts du flux. Il ne mesure pas l’activité exclusive des unités de calcul."
    return dict(observations=rows, parametres=parametres, comparaisons=comps, conclusion=result,
                limites=limit, type="Simulation S01" if parametres["synthetique"] else "Mesure CUDA sur T4")


def run(work):
    return analyser(fixture(), dict(synthetique=True, dimension=2048, cycles=3, fenetre="secondes fictives",
                                    chauffe="3 opérations par cycle exclues"))
