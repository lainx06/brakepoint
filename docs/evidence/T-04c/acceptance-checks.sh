#!/bin/bash
# T-04c (card acceptance A1-A7): the mechanical checks on the card's committed runs and records. Host only: it starts
# no QEMU and no QNX tool. It re-runs a6 on every named run, the baseline gate from outside the tree, the A3/A4 report
# checks (a second clone), verify.sh on a clean clone and its red case, the scope-4 comparison and the host suites;
# for the clean-build red/green and mutation records it checks the committed records' own result lines. Plain shell:
# it names no TMPDIR (the gate's copy goes in a bare `mktemp -d`, outside the repository, removed at the end).
# Usage, from the repository root:  bash docs/evidence/T-04c/acceptance-checks.sh
# Prints each command and its output. Exit 0 means every CHECK gave the result this script expects. Runs are named by
# id, never found by counting folders (the T-03a lesson). Python runs with -I -B (no bytecode in the tree).
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"
TMP=$(mktemp -d) || exit 2
trap 'rm -rf -- "${TMP:?}"' EXIT
E=docs/evidence/T-04c
PY="python3 -I -B"
OLD=835ae8d          # T-04b's close, before R147 (the red side of A1)
BASE=dac28f42c4ca66beab24bb98112224a8344bcd0a   # the owner's checker-v6 baseline (tag checker-v6, R149)
LAB=lab-20261118T222336Z    SIM=sim-20261118T223525Z       # scope 4 (lab-sim-prerun.md), docs/evidence/T-04c/runs
T03C=docs/evidence/T-03c/runs/lab-20261116T222413Z         # report runs (docs/verify-runs.txt)
T05=docs/evidence/T-05/runs/lab-20261114T043339Z
T04B="lab-20261117T151749Z lab-20261117T221738Z sim-20261117T152814Z sim-20261117T222852Z
  matrix-reference-20261117T045233Z matrix-logblock-20261117T045803Z matrix-plain-20261117T050323Z
  matrix-reference-20261117T223046Z matrix-logblock-20261117T223608Z matrix-plain-20261117T224144Z
  matrix-ai-patch-1-20261117T165358Z matrix-ai-patch-1-20261117T224649Z matrix-ai-patch-2-20261117T225154Z
  matrix-ai-patch-3-20261118T032550Z matrix-contract-only-1-20261118T044640Z"   # R148: every committed T-04b run
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
record() {   # a committed record: its sha256, its last two lines, and whether they are the expected ones
  [ -s "$E/$1" ] || { echo "CHECK FAIL  $E/$1 is missing or empty"; bad=1; return; }
  echo "record $E/$1 sha256 $(sha "$E/$1"): $(tail -n 2 "$E/$1" | tr '\n' '|')"
  expect "$(tail -n 2 "$E/$1" | tr '\n' '|')" "$2" "$1: $3"
  expect "$(grep -c '^CHECK FAIL' "$E/$1")" 0 "$1: no CHECK FAIL line"
}
for x in $LAB $SIM; do [ -s "$E/runs/$x/serial.log" ] || { echo "input missing or empty: $E/runs/$x/serial.log"; exit 2; }; done
for x in $T04B; do [ -s "docs/evidence/T-04b/runs/$x/serial.log" ] || { echo "input missing: $x"; exit 2; }; done

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh verify.sh host/verify_compare.py docs/verify-runs.txt host/run_report.py host/replay.py \
         host/a6_check.py host/freeze_check.py host/baseline_gate.py checker/check.py checker/rules.py \
         checker/thresholds.json tests/baseline/verdicts.json $E/subjects.json; do
  echo "sha256 $(sha "$f")  $f"
done
for x in $LAB $SIM; do
  echo "run $x: serial.log sha256 $(sha "$E/runs/$x/serial.log"), built at $(sed -n 's/^git_commit=//p' "$E/runs/$x/deploy-manifest.txt" | cut -c1-7), dirty=$(sed -n 's/^git_modified_tracked_files=//p' "$E/runs/$x/deploy-manifest.txt")"
done
echo "python: $(python3 --version); gcc: $(gcc --version | head -n 1); host: $(uname -sr)"
echo "qemu and SDP, from the lab run's own record: $(sed -n 's/^qemu_version=//p' "$E/runs/$LAB/env.txt" | head -n 1); $(sed -n 's/^sdp_version_tree=//p' "$E/runs/$LAB/env.txt" | cut -c1-90)"

echo; echo "## A1: R147 red on $OLD and green after, each with its mutant; checker-v6 baselined and tagged; the gate"
record redgreen-r147.txt "red/green R147: every CHECK passed|exit=0|" "every R147 item red on $OLD, green after (clean clones)"
record mutants-r147.txt "evidence mutants R147: every CHECK passed|exit=0|" "one evidence mutant per finding, each caught"
record qnx-path-check.txt "qnx-path-check: every CHECK passed|exit=0|" "F-4's QNX path unchanged"
record redgreen-r156.txt "red/green R156: every CHECK passed|exit=0|" "R156 (b) red then green"
record qnx-path-check-2.txt "qnx-path-check: every CHECK passed|exit=0|" "R156's QNX path unchanged"
record rehearsal-v6.txt "T-04c owner-baseline (checker-v6) rehearsal: every CHECK passed|exit=0|" "the owner's step rehearsed"
expect "$(git cat-file -t checker-v6)/$(git rev-parse 'checker-v6^{commit}')" "tag/$BASE" "checker-v6 is an annotated tag on $BASE"
expect "$(git log -1 --format=%s "$BASE" | cut -c1-7)" "owner: " "$BASE is the owner's commit"
git diff --quiet "$BASE" HEAD -- tests/baseline; expect "$?" 0 "tests/baseline/ unchanged since $BASE"
git show "$BASE:host/baseline_gate.py" > "$TMP/baseline_gate.py" || exit 2
echo "\$ python3 -I <mktemp -d>/baseline_gate.py --repo . --baseline-commit $BASE --previous ... (the 17 records of owner-baseline.md step 3)"
gate=$(python3 -I "$TMP/baseline_gate.py" --repo . --baseline-commit "$BASE" \
  --previous 52c59b5:tests/baseline/verdicts.json \
  --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json \
  --previous 4552fdc:tests/baseline/verdicts.json \
  --previous 61385e5:tests/baseline/verdicts.json \
  --previous 2dbbe4a:tests/baseline/verdicts.json \
  --previous 60132b2:tests/baseline/verdicts.json \
  --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json \
  --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json \
  --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json \
  --previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json \
  --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-reference-20261117T223046Z/matrix.json \
  --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json \
  --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-plain-20261117T224144Z/matrix.json \
  --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json \
  --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json \
  --previous 5bd9abd:docs/evidence/T-04b/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json \
  --previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json 2>&1); grc=$?
echo "$gate" | grep -E 'cells equal|GATE FAIL|baseline gate: PASS|baseline gate: FAIL'
expect "$grc/$(echo "$gate" | grep -c ' cells equal$')/$(echo "$gate" | grep -c 'GATE FAIL')/$(echo "$gate" | tail -n 1 | cut -c1-19)" \
  "0/17/0/baseline gate: PASS" "the gate from outside the tree: exit 0, 17 earlier records equal, PASS"

echo; echo "## A2: R148, the T-04b records re-checked with the fixed tools"
only=""; for x in $T04B; do only="$only --only $x"; done
echo "\$ $PY host/a6_check.py docs/evidence/T-04b/runs$only"
a6=$($PY host/a6_check.py docs/evidence/T-04b/runs $only 2>&1); a6rc=$?; echo "$a6" | grep -v '^  rule 9'
expect "$a6rc/$(echo "$a6" | grep -c '^A6 PASS run=')" 0/15 "the fixed a6 accepts every committed T-04b run (15)"
for f in r148/freeze-at-build.txt r148/transcripts-compare.txt r148/accounts.txt; do echo "record $E/$f sha256 $(sha "$E/$f")"; done
expect "$(grep -c -- '-> SAME$' "$E/r148/freeze-at-build.txt")" 11 "the fixed freeze check gives each matrix run's freeze lines at its build commit (11)"
expect "$(grep -c '(R147 F-3 reasons 0)$' "$E/r148/transcripts-compare.txt")/$(grep -c 'ESCALATION lines 0;' "$E/r148/transcripts-compare.txt")" \
  4/4 "the four transcripts: no bracket-form call (F-3 reasons 0), no escalation"
expect "$(grep -c 'non-string refusal: none' "$E/r148/accounts.txt")" 4 "the four transcripts: no non-string account value"

echo; echo "## A3 and A4: the eight reports made twice in a second clone, byte for byte; V7 fields; sentences; replay; words; kernel facts"
echo "\$ $PY $E/r150_checks.py HEAD"
a3=$($PY $E/r150_checks.py HEAD 2>&1); a3rc=$?; echo "$a3" | grep -E '^CHECK FAIL|^CHECK PASS A4|r150 checks:'
expect "$a3rc/$(echo "$a3" | grep -c '^CHECK PASS')/$(echo "$a3" | grep -c '^CHECK FAIL')" 0/105/0 "A3/A4: 105 CHECK PASS, none failed"
expect "$(echo "$a3" | grep -c '^CHECK PASS A4 ')" 3 "A4: the kernel facts of T-03c C7, T-05 C7 and logblock M5"
echo "\$ $PY -m unittest discover -s tests/host -t tests/host -p test_t04c_report.py -k shifted"
ut=$($PY -m unittest discover -s tests/host -t tests/host -p test_t04c_report.py -k shifted 2>&1); utrc=$?
echo "$ut" | tail -n 3
expect "$utrc/$(echo "$ut" | grep -c '^Ran 2 tests')" 0/1 "A4: a shifted interval (2 cycles) prints the disagreement and leaves the fact out; 1 cycle still agrees"
record r150-mutants-r157.txt "generator mutants: 24 of 24 caught; every CHECK passed|exit 0|" "the generator's mutants"
record redgreen-r157.txt "red/green R157: every CHECK passed|exit 0|" "R157 red then green"
record redgreen-cells.txt "red/green, INCONCLUSIVE cells: every CHECK passed|exit 0|" "the INCONCLUSIVE-cell fix red then green"

echo; echo "## A5: ./verify.sh --evidence-only on a clean clone with no QNX environment; and its red case"
echo "\$ bash $E/verify-clean-clone.sh HEAD"
vc=$(bash $E/verify-clean-clone.sh HEAD 2>&1); vcrc=$?; echo "$vc" | cut -c1-160
expect "$vcrc/$(echo "$vc" | grep -c '  a6 PASS  .*  verdicts EQUAL  replay SAME$')/$(echo "$vc" | grep -c '^files left in its TMPDIR: 0$')/$(echo "$vc" | grep -c 'in the clone after the run: 0$')" \
  0/8/1/1 "verify.sh on a clean clone: exit 0, 8 runs SAME, nothing left behind"
echo "\$ bash $E/verify-red-case.sh"
vr=$(bash $E/verify-red-case.sh 2>&1); vrrc=$?; echo "$vr" | grep -E '^lab-|exit status|^red case|^changed' | cut -c1-160
expect "$vrrc/$(echo "$vr" | grep -c 'replay DIFFERENT$')/$(echo "$vr" | grep -c '^verify.sh exit status: 1$')" 0/1/1 \
  "one changed plant-trace byte: replay DIFFERENT, exit 1 (the unchanged copy exit 0)"

echo; echo "## A6: no regression: the host suites; make lab 15/15 and make sim 21/21 (target/ changed)"
for x in $LAB $SIM; do
  expect "$(sed -n 's/^status=//p' "$E/runs/$x/result.txt")/$(sed -n 's/^git_modified_tracked_files=//p' "$E/runs/$x/deploy-manifest.txt")" COMPLETE/0 "$x: COMPLETE, built from a clean tree"
done
expect "$(tr -d '\r' < "$E/runs/$LAB/serial.log" | grep -c '^TESTS total=15 pass=15 fail=0 inconclusive=0$')" 1 "$LAB: 15/15"
expect "$(tr -d '\r' < "$E/runs/$SIM/serial.log" | grep -c '^TESTS total=21 pass=21 fail=0 inconclusive=0$')" 1 "$SIM: 21/21"
echo "\$ $PY host/a6_check.py $E/runs --only $LAB --only $SIM"
a6n=$($PY host/a6_check.py $E/runs --only $LAB --only $SIM 2>&1); a6nrc=$?; echo "$a6n"
expect "$a6nrc/$(echo "$a6n" | grep -c '^A6 PASS run=.*(acceptance)$')" 0/2 "a6 accepts both scope-4 runs"
echo "\$ $PY $E/scope4_compare.py"
s4=$($PY $E/scope4_compare.py 2>&1); s4rc=$?; echo "$s4"
expect "$s4rc" 0 "the lab run's checker-v6 cells equal the baseline's 55; only runner and boundary_probe rebuilt differently"
git diff --quiet checker-v6 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py
expect "$?" 0 "no checker file differs from checker-v6"
echo "\$ make host-test; make hero-test"
ht=$(make host-test 2>&1); htrc=$?; echo "$ht" | grep -E '^host-test'
hh=$(make hero-test 2>&1); hhrc=$?; echo "$hh" | grep -E '^hero-test: PASS|^hero-test: FAIL'
expect "$htrc/$hhrc/$(echo "$ht" | grep -c '^host-test.*: PASS (.* 0 skipped)$')/$(echo "$hh" | grep -c '^hero-test: PASS (.* 0 skipped)$')" \
  0/0/2/1 "host-test (and its tools suite) and hero-test pass, 0 skipped"

echo; echo "## A7: report.md per the WORKFLOW template"
r=$E/report.md
if [ -s "$r" ]; then
  miss=""
  for h in "## T-04c report" "| Step | Exit code | Result |" "Acceptance:" "Tests:" "Tool versions and exact command lines:" \
           "Hashes:" "Commit:" "Model / effort used, and any escalation:" "Assumptions every verdict depends on:" \
           "UNVERIFIED (not run or not checked):" "Deviations from the card and open questions:" "Mistakes this round:" \
           "Lessons for CLAUDE.md (owner applies):" "The owner's first step:"; do
    grep -qF -- "$h" "$r" || miss="$miss [$h]"
  done
  expect "${miss:-none}" none "report.md has every part of the template"
  miss=""
  for a in A1 A2 A3 A4 A5 A6 A7; do grep -q "^- $a PASS" "$r" || miss="$miss $a"; done
  expect "${miss:-none}" none "report.md gives each of A1-A7 a PASS line"
  expect "$(grep -ciwE 'proven|verified|safe|secure|guaranteed|certified|real-time' "$r")" 0 "report.md has no claim word"
  expect "$(grep -c -e "$LAB" "$r" | awk '{print ($1 > 0)}')/$(grep -c -e "$SIM" "$r" | awk '{print ($1 > 0)}')" 1/1 \
    "report.md names the scope-4 runs by id"
else
  echo "CHECK FAIL  $r is missing or empty"; bad=1
fi

echo
if [ $bad -eq 0 ]; then echo "T-04c acceptance: every CHECK passed"; else echo "T-04c acceptance: some CHECK failed"; fi
exit $bad
