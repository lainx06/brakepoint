#!/bin/bash
# T-04d scope 5 (R167, R201): the run reports of this card's three judged runs, into docs/evidence/T-04d/reports/<run>/,
# made by T-04c's generator (host/run_report.py, as frozen at LAB_FREEZE 3) from checker-v7's verdicts and the
# kernel-trace folders of scope 2. Each report compares its rows with docs/evidence/T-04d/verdicts/<run>/matrix.json
# (scope5/verdict_records.py). No report of the sim run (its sections hold no controller) or of the trial run (R199).
set -u
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
for v in $(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
E=docs/evidence/T-04d
rc=0
for id in lab-20261119T173829Z matrix-reference-20261119T175128Z matrix-logblock-20261119T175705Z; do
  python3 -I -B host/run_report.py --run "$E/runs/$id" --verdicts "$E/scope2/verdicts/$id" \
      --subjects docs/evidence/T-04c/subjects.json --checker-tag checker-v7 --out "$E/reports/$id" \
      --timeline "$E/scope2/timeline/$id" || rc=1
done
exit $rc
