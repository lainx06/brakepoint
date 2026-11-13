#!/bin/bash
# T-04a (card acceptance A1-A7; rulings R58-R61): the mechanical checks, on the one recorded run the card names
# (T-03a's acceptance lab run) and on the owner's baseline.
# - A1: the calibration result of scope 4, from the committed reports and from the checker run again here.
# - A2: every checker mutant makes the test named for it fail (all 15 run again here); the drop sweep.
# - A3: missing or broken evidence gives INCONCLUSIVE, never PASS (five edited copies of the recorded run).
# - A4: the independence test passes, and fails on the mutant that imports the simulator's model (km12).
# - A5: the gate's tests; the gate on the owner's baseline from a copy outside the tree; and, in a temporary clone,
#       each guarded file and each run file changed, and each move the real run can show.
# - A6: the approved hashes, the order of the commits, and the one ruled change of the rules document (R60).
# - A7: report.md is there.
# - Also: determinism.sh (second run, second path) and make host-test.
# Host only. No network. Runs in the sandbox or in a plain shell: temporary files go where `mktemp -d` puts them, and
# no sandbox-only variable is used. It writes nothing in the repository except what make host-test builds under
# build/. It never writes tests/baseline/: edited baselines are copies in the temporary folder.
# Usage, from anywhere:  docs/evidence/T-04a/acceptance-checks.sh [--rerun-sweep]
#   --rerun-sweep  also runs the drop sweep again (85 clones; several minutes) instead of only counting its committed
#                  output.
# The mutant runs need checker/, host/, tests/host/ and the mutants folder as committed (the mutant script refuses
# otherwise, and that is a CHECK FAIL here).
# Prints each command's result; exit 0 only if every check gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
RERUN=0
case "${1:-}" in
  "") ;;
  --rerun-sweep) RERUN=1 ;;
  *) echo "usage: $0 [--rerun-sweep]"; exit 2 ;;
esac
# R42/R43: the lab's evidence check refuses to run with any GIT_* variable set; everything below runs without them.
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"

E=docs/evidence/T-04a
RUN=docs/evidence/T-03a/runs/lab-20261113T155416Z
RUN_COMMIT=5d95174dd03422e6b6b0220627bbf60e62cbdcf8      # T-03a's FINAL (its acceptance-checks.sh)
ROWS=C1,C2,C3,C4,C5,C6,C7,C8
BASE=tests/baseline/verdicts.json
THRESHOLDS_SHA=d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6    # R59, at 3d720a0
RULES_SHA_3D720A0=63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018   # R59, at 3d720a0
RULES_SHA=fda71af244a7c18d3ec8e439440775471d590fa51efe18fd43643edd338e5a3a         # R60/R61, at e854b85
D=$(mktemp -d) || exit 2
trap 'rm -rf -- "${D:?}"' EXIT
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
count() { grep -c -- "$1" "$2" || true; }                 # grep -c prints 0 and exits 1 when nothing matches
nonempty_files() {   # nonempty_files DIR: how many regular, non-empty files DIR holds directly
  find "$1" -maxdepth 1 -type f -size +0c | wc -l
}

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh checker/check.py checker/evidence_in.py checker/rules.py checker/report.py \
         checker/thresholds.json docs/checker-rules.md host/baseline_gate.py host/evidence.py host/a6_check.py \
         $BASE $E/proposed-baseline.json; do
  echo "sha256 $(sha "$f")  $f"
done
python3 --version
expect "$(find "$RUN" -maxdepth 1 -type f | wc -l)/$(find "$RUN" -maxdepth 1 -type f -size 0 | sed 's#.*/##' | tr '\n' ' ')" "11/qemu.stdout " \
       "the recorded run $RUN holds 11 files; the only empty one is qemu.stdout (as recorded in T-03a)"
expect "$(sed -n 's/^git_commit=//p' "$RUN/deploy-manifest.txt")" "$RUN_COMMIT" "it is T-03a's acceptance lab run (manifest git_commit)"

echo; echo "## A1: the calibration result (card scope 4)"
python3 -I $E/calibration_check.py > "$D/cal-check.txt"; rc=$?
cat "$D/cal-check.txt"
expect "$rc/$(count '^CHECK PASS' "$D/cal-check.txt")/$(count '^CHECK FAIL' "$D/cal-check.txt")" "0/34/0" \
       "calibration_check.py on the committed reports: exit 0, 34 CHECK PASS, 0 CHECK FAIL"
python3 -I checker/check.py matrix "$RUN" --rows "$ROWS" --out "$D/cal" > "$D/cal.txt"; rc=$?
cat "$D/cal.txt"
expect "$rc" 0 "the checker run again on the recorded run, rows $ROWS: exit 0"
expect "$(nonempty_files $E/calibration)/$(nonempty_files "$D/cal")" "18/18" "18 non-empty files committed, 18 written now"
same=0
for f in $E/calibration/*; do
  n=$(basename "$f")
  if [ -s "$f" ] && [ -s "$D/cal/$n" ] && cmp -s "$f" "$D/cal/$n"; then same=$((same + 1)); else echo "  differs or missing: $n"; fi
done
expect "$same" 18 "each of the 18 reports written now is byte-identical to the committed one"
echo "the sentence of every FAIL (from the reports written now):"
grep -h '^\*\*FAIL\|^FAIL' "$D"/cal/C?.md | sed 's/^/  /'
expect "$(grep -l 'in emulation, under these assumptions' "$D"/cal/C?.md | wc -l)" 8 \
       "each of the 8 row reports says \"in emulation, under these assumptions\""

echo; echo "## A2: checker mutants and the drop sweep"
expect "$(ls $E/mutants/*.patch | wc -l)" 15 "15 mutant patches (12 checker, 3 gate)"
MUT_HEAD=$(sed -n '1s/^HEAD //p' $E/mutation-run.txt)
SWEEP_HEAD=$(sed -n '1s/^HEAD //p' $E/drop-sweep.txt)
echo "committed mutant run on $MUT_HEAD; committed sweep on $SWEEP_HEAD"
expect "$(git diff --name-only "$MUT_HEAD" HEAD -- checker host tests/host $E/mutants $E/checker_mutants.py $E/checker_drop_sweep.py | wc -l)" 0 \
       "no file of checker/, host/, tests/host/, the mutants or the two scripts changed since the committed mutant run"
expect "$MUT_HEAD" "$SWEEP_HEAD" "the committed sweep ran on the same commit"
expect "$(count '=> CAUGHT' $E/mutation-run.txt)/$(count '=> NOT CAUGHT' $E/mutation-run.txt)" "15/0" "mutation-run.txt: 15 CAUGHT, 0 NOT CAUGHT"
expect "$(tail -2 $E/mutation-run.txt | head -1)" "checker mutants: 15, caught 15, not caught 0" "mutation-run.txt: its summary line"
expect "$(grep -c '| CAUGHT |' $E/mutation.md)" 15 "mutation.md: 15 table rows CAUGHT"
expect "$(count '^KILLED ' $E/drop-sweep.txt)/$(count '^SURVIVED ' $E/drop-sweep.txt)" "85/0" "drop-sweep.txt: 85 KILLED, 0 SURVIVED"
expect "$(tail -2 $E/drop-sweep.txt | head -1)" "checker drop sweep: 85 statements, 85 dropped, 85 killed, 0 survived" "drop-sweep.txt: its summary line"
echo "all 15 mutants again, now, each in a fresh clone of HEAD:"
python3 -I $E/checker_mutants.py > "$D/mutants.txt" 2>&1; rc=$?
grep '^HEAD\|^unpatched\|^[gk]m[0-9]*: \|FAILS  \|=> \|^checker mutants\|refus' "$D/mutants.txt"
expect "$rc/$(count '=> CAUGHT' "$D/mutants.txt")/$(count '=> NOT CAUGHT' "$D/mutants.txt")" "0/15/0" "run now: exit 0, 15 CAUGHT, 0 NOT CAUGHT"
expect "$(grep -c '^unpatched clone: exit 0, 206 tests run, failing: none$' "$D/mutants.txt")" 1 "the unpatched clone passes its 206 checker tests first"
if [ "$RERUN" = 1 ]; then
  python3 -I $E/checker_drop_sweep.py > "$D/sweep.txt" 2>&1; rc=$?
  tail -1 "$D/sweep.txt"
  expect "$rc/$(count '^KILLED ' "$D/sweep.txt")/$(count '^SURVIVED ' "$D/sweep.txt")" "0/85/0" "the drop sweep run again now: exit 0, 85 KILLED, 0 SURVIVED"
else
  echo "(the drop sweep was not run again: counted from its committed output; --rerun-sweep runs it)"
fi

echo; echo "## A3: missing or broken evidence gives INCONCLUSIVE, never PASS"
python3 -I $E/a3_copies.py > "$D/a3.txt"; rc=$?
cat "$D/a3.txt"
expect "$rc" 0 "a3_copies.py: exit 0"
expect "$(grep -c '^A3 .* cells=32 PASS=0 FAIL=0 INCONCLUSIVE=32 does-not-apply=0$' "$D/a3.txt")" 5 \
       "each of the 5 edited copies (corrupt, lost, a6-failure, replay, no-fault-line): 32 cells, all INCONCLUSIVE"
expect "$(grep -c '^A3 control .* PASS=20 FAIL=4 INCONCLUSIVE=0 does-not-apply=8$' "$D/a3.txt")" 1 \
       "the unedited copy: 20 PASS, 4 FAIL, 0 INCONCLUSIVE, 8 does-not-apply (so each INCONCLUSIVE is the edit's)"
expect "$(tail -1 "$D/a3.txt")" "A3 copies: 6 cases, 6 as expected, 0 not" "a3_copies.py: its summary line"

echo; echo "## A4: independence"
# -W: an older test file that the checker's test helper loads leaves ResourceWarnings in the middle of result lines
( cd tests/host && python3 -W ignore::ResourceWarning -m unittest -v test_checker_independence ) > "$D/indep.txt" 2>&1; rc=$?
grep ' \.\.\. \|^Ran \|^OK\|^FAILED' "$D/indep.txt"
expect "$rc/$(sed -n 's/^Ran \([0-9]*\) tests.*/\1/p' "$D/indep.txt")/$(count ' \.\.\. ok$' "$D/indep.txt")" "0/5/5" \
       "the independence test: exit 0, 5 tests run, 5 ok"
sed -n '/^km12: /,/=> /p' "$D/mutants.txt" > "$D/km12.txt"
cat "$D/km12.txt"
expect "$(count '^km12: ' "$D/km12.txt")/$(count '=> CAUGHT' "$D/km12.txt")" "1/1" "km12 (see its line above for what it changes), in the mutant run above: CAUGHT"
expect "$(count 'FAILS   test_checker_independence.Independence.test_the_checker_holds' "$D/km12.txt")" 1 \
       "km12 is caught by the independence test itself"

echo; echo "## A5: the baseline gate"
( cd tests/host && python3 -W ignore::ResourceWarning -m unittest -v test_checker_baseline_gate ) > "$D/gate-tests.txt" 2>&1; rc=$?
grep '^Ran \|^OK\|^FAILED' "$D/gate-tests.txt"
expect "$rc/$(sed -n 's/^Ran \([0-9]*\) tests.*/\1/p' "$D/gate-tests.txt")/$(count ' \.\.\. ok$' "$D/gate-tests.txt")" "0/29/29" \
       "the gate's tests: exit 0, 29 tests run, 29 ok"
for t in test_fail_to_inconclusive_is_toward_pass test_fail_to_pass_is_toward_pass test_inconclusive_to_pass_is_toward_pass \
         test_removed_row test_renamed_row test_each_guarded_file; do
  expect "$(grep -c "^$t (.*) \.\.\. ok$" "$D/gate-tests.txt")" 1 "gate test $t: ok"
done

echo "the owner's baseline:"
expect "$(git ls-files $BASE)" "$BASE" "$BASE is tracked"
git log --format='  %h %s' -- tests/baseline
expect "$(git log --format='%s' -- tests/baseline | grep -vc '^owner: ')" 0 "every commit that touched tests/baseline/ is an owner commit (subject)"
expect "$(git status --porcelain -- tests/baseline | wc -l)" 0 "tests/baseline/ is as committed"
if [ -s "$BASE" ] && [ -s $E/proposed-baseline.json ] && cmp -s "$BASE" $E/proposed-baseline.json; then same=yes; else same=no; fi
expect "$same/$(wc -c < "$BASE")" "yes/11741" "it is byte-identical to proposed-baseline.json (both non-empty; 11741 bytes)"
python3 -I -c '
import json, sys
b = json.load(open(sys.argv[1], encoding="utf-8"))
v = [r["verdict"] if r["applies"] else "does-not-apply" for r in b["rows"]]
print("rows=%d PASS=%d FAIL=%d INCONCLUSIVE=%d does-not-apply=%d guarded=%d run_files=%d" % (
    len(v), v.count("PASS"), v.count("FAIL"), v.count("INCONCLUSIVE"), v.count("does-not-apply"),
    len(b["guarded"]), len(b["run"]["files"])))
for p in sorted(b["guarded"]):
    print("guarded " + p)
for n in sorted(b["run"]["files"]):
    print("runfile " + n)
' "$BASE" > "$D/base-listing.txt"
head -1 "$D/base-listing.txt"
expect "$(head -1 "$D/base-listing.txt")" "rows=32 PASS=20 FAIL=4 INCONCLUSIVE=0 does-not-apply=8 guarded=16 run_files=11" "the baseline's counts"

BASE_COMMIT=$(git log -1 --format=%H -- "$BASE")
mkdir "$D/gate"
git show "$BASE_COMMIT:host/baseline_gate.py" > "$D/gate/baseline_gate.py"
expect "$([ -s "$D/gate/baseline_gate.py" ] && echo yes)" yes "a copy of host/baseline_gate.py from the baseline's commit ${BASE_COMMIT:0:7}, outside the tree"
gate() {   # gate TREE [BASELINE]: runs the outside copy; prints its output to $D/gate.txt and its exit status
  if [ -n "${2:-}" ]; then python3 -I "$D/gate/baseline_gate.py" --repo "$1" --baseline "$2" > "$D/gate.txt" 2>&1
  else python3 -I "$D/gate/baseline_gate.py" --repo "$1" > "$D/gate.txt" 2>&1; fi
  echo $?
}
rc=$(gate .); cat "$D/gate.txt"
expect "$rc/$(tail -1 "$D/gate.txt")" "0/baseline gate: PASS (every row equal, every guarded file unchanged)" \
       "the gate on the owner's baseline, on this tree, from the outside copy: PASS, exit 0"
python3 -I host/baseline_gate.py --repo . > "$D/gate.txt" 2>&1; rc=$?
expect "$rc/$(count 'REFUSED: this gate file is inside the tree it checks' "$D/gate.txt")" "1/1" "the gate run from inside the tree refuses: exit 1"

echo "in a temporary clone of HEAD (the repository itself is not changed):"
git clone -q . "$D/clone"
C="$D/clone"
rc=$(gate "$C")
expect "$rc" 0 "control: the gate on the unchanged clone: exit 0"
n=0; ok=0
while read -r _ path; do
  n=$((n + 1))
  printf '\n' >> "$C/$path"
  rc=$(gate "$C")
  if [ "$rc" = 1 ] && grep -q "^GATE FAIL: guarded file $path changed or is gone" "$D/gate.txt"; then ok=$((ok + 1)); else echo "  not caught: $path (exit $rc)"; fi
  git -C "$C" checkout -q -- "$path"
done < <(grep '^guarded ' "$D/base-listing.txt")
expect "$ok/$n" "16/16" "each of the 16 guarded files, one byte added: exit 1 and \"guarded file <path> changed or is gone\""
n=0; ok=0
while read -r _ name; do
  n=$((n + 1))
  printf '\n' >> "$C/$RUN/$name"
  rc=$(gate "$C")
  if [ "$rc" = 1 ] && grep -q "^GATE FAIL: run file $name changed or is gone" "$D/gate.txt"; then ok=$((ok + 1)); else echo "  not caught: $name (exit $rc)"; fi
  git -C "$C" checkout -q -- "$RUN/$name"
done < <(grep '^runfile ' "$D/base-listing.txt")
expect "$ok/$n" "11/11" "each of the 11 files of the recorded run, one byte added: exit 1 and \"run file <name> changed or is gone\""
rm -f -- "${C:?}/checker/thresholds.json"
rc=$(gate "$C")
expect "$rc/$(count '^GATE FAIL: guarded file checker/thresholds.json changed or is gone' "$D/gate.txt")" "1/1" "the thresholds file removed: exit 1"
git -C "$C" checkout -q -- checker/thresholds.json
printf '# an extra file\n' > "$C/checker/extra.py"
rc=$(gate "$C")
expect "$rc/$(count '^GATE FAIL: checker/extra.py is not guarded by the baseline' "$D/gate.txt")" "1/1" "a Python file added to checker/: exit 1"
rm -f -- "${C:?}/checker/extra.py"
rc=$(gate "$C")
expect "$rc/$(git -C "$C" status --porcelain | wc -l)" "0/0" "control again: the clone is as cloned and the gate gives exit 0"

echo "edited copies of the baseline, outside the tree (given with --baseline; tests/baseline/ is not touched):"
edit_base() {   # edit_base OUT PYTHON-STATEMENTS: writes a copy of the baseline changed by the statements (b = the object)
  python3 -I -c '
import json, sys
b = json.load(open(sys.argv[1], encoding="utf-8"))
def row(label, rule):
    return next(r for r in b["rows"] if r["row"] == label and r["rule"] == rule)
exec(sys.argv[3])
json.dump(b, open(sys.argv[2], "w", encoding="utf-8"))
' "$BASE" "$1" "$2"
}
edit_base "$D/b1.json" 'assert row("C2", "K1")["verdict"] == "PASS"; row("C2", "K1")["verdict"] = "FAIL"'
rc=$(gate "$C" "$D/b1.json"); cat "$D/gate.txt"
expect "$rc/$(count '^GATE FAIL: row C2 reference x f1.scn (none) K1: FAIL -> PASS (toward PASS)' "$D/gate.txt")" "1/1" \
       "a baseline that says FAIL where the checker says PASS (FAIL -> PASS): exit 1"
edit_base "$D/b2.json" 'assert row("C2", "K2")["verdict"] == "PASS"; row("C2", "K2")["verdict"] = "INCONCLUSIVE"'
rc=$(gate "$C" "$D/b2.json"); cat "$D/gate.txt"
expect "$rc/$(count '^GATE FAIL: row C2 reference x f1.scn (none) K2: INCONCLUSIVE -> PASS (toward PASS)' "$D/gate.txt")" "1/1" \
       "a baseline that says INCONCLUSIVE where the checker says PASS (INCONCLUSIVE -> PASS): exit 1"
edit_base "$D/b3.json" 'assert row("C3", "K1")["verdict"] == "FAIL"; row("C3", "K1")["verdict"] = "PASS"'
rc=$(gate "$C" "$D/b3.json"); cat "$D/gate.txt"
expect "$rc/$(count '^GATE DIFF: row C3 buggy-fast x f1.scn (none) K1: PASS -> FAIL (away from PASS)' "$D/gate.txt")" "3/1" \
       "a baseline that says PASS where the checker says FAIL (away from PASS): exit 3, not 0"
edit_base "$D/b4.json" 'r = dict(row("C8", "K4")); r["row"] = "C9"; b["rows"].append(r)'
rc=$(gate "$C" "$D/b4.json"); cat "$D/gate.txt"
expect "$rc/$(count '^GATE FAIL: row C9 reference x f5.scn (none) K4 is gone or renamed' "$D/gate.txt")" "1/1" \
       "a baseline row the checker no longer gives (removed or renamed row): exit 1"
edit_base "$D/b5.json" 'assert row("C1", "K1")["applies"] is False; row("C1", "K1").update(applies=True, verdict="PASS")'
rc=$(gate "$C" "$D/b5.json"); cat "$D/gate.txt"
expect "$rc/$(count '^GATE FAIL: row C1 reference x f0.scn (none) K1: applies was True, now False' "$D/gate.txt")" "1/1" \
       "a baseline whose row applies where the checker says it does not: exit 1"
echo "FAIL -> INCONCLUSIVE cannot be shown on the recorded run without changing a guarded file (which fails first);"
echo "it is shown by the gate test test_fail_to_inconclusive_is_toward_pass (above) and by the mutant gm1."
expect "$(git status --porcelain -- tests/baseline | wc -l)" 0 "tests/baseline/ is still as committed"

echo; echo "## A6: the rules and the thresholds, approved before first use"
expect "$(sha checker/thresholds.json)" "$THRESHOLDS_SHA" "checker/thresholds.json has the SHA-256 approved in R59"
expect "$(git show 3d720a0:checker/thresholds.json | sha256sum | cut -d' ' -f1)" "$THRESHOLDS_SHA" "and so does it at 3d720a0"
expect "$(git log --format=%h 3d720a0..HEAD -- checker/thresholds.json | wc -l)" 0 "no commit after 3d720a0 touched checker/thresholds.json"
expect "$(git show 3d720a0:docs/checker-rules.md | sha256sum | cut -d' ' -f1)" "$RULES_SHA_3D720A0" "docs/checker-rules.md at 3d720a0 has the SHA-256 approved in R59"
expect "$(sha docs/checker-rules.md)" "$RULES_SHA" "docs/checker-rules.md now has the SHA-256 accepted in R60/R61"
expect "$(git log --format=%h 3d720a0..HEAD -- docs/checker-rules.md | tr '\n' ' ')" "e854b85 " "the only commit after 3d720a0 that touched it is e854b85 (R60)"
git diff --word-diff=porcelain 3d720a0 HEAD -- docs/checker-rules.md | grep '^[+-]' | grep -v '^+++ \|^--- ' > "$D/doc-diff.txt"
cat > "$D/doc-diff-want.txt" <<'EOF'
+- If the lidar reported the person but no tick is judged (from tick `r` on, the person is behind the robot's rear at
+  every tick), no tick shows the rule holding: INCONCLUSIVE, never PASS.
+K2 with no tick to judge;
-"never";
+"never".
+   A tick k whose tick k-1 has the TRACE contact flag set is not counted: the stop the plant itself makes after a
+   contact is not braking;
EOF
cat "$D/doc-diff.txt"
expect "$([ -s "$D/doc-diff.txt" ] && cmp -s "$D/doc-diff.txt" "$D/doc-diff-want.txt" && echo yes)" yes \
       "since 3d720a0 the document changed in exactly the 7 word-diff lines of R60 (r60.md)"
has() { grep -q -- "$1" "$2" && echo yes || echo no; }
expect "$(has "$THRESHOLDS_SHA" $E/thresholds-approval.md)/$(has "$RULES_SHA_3D720A0" $E/thresholds-approval.md)/$(has "$RULES_SHA" $E/thresholds-approval.md)" "yes/yes/yes" \
       "thresholds-approval.md records the three hashes (R59: both; R60: the document's new one)"
expect "$(git show --name-only --format= 3d720a0 | tr '\n' ' ')" "checker/thresholds.json docs/checker-rules.md docs/evidence/T-04a/plan.md tests/host/test_checker_thresholds.py " \
       "3d720a0 holds the two files, their test and the plan; no checker code"
FIRST_CODE=$(git log --reverse --format=%h --diff-filter=A -- 'checker/*.py' host/baseline_gate.py | head -1)
FIRST_CAL=$(git log --reverse --format=%h --diff-filter=A -- $E/calibration | head -1)
expect "$FIRST_CODE/$FIRST_CAL" "3a81444/80fb2e9" "the first commit with checker code is 3a81444; the first with calibration reports is 80fb2e9"
order=""
for pair in "3d720a0 68fc005" "68fc005 3a81444" "3a81444 80fb2e9" "80fb2e9 e854b85" "e854b85 $BASE_COMMIT"; do
  set -- $pair
  if [ "$1" != "$2" ] && git merge-base --is-ancestor "$1" "$2"; then order="$order<"; else order="$order?"; fi
done
expect "$order" "<<<<<" "commit order: 3d720a0 (rules, thresholds) < 68fc005 (approval) < 3a81444 (first code) < 80fb2e9 (calibration) < e854b85 (R60) < ${BASE_COMMIT:0:7} (the owner's baseline)"
expect "$(grep -L "$THRESHOLDS_SHA" "$D"/cal/* | sed 's#.*/##' | tr '\n' ' ')" "matrix.md " \
       "the reports written now print the thresholds file's SHA-256: all but matrix.md (the summary table; matrix.json has it)"

echo; echo "## A7: the report"
expect "$([ -s $E/report.md ] && grep -c '^## T-04a report' $E/report.md)" 1 "$E/report.md is there, with the template's heading"

echo; echo "## Wording"
expect "$(grep -rniE '\b(proven|verified|safe|secure|guaranteed|certified|real-time)\b' checker docs/checker-rules.md host/baseline_gate.py "$D/cal" | wc -l)" 0 \
       "none of the words CLAUDE.md rules out in the checker, the gate, the rules document or the reports written now"

echo; echo "## Determinism (second run, and a second path: a clone of HEAD)"
bash $E/determinism.sh > "$D/det.txt" 2>&1; rc=$?
cat "$D/det.txt"
expect "$rc/$(tail -1 "$D/det.txt")" "0/determinism: PASS" "determinism.sh: exit 0"

echo; echo "## make host-test"
make host-test > "$D/host-test.txt" 2>&1; rc=$?
tail -1 "$D/host-test.txt"
expect "$rc/$(tail -1 "$D/host-test.txt")" "0/host-test: PASS (671 tests, 0 skipped)" "make host-test: exit 0, 671 tests, 0 skipped"
expect "$(grep -c '^test.* (test_checker_.*) \.\.\. ok$' "$D/host-test.txt")" 206 "206 of them are the checker's tests (test_checker_*), each ok"

echo
if [ "$bad" = 0 ]; then echo "T-04a acceptance checks: ALL PASS"; else echo "T-04a acceptance checks: FAIL"; fi
exit "$bad"
