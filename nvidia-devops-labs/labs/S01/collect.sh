#!/usr/bin/env bash
# Linux, dans le Pod ou sur son hôte déjà autorisé. Aucun fichier écrit.
set -euo pipefail
export LC_ALL=C
printf 'utc=%s kernel=%s arch=%s uid=%s\n' "$(date -u +%FT%TZ)" "$(uname -r)" "$(uname -m)" "$(id -u)"
if ! command -v nvidia-smi >/dev/null 2>&1; then
  printf '%s\n' 'nvidia-smi absent' >&2
  exit 3
fi
printf '%s\n' 'uuid,model,driver,bus,util_pct,total_MiB,used_MiB'
nvidia-smi --query-gpu=uuid,name,driver_version,pci.bus_id,utilization.gpu,memory.total,memory.used --format=csv,noheader,nounits
printf '%s\n' 'gpu_uuid,pid,used_MiB'
nvidia-smi --query-compute-apps=gpu_uuid,pid,used_gpu_memory --format=csv,noheader,nounits
if [[ -r /proc/self/status ]]; then
  grep -E '^(NSpid|Cpus_allowed_list|Mems_allowed_list):' /proc/self/status || true
fi
