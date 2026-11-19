#!/bin/bash
# T-04d (card acceptance A1-A3, A6, A7; R172 moved A4 and A5 to T-09): the mechanical checks on the card's committed
# runs and records. Host only: it starts no QEMU and no QNX tool. It re-runs freeze_check, a6 on the four runs of
# scope 2, checker-v7 on them against every earlier record, the kernel-trace check on the committed filtered texts,
# R198's B1 and B2, A5's check on the new traces, the baseline gate of d416d11 from outside the tree
# (close_checks.py), the run-report checks in a second clone (scope5/report_checks.py) and the host suites; for the
# clean-build red/green and mutation records it checks the committed records' own result lines. Plain shell: it names
# no TMPDIR (close_checks.py's folders come from Python's mkdtemp, outside the repository, removed at the end).
# Usage, from the repository root:  bash docs/evidence/T-04d/acceptance-checks.sh
# Prints each command and its output. Exit 0 means every CHECK gave the result this script expects. Runs are named by
# id, never found by counting folders (the T-03a lesson). Python runs with -I -B (no bytecode in the tree).
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"
E=docs/evidence/T-04d
PY="python3 -I -B"
BASE=d416d11eb5cc2b6a2f17625928207ded5acaa909    # the owner's checker-v7 baseline (tag checker-v7, R165)
FREEZE=f7d7ff4dcbd9d6e9c34cc50120bac5479ec6344b  # LAB_FREEZE 3 (lab-freeze.txt, the owner's d869a3d)
LAB=lab-20261119T173829Z  SIM=sim-20261119T174932Z  # scope 2 (prerun-scope2.md), docs/evidence/T-04d/runs
REF=matrix-reference-20261119T175128Z  LOGB=matrix-logblock-20261119T175705Z
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
record() {   # a committed record: its sha256, its last two lines, and whether they are the expected ones
  [ -s "$E/$1" ] || { echo "CHECK FAIL  $E/$1 is missing or empty"; bad=1; return; }
  echo "record $E/$1 sha256 $(sha "$E/$1"): $(tail -n 2 "$E/$1" | tr '\n' '|')"
  expect "$(tail -n 2 "$E/$1" | tr '\n' '|')" "$2" "$1: $3"
  expect "$(grep -c '^CHECK FAIL' "$E/$1")" 0 "$1: no CHECK FAIL line"
}
for x in $LAB $SIM $REF $LOGB; do [ -s "$E/runs/$x/serial.log" ] || { echo "input missing or empty: $E/runs/$x/serial.log"; exit 2; }; done

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh $E/close_checks.py $E/scope2/scope2_checks.py $E/scope5/report_checks.py \
         $E/make_reports.sh $E/scope5/verdict_records.py $E/tools/plant_identity.py host/run_report.py host/ktrace.py \
         host/a6_check.py host/freeze_check.py host/baseline_gate.py checker/check.py checker/rules.py \
         checker/thresholds.json tests/baseline/verdicts.json target/sim/simd.c target/include/sim_marks.h \
         docs/evidence/T-04c/subjects.json; do
  echo "sha256 $(sha "$f")  $f"
done
for x in $LAB $SIM $REF $LOGB; do
  echo "run $x: serial.log sha256 $(sha "$E/runs/$x/serial.log"), built at $(sed -n 's/^git_commit=//p' "$E/runs/$x/deploy-manifest.txt" | cut -c1-7), dirty=$(sed -n 's/^git_modified_tracked_files=//p' "$E/runs/$x/deploy-manifest.txt")"
done
echo "python: $(python3 --version); gcc: $(gcc --version | head -n 1); host: $(uname -sr)"
echo "qemu and SDP, from the lab run's own record: $(sed -n 's/^qemu_version=//p' "$E/runs/$LAB/env.txt" | head -n 1); $(sed -n 's/^sdp_version_tree=//p' "$E/runs/$LAB/env.txt" | cut -c1-90)"

echo; echo "## The re-runs: close_checks.py (scope 2's checks from committed files: freeze, a6, verdicts, kernel traces, B1/B2, A5, the gate)"
echo "\$ $PY $E/close_checks.py"
cc=$($PY $E/close_checks.py 2>&1); ccrc=$?
echo "$cc" | grep -E '^(CHECK|NOTE|==|--|close checks)' | cut -c1-220
pass() { echo "$cc" | grep -c "^CHECK PASS .*$1"; }

echo; echo "## A1: R165 red then green, with mutants; checker-v7 baselined and tagged by the owner; the gate passes with every earlier record"
record redgreen-r165.txt "red/green R165: every CHECK passed|exit=0|" "every R165 item red on the old code, green after (clean clones)"
record recheck-r165.txt "re-check R165: every CHECK passed|exit=0|" "every committed run re-checked under R165's rule"
record mutants-m1.txt "mutants, milestone 1: every CHECK passed|script exit=0|" "milestone 1's mutants, each caught"
record records-m1.txt "records, milestone 1: every CHECK passed|script exit=0|" "milestone 1's host records"
record rehearsal-v7.txt "T-04d owner-baseline (checker-v7) rehearsal: every CHECK passed|exit=0|" "the owner's checker-v7 step rehearsed"
expect "$(git cat-file -t checker-v7)/$(git rev-parse 'checker-v7^{commit}')" "tag/$BASE" "checker-v7 is an annotated tag on $BASE"
expect "$(git log -1 --format=%s "$BASE" | cut -c1-7)" "owner: " "$BASE is the owner's commit"
git diff --quiet "$BASE" HEAD -- tests/baseline; expect "$?" 0 "tests/baseline/ unchanged since $BASE"
git diff --quiet checker-v6 checker-v7 -- checker/rules.py; expect "$?" 0 "K1-K5 unchanged: git diff checker-v6 checker-v7 -- checker/rules.py is empty"
expect "$(pass 'freeze_check: LAB_FREEZE 3 (f7d7ff4) and checker-v7 (d416d11), 0 changed files each')" 1 "freeze_check names the newest tag checker-v7 and LAB_FREEZE 3, 0 changed files each"
expect "$(pass 'the baseline gate exits 0')/$(pass 'each of the 27 earlier records: every cell equal')" 1/1 "the gate of $BASE from outside the tree: exit 0, PASS, 27 earlier records equal"

echo; echo "## A2: markers in the new runs; the marker check agrees on every traced row; plant traces (R198); System Profiler"
record redgreen-r206.txt "red/green R206: every CHECK passed|script exit=0|" "the decoder reads traceprinter's two printed forms, red then green"
record mutants-r206.txt "mutants, R206: every CHECK passed|script exit=0|" "R206's mutants, each caught"
record scope2/checks.txt "NOTE B3 (reported only) $LOGB against docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z: exit 0|scope 2 checks: every CHECK passed|" "scope 2's checks (74 CHECK PASS)"
expect "$(pass 'host/ktrace.py check on the committed filtered text: exit 0, trace COMPLETE, markers AGREE, crosscheck AGREE')" 4 "the four traced rows (lab C6, C7; reference M5; logblock M5): COMPLETE, markers AGREE, crosscheck AGREE"
expect "$(pass 'its output files .* equal the committed ones, byte for byte')" 4 "the check's cross-check and alignment files equal the committed ones (4 rows)"
expect "$(echo "$cc" | grep -c '^CHECK PASS B1 .*SAME through its own core')" 4 "B1: every simd section of the four runs SAME through its own core and 1eb4440's"
expect "$(pass 'B2: S1, S2, S2-early, S3, S4-replay1, S4-replay2')" 1 "B2: the replayed sim rows equal T-04c's, C7-replay equals C7"
expect "$(pass 'no home folder and no login name in the trace')" 4 "A5: no home folder and no login name in the four new .kev files"
P=$E/system-profiler.md
echo "record $P sha256 $(sha "$P")"
expect "$(grep -c '^User events 1000 beside simd.s thread states: shown$' "$P")/$(grep -c '^User events 1001: shown$' "$P")" 1/1 "System Profiler (the owner): user events 1000 and 1001 shown"
expect "$(sed -n 's/^SHA-256 of the file opened (sha256sum): //p' "$P")" "$(sha "$E/runs/$LAB/ktrace/C7.kev")" "the file the owner opened is the committed C7.kev"
for f in system-profiler-C7.png system-profiler-C7-log-5174.png system-profiler-C7-log-3104.png system-profiler-C7-log-0104.png; do
  expect "$(head -c 8 "$E/$f" | od -An -tx1 | tr -d ' \n')/$([ -s "$E/$f" ] && echo nonempty)" "89504e470d0a1a0a/nonempty" "$f: a non-empty PNG"
done

echo; echo "## A3: every report of this card has a device-use line per row, equal to a count taken from the serial log"
echo "\$ $PY $E/scope5/report_checks.py HEAD"
a3=$($PY $E/scope5/report_checks.py HEAD 2>&1); a3rc=$?; echo "$a3" | grep -E '^CHECK FAIL|^CHECK PASS A3|^CHECK PASS R166|report checks:'
expect "$a3rc/$(echo "$a3" | grep -c '^CHECK FAIL')" 0/0 "the report checks: exit 0, no CHECK failed"
expect "$(echo "$a3" | grep -c '^CHECK PASS A3 .*: device_use equals awk.s count from serial.log')" 21 "A3: 21 rows (11 + 5 + 5), each row's device use equals awk's count"
expect "$(echo "$a3" | grep -c '^CHECK PASS A3 .*: report.md has .* device-use lines, one per row')" 3 "A3: one device-use line per row in each of the three reports"
record scope5/verdict-records.txt "CHECK PASS $SIM: the checker reads no controller, scenario or fault in any of its 10 sections, and gives each of their 50 cells INCONCLUSIVE, so no run report is made of it|verdict records: every CHECK passed|" "the card's verdict records equal scope 2's; the sim run's sections hold no controller"

echo; echo "## A4, A5: moved to T-09 by R172 (the fix package and the AI attempts); not part of this card"

echo; echo "## A6: make lab 15/15 and make sim 21/21 at LAB_FREEZE 3; the matrices equal their earlier verdicts; the host suites"
for x in $LAB $SIM $REF $LOGB; do
  expect "$(pass "$x: result.txt says status=COMPLETE")" 1 "$x: COMPLETE"
done
expect "$(pass ': a6 PASS (acceptance), with its rule 9 line')" 4 "a6 accepts the four runs (acceptance), rule 9 included"
expect "$(tr -d '\r' < "$E/runs/$LAB/serial.log" | grep -c '^TESTS total=15 pass=15 fail=0 inconclusive=0$')" 1 "$LAB: 15/15"
expect "$(tr -d '\r' < "$E/runs/$SIM/serial.log" | grep -c '^TESTS total=21 pass=21 fail=0 inconclusive=0$')" 1 "$SIM: 21/21"
expect "$(pass '55 of 55 cells equal to the checker-v7 baseline')/$(pass "55 of 55 cells equal to T-04c's lab run record")" 1/1 "the lab: 55 of 55 cells equal the baseline and T-04c's record"
expect "$(pass '25 of 25 cells equal to its checker-v6 record')" 2 "each matrix: 25 of 25 cells equal its earlier record"
expect "$(pass 'TEST lines; each verdict equals')" 4 "every TEST line equals the earlier run's (lab, sim, both matrices)"
expect "$(pass 'the .* verdict files equal the committed ones')" 3 "checker-v7's verdicts made again equal the committed ones, byte for byte"
expect "$ccrc/$(echo "$cc" | grep -c '^CHECK FAIL')/$(echo "$cc" | tail -n 1)" "0/0/close checks: every CHECK passed" "close_checks.py: exit 0, no CHECK failed"
echo "\$ make host-test; make hero-test"
ht=$(make host-test 2>&1); htrc=$?; echo "$ht" | grep -E '^host-test'
hh=$(make hero-test 2>&1); hhrc=$?; echo "$hh" | grep -E '^hero-test: PASS|^hero-test: FAIL'
expect "$htrc/$hhrc/$(echo "$ht" | grep -c '^host-test.*: PASS (.* 0 skipped)$')/$(echo "$hh" | grep -c '^hero-test: PASS (.* 0 skipped)$')" \
  0/0/3/1 "host-test (and its two tools suites) and hero-test pass, 0 skipped"

echo; echo "## A7: report.md per the WORKFLOW template"
r=$E/report.md
if [ -s "$r" ]; then
  miss=""
  for h in "## T-04d report" "| Step | Exit code | Result |" "Acceptance:" "Tests:" "Tool versions and exact command lines:" \
           "Hashes:" "Commit:" "Model / effort used, and any escalation:" "Assumptions every verdict depends on:" \
           "UNVERIFIED (not run or not checked):" "Deviations from the card and open questions:" "Mistakes this round:" \
           "Lessons for CLAUDE.md (owner applies):" "The owner's first step:"; do
    grep -qF -- "$h" "$r" || miss="$miss [$h]"
  done
  expect "${miss:-none}" none "report.md has every part of the template"
  miss=""
  for a in A1 A2 A3 A6 A7; do grep -q "^- $a PASS" "$r" || miss="$miss $a"; done
  for a in A4 A5; do grep -q "^- $a: moved to T-09 (R172)" "$r" || miss="$miss $a"; done
  expect "${miss:-none}" none "report.md gives A1-A3, A6 and A7 a PASS line, and A4 and A5 R172's move"
  expect "$(grep -ciwE 'proven|verified|safe|secure|guaranteed|certified|real-time' "$r")" 0 "report.md has no claim word"
  miss=""
  for x in $LAB $SIM $REF $LOGB 1eb4440; do grep -q -e "$x" "$r" || miss="$miss $x"; done
  expect "${miss:-none}" none "report.md names the four runs by id, and T-04c's close commit 1eb4440 (R201)"
else
  echo "CHECK FAIL  $r is missing or empty"; bad=1
fi

echo
if [ $bad -eq 0 ]; then echo "T-04d acceptance: every CHECK passed"; else echo "T-04d acceptance: some CHECK failed"; fi
exit $bad
