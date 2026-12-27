"""Tests hors ligne de lab.sh bench. Depuis la racine : python3 -B tests/test_bench.py"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
# Ne charger ni le fichier d'environnement du lab ni les fonctions qui contactent le cluster.
SOURCE = (ROOT / "lab.sh").read_text(encoding="utf-8")
BENCH = SOURCE[SOURCE.index("cmd_bench() {"):SOURCE.index("\n}\n", SOURCE.index("bench_summary() {")) + 3]
FAKES = """
set -euo pipefail
ROOT=$PWD
log() { echo "$*" >&2; }
die() { log ERR "$*"; exit 1; }
use_cluster() { :; }
active_scenario() { echo baseline-7b; }
git() { echo abc123; }
grafana_annotation() { :; }
litellm_key() { echo "$FAKE_KEY"; }
helm() {
  echo "$*" > helm.args
  cat
}
kubectl() {
  case "$*" in
    *"get cm litellm-config"*) echo "- model_name: qwen" ;;
    *"get llminferenceservices"*) echo "qwen model/name qwen-service" ;;
    "apply -f -")
      echo apply >> calls
      cat >/dev/null
      if [[ ${APPLY_ERROR:-} ]]; then echo "erreur $FAKE_KEY" >&2; return 1; fi ;;
    *"get job/"*) echo "${CONDITION:-Complete=True}" ;;
    *"delete secret bench-smoke-"*) echo "$*" >> nettoyages ;;
    *"logs job/"*) cat journal; return "${LOG_CODE:-0}" ;;
    *) echo "appel inattendu" >&2; return 2 ;;
  esac
}
"""


def journal(summary=None, stage=None, extra=""):
    data = json.dumps({"load_summary": {"count": 2}, "successes": {"count": 1},
                       "failures": {"count": 1}})
    return ("diagnostic\n===LAB-RESULTS-BEGIN===\n"
            "=== FILE config.yaml\napi_key: " + Bench.KEY + "\n"
            "=== FILE stage_0_lifecycle_metrics.json\n" + (stage or data) + "\n"
            "=== FILE summary_lifecycle_metrics.json\n" + (summary or data) + "\n"
            + extra + "===LAB-RESULTS-END===\n")


class Bench(unittest.TestCase):
    KEY = "cle-factice.x/42"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        for folder in ("gitops", "scripts"):
            (self.work / folder).symlink_to(ROOT / folder, target_is_directory=True)

    def bench(self, *args, log=None, **options):
        body = log if log is not None else journal()
        if "direct" in args or "gateway" in args:
            body = body.replace(self.KEY, "null")  # Aucun accès à la clé LiteLLM sur ces trajets.
        (self.work / "journal").write_text(body, encoding="utf-8")
        env = dict(PATH=os.defpath, FAKE_KEY=self.KEY, BENCH_TIMEOUT="5", RESULT_TAG="essai")
        env.update(options)
        result = subprocess.run(["bash", "-c", FAKES + BENCH + '\ncmd_bench "$@"', "lab.sh", "smoke", *args],
                                cwd=self.work, env=env, text=True, capture_output=True, timeout=10)
        self.assertNotIn(self.KEY, result.stdout + result.stderr)
        for path in (self.work / "results").glob("*/*"):
            self.assertNotIn(self.KEY.encode(), path.read_bytes())
        return result

    def test_partial_failures_and_csv(self):
        rows = ("=== FILE requests.csv\nstart,end,input_tokens,output_tokens,ttft,tpot,error\n"
                "0,1,16,5,0.2,0.2,0\n1,2,16,0,,,1\n")
        result = self.bench(log=journal(extra=rows), PER_REQUEST="true")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("succès=1, erreurs=1", result.stdout)
        self.assertNotIn(self.KEY, (self.work / "helm.args").read_text())
        out, = (self.work / "results").glob("*-baseline-7b-smoke-essai")
        self.assertEqual(json.loads((out / "meta.json").read_text())["job_state"], "complete")
        self.assertIn("REDACTED", (out / "config.yaml").read_text())
        job = json.loads((out / "meta.json").read_text())["job"]
        self.assertIn(f"-n inference delete secret {job}-config ", (self.work / "nettoyages").read_text())

    def test_timeout_preserves_config_for_running_job(self):
        result = self.bench(BENCH_TIMEOUT="0")
        self.assertEqual(result.returncode, 124)
        self.assertFalse((self.work / "nettoyages").exists())

    def test_unknown_target_or_model(self):
        for args in (("--target", "autre"), ("--model", "introuvable"), ("--target",)):
            with self.subTest(args=args):
                self.assertNotEqual(self.bench(*args).returncode, 0)
                self.assertFalse((self.work / "calls").exists())

    def test_print_dir_only_after_success(self):
        success = self.bench("--print-dir", "--target", "gateway")
        self.assertEqual(success.returncode, 0, success.stderr)
        out, = (self.work / "results").glob("*-gateway-essai")
        self.assertEqual(success.stdout.strip(), str(out))
        self.assertIn("succès=1", success.stderr)
        failure = self.bench("--print-dir", CONDITION="Failed=True")
        self.assertEqual(failure.returncode, 1)
        self.assertEqual(failure.stdout, "")

    def test_previous_run_cannot_validate_a_new_one(self):
        self.assertEqual(self.bench("--target", "direct").returncode, 0)
        path, = (self.work / "results").glob("*-direct-essai/run.log")
        previous = path.read_bytes()
        self.assertNotEqual(self.bench("--target", "direct", log="incomplet").returncode, 0)
        self.assertEqual(path.read_bytes(), previous)
        self.assertEqual((self.work / "calls").read_text(), "apply\n")

    def test_failed_or_timed_out_job_keeps_reports(self):
        for state, code, options in (("failed", 1, {"CONDITION": "Failed=True"}),
                                     ("timeout", 124, {"BENCH_TIMEOUT": "0"})):
            with self.subTest(state=state):
                result = self.bench("--target", "gateway", RESULT_TAG=state, **options)
                self.assertEqual(result.returncode, code, result.stderr)
                out, = (self.work / "results").glob(f"*-gateway-{state}")
                self.assertTrue((out / "summary_lifecycle_metrics.json").exists())
                self.assertEqual(json.loads((out / "meta.json").read_text())["job_state"], state)

    def test_bad_reports_or_collection(self):
        broken_csv = "=== FILE requests.csv\nstart,end,input_tokens,output_tokens,ttft,tpot,error\n0,1\n1,2\n"
        for tag, options in {
            "missing": {"log": "diagnostic " + self.KEY},
            "absent": {"log": journal().replace("summary_lifecycle_metrics.json", "other.json")},
            "truncated": {"log": journal().split("===LAB-RESULTS-END===")[0]},
            "summary": {"log": journal(summary="{")},
            "stage": {"log": journal(stage="{}")},
            "csv": {"PER_REQUEST": "true"},
            "bad-csv": {"PER_REQUEST": "true", "log": journal(extra=broken_csv)},
            "logs": {"LOG_CODE": "1"},
            "apply": {"APPLY_ERROR": "1"},
        }.items():
            with self.subTest(tag=tag):
                result = self.bench(RESULT_TAG=tag, **options)
                self.assertNotEqual(result.returncode, 0)
                path, = (self.work / "results").glob(f"*-smoke-{tag}/run.log")
                self.assertTrue(path.stat().st_size)


@unittest.skipUnless(shutil.which("helm"), "Helm absent, rendu local du chart ignoré")
class ChartBench(unittest.TestCase):
    def test_config_avec_et_sans_cle(self):
        chart = ROOT / "gitops/bench"
        profils = sorted((chart / "profiles").glob("*.yaml"))
        self.assertTrue(profils)
        for profil in profils:
            for cle in (Bench.KEY, ""):
                with self.subTest(profil=profil.stem, authentifie=bool(cle)):
                    rendu = subprocess.run(
                        ["helm", "template", "bench", str(chart), "--set", f"profile={profil.stem}",
                         "--set-file", "apiKey=-"], input=cle, text=True, capture_output=True, timeout=15)
                    self.assertEqual(rendu.returncode, 0, rendu.stderr)
                    config, job = list(yaml.safe_load_all(rendu.stdout))
                    self.assertEqual(config["kind"], "Secret" if cle else "ConfigMap")
                    donnees = config["stringData" if cle else "data"]
                    serveur = yaml.safe_load(donnees["config.yml"])["server"]
                    self.assertEqual(serveur.get("api_key", ""), cle)
                    self.assertNotIn(Bench.KEY, str(job))
                    volumes = job["spec"]["template"]["spec"]["volumes"]
                    cfg = next(v for v in volumes if v["name"] == "cfg")
                    source = cfg["secret"]["secretName"] if cle else cfg["configMap"]["name"]
                    self.assertEqual(source, config["metadata"]["name"])


if __name__ == "__main__":
    unittest.main()
