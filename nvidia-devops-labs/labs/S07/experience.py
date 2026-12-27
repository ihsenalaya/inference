"""Lectures réelles d’un fichier local et deux perturbations circonscrites au processus."""
import math
from pathlib import Path
from statistics import median
from time import perf_counter_ns, thread_time_ns, sleep
from zlib import crc32

SIZE = 256 * 1024
CONDITIONS = ["première", "relecture", "pause", "préparation", "retour"]


def measure(path, label, turn, expected_crc, loops=1, pause_ms=0):
    start = perf_counter_ns()
    cpu = thread_time_ns()
    with path.open("rb") as file:
        block = file.read(SIZE+1)
    read = perf_counter_ns()
    if len(block) != SIZE:
        raise ValueError("Bloc incomplet ou trop volumineux")
    if pause_ms:
        sleep(pause_ms / 1000)
    ready = perf_counter_ns()
    for _ in range(loops):
        if crc32(block) != expected_crc:
            raise ValueError("Contenu altéré")
    end = perf_counter_ns()
    return dict(cas=label, tour=turn, taille_B=len(block), controles=loops, pause_demandee_ms=pause_ms,
                lecture_ms=(read-start)/1e6, attente_ms=(ready-read)/1e6,
                preparation_ms=(end-ready)/1e6, lot_ms=(end-start)/1e6,
                cpu_ms=(thread_time_ns()-cpu)/1e6)


def analyser(observations, parametres):
    keys = [(r["tour"],r["cas"]) for r in observations]
    if sorted(keys) != sorted((i,c) for i in range(4) for c in CONDITIONS):
        raise ValueError("Condition manquante ou répétée")
    for row in observations:
        if row["taille_B"] != SIZE or not all(
                type(row[k]) in (int,float) and math.isfinite(row[k]) and row[k] >= 0
                for k in ("lecture_ms","attente_ms","preparation_ms","lot_ms","cpu_ms")):
            raise ValueError("Unité, taille ou durée invalide")
        if not math.isclose(sum(row[k] for k in ("lecture_ms","attente_ms","preparation_ms")),
                            row["lot_ms"], abs_tol=1e-6):
            raise ValueError("Chronologie incohérente")

    def value(case, field):
        return median(r[field] for r in observations if r["tour"] > 0 and r["cas"] == case)

    def compare(field, a, b, label, why, alt, test):
        return dict(nom=label, avant=value(a, field), apres=value(b, field), unite="ms",
                    source=f"observations.{field}, médiane des tours 1 à 3, {a} puis {b}",
                    interpretation=why, alternative=alt, test=test)

    comparisons = [
        compare("lecture_ms", "première", "relecture", "Première lecture et relecture",
                "Les données viennent d’être écrites. Le cache est potentiellement déjà chaud.",
                "Une inspection antivirus peut influer sur la première ouverture.",
                "Comparer des blocs distincts préexistants avec lectures aléatoires sans purger les caches."),
        compare("lot_ms", "relecture", "pause", "Lot avec attente injectée",
                "La pause intervient après la fermeture du fichier.",
                "Une désélection du thread peut allonger cette attente.",
                "Comparer attente_ms à pause_demandee_ms puis mesurer le retour sans délai."),
        compare("lecture_ms", "relecture", "pause", "Lecture avant la pause",
                "Ce chronomètre s’arrête à la fermeture du fichier.",
                "Un autre lecteur peut entrer en concurrence.",
                "Comparer la file disque et une seconde série sans concurrence."),
        compare("cpu_ms", "relecture", "préparation", "CPU du thread avec préparation accrue",
                "Le contrôle du même bloc est répété, sans relire le fichier.",
                "Les autres processus peuvent retarder le thread sans consommer son temps CPU.",
                "Rapprocher preparation_ms et cpu_ms des limites CPU du conteneur."),
        compare("lot_ms", "pause", "retour", "Retour au traitement de référence",
                "Le dernier lot utilise de nouveau un seul contrôle sans injection.",
                "Une baisse peut aussi venir du cache.",
                "Refaire les paires dans l’ordre inverse.")
    ]
    match = (value("pause","lot_ms") > 200 and
             value("pause","lecture_ms") - value("relecture","lecture_ms") < 20 and
             value("préparation","cpu_ms") > value("relecture","cpu_ms"))
    return dict(type="Mesure locale CPU et stockage, délai artificiel", parametres=parametres,
                observations=observations, comparaisons=comparisons,
                conclusion=("Critères locaux atteints." if match else "Au moins un critère manque, approfondir.") +
                           " Examiner séparément le temps de lecture et le temps du lot.",
                limites="Trois blocs sur le même poste, aucun montage distant ni débit GPU validé. Cache froid non démontré.")


def run(work: Path):
    rows = []
    for i in range(4):
        path = work / f"bloc-{i}.bin"
        block = bytes(range(256))*1024
        expected = crc32(block)
        with path.open("xb") as file:
            file.write(block)
        order = CONDITIONS[:] if i%2 else CONDITIONS[:2]+["préparation","pause","retour"]
        for name in order:
            rows.append(measure(path, name, i, expected, loops=256 if name=="préparation" else 1,
                                pause_ms=220 if name=="pause" else 0))
    return analyser(rows, dict(taille_B=SIZE, repetitions=3, tour_chauffe=0, unite="ms",
                               attente_injectee_ms=220, controles_preparation=256))
