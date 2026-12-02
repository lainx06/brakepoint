#!/bin/bash --norc
# docs/evidence/P-03/a3_check.sh (P-03 A3): each named commit lists at least one path, and every path it lists lies
# under tools/loop/, docs/evidence/P-01/tools/ or docs/evidence/P-03/, or is locks/card (allowed, not required: R337
# Q0). Read from git's own record of the commit (git show --name-only), never the working tree.
#   bash --norc docs/evidence/P-03/a3_check.sh COMMIT...        (from the repository root)
# Prints each commit's paths and "A3 <hash>: PASS" or "A3 <hash>: FAIL (<paths outside>)"; exit 0 when all PASS.
set -u
[ $# -gt 0 ] || { echo "usage: a3_check.sh COMMIT..." >&2; exit 2; }
bad=0
for c in "$@"; do
  if ! h=$(git rev-parse --verify --quiet "$c^{commit}"); then
    echo "A3 $c: FAIL (not a commit)"; bad=1; continue
  fi
  files=$(git show --name-only --format= "$h" | grep .)
  n=$(printf '%s' "$files" | grep -c .)
  outside=$(printf '%s\n' "$files" | grep . | grep -v -E '^(tools/loop/|docs/evidence/P-01/tools/|docs/evidence/P-03/)' \
    | grep -v -x -F 'locks/card' | tr '\n' ' ')
  echo "== $(git log -1 --format='%h %s' "$h" | cut -c1-110): $n path(s)"
  printf '%s\n' "$files" | grep . | sed 's/^/  /'
  if [ "$n" -gt 0 ] && [ -z "$outside" ]; then
    echo "A3 $h: PASS"
  else
    echo "A3 $h: FAIL (${outside:-no paths})"; bad=1
  fi
done
exit "$bad"
