#!/bin/bash
# T-04g A6 (plan.md 5): each builder commit's `git show --name-only`, and a check that it lists no CHECKER_PATHS file
# (host/freeze_check.py: checker/, docs/checker-rules.md, host/evidence.py, host/a6_check.py), host/run_report.py
# (the card's Don't; T-04e's script plus this path), nothing under
# tests/baseline/, and no committed run, verdict record or report (docs/evidence/<card>/runs/, verdicts/, reports/;
# timeline/ too, the decoded kernel traces of runs).
#
#   a6_listing.sh COMMIT...        prints each listing and `A6 PASS|FAIL <commit>`; exit 0 only when every one passes
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
[ $# -gt 0 ] || { echo "usage: a6_listing.sh COMMIT..."; exit 2; }
bad=0
for c in "$@"; do
  h=$(git rev-parse --verify -q "$c^{commit}") || { echo "a6_listing: no commit $c"; exit 2; }
  echo "== $(git log -1 --format='%h %ad' --date=short "$h"): $(git log -1 --format=%s "$h" | cut -c1-100)..."
  files=$(git show --name-only --format= "$h")
  printf '%s\n' "$files" | sed '/^$/d; s/^/  /'
  hit=$(printf '%s\n' "$files" | grep -E '^(checker/|docs/checker-rules\.md$|host/evidence\.py$|host/a6_check\.py$|host/run_report\.py$|tests/baseline/|docs/evidence/[^/]+/(runs|verdicts|reports|timeline)/)' || true)
  n=$(printf '%s\n' "$files" | sed '/^$/d' | wc -l)
  if [ -z "$hit" ]; then
    echo "A6 PASS ${h:0:7}: $n files, none a CHECKER_PATHS file, host/run_report.py, under tests/baseline/, or a committed run, verdict record, report or timeline"
  else
    bad=1
    echo "A6 FAIL ${h:0:7}: $(printf '%s\n' "$hit" | tr '\n' ' ')"
  fi
done
exit $bad
