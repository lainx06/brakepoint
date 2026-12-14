#!/bin/bash
# gate_a3.sh: throwaway, not product code (T-12c A3; NEXT 138). step3.md's owner command 3 as written, run by the
# builder for the close's record: the baseline gate, a copy taken from the owner's baseline commit (the last commit
# that changes tests/baseline/verdicts.json), run from outside the tree: alone (wanted: exit 0, "baseline gate:
# PASS"), then with checker-v7's baseline fbc7860 (wanted: exit 3, "DIFFERS (25 difference(s), none toward PASS)").
#   bash --norc docs/evidence/T-12c/gate_a3.sh > docs/evidence/T-12c/step4/gate-a3.txt 2>&1
# The copy goes to a folder from mktemp -d, as in step3.md (the gate refuses a copy inside the tree it checks, so not
# under build/; its run 1 put it there and was refused), removed after; its path is not printed. Prints the gate's
# output whole, each exit, and A3=PASS when both are as wanted, else A3=FAIL. No network; writes nothing else.
set -u
[ -f docs/tasks/T-12c.md ] || { echo "gate_a3: run it from the repository root"; exit 2; }
B=$(git log -1 --format=%H -- tests/baseline/verdicts.json) || { echo "gate_a3: no baseline commit"; exit 2; }
D=$(mktemp -d) || { echo "gate_a3: mktemp"; exit 2; }
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py" || { echo "gate_a3: git show"; exit 2; }
echo "# gate_a3.sh sha256 $(sha256sum < "$0" | cut -c1-64); HEAD $(git rev-parse HEAD)"
echo "# baseline commit $B ($(git log -1 --format=%s "$B"))"
echo "# host/baseline_gate.py at it: sha256 $(sha256sum < "$D/baseline_gate.py" | cut -c1-64)"
echo "# 1. python3 -I <copy>/baseline_gate.py --repo . --baseline-commit $B"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" < /dev/null; a=$?
echo "exit=$a"
echo "# 2. python3 -I <copy>/baseline_gate.py --repo . --baseline-commit $B --previous fbc7860:tests/baseline/verdicts.json"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" --previous fbc7860:tests/baseline/verdicts.json \
  < /dev/null > "$D/second.txt" 2>&1; b=$?
cat -- "$D/second.txt"
echo "exit=$b"
away=$(grep -c '^GATE DIFF: .* PASS -> INCONCLUSIVE (away from PASS)$' "$D/second.txt")
diffs=$(grep -c '^GATE DIFF: ' "$D/second.txt")
grep -qx 'baseline gate: DIFFERS (25 difference(s), none toward PASS)' "$D/second.txt"; last=$?
rm -rf -- "${D:?}"
echo "A3_COUNTS first_exit=$a second_exit=$b gate_diff_lines=$diffs PASS_to_INCONCLUSIVE=$away none_toward_PASS_line=$((1 - last))"
if [ "$a" = 0 ] && [ "$b" = 3 ] && [ "$away" = 25 ] && [ "$diffs" = 25 ] && [ "$last" = 0 ]; then
  echo "A3=PASS (the gate from the owner's baseline commit exit 0; with --previous fbc7860 exit 3, 25 PASS -> INCONCLUSIVE, none toward PASS)"
  exit 0
fi
echo "A3=FAIL (first exit $a, second exit $b, $away PASS -> INCONCLUSIVE lines)"
exit 1
