#!/bin/bash --norc
# build/p03/suite-report.sh (scratch; copied as docs/evidence/P-03/suite-report.sh): P-03 NEXT 68 step 4, the full
# suite before the report commit (the plan commit's suite-plan.sh with report in the names).
set -u
[ -f docs/tasks/P-03.md ] && [ -d .git ] || { echo "suite-report: run it from the repository root" >&2; exit 1; }
for f in build/p03/suite-report-host.txt build/p03/suite-report-hero.txt build/p03/suite-report-times.txt; do
  [ -e "$f" ] && { echo "suite-report: exists already: $f" >&2; exit 1; }
done
[ -s build/p03/report-files.sha256 ] || { echo "suite-report: no hash list" >&2; exit 1; }
host_start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=60 3000 make host-test > build/p03/suite-report-host.txt 2>&1 < /dev/null
rc=$?
echo "host-test exit=$rc" >> build/p03/suite-report-host.txt
host_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
timeout --kill-after=30 600 make hero-test > build/p03/suite-report-hero.txt 2>&1 < /dev/null
rc=$?
echo "hero-test exit=$rc" >> build/p03/suite-report-hero.txt
hero_end=$(date -u +%Y-%m-%dT%H:%M:%SZ)
{
  echo "host_start=$host_start host_end=$host_end hero_end=$hero_end"
  sha256sum -c build/p03/report-files.sha256
  echo "check rc=$?"
} > build/p03/suite-report-times.txt 2>&1
