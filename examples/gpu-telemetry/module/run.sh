#!/bin/sh
set -eu

label="${1:?input label is required}"
output="${2:?output path is required}"
mkdir -p "$(dirname "$output")"

snapshot() {
  nvidia-smi \
    --query-gpu=index,name,uuid,memory.total,utilization.gpu,memory.used \
    --format=csv,noheader,nounits
}

{
  printf 'GPU telemetry example: %s\n\n' "$label"
  printf 'Initial device inventory\n'
  snapshot
  printf '\nWorkload\n'
} > "$output"

python=""
if command -v python3 >/dev/null 2>&1; then
  python=python3
elif command -v python >/dev/null 2>&1; then
  python=python
fi

if [ -n "$python" ]; then
  if ! "$python" gpu-load.py >> "$output" 2>&1; then
    printf 'Optional CUDA workload failed; telemetry still sampled this module.\n' >> "$output"
  fi
else
  printf 'Python is unavailable; waiting four seconds so telemetry can sample this host.\n' >> "$output"
  sleep 4
fi

{
  printf '\nFinal device inventory\n'
  snapshot
} >> "$output"

printf 'Wrote %s\n' "$output"
