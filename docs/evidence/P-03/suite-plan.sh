#!/bin/bash --norc
# build/p03/suite-plan.sh (scratch, not tracked): P-03 NEXT 67 step 3, the full suite before the plan commit
# (T-07b's build/t07b/suite-plan.sh with p03 in the paths).
set -u
[ -f docs/tasks/P-03.md ] && [ -d .git ] || { echo "suite-plan: run it from the repository root" >&2; exit 1; }
for f in build/p03/suite-plan-host.txt build/p03/suite-plan-hero.txt build/p03/suite-plan-times.txt; do
  [ -e "$f" ] && { echo "suite-plan: exists already: $f" >&2; exit 1; }
done
[ -s build/p03/plan-files.sha256 ] || { echo "suite-plan: no hash list" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=60 3000 make host-test > build/p03/suite-plan-host.txt 2>&1 < /dev/null
rc=$?
echo "host-test exit=$rc" >> build/p03/suite-plan-host.txt
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > build/p03/suite-plan-hero.txt 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> build/p03/suite-plan-hero.txt
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end hero_end=$hero_end"
  sha256sum -c build/p03/plan-files.sha256
  echo "check rc=$?"
} > build/p03/suite-plan-times.txt 2>&1
