#!/bin/bash --norc
# docs/evidence/P-03/green_diff.sh (P-03 plan.md section 6 item 3): what green changed, against the red commit.
#   bash --norc docs/evidence/P-03/green_diff.sh RED_COMMIT        (from the repository root; prints the record)
# 1. GNU diff -u of each of the three scripts, RED_COMMIT's copy against the working tree's (T-01f: GNU diff, not git).
# 2. lead-sync.sh: everything from its `loop_unset_git` line to the end (the archive, INCOMPLETE, find, tar and
#    MIRROR_COMMIT.txt steps) is byte for byte RED_COMMIT's (cmp), and the diff removes no line but the Exit comment.
# 3. The tests are the red run's: the SHA-256 lines of docs/evidence/P-01/tools/ in docs/evidence/P-03/red.txt and in
#    build/p03/green.txt are equal (both lists checked non-empty and of the same length first).
# Writes only under build/p03/green-diff/. Exit 0 when 2 and 3 hold.
set -u
rev=${1:?usage: green_diff.sh RED_COMMIT}
[ -f docs/tasks/P-03.md ] && [ -d .git ] || { echo "green_diff: run it from the repository root" >&2; exit 2; }
w=build/p03/green-diff
mkdir -p "$w"
bad=0
echo "green_diff: RED_COMMIT=$(git rev-parse "$rev^{commit}") working tree HEAD=$(git rev-parse HEAD)"
for f in tools/loop/hooks/time-guard.sh tools/loop/run-block.sh tools/loop/lead-sync.sh; do
  old=$w/$(basename "$f").red
  git show "$rev:$f" > "$old"
  [ -s "$old" ] && [ -s "$f" ] || { echo "WRONG: empty input for $f"; bad=1; continue; }
  echo "== diff -u $f (red: $(wc -c < "$old") bytes, sha256 $(sha256sum < "$old" | cut -c1-64); green: $(wc -c < "$f") bytes, sha256 $(sha256sum < "$f" | cut -c1-64))"
  diff -u --label "$f@red" --label "$f" "$old" "$f"
done
old=$w/lead-sync.sh.red
o=$(grep -n -x 'loop_unset_git' "$old" | cut -d: -f1)
n=$(grep -n -x 'loop_unset_git' tools/loop/lead-sync.sh | cut -d: -f1)
if [ -z "$o" ] || [ -z "$n" ] || [ "$(printf '%s\n' "$o" | wc -l)" != 1 ] || [ "$(printf '%s\n' "$n" | wc -l)" != 1 ]; then
  echo "WRONG: not one loop_unset_git line in each lead-sync.sh"; bad=1
else
  tail -n "+$o" "$old" > "$w/steps.red"
  tail -n "+$n" tools/loop/lead-sync.sh > "$w/steps.green"
  echo "== lead-sync.sh from loop_unset_git to the end: red lines $o-$(wc -l < "$old"), green lines $n-$(wc -l < tools/loop/lead-sync.sh), $(wc -c < "$w/steps.red") and $(wc -c < "$w/steps.green") bytes"
  if [ -s "$w/steps.red" ] && cmp -- "$w/steps.red" "$w/steps.green"; then
    echo "unchanged steps: IDENTICAL"
  else
    echo "WRONG: the steps differ"; bad=1
  fi
fi
removed=$(diff "$old" tools/loop/lead-sync.sh | grep -c '^<')
removed_other=$(diff "$old" tools/loop/lead-sync.sh | grep '^<' | grep -v -c -F -x '< # Exit: 0 mirrored; 2 refused (no mirror, not a mirror, HEAD holds _lead/ or _handoff/); 1 git or tar failed.')
echo "lead-sync.sh lines removed: $removed (other than the Exit comment: $removed_other)"
[ "$removed_other" = 0 ] || bad=1
# the hash lines only (`  <sha256>  <path>`): red.txt's git status and diff --stat lines name the test files too
grep -E '^  [0-9a-f]{64}  docs/evidence/P-01/tools/' docs/evidence/P-03/red.txt > "$w/tests.red"
grep -E '^  [0-9a-f]{64}  docs/evidence/P-01/tools/' build/p03/green.txt > "$w/tests.green"
echo "== the test files' SHA-256 (red.txt: $(wc -l < "$w/tests.red") lines, green.txt: $(wc -l < "$w/tests.green") lines)"
if [ -s "$w/tests.red" ] && [ "$(wc -l < "$w/tests.red")" = "$(wc -l < "$w/tests.green")" ] && cmp -- "$w/tests.red" "$w/tests.green"; then
  echo "tests: IDENTICAL to the red run's"
  cat "$w/tests.green"
else
  echo "WRONG: the tests differ from the red run's"; bad=1
fi
echo "green_diff: $([ "$bad" = 0 ] && echo PASS || echo FAIL)"
exit "$bad"
