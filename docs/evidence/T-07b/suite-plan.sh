#!/bin/bash --norc
# build/t07b/suite-plan.sh (scratch, not tracked): T-07b NEXT 65 step 2, the full suite before the plan commit
# (T-07's build/t07/suite-plan.sh with t07b in the paths).
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "suite-plan: run it from the repository root" >&2; exit 1; }
for f in build/t07b/suite-plan-host.txt build/t07b/suite-plan-hero.txt build/t07b/suite-plan-times.txt; do
  [ -e "$f" ] && { echo "suite-plan: exists already: $f" >&2; exit 1; }
done
[ -s build/t07b/plan-files.sha256 ] || { echo "suite-plan: no hash list" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=60 3000 make host-test > build/t07b/suite-plan-host.txt 2>&1 < /dev/null
rc=$?
echo "host-test exit=$rc" >> build/t07b/suite-plan-host.txt
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > build/t07b/suite-plan-hero.txt 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> build/t07b/suite-plan-hero.txt
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end hero_end=$hero_end"
  sha256sum -c build/t07b/plan-files.sha256
  echo "check rc=$?"
} > build/t07b/suite-plan-times.txt 2>&1
