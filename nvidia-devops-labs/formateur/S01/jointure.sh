#!/usr/bin/env bash
set -euo pipefail
awk -F, '
  /^uuid,/ {mode=1; next}
  /^gpu_uuid,/ {mode=2; next}
  /^GPU-/ {gsub(/ /,"")
    if (mode==1) {
      if ($5 !~ /^[0-9]+$/ || $5>100 || NF!=7) {bad=1;exit 2}
      util[$1]=$5; alias[$1]=++n
    } else if (mode==2) {
      if ($2 ~ /^[0-9]+$/) pid[$1]++
      else miss[$1]=1
    }
  }
  END {
    if (bad || !n) exit 2
    for (g in util) printf "carte-%d %d%% PID=%s\n",alias[g],util[g],(mode!=2 || miss[g] ? "inconnu" : pid[g]+0)
  }'
