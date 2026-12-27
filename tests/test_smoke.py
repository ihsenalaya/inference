"""Vérifie le parcours de smoke avec de fausses réponses de Kubernetes et HTTP."""
import os
from pathlib import Path
import subprocess
import unittest


LAB = (Path(__file__).resolve().parents[1] / "lab.sh").read_text(encoding="utf-8")
SMOKE = LAB[LAB.index("PASS=0; FAILN=0"):LAB.index("# ---", LAB.index("cmd_smoke() {"))]
SIMULATION = r"""
log() { echo "$@" >&2; }
die() { log ERR "$@"; exit 1; }
readiness() { echo "[OK] plateforme simulée"; }
active_scenario() { echo "$SCENARIO"; }
litellm_key() { echo "$CLE"; }
with_pf() { shift 5; "$@"; }
kubectl() {
  case "$*" in
    *"get gateway "*) echo True ;;
    *"get cm litellm-config"*) echo "$MODELES" ;;
    *"get application root"*) echo "$EXCLUS" ;;
    *"get svc kps-prometheus"*) [[ "$PROM" == oui ]] ;;
    *) return 1 ;;
  esac
}
curl() {
  case "$*" in
    */api/v1/targets*) echo "$CIBLES" ;;
    */api/v1/rules*) echo "$REGLES" ;;
    *'/v1/chat/completions'*'"stream":true'*) echo "$FLUX" ;;
    *'/v1/chat/completions'*) echo "$CHAT" ;;
    *) return 1 ;;
  esac
}
export -f kubectl curl
smoke_checks 0
"""

FLUX = 'data: {"choices":[{"delta":{"content":"Un GPU calcule."}}]}\n\ndata: [DONE]'


class Smoke(unittest.TestCase):
    def simuler(self, **variables):
        env = dict(PATH=os.defpath, SCENARIO="baseline-7b", CLE="test-fictif", MODELES="- model_name: qwen",
                   EXCLUS="", PROM="oui", FLUX=FLUX,
                   CHAT='{"choices":[{"message":{"content":"Un GPU calcule."}}]}',
                   CIBLES='{"data":{"activeTargets":[{"scrapePool":"lab-test","health":"up"}]}}',
                   REGLES='{"data":{"groups":[{"name":"lab.slo","rules":[{"health":"ok"}]}]}}')
        env.update(variables)
        return subprocess.run(["bash", "-c", "set -euo pipefail\n" + SMOKE + SIMULATION],
                              env=env, text=True, capture_output=True, timeout=10)

    def test_tous_les_modeles(self):
        resultat = self.simuler(MODELES="- model_name: qwen\n- model_name: petit")
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        for alias in ("qwen", "petit"):
            self.assertIn(f"chat {alias} (streaming)", resultat.stderr)

    def test_chat_impossible(self):
        for options in ({"CLE": ""}, {"MODELES": ""}, {"CHAT": '{"choices":[]}'}):
            with self.subTest(options=options):
                self.assertNotEqual(self.simuler(**options).returncode, 0)

    def test_flux_vide_ou_incomplet(self):
        for flux in ("data: [DONE]", FLUX.split("\n")[0]):
            with self.subTest(flux=flux):
                self.assertNotEqual(self.simuler(FLUX=flux).returncode, 0)

    def test_prometheus_absent_ou_vide(self):
        for options in ({"PROM": "non"}, {"CIBLES": '{"data":{"activeTargets":[]}}'},
                        {"REGLES": '{"data":{"groups":[]}}'}):
            with self.subTest(options=options):
                self.assertNotEqual(self.simuler(**options).returncode, 0)

    def test_kind_sans_streaming_et_supervision_desactivee(self):
        resultat = self.simuler(SCENARIO="kind-mock", EXCLUS="kube-prometheus-stack,observability-config",
                                PROM="non", FLUX="", CHAT='{"choices":[{"message":{"content":"réponse"}}]}')
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("streaming non testé", resultat.stderr)
        self.assertIn("supervision désactivée", resultat.stderr)


if __name__ == "__main__":
    unittest.main()
