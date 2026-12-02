#!/bin/bash --norc
# build/p03/suite-red.sh (scratch; copied as docs/evidence/P-03/suite-red.sh): P-03 NEXT 68 step 2, the full suite on
# the red tree (R316/R337 Q2, T-01g's form). make host-test stops at the first failing tools folder (P-01b lesson):
# tests/host first, then docs/evidence/P-01/tools, which fails by design; the later tools folders are then run
# directly as the Makefile runs them; then make hero-test.
set -u
[ -f docs/tasks/P-03.md ] && [ -d .git ] || { echo "suite-red: run it from the repository root" >&2; exit 1; }
for f in build/p03/suite-red-host.txt build/p03/suite-red-tools.txt build/p03/suite-red-hero.txt \
         build/p03/suite-red-times.txt; do
  [ ! -e "$f" ] || { echo "suite-red: exists already: $f" >&2; exit 1; }
done
[ -s build/p03/red-files.sha256 ] || { echo "suite-red: no hash list" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=60 3000 make host-test > build/p03/suite-red-host.txt 2>&1 < /dev/null
rc=$?
echo "host-test exit=$rc" >> build/p03/suite-red-host.txt
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
for d in docs/evidence/*/tools; do
  [ -d "$d" ] || continue
  [ "$d" != docs/evidence/P-01/tools ] || continue
  timeout 900 python3 -I tests/host/run.py "$d" "host-test ($d)" < /dev/null
  echo "== $d exit=$?"
done > build/p03/suite-red-tools.txt 2>&1
tools_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > build/p03/suite-red-hero.txt 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> build/p03/suite-red-hero.txt
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end tools_end=$tools_end hero_end=$hero_end"
  sha256sum -c build/p03/red-files.sha256
  echo "check rc=$?"
} > build/p03/suite-red-times.txt 2>&1
