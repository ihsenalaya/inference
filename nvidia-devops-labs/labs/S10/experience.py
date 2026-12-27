"""Essai HTTP local. Aucun changement de réseau, de DNS ou de service externe."""
from contextlib import contextmanager, ExitStack
from http.client import HTTPConnection, IncompleteRead
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import median
from threading import Thread
from time import monotonic_ns
from datetime import datetime, timezone


class Origine(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(2)

    def repondre(self, code, texte=b"", couper=False):
        self.send_response(code)
        self.send_header("Content-Length", str(len(texte)))
        self.end_headers()
        if couper:
            self.server.defaut_ns = monotonic_ns()
            self.server.pret = False
            texte = texte[:3]
        self.wfile.write(texte)

    def do_GET(self):
        if self.path not in ("/live", "/ready/model-v1"):
            return self.repondre(404)
        self.repondre(200 if self.path == "/live" or self.server.pret else 503)

    def do_POST(self):
        s = self.server
        if self.path != "/chat" or not s.pret:
            return self.repondre(503)
        cle = self.headers.get("Idempotency-Key")
        if cle not in ("warm", "req-1"):
            return self.repondre(400)
        if cle != "warm":
            if not s.proteger or cle not in s.effets:
                s.effets.append(cle)
        self.repondre(200, b"bonjour", s.couper)


@contextmanager
def origine(pret, proteger, effets):
    with ThreadingHTTPServer(("127.0.0.1", 0), Origine) as serveur:
        serveur.pret, serveur.couper = pret, False
        serveur.effets, serveur.proteger = effets, proteger
        thread = Thread(target=serveur.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
        thread.start()
        try:
            yield serveur
        finally:
            serveur.shutdown()
            thread.join(timeout=2)


def appel(serveur, chemin, cle=None):
    if serveur.server_address[0] != "127.0.0.1":
        raise ValueError("Origine locale exigée")
    client = HTTPConnection(*serveur.server_address, timeout=2)
    try:
        headers = {"Idempotency-Key": cle} if cle else {}
        client.request("POST" if cle else "GET", chemin, headers=headers)
        reponse = client.getresponse()
        try:
            return reponse.status, reponse.read().decode("ascii"), True
        except IncompleteRead as err:
            return reponse.status, err.partial.decode("ascii"), False
    finally:
        client.close()


def router(origines):
    codes = [appel(o, "/ready/model-v1")[0] for o in origines]
    return next((i for i, code in enumerate(codes) if code == 200), None), codes


def essai(no, proteger):
    effets = []
    with ExitStack() as stack:
        a,b = [stack.enter_context(origine(pret, proteger, effets)) for pret in (True,False)]
        origines = [a,b]
        vie = appel(b, "/live")[0]
        froid = router(origines)[1]
        b.pret = True
        principal, pret = router(origines)
        if principal != 0 or pret != [200,200] or appel(a,"/chat","warm") != (200,"bonjour",True):
            raise RuntimeError("Échec du préchauffage")
        a.couper = True
        utc = datetime.now(timezone.utc).isoformat()
        statut, prefixe, complet = appel(origines[principal],"/chat","req-1")
        secours, panne = router(origines)
        if secours != 1:
            raise RuntimeError("Secours indisponible")
        code, texte, fini = appel(origines[secours],"/chat","req-1")
        delai = (monotonic_ns()-a.defaut_ns)/1e6
        a.pret, a.couper = True, False
        retour = router(origines)[0]
        return dict(repetition=no, utc=utc, protection=proteger, vie_b=vie, modeles_froids=froid,
                    modeles_prets=pret, statut_a=statut, tronque=not complet, extrait=prefixe,
                    sondes_apres=panne, secours="B", statut_b=code, recu=texte, complet=fini,
                    effets=len(effets), reprise_ms=delai, retour_a=retour==0)


def run(work: Path):
    observations = []
    for no in (1,2,3):
        for proteger in ([False,True] if no%2 else [True,False]):
            try:
                observations.append(essai(no, proteger))
            except (OSError, RuntimeError) as err:
                observations.append(dict(repetition=no, protection=proteger, erreur=type(err).__name__))
    return analyser(observations, {"repetitions":3, "octets":7, "timeout_s":2,
                                  "sonde":"GET /ready/model-v1", "chauffe_exclue":1})


def analyser(observations, parametres):
    def conforme(r):
        return ("erreur" not in r and r["vie_b"] == 200 and r["modeles_froids"] == [200,503]
                and r["statut_a"] == 200 and r["tronque"] and r["extrait"] == "bon"
                and r["sondes_apres"] == [503,200] and r["secours"] == "B" and r["statut_b"] == 200
                and r["complet"] and r["recu"] == "bonjour" and r["retour_a"] and r["reprise_ms"] >= 0)
    bras = [[r for r in observations if r["protection"] == p and conforme(r)] for p in (False,True)]
    resultats = []
    complet = all(len(cas)==parametres["repetitions"] for cas in bras)
    if complet:
        for champ, nom, unite, explication, autre, test in (
            ("effets","Effets par demande","effets","Une clé commune protège le compteur local.",
             "Un registre isolé par région perdrait cette garantie.","Tester deux registres et une écriture concurrente."),
            ("reprise_ms","Reprise sur boucle locale","ms","Ce délai inclut la détection et la réponse de B.",
             "Le système peut retarder un thread.","Répéter à charge contrôlée, sans conclure sur quelques millisecondes.")):
            x, y = [median(r[champ] for r in cas) for cas in bras]
            resultats.append(dict(nom=nom, avant=x, apres=y, unite=unite,
                                  source=f"experience.py, essai, médiane de {champ} par protection (3 par bras)",
                                  interpretation=explication, alternative=autre, test=test))
    ok = complet and all(r["effets"] == (1 if r["protection"] else 2) for r in observations)
    return dict(type="Mesure HTTP en boucle locale, modèle factice et effet simulé",
                parametres=parametres, observations=observations, comparaisons=resultats,
                conclusion=("Critères locaux atteints. Une nouvelle requête remplace le flux incomplet." if ok else
                            "ÉCHEC de la maquette. Examiner les observations, ne pas annoncer une reprise."),
                limites="Routage en mémoire à sonde immédiate, appels séquentiels, registre commun sans concurrence. Aucun Front Door ni GPU.")
