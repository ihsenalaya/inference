"""Recalcule la sélection de novembre et décembre pour le lecteur hors ligne.

    python3 -B tests/gen_resultats.py [--check]

Liste explicite pour ne jamais publier par mégarde un nouvel essai local.
Les fichiers de résultats restent en lecture seule.
"""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SORTIE = ROOT / "docs/formation/archives.js"

# Identifiant stable, titre pédagogique et dossier de l'essai.
ESSAIS = {
    "Saturation et pics": [
        ("paliers", "7B · De 0,5 à 4 req/s", "baseline-7b-sweep"),
        ("paliers-petit", "1,5B · De 2 à 24 req/s", "small-fp16-sweep"),
        ("keda", "7B · Ajout d’une copie avec KEDA", "baseline-7b-keda-burst"),
        ("pic", "7B · Pic prolongé et alertes", "baseline-7b-burst-alert-test"),
    ],
    "Expérience utilisateur": [
        ("rag", "1,5B · Questions sur documents", "small-fp16-long-prompt-class"),
        ("rag-7b", "7B · Questions sur documents", "baseline-7b-long-prompt-class-nominal"),
        ("lot", "7B · Traitement par lot", "baseline-7b-batch-class"),
        ("lot-petit", "1,5B · Traitement par lot", "small-fp16-batch-class"),
        ("conversation", "7B · Conversation", "baseline-7b-multi-turn-class"),
        ("conversation-petit", "1,5B · Conversation", "small-fp16-multi-turn-class"),
        ("contexte", "1,5B · Historique trop long", "small-fp16-multi-turn-class-2rps-context-overflow"),
        ("chat", "7B · Chat court", "baseline-7b-interactive-class"),
        ("chat-petit", "1,5B · Chat court", "small-fp16-interactive-class"),
    ],
    "Textes longs et surcharge": [
        ("documents", "7B · 150 questions", "baseline-7b-long-prompt"),
        ("documents-long", "7B · 300 questions", "baseline-7b-long-prompt-overload"),
        ("documents-petit", "1,5B · 150 questions", "small-fp16-long-prompt"),
    ],
    "Routage et préfixes partagés": [
        ("llmd", "7B · Istio et llm-d · Décembre", "baseline-7b-shared-prefix-gateway-tp-llmd-154340"),
        ("direct", "7B · Accès direct · Décembre", "baseline-7b-shared-prefix-direct-tp-llmd-154746"),
        ("routage", "7B · Deux copies, réglage par défaut", "baseline-7b-shared-prefix-2replicas-default"),
        ("charge", "7B · Deux copies, charge seule", "baseline-7b-load-only-shared-prefix-2replicas-load-only"),
        ("prefixe", "7B · Une copie", "baseline-7b-shared-prefix"),
        ("prefixe-petit", "1,5B · Une copie", "small-fp16-shared-prefix"),
    ],
    "Charge constante et répétitions": [
        ("controle", "7B · Vérification courte", "baseline-7b-smoke"),
        ("stable", "7B · Via LiteLLM", "baseline-7b-steady"),
        ("istio", "7B · Via Istio", "baseline-7b-steady-gateway"),
        ("stable-petit", "1,5B · Via LiteLLM", "small-fp16-steady"),
        ("istio-petit", "1,5B · Via Istio", "small-fp16-steady-gateway"),
        *[(f"bruit-{modele}-{i}", f"{titre} · Répétition {i}", f"{modele}-steady-noise-r{i}")
          for modele, titre in (("baseline-7b", "7B"), ("small-fp16", "1,5B")) for i in range(1, 4)],
    ],
    "Carte T4 et réglages": [
        ("prefill", "Lecture d’une longue entrée", "gpu-health-prefill-only-s4"),
        ("decode", "Production d’une longue réponse", "gpu-health-decode-only-direct-s4"),
        *[(f"gpu-{r}", f"Escalier · {r.replace('.', ',')} req/s", f"gpu-health-steady-direct-escalier-r{r}")
          for r in ("0.5", "1.5", "2.5")],
        *[(f"gpu-{k}", titre, f"gpu-health-steady-direct-s5-{k}") for k, titre in
          (("lgc750", "Horloge · 750 MHz"), ("lgc900", "Horloge · 900 MHz"),
           ("pl60", "Limite demandée · 60 W"), ("pl65", "Limite demandée · 65 W"))],
    ],
}


def lire(fichier):
    return json.loads(fichier.read_text(encoding="utf-8"))


def palier(fichier):
    data = lire(fichier)
    charge, succes, erreurs = (data[k] for k in ("load_summary", "successes", "failures"))
    if charge["count"] != succes["count"] + erreurs["count"]:
        raise ValueError(f"Décompte incohérent dans {fichier}")
    durees = succes.get("latency") or {}
    ttft = durees.get("time_to_first_token") or {}
    return dict(n=charge["count"], erreurs=erreurs["count"], cible=charge["requested_rate"],
                envoyees=charge["achieved_rate"], servies=(succes.get("throughput") or {}).get("requests_per_sec", 0),
                duree=data["benchmark_time_seconds"], envoi=charge["send_duration"],
                mediane=ttft.get("median"), debut=ttft.get("p95"),
                fin=(durees.get("request_latency") or {}).get("p95"))


def fenetre(dossier):
    """Même fenêtre que goodput.py, mais seuils archivés et décompte des deux retards."""
    g = lire(dossier / "goodput.json")
    with (dossier / "requests.csv").open(newline="", encoding="utf-8") as flux:
        lignes = list(csv.DictReader(flux))
    duree = g["window_s"]
    origine = max(float(r["start"]) for r in lignes) + 1e-6 - duree
    debut, fin = g["slo"]["ttft_le"], g["slo"]["e2e_le"]
    tiers = [dict(ok=0, erreur=0, retard=0) for _ in range(3)]
    tard_debut = tard_fin = cumul = 0
    for r in lignes:
        instant = float(r["start"]) - origine
        if not 0 <= instant < duree:
            continue
        groupe = tiers[int(3 * instant / duree)]
        if r["error"] == "1":
            groupe["erreur"] += 1
            continue
        lent = debut is not None and (not r["ttft"] or float(r["ttft"]) > debut)
        long = fin is not None and float(r["end"]) - float(r["start"]) > fin
        tard_debut += lent
        tard_fin += long
        cumul += lent and long
        groupe["retard" if lent or long else "ok"] += 1
    bilan = {"requests": sum(sum(t.values()) for t in tiers), "errors": sum(t["erreur"] for t in tiers),
             "good": sum(t["ok"] for t in tiers), "bad_ttft": tard_debut, "bad_e2e": tard_fin}
    if any(g[cle] != valeur for cle, valeur in bilan.items()):
        raise ValueError(f"Le CSV diffère du bilan de {dossier.name}")
    return dict(duree=duree, seuilDebut=debut, seuilFin=fin, tiers=tiers, cumul=cumul, **bilan)


def archives():
    for groupe, essais in ESSAIS.items():
        for ident, titre, suffixe in essais:
            date = "2026-12-23" if "-tp-llmd-" in suffixe else "2026-11-17"
            dossier = ROOT / "results" / f"{date}-{suffixe}"
            meta = lire(dossier / "meta.json")
            fichiers = sorted(dossier.glob("stage_*_lifecycle_metrics.json"))
            paliers = [palier(dossier / f"stage_{i}_lifecycle_metrics.json") for i in range(len(fichiers))]
            resume = lire(dossier / "summary_lifecycle_metrics.json")
            if (not paliers or sum(p["n"] for p in paliers) != resume["load_summary"]["count"]
                    or sum(p["erreurs"] for p in paliers) != resume["failures"]["count"]):
                raise ValueError(f"Paliers incomplets dans {dossier.name}")
            essai = dict(id=ident, groupe=groupe, titre=titre, dossier=dossier.name,
                         trajet=meta["target"], profil=meta["profile"], paliers=paliers)
            if (dossier / "goodput.json").is_file():
                essai["client"] = fenetre(dossier)
            yield essai


def contenu():
    donnees = [json.dumps(a, ensure_ascii=False, allow_nan=False, separators=(",", ":")) for a in archives()]
    return ("// Généré par tests/gen_resultats.py à partir des mesures archivées.\n"
            "const archives = [\n" + ",\n".join(donnees) + "\n];\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    texte = contenu()
    if args.check:
        if texte != SORTIE.read_text(encoding="utf-8"):
            raise SystemExit("Données du lecteur à actualiser avec python3 -B tests/gen_resultats.py")
    else:
        SORTIE.write_text(texte, encoding="utf-8")
