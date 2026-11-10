#!/bin/bash
# T-01b red/green driver for E-03 (A6 passes a relabelled mutant run). Host only.
# Usage: docs/evidence/T-01b/redgreen/e03.sh CLONE_DIR [RUN_DIR]
#   CLONE_DIR  a clean clone (3007b6d for red, the new code for green)
#   RUN_DIR    the mutant run to relabel, relative to CLONE_DIR (default docs/evidence/T-01/runs/target-test-m1-20261110T021124Z)
# Codex's exact steps (BREAKER-T01.md, E-03): copy the m1 run to an acceptance-shaped folder name, change only
# "mutant=m1" to "mutant=none" in deploy-manifest.txt and "make: make target-test MUTANT=m1" to "make: make target-test"
# in commands.txt; nothing else (no hash, env.txt, serial.log or result is touched). Then run the clone's a6_check.py.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: e03.sh CLONE_DIR [RUN_DIR]"; exit 2; }
run=${2:-docs/evidence/T-01/runs/target-test-m1-20261110T021124Z}
cd "$clone" || exit 2
[ -z "$(git status --porcelain)" ] || { echo "e03: $clone is not clean"; exit 2; }
w=build/rg-e03
rm -rf "$w"
mkdir -p "$w/T-01/runs"
cp docs/evidence/T-01/accel "$w/T-01/accel"
[ -e docs/evidence/T-01/host-tools.lock ] && cp docs/evidence/T-01/host-tools.lock "$w/T-01/host-tools.lock"
fake=$w/T-01/runs/target-test-20990101T000000Z
cp -a "$run" "$fake"
echo "commit: $(git rev-parse HEAD)"
for f in host/a6_check.py host/evidence.py; do
  [ -e "$f" ] && echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done
echo "source run: $run"
sed -i 's/^mutant=m[0-9]*$/mutant=none/' "$fake/deploy-manifest.txt"
sed -i 's/^make: make target-test MUTANT=m[0-9]*$/make: make target-test/' "$fake/commands.txt"
echo "relabelled: $(grep -c '^mutant=none$' "$fake/deploy-manifest.txt") manifest line, $(grep -c '^make: make target-test$' "$fake/commands.txt") commands line"
locks=()
python3 -I host/a6_check.py --help 2>/dev/null | grep -q -- '--locks' && locks=(--locks "$w/T-01")
python3 -I host/a6_check.py "$w/T-01/runs" --only target-test-20990101T000000Z "${locks[@]}" > "$w/a6.out" 2>&1
echo "a6_check_exit=$?"
cat "$w/a6.out"
echo "env.txt:  $(grep -E '^(suite|mutant)=' "$fake/env.txt" | tr '\n' ' ')"
echo "stored manifest hash: $(cut -d' ' -f1 "$fake/deploy-manifest.sha256")"
echo "actual manifest hash: $(sha256sum "$fake/deploy-manifest.txt" | cut -d' ' -f1)"
rm -rf "$w"
echo "clean after: $([ -z "$(git status --porcelain)" ] && echo yes || echo no)"
