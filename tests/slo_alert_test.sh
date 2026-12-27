#!/usr/bin/env bash
# Essai réel d'une alerte de burn rate : surcharge volontaire de la classe RAG (prompts longs au-dessus de la capacité), puis
# surveillance des alertes SLO dans Prometheus. Usage : tests/slo_alert_test.sh [débit] [durée s]
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
RATE="${1:-0.5}"; DUR="${2:-600}"; LOG="${TMPDIR:-/tmp}/slo-alert-test.log"
BENCH_KEY=lab-rag PER_REQUEST=true RESULT_TAG="${TAG:-overload}" RAG_RATE="$RATE" DURATION="$DUR" WARMUP=0 BENCH_TIMEOUT=1800 bash ./lab.sh bench long-prompt >"$LOG" 2>&1 &
BP=$!
wait_bench() {
  local rc
  wait "$BP" || { rc=$?; echo "Échec du banc (code $rc), voir $LOG" >&2; exit "$rc"; }
  BP=""
}
t0=$(date +%s)
echo "== surcharge RAG à $RATE req/s pendant $DUR s ($(date +%T))"
q() { curl -s -m 10 --data-urlencode "query=$1" http://127.0.0.1:19090/api/v1/query | python3 -c "import sys,json; r=json.load(sys.stdin)['data']['result']; print(' '.join(f\"{x['metric'].get('sli','')}={float(x['value'][1]):.3g}\" for x in r) or '-')"; }
fired=""
while [[ $(( $(date +%s) - t0 )) -lt $(( DUR + 300 )) ]]; do
  b1="$(q 'slo:burn_rate:1h{class="rag"}')"; b5="$(q 'slo:burn_rate:5m{class="rag"}')"
  a="$(curl -s -m 10 http://127.0.0.1:19090/api/v1/alerts | python3 -c "import sys,json; print(','.join(sorted({x['labels']['alertname']+':'+x['labels'].get('sli','')+':'+x['state'] for x in json.load(sys.stdin)['data']['alerts'] if x['labels']['alertname'].startswith('LabSLO')})) or '-')")"
  echo "$(date +%T) t+$(( $(date +%s) - t0 ))s burn1h[$b1] burn5m[$b5] alertes[$a]"
  [[ -z "$fired" && "$a" == *LabSLO*firing* ]] && { fired=$(( $(date +%s) - t0 )); echo ">>> alerte SLO FIRING à t+${fired}s : $a"; }
  [[ -n "$fired" && $(( $(date +%s) - t0 )) -ge $(( fired + 90 )) ]] && break   # 90 s de plus pour laisser Alertmanager notifier le récepteur
  # Ne pas attendre la fin de la fenêtre d'alerte si le Job ou la collecte a échoué.
  for _ in {1..15}; do
    if [[ -n "$BP" ]] && ! kill -0 "$BP" 2>/dev/null; then wait_bench; fi
    sleep 1
  done
done
[[ -z "$BP" ]] || wait_bench
echo "premier déclenchement : ${fired:-jamais} s"
