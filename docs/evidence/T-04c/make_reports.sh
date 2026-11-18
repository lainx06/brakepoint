#!/bin/bash
# the eight reports of card scope 2 (plan.md 2.7), into docs/evidence/T-04c/reports/<run>/
set -u
cd "$(cd "${0%/*}" && pwd -P)/../../.." || exit 2
for v in $(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
V=docs/evidence/T-04c/verdicts
rc=0
while read -r run tl; do
  id=${run##*/}
  python3 -I -B host/run_report.py --run "$run" --verdicts "$V/$id" --subjects docs/evidence/T-04c/subjects.json \
      --checker-tag checker-v6 --out "docs/evidence/T-04c/reports/$id" ${tl:+--timeline "$tl"} || rc=1
done <<LIST
docs/evidence/T-03c/runs/lab-20261116T222413Z docs/evidence/T-04c/timeline/lab-20261116T222413Z
docs/evidence/T-05/runs/lab-20261114T043339Z docs/evidence/T-05/timeline/lab-20261114T043339Z
docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z
docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z docs/evidence/T-04c/timeline/matrix-logblock-20261117T223608Z
docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z
docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z
docs/evidence/T-04b/runs/matrix-contract-only-1-20261118T044640Z
docs/evidence/T-04b/runs/matrix-ai-patch-3-20261118T032550Z
LIST
exit $rc
