#!/bin/bash
# T-01b regression for scope 3: the new host/serial_dump.py must condense every T-01 raw serial log exactly as the
# T-01 tooling did (same condensed serial.log, same dumps.txt). Host only.
# Usage: docs/evidence/T-01b/redgreen/recondense.sh CLONE_DIR RAW_RUNS_DIR
#   CLONE_DIR     a clean clone with the serial_dump.py under test (and the committed T-01 evidence)
#   RAW_RUNS_DIR  the folder holding T-01's raw logs (<run id>/serial.log; build/run in the builder's checkout)
# Each raw log is used only if its SHA-256 equals the run's committed serial-raw.sha256. Sizes are printed so that
# an "identical" result can't come from empty files.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: recondense.sh CLONE_DIR RAW_RUNS_DIR"; exit 2; }
raw_runs=$(cd "$2" && pwd -P) || { echo "usage: recondense.sh CLONE_DIR RAW_RUNS_DIR"; exit 2; }
cd "$clone" || exit 2
w=build/rg-recondense
rm -rf "$w" && mkdir -p "$w"
echo "commit: $(git rev-parse HEAD)"
echo "sha256 $(sha256sum host/serial_dump.py | cut -d' ' -f1)  host/serial_dump.py"
n=0 same=0
for ev in docs/evidence/T-01/runs/*/; do
  id=$(basename "$ev")
  [ -s "$ev/serial-raw.sha256" ] && [ -s "$ev/deploy-manifest.txt" ] || continue
  raw=$raw_runs/$id/serial.log
  rec=$(cut -d' ' -f1 "$ev/serial-raw.sha256")
  [ -s "$raw" ] || { echo "$id: raw log missing"; continue; }
  [ "$(sha256sum "$raw" | cut -d' ' -f1)" = "$rec" ] || { echo "$id: raw log hash differs from the record"; continue; }
  n=$((n + 1))
  python3 -I host/serial_dump.py --raw "$raw" --manifest "$ev/deploy-manifest.txt" --out "$w/c.log" --report "$w/r.txt"
  rc=$?
  sed -e "s#${HOME}#~#g" "$w/c.log" > "$w/c2.log"
  sizes="raw=$(wc -c < "$raw") condensed=$(wc -c < "$w/c2.log")/$(wc -c < "$ev/serial.log") report=$(wc -c < "$w/r.txt")/$(wc -c < "$ev/dumps.txt")"
  if [ -s "$w/c2.log" ] && [ -s "$w/r.txt" ] && cmp -s "$w/c2.log" "$ev/serial.log" && cmp -s "$w/r.txt" "$ev/dumps.txt"; then
    same=$((same + 1)); echo "$id rc=$rc identical $sizes"
  else
    echo "$id rc=$rc DIFFERENT $sizes"
  fi
done
rm -rf "$w"
echo "raw logs checked=$n identical=$same"
