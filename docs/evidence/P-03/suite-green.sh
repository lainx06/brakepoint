#!/bin/bash --norc
# build/p03/suite-green.sh (scratch; copied as docs/evidence/P-03/suite-green.sh): P-03 NEXT 68 step 3, the full
# suite before the green commit (the plan commit's suite-plan.sh with green in the names).
set -u
[ -f docs/tasks/P-03.md ] && [ -d .git ] || { echo "suite-green: run it from the repository root" >&2; exit 1; }
for f in build/p03/suite-green-host.txt build/p03/suite-green-hero.txt build/p03/suite-green-times.txt; do
  [ -e "$f" ] && { echo "suite-green: exists already: $f" >&2; exit 1; }
done
[ -s build/p03/green-files.sha256 ] || { echo "suite-green: no hash list" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=60 3000 make host-test > build/p03/suite-green-host.txt 2>&1 < /dev/null
rc=$?
echo "host-test exit=$rc" >> build/p03/suite-green-host.txt
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > build/p03/suite-green-hero.txt 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> build/p03/suite-green-hero.txt
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end hero_end=$hero_end"
  sha256sum -c build/p03/green-files.sha256
  echo "check rc=$?"
} > build/p03/suite-green-times.txt 2>&1
