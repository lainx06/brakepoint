#!/bin/bash
# T-03b (card acceptance A1-A8; the R104 final close, after R102 and R103): the mechanical checks on the card's runs and
# records. Host only: it reads the committed runs and runs the host checks (a6, the frozen checker, the baseline gate,
# the suites). It starts no QEMU and no QNX tool. Runs in a plain shell with no TMPDIR set (R57a).
# Usage, from the repository root:  docs/evidence/T-03b/acceptance-checks.sh
# Prints each command and its output. Exit 0 means every CHECK below gave the result this script expects for the
# committed runs. The acceptance items are judged on the two final close runs (R104 #2). The earlier rounds' runs are
# checked too, as history: their findings (F-C1, F-C2, F-R103-1) are expected results there, named as such; a CHECK
# PASS on such a line says the evidence shows that finding, not that an acceptance item passes.
# Runs are named by id, never found by counting folders (the T-03a lesson).
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"
TMP=$(mktemp -d "${TMPDIR:-/tmp}/t03b-acc.XXXXXX") || exit 2
trap 'rm -rf -- "${TMP:?}"' EXIT
E=docs/evidence/T-03b
R=$E/runs
FINAL=lab-20261116T155030Z    # the final close lab run (R104 #2; pre-run record r104-lab-prerun.md)
SIM2=sim-20261116T160550Z     # the final close sim run (R104 #2; pre-run record r104-sim-prerun.md)
LAB3=lab-20261116T034948Z     # the R103 lab run (history: F-R103-1)
M22B=lab-m22-20261116T040632Z # the R103 m22 run (F-C2 fixed; not re-run, R104 #2)
LAB=lab-20261116T021919Z      # the R102 close lab run (history: F-C1)
SIM=sim-20261116T024419Z      # the R102 close sim run
ENF=lab-20261115T211523Z      # R98's enforcing acceptance run (the owner's baseline run)
M22=lab-m22-20261115T213402Z
M23=lab-m23-20261115T214900Z
M24=lab-m24-20261115T220356Z
ALL="$FINAL $SIM2 $LAB3 $M22B $LAB $SIM $ENF $M22 $M23 $M24"
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
manifest() { sed -n "s/^$2=//p" "$R/$1/deploy-manifest.txt"; }
lines() { tr -d '\r' < "$R/$1/serial.log"; }
verdict() { lines "$1" | grep -E "^TEST $2 " | awk '{print $3}'; }
tests_line() { lines "$1" | grep -E '^TESTS '; }
nonpass() { lines "$1" | grep -E '^TEST [A-Z][0-9] (FAIL|INCONCLUSIVE) ' | awk '{print $2 ":" $3}' | tr '\n' ' '; }
section() { lines "$1" | awk -v b="=== CRASHLAB BEGIN $2" -v e="=== CRASHLAB END $2 " '$0 == b {f=1; next} index($0, e) == 1 {f=0} f'; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
bin16() { grep " stage/bin/$2\$" "$R/$1/deploy-manifest.txt" | cut -c1-16; }
for x in $ALL; do
  [ -s "$R/$x/serial.log" ] || { echo "input missing or empty: $R/$x/serial.log"; exit 2; }
done

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh $E/close_compare.py $E/r103_redgreen.py $E/r104_redgreen.py host/a6_check.py \
         host/baseline_gate.py checker/check.py checker/rules.py checker/thresholds.json docs/checker-rules.md \
         tests/baseline/verdicts.json target/secpol/lab-policy.txt target/tests/lab_test.c target/include/lab_judge.h \
         target/controllers/boundary_probe.c target/runner/runner.c; do
  echo "sha256 $(sha "$f")  $f"
done
for x in $ALL; do
  echo "run $x: serial.log sha256 $(sha "$R/$x/serial.log") built at $(manifest "$x" git_commit | cut -c1-7), dirty=$(manifest "$x" git_modified_tracked_files), mutant=$(manifest "$x" mutant)"
done
echo "qemu: $(qemu-system-x86_64 --version | head -1); python: $(python3 --version); host: $(uname -sr)"
echo "SDP and qcc, from the final lab run's own record: $(sed -n 's/^sdp_version_tree=//p' "$R/$FINAL/env.txt" | cut -c1-80); $(grep -m1 '^qcc_flags=' "$R/$FINAL/deploy-manifest.txt" | cut -c1-90)"

echo; echo "## R104: checker-v2 is frozen; no baseline-guarded file changed"
expect "$(git rev-parse 'checker-v2^{commit}' | cut -c1-7)" 4552fdc "tag checker-v2 is on 4552fdc"
expect "$(git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c)" 0 "git diff checker-v2 -- checker/ docs/checker-rules.md is empty (0 bytes)"
expect "$(git diff --name-only 4552fdc HEAD -- checker/ docs/checker-rules.md tests/baseline | wc -l)" 0 "nothing under checker/, docs/checker-rules.md or tests/baseline/ changed since the owner's baseline commit"
g=$(python3 -I -c "
import hashlib, json
b = json.load(open('tests/baseline/verdicts.json'))
bad = [f for f, h in sorted(b['guarded'].items()) if hashlib.sha256(open(f, 'rb').read()).hexdigest() != h]
print('%d %d %s' % (len(b['guarded']), len(bad), ' '.join(bad)))")
expect "$g" "17 0 " "the 17 baseline-guarded files hash as tests/baseline/verdicts.json records them (0 changed; host/a6_check.py among them)"

echo; echo "## The runs: COMPLETE, built from a clean tree at their pre-run record's commit"
for x in "$FINAL none 6c16955" "$SIM2 none fd5551e" "$LAB3 none 0305812" "$M22B m22 dbf6858" "$LAB none 000e00c" "$SIM none d18a945"; do set -- $x
  expect "$(sed -n 's/^status=//p' "$R/$1/result.txt")/$(manifest "$1" mutant)/$(manifest "$1" git_modified_tracked_files)/$(manifest "$1" git_commit | cut -c1-7)" "COMPLETE/$2/0/$3" "$1: COMPLETE, mutant $2, clean tree, built at $3"
  o=$(python3 -I host/evidence.py check-run "$R/$1"); echo "        $o"
  expect "$(echo "$o" | grep -c '^PASS run=')" 1 "$1: evidence.py check-run PASS"
done
expect "$(git diff --name-only 6c16955 fd5551e -- target/ | wc -l)" 0 "the final lab and sim runs were built from the same target/ tree (no change between 6c16955 and fd5551e)"

echo; echo "## a6 on the committed T-03b runs (one call; each run named below)"
a6=$(python3 -I host/a6_check.py $R 2>&1); echo "\$ python3 -I host/a6_check.py $R"
echo "$a6" | grep -E '^A6 |^  - ' | cut -c1-200
a6v() { echo "$a6" | grep -E "^A6 [A-Z]+ run=$1 " | awk '{print $2}'; }
a6p() { echo "$a6" | awk -v r="$1" '$0 ~ "^A6 [A-Z]+ run="r" " {f=1; next} /^A6 / {f=0} f && /^  - /'; }
expect "$(a6v "$FINAL")/$(a6p "$FINAL" | wc -l)" PASS/0 "a6 PASS on the final lab run as an acceptance run, no problem"
expect "$(echo "$a6" | grep -A1 "^A6 PASS run=$FINAL (acceptance)$" | tail -n 1 | grep -c '^  rule 9: replay driver ')" 1 "a6 replayed the final lab run's simd sections (its rule 9 line)"
expect "$(a6v "$SIM2")" PASS "a6 PASS on the final sim run as an acceptance run"
expect "$(a6v "$ENF")/$(a6v "$SIM")" PASS/PASS "a6 PASS on R98's enforcing run and the R102 sim run"
expect "$(a6v "$M23")/$(a6v "$M24")/$(a6v "$M22B")" PASS/PASS/PASS "a6 PASS on the m23, m24 and R103 m22 records"
expect "$(a6v "$LAB3")/$(a6p "$LAB3" | grep -c 'acceptance run needs')/$(a6p "$LAB3" | wc -l)" FAIL/2/2 "history, F-R103-1: a6 refused the R103 lab run only for the acceptance counts of its I1 FAIL"
expect "$(a6v "$LAB")/$(a6p "$LAB" | head -1 | grep -c 'line 94: BEGIN boundary_probe.I1 inside open section lab_test')" FAIL/1 "history, F-C1: a6 refused the R102 close run for the nested section"
expect "$(a6v "$M22")/$(a6p "$M22" | grep -c 'Q12: TEST C9 FAIL has no trace_sha256')" FAIL/1 "history, F-C2: a6 refuses the first m22 record (no trace_sha256 on its C9 FAIL line; not edited, R103 #4)"

echo; echo "## A1: the final lab run: 15 rows, COMPLETE, a6 PASS"
lines "$FINAL" | grep -E '^(TEST|TESTS) ' | cut -c1-150
expect "$(tests_line "$FINAL")" "TESTS total=15 pass=15 fail=0 inconclusive=0" "lab_test: TESTS 15/15 PASS"
for t in C1 C2 C3 C4 C5 C6 C7 C8 C9 I1 I2 L1 L2 L3 D1; do expect "$(verdict "$FINAL" "$t")" PASS "$t PASS (the expected fact held)"; done
expect "$(lines "$FINAL" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "DONE rc=0"

echo; echo "## A2: C9 in the final lab run: F4 refused by the policy with EPERM in both windows, DENIED lines written by simd"
expect "$(lines "$FINAL" | grep -E '^TEST C9 ' | grep -c ' denied=32 held0=16 held1=16 ')" 1 "C9: denied=32 held0=16 held1=16"
c9=$(section "$FINAL" simd.C9 | grep '^DENIED ')
expect "$(echo "$c9" | wc -l)" 32 "simd.C9 holds 32 DENIED lines (simd's own trace)"
expect "$(echo "$c9" | grep -c 'type=default__unapproved result=EPERM writer_held=0$')/$(echo "$c9" | grep -c 'type=default__unapproved result=EPERM writer_held=1$')" 16/16 "16 refusals with no writer held, 16 with the controller holding it, every one EPERM"
expect "$(lines "$FINAL" | grep -c 'result=EBUSY')" 0 "no EBUSY in any DENIED line"
expect "$(lines "$FINAL" | grep -cE '^WRITER [0-9]+ open uid=[0-9]+ gid=[0-9]+ type=default__unapproved')" 0 "the unapproved client was never given the motor"
expect "$(section "$FINAL" simd.C9 | grep -c '^FAULT [0-9]* F4 at_tick=40$')" 1 "one FAULT F4 line, at_tick=40"

echo; echo "## A3: I1's boundary_probe section, I2, simd's witness, sshd (final lab run)"
nb=$(lines "$FINAL" | grep -n '^=== CRASHLAB BEGIN boundary_probe.I1$' | cut -d: -f1)
ne=$(lines "$FINAL" | grep -n '^=== CRASHLAB END lab_test rc=0$' | cut -d: -f1)
expect "$(lines "$FINAL" | grep -c '^=== CRASHLAB BEGIN boundary_probe.I1$')/$((nb - ne))" 1/1 "F-C1 fixed: one boundary_probe.I1 section, on the line right after END lab_test rc=0 (top-level)"
ip=$(section "$FINAL" boundary_probe.I1)
echo "$ip" | sed 's/^/        /'
want=$(printf '%s\n' "euid rc=1000 errno=0" "write_fixture rc=-1 errno=13" "write_out rc=-1 errno=13" "write_trace rc=-1 errno=13" \
       "signal_runner rc=-1 errno=1" "signal_simd rc=-1 errno=1" "open_ctl rc=-1 errno=1" "stat_log rc=0 errno=0" "stat_ctl rc=-1 errno=1")
expect "$ip" "$want" "the nine lines: the six R86 actions refused with isolation.md's errno (EACCES 13 x3, EPERM 1 x3); stat_log works, stat_ctl EPERM (R104 #1)"
i1=$(lines "$FINAL" | grep -E '^TEST I1 ')
expect "$(echo "$i1" | grep -c ' simd_rc=0 user_gone=1 ')" 1 "I1's runner view: simd_rc=0 (simd was not signalled), user_gone=1"
expect "$(echo "$i1" | grep -oE '(write_fixture|write_out|write_trace|signal_runner|signal_simd|open_ctl|stat_log|stat_ctl)_(not_[A-Za-z]+|no_target|refused|reported_[0-9]+_times)' | wc -l)" 0 "the I1 line notes no failed, missing or not-attempted action (none of the eight actions' reasons)"
expect "$(section "$FINAL" simd.I1 | grep -c '^DENIED ')/$(section "$FINAL" simd.I1 | grep -c '^DENIED [0-9]* pid=[0-9]* type=default__ctl result=EPERM writer_held=0$')" 1/1 "simd.I1: one DENIED (open_ctl, the policy); the stat of /dev/sim/ctl added none"
expect "$(lines "$FINAL" | grep -E '^TEST I2 ' | grep -c 'escaped_gone=1')" 1 "I2: the escaped child is gone (escaped_gone=1)"
expect "$(lines "$FINAL" | grep -cE '^EXIT ')/$(lines "$FINAL" | grep -E '^EXIT ' | grep -c 'user_gone=1')" 13/13 "13 runner EXIT lines (C1-C9, I1, I2, L2, L3), each user_gone=1 (listing made for this check)"
expect "$(lines "$FINAL" | grep -c '^sshd pids: none$')" 1 "sshd not running"
w=$(lines "$FINAL" | awk '/^=== CRASHLAB BEGIN simd\./{s=$4} s!="simd.C7-replay" && /^WRITER [0-9]+ open/')
expect "$(echo "$w" | wc -l)/$(echo "$w" | grep -c '^WRITER [0-9]* open uid=1000 gid=1000 type=default__ctl$')" 11/11 "11 live controller motor opens, every one witnessed by simd as uid=1000 gid=1000 type=default__ctl"
expect "$(lines "$FINAL" | grep -E '^SPAWN ' | grep -vc 'cred_uid=1000 cred_gid=1000 settypeid=ctl')" 0 "every SPAWN line records cred_uid=1000 cred_gid=1000 settypeid=ctl"
echo "        known limit F-C5 (R103 #5, no change): every SPAWN line still reads euid=-1 ($(lines "$FINAL" | grep -E '^SPAWN ' | grep -o 'euid_open_errno=[0-9]*' | sort -u | tr '\n' ' ')); simd's witness is the evidence"
echo "        recorded for the Codex round (R104 #3): lab_test ranks INCONCLUSIVE above FAIL in a row's result: $(grep -c 'enum lj_verdict { LJ_PASS = 0, LJ_FAIL = 1, LJ_INC = 2 };' target/include/lab_judge.h) enum line, lj_worsen keeps the highest"

echo; echo "## A4: the lab mutants, each built from a clean copy, each caught by its named row"
for m in "m22 $M22" "m23 $M23" "m24 $M24" "m22 $M22B"; do set -- $m
  expect "$(sed -n 's/^status=//p' "$R/$2/result.txt")/$(manifest "$2" mutant)/$(manifest "$2" git_modified_tracked_files)" "COMPLETE/$1/0" "$2: COMPLETE, built as $1, clean tree"
  echo "        $2: $(tests_line "$2" | cut -c7-)   not PASS: $(nonpass "$2")   simd $(bin16 "$2" simd) runner $(bin16 "$2" runner)"
done
expect "$(nonpass "$M22")" "C9:FAIL " "m22: C9 FAIL, no other row not PASS"
expect "$(tests_line "$M23")" "TESTS total=15 pass=3 fail=1 inconclusive=11" "m23 (the controller keeps root): 3 PASS, 1 FAIL (I2), 11 INCONCLUSIVE, never a false PASS"
expect "$(nonpass "$M24")" "I2:FAIL " "m24 (group-only cleanup): I2 FAIL, no other row not PASS"
expect "$(nonpass "$M22B")" "C9:FAIL I1:FAIL " "the R103 m22 (not re-run, R104 #2): C9 FAIL, its purpose; I1 FAIL from the old stat expectation, as in its green, the R103 lab run"
expect "$(lines "$M22B" | grep -E '^TEST I1 ' | grep -oE '[a-z0-9_]+_not_[A-Za-z]+' | tr '\n' ' ')" "stat_log_not_refused " "the R103 m22's I1 FAIL is stat_log_not_refused only (the expectation R104 #1 replaced)"
c9b=$(lines "$M22B" | grep -E '^TEST C9 ')
expect "$(echo "$c9b" | grep -cE ' f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved controller=[a-z:0-9]+ runner_section_sha256=[0-9a-f]{64} trace_sha256=[0-9a-f]{64}$')" 1 "F-C2 fixed: the R103 m22's C9 FAIL line names the cause and carries runner_section_sha256 and trace_sha256"
expect "$(grep -c '_(after the stop)_' $E/mutation.md)" 0 "R103 #6: mutation.md has no unfilled run cell"
for x in "$M22" "$M23" "$M24" "$M22B"; do
  expect "$(grep -F "\`$x\`" $E/mutation.md | grep -cF "\`$(bin16 "$x" simd)\`... | \`$(bin16 "$x" runner)\`...")" 1 "mutation.md's row for $x has its run's simd and runner hashes"
done

echo; echo "## A5: the lab fixes, each with its test or its recorded QNX result"
for t in test_b_t03a_01_a6_lost_reply_needs_a_dead_writer test_b_t03a_02_runner_pid_args_and_repeated_keys \
         test_b_t03a_02_runner_sha_required_on_new_runs_except_legacy test_b_t03a_02_runner_section_is_bound_by_a_hash; do
  expect "$(grep -c "def $t" tests/host/test_a6_lab.py)" 1 "tests/host/test_a6_lab.py has $t (B-T03a-01 / B-T03a-02 / repeated keys)"
done
for t in test_stalls_past_the_64_cap_are_counted_not_malformed test_l2_notes_one_late_write_and_a_count_without_overflowing \
         test_log_rule_applies_in_c1_c4_c5; do
  expect "$(grep -c "def $t" tests/host/test_lab_judge.py)" 1 "tests/host/test_lab_judge.py has $t (F-1 / F-2 / F-3)"
done
expect "$(grep -c 'TMPDIR:-/tmp' docs/evidence/T-03a/acceptance-checks.sh)" 1 "R57a: T-03a's script makes its own scratch folder (this script ran with TMPDIR='${TMPDIR:-unset}')"
expect "$(grep -c '#if defined(__QNX__)' target/include/sim_motor.h)" 1 "sim_motor.h guards on __QNX__"
expect "$(echo "$ip" | grep -c '^stat_log rc=0 errno=0$')/$(echo "$ip" | grep -c '^stat_ctl rc=-1 errno=1$')" 1/1 "the stat question's QNX result (controller's user and type): stat(/dev/sim/log) works, stat(/dev/sim/ctl) EPERM; judged in I1 by design (R104 #1)"
for c in "lab-policy.txt lines 18-19" "line 83" "lines 89-91" "lines 105-114"; do
  expect "$(grep -c "$c" target/include/lab_judge.h | awk '$1 > 0 {print "cited"}')/$(tr -d '`' < $E/isolation.md | grep -c "$c" | awk '$1 > 0 {print "cited"}')" cited/cited "R104 #1: lab_judge.h and isolation.md cite '$c'"
done
expect "$(sed -n 83p target/secpol/lab-policy.txt)/$(sed -n 89p target/secpol/lab-policy.txt)/$(grep -c '^class ' target/secpol/lab-policy.txt)" "    /dev/sim/log/allow default default:sim_ctl {/2" "the cited lines: 83 is /dev/sim/log in simd's attach list, 89 grants sim_ctl to default, two classes only (tests/host/test_t03b_r104.py checks all of them)"

echo; echo "## A6: checker-v2 (frozen); the gate from outside the tree; the final lab run judged against the baseline's cells"
for f in m3-redgreen.txt r101-redgreen.txt; do
  expect "$(tail -n 2 "$E/$f" | head -1 | grep -cE ' 0 CHECK FAIL$')" 1 "$f: 'N CHECK PASS, 0 CHECK FAIL'"
done
expect "$(grep -c '^CHECK FAIL' $E/r103-redgreen.txt)/$(grep -c '^CHECK PASS' $E/r103-redgreen.txt)" "0/33" "r103-redgreen.txt: 33 CHECK PASS, 0 CHECK FAIL"
expect "$(grep -c '^CHECK FAIL' $E/r104-redgreen.txt)/$(grep -c '^CHECK PASS' $E/r104-redgreen.txt)/$(tail -n 2 $E/r104-redgreen.txt | head -1)" "0/15/r104 red/green: every CHECK passed" "r104-redgreen.txt: the R104 tests red on 2d3b54a, green on 7495fb3 (15 CHECK PASS)"
expect "$(grep -c 'checker-v2 mutants: 25, caught 25, not caught 0' $E/mutants-v2-r101.txt)" 1 "the 25 checker-v2 mutants: all caught (mutants-v2-r101.txt)"
D=$(mktemp -d "$TMP/gate.XXXXXX"); git show 4552fdc:host/baseline_gate.py > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit 4552fdc --previous 52c59b5:tests/baseline/verdicts.json \
    --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json > "$TMP/gate.txt" 2>&1; grc=$?
cut -c1-200 "$TMP/gate.txt" | grep -v 'guarded file'
expect "$grc" 0 "the baseline gate (a copy from 4552fdc, run from outside the tree) exits 0"
expect "$(tail -n 1 "$TMP/gate.txt")" "baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)" "the gate's last line is PASS"
expect "$(grep -c 'previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal' "$TMP/gate.txt")/$(grep -c '8 of 8 cells equal' "$TMP/gate.txt")" 1/1 "T-03a's 32 of 32 and T-05's 8 of 8 cells equal under checker-v2"
cf=$(python3 -I $E/close_compare.py "$R/$FINAL"); echo "$cf" | grep -E '^  [CI][0-9] |^cells compared'
expect "$(echo "$cf" | grep -c '^cells compared: 55, equal: 55, differing: 0$')" 1 "checker-v2 on the final lab run equals the owner's baseline in 55 of 55 cells"
c0=$(python3 -I $E/close_compare.py "$R/$ENF"); echo "$c0" | tail -n 2 | head -1
expect "$(echo "$c0" | grep -c '^cells compared: 55, equal: 55, differing: 0$')" 1 "control: checker-v2 on the baseline's own run equals it in 55 of 55 cells"
c3=$(python3 -I $E/close_compare.py "$R/$LAB3"); echo "$c3" | tail -n 2 | head -1
expect "$(echo "$c3" | grep -c '^cells compared: 55, equal: 0, differing: 55$')" 1 "history, F-R103-1: the R103 lab run's 55 cells were all INCONCLUSIVE (its run gate refused it)"
k5=$(python3 -I -c "
import sys; sys.path.insert(0, 'tests/host')
import test_checker_recorded_t03b as t
g = t.k5_of('$FINAL'); f = g['facts']
print(g['verdict'], f['refusals'], f['refusals_no_writer'], f['refusals_writer_held'], f['controller_uid'], f['controller_type'])")
expect "$k5" "PASS 32 16 16 1000 default__ctl" "K5's facts on the final run's C9: PASS, 32 = 16 + 16 refusals, controller uid 1000 default__ctl"

echo; echo "## A7: no regression"
expect "$(tests_line "$SIM2")" "TESTS total=21 pass=21 fail=0 inconclusive=0" "make sim: 21/21 PASS (the final close sim run, R104 #2)"
expect "$(lines "$SIM2" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "sim DONE rc=0"
for t in C1 C2 C3 C4 C5 C6 C7 C8 L1 L2 L3 D1; do
  [ "$(verdict "$FINAL" "$t")" = PASS ] || { echo "CHECK FAIL  T-03a row $t is not PASS in the final lab run"; bad=1; }
done
echo "        the T-03a rows C1-C8, L1-L3, D1: PASS in the final lab run (A1 above); their 32 cells equal the owner's T-03a baseline (the gate's --previous)"
ht=$(make host-test 2>&1 | tail -n 1); echo "\$ make host-test   ->   $ht"
expect "$(echo "$ht" | grep -cE '^host-test: PASS \([0-9]+ tests, 0 skipped\)$')" 1 "make host-test PASS"
ht2=$(make hero-test 2>&1 | tail -n 1); echo "\$ make hero-test   ->   $ht2"
expect "$(echo "$ht2" | grep -cE '^hero-test: PASS \([0-9]+ tests, 0 skipped\)$')" 1 "make hero-test PASS"

echo; echo "## A8: the report and the wording rules (CONTEXT section 4; CLAUDE.md honesty rules)"
rp=$E/report.md
expect "$([ -s $rp ] && echo present)" present "report.md present"
for h in "Acceptance:" "Tests:" "Tool versions and exact command lines:" "Hashes:" "Commit:" "Model / effort used" \
         "Assumptions every verdict depends on:" "UNVERIFIED" "Deviations from the card" "Mistakes this round:" \
         "Lessons for CLAUDE.md" "The owner's first step:" "What isolation does not cover" "F-R103-1" "INCONCLUSIVE above FAIL" \
         "$FINAL" "$SIM2"; do
  expect "$(grep -c -- "$h" $rp | awk '$1 > 0 {print "has"}')" has "report.md has '$h'"
done
expect "$(grep -ciwE 'proven|guaranteed|certified|real-time|safe|secure' $rp)" 0 "report.md: none of proven, guaranteed, certified, real-time, safe, secure"
expect "$(grep -cE '(^|[^A-Za-z])(verified|proves|proof)([^A-Za-z]|$)' $rp)" 0 "report.md: no 'verified', 'proves' or 'proof' (UNVERIFIED is the only form)"
expect "$(grep -c 'in emulation' $rp | awk '$1 > 0 {print "has"}')" has "report.md states results 'in emulation, under these assumptions'"

echo
echo "## The acceptance reading (the builder's; the lead rules)"
echo "A1 PASS    final lab run $FINAL: C1-C9, I1, I2, L1-L3, D1 15/15 PASS, COMPLETE, a6 PASS (acceptance)."
echo "A2 PASS    C9: EPERM in both windows (16 + 16), 32 DENIED lines written by simd, no WRITER open by the unapproved type."
echo "A3 PASS    I1: the six R86 refusals each with isolation.md's errno (signal_simd at simd's pid: EPERM); I2: no process of the controller's user left (escaped_gone=1, user_gone=1)."
echo "A4 PASS    m22 C9, m24 I2, m23 fail-closed (I1 INCONCLUSIVE, I2 FAIL: the deviation from 'I1 FAIL'); F-C2 fixed in the R103 m22."
echo "A5 PASS    every item closed with its test or its recorded QNX result; the stat question: log works, ctl EPERM, judged by design with the policy lines cited."
echo "A6 PASS    checker-v2: red on v1 then green, 25/25 mutants, the gate from outside the tree PASS; the final lab run equals the owner's baseline in 55 of 55 cells."
echo "A7 PASS    make sim 21/21 (final sim run); host-test and hero-test PASS; the T-03a rows PASS and their cells unchanged."
echo "A8 see report.md"
echo
if [ "$bad" = 0 ]; then echo "acceptance-checks: every check gave the result this script expects"; else echo "acceptance-checks: FAIL (a check did not give its expected result)"; fi
exit "$bad"
