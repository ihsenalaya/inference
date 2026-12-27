#!/usr/bin/env python3
"""TP 09. Diagnostic local, revue de métadonnées expurgées et comparaison.

Aucune clé, aucune modification du mode CC et aucun droit de libération de modèle.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import time

# Contrat pédagogique de restitution, pas des claims bruts d'un jeton.
REQUIRED = {
    "cpu": {"sev_snp", "secure_boot", "uki_approved", "fde_policy", "tcb_approved"},
    "gpu": {"cc_production", "h100_nvl", "tcb_approved"},
    "runtimeguard": {"workload_approved", "policy_enforced", "no_open_alert"},
}
PROFILE = {"sku", "gpu", "driver", "kernel", "image", "model", "precision",
           "batch", "input_tokens", "output_tokens", "concurrency",
           "power_limit", "warmup_s", "window_s"}
AGE = 300  # secondes, hypothèse du TP uniquement


def probe(*cmd):
    try:
        return subprocess.run(cmd, check=True, timeout=8, text=True, capture_output=True).stdout.strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""


def secure_boot():
    path = Path("/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c")
    try:
        data = path.read_bytes()
    except OSError:
        return "inconnu"
    return {b"\x01": "actif", b"\x00": "inactif"}.get(data[4:], "inconnu")


def inspect():
    output = probe("nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                   "--format=csv,noheader,nounits")
    rows = list(csv.reader(output.splitlines(), skipinitialspace=True))
    card = rows[0] if len(rows) == 1 and len(rows[0]) == 3 else None
    status = probe("nvidia-smi", "conf-compute", "-f") if card else ""
    detail = probe("nvidia-smi", "conf-compute", "-q") if card else ""
    checks = {
        "single_h100_nvl": bool(card and "H100 NVL" in card[0]),
        "secure_boot": secure_boot(),
        "cc_on": bool(re.search(r"^\s*CC status:\s*ON\s*$", status, re.M)),
        "ready": bool(re.search(r"^\s*CC GPUs Ready State\s*:\s*Ready\s*$", detail, re.M)),
    }
    observed = all(checks[k] is True for k in ("single_h100_nvl", "cc_on", "ready"))
    observed = observed and checks["secure_boot"] == "actif"
    return {
        "status": "PASSED" if observed else "BLOCKED BY ENVIRONMENT",
        "scope": "indices locaux seulement, inconnu traité comme un blocage",
        "kernel": platform.release(), "gpu_name_driver_mib": card,
        "disk_hints": probe("lsblk", "-dn", "-o", "NAME,TYPE,TRAN,HCTL").splitlines(),
        "checks": checks, "attestation": "NOT TESTED", "release_allowed": False,
    }


def review(reports, session, workload, now):
    """Repérer les incohérences. Ne valide aucune attestation, même si tout est présent."""
    if not session.strip() or not workload.strip() or not isinstance(reports, dict):
        raise ValueError("Identifiants ou entrée absents")
    blockers = []
    for key, fields in REQUIRED.items():
        doc = reports.get(key)
        if not isinstance(doc, dict):
            blockers.append(key + " absent")
            continue
        if doc.get("session") != session or doc.get("workload") != workload:
            blockers.append(key + " hors session ou workload")
        issued, expires = doc.get("issued"), doc.get("expires")
        if (type(issued) is not int or type(expires) is not int or
                not now - AGE <= issued <= now < expires):
            blockers.append(key + " date invalide ou expirée")
        for field in sorted(fields | {"verified_by_service", "session_binding"}):
            if doc.get(field) is not True:
                blockers.append(key + "." + field)
    return {"status": "BLOCKED BY ENVIRONMENT" if blockers else "NOT TESTED",
            "blockers": blockers, "release_allowed": False,
            "scope": "revue hors ligne, décision de confiance réservée au vérificateur externe"}


def demo():
    # Aucun cas ne fabrique une attestation positive.
    result = review({"gpu": {"cc_production": True}}, "exemple", "public", 1000)
    if result["release_allowed"] or "cpu absent" not in result["blockers"]:
        raise ValueError("Décision inattendue")
    return {"status": "PASSED", "scope": "exercice de refus sur CPU", "review": result}


def compare(pair):
    baseline, cc = pair["reference"], pair["confidentiel"]
    if not isinstance(baseline, dict) or not isinstance(cc, dict):
        raise ValueError("Jeux invalides")
    if baseline["cc"] is not False or cc["cc"] is not True:
        raise ValueError("Modes non comparables")
    for field in sorted(PROFILE):
        value = baseline.get(field)
        if type(value) is not type(cc.get(field)) or value != cc.get(field):
            raise ValueError("Configuration absente ou différente : " + field)
        if field in {"batch", "input_tokens", "output_tokens", "concurrency"}:
            valid = type(value) is int and value > 0
        elif field in {"power_limit", "warmup_s", "window_s"}:
            valid = (type(value) in (int, float) and math.isfinite(value)
                     and (value >= 0 if field == "warmup_s" else value > 0))
        else:
            valid = isinstance(value, str) and value.strip()
        if not valid:
            raise ValueError("Profil invalide : " + field)
    result = {}
    for field in ("ttft_p95_ms", "tokens_s"):
        a, b = baseline[field], cc[field]
        if (not isinstance(a, list) or not isinstance(b, list) or len(a) < 3 or len(a) != len(b)
                or len(a) != len(baseline["ttft_p95_ms"])
                or any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in a + b)):
            raise ValueError("Au moins trois répétitions positives par mode pour " + field)
        left, right = statistics.median(a), statistics.median(b)
        result[field] = {"reference": left, "confidentiel": right,
                         "delta_pct": round((right / left - 1) * 100, 2)}
    return {"status": "PASSED", "scope": "écart descriptif, causalité non démontrée", "medians": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("demo")
    sub.add_parser("inspect")
    command = sub.add_parser("review")
    command.add_argument("--session", required=True)
    command.add_argument("--workload", required=True)
    sub.add_parser("compare")
    args = parser.parse_args()
    if args.action == "demo":
        out = demo()
    elif args.action == "inspect":
        out = inspect()
    elif args.action == "review":
        out = review(json.load(sys.stdin), args.session, args.workload, int(time.time()))
    else:
        out = compare(json.load(sys.stdin))
    print(json.dumps(out, indent=2, ensure_ascii=False, allow_nan=False))
    return 0 if out["status"] == "PASSED" else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, ValueError, TypeError, OSError, OverflowError) as err:
        # Ne pas journaliser un document ou le détail d'un jeton invalide.
        sys.exit("FAILED — entrée absente ou non comparable, vérifier le schéma (" + type(err).__name__ + ")")
