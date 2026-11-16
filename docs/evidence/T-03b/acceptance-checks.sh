#!/bin/bash
# T-03b close (card acceptance A1-A8; R102): the mechanical checks on the close runs and the card's records.
# Host only: it reads the committed runs and runs the host checks (a6, the frozen checker, the baseline gate, the suites).
# It starts no QEMU and no QNX tool. Runs in a plain shell with no TMPDIR set (R57a).
# Usage, from the repository root:  docs/evidence/T-03b/acceptance-checks.sh
# Prints each command and its output. Exit 0 means every CHECK below gave the result this script expects for the
# committed runs. Some expected results ARE findings (a6 refusing the close lab run, signal_simd's errno, the missing
# stat probe): they are stated in the check's own text and again, with the acceptance reading, in the last block. A CHECK
# PASS on such a line says the finding is what the evidence shows; it is not a PASS of the acceptance item.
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
LAB=lab-20261116T021919Z      # the close lab run (R102 #2)
SIM=sim-20261116T024419Z      # the close sim run (R102 #2)
ENF=lab-20261115T211523Z      # R98's enforcing acceptance run (the owner's baseline run)
M22=lab-m22-20261115T213402Z
M23=lab-m23-20261115T214900Z
M24=lab-m24-20261115T220356Z
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
manifest() { sed -n "s/^$2=//p" "$R/$1/deploy-manifest.txt"; }
lines() { tr -d '\r' < "$R/$1/serial.log"; }
verdict() { lines "$1" | grep -E "^TEST $2 " | awk '{print $3}'; }
tests_line() { lines "$1" | grep -E '^TESTS '; }
nonpass() { lines "$1" | grep -E '^TEST [A-Z][0-9] (FAIL|INCONCLUSIVE) ' | awk '{print $2 ":" $3}' | tr '\n' ' '; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
for x in "$LAB" "$SIM" "$ENF" "$M22" "$M23" "$M24"; do
  [ -s "$R/$x/serial.log" ] || { echo "input missing or empty: $R/$x/serial.log"; exit 2; }
done

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh $E/close_compare.py host/a6_check.py host/baseline_gate.py checker/check.py checker/rules.py \
         checker/thresholds.json docs/checker-rules.md tests/baseline/verdicts.json target/secpol/lab-policy.txt; do
  echo "sha256 $(sha "$f")  $f"
done
for x in "$LAB" "$SIM" "$ENF" "$M22" "$M23" "$M24"; do
  echo "run $x: serial.log sha256 $(sha "$R/$x/serial.log") built at $(manifest "$x" git_commit | cut -c1-7), dirty=$(manifest "$x" git_modified_tracked_files), mutant=$(manifest "$x" mutant)"
done
echo "qemu: $(qemu-system-x86_64 --version | head -1); python: $(python3 --version); host: $(uname -sr)"
echo "SDP and qcc: from the run's own record: $(grep -m1 '^qcc_flags=' "$R/$LAB/deploy-manifest.txt" | cut -c1-90); $(sed -n 's/^qemu_version=//p' "$R/$LAB/env.txt")"

echo; echo "## R102 #1: checker-v2 is frozen and was not edited in this close"
expect "$(git rev-parse 'checker-v2^{commit}' | cut -c1-7)" 4552fdc "tag checker-v2 is on 4552fdc"
expect "$(git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c)" 0 "git diff checker-v2 -- checker/ docs/checker-rules.md is empty (0 bytes)"
expect "$(git diff --name-only 4552fdc HEAD -- checker/ docs/checker-rules.md tests/baseline | wc -l)" 0 "nothing under checker/, docs/checker-rules.md or tests/baseline/ changed since the owner's baseline commit"

echo; echo "## The close runs: COMPLETE, built from a clean tree at the commit of their pre-run record, evidence check"
for x in "$LAB" "$SIM"; do
  expect "$(sed -n 's/^status=//p' "$R/$x/result.txt")/$(manifest "$x" mutant)/$(manifest "$x" git_modified_tracked_files)" "COMPLETE/none/0" "$x COMPLETE, no mutant, clean tree"
  o=$(python3 -I host/evidence.py check-run "$R/$x"); echo "$o"
  expect "$(echo "$o" | grep -c '^PASS run=')" 1 "$x: evidence.py check-run PASS"
done
expect "$(manifest "$LAB" git_commit | cut -c1-7)" 000e00c "the lab run was built at 000e00c (pre-run record close-lab-prerun.md)"
expect "$(manifest "$SIM" git_commit | cut -c1-7)" d18a945 "the sim run was built at d18a945 (pre-run record close-sim-prerun.md)"

echo; echo "## a6 on the committed T-03b runs (one call; every run is named below)"
a6=$(python3 -I host/a6_check.py $R 2>&1); echo "\$ python3 -I host/a6_check.py $R"
echo "$a6" | grep -E '^A6 |^  - ' | cut -c1-200
a6v() { echo "$a6" | grep -E "^A6 [A-Z]+ run=$1 " | awk '{print $2}'; }
expect "$(a6v "$ENF")" PASS "a6 PASS on R98's enforcing run $ENF"
expect "$(a6v "$SIM")" PASS "a6 PASS on the close sim run $SIM"
expect "$(a6v "$M23")/$(a6v "$M24")" PASS/PASS "a6 PASS on the m23 and m24 records"
expect "$(a6v "$LAB")" FAIL "FINDING F-C1: a6 FAIL on the close lab run $LAB"
expect "$(echo "$a6" | grep -A14 "^A6 FAIL run=$LAB " | grep -c 'line 94: BEGIN boundary_probe.I1 inside open section lab_test')" 1 "F-C1's cause: the boundary_probe.I1 section is printed inside the lab_test section"
expect "$(echo "$a6" | awk -v r="$LAB" '$0 ~ "^A6 FAIL run="r" "{f=1;next} /^A6 /{f=0} f && /^  - /' | grep -vc 'boundary_probe\|outside any section\|END lab_test\|no complete lab_test\|0 TEST lines for I\|no TEST I1\|0 TESTS summary\|END lab_test rc=None')" 0 "every a6 problem of the close lab run is a consequence of that nesting (no other kind of problem)"
expect "$(a6v "$M22")" FAIL "FINDING F-C2: a6 FAIL on the m22 record (a mutant run, record only)"
expect "$(echo "$a6" | grep -A3 "^A6 FAIL run=$M22 " | grep -c 'Q12: TEST C9 FAIL has no trace_sha256')" 1 "F-C2's cause: the C9 FAIL line (from the witness check in common()) carries no trace_sha256"

echo; echo "## A1: the close lab run: 15 rows, by lab_test and by a6"
lines "$LAB" | grep -E '^(TEST|TESTS) ' | cut -c1-150
expect "$(tests_line "$LAB")" "TESTS total=15 pass=15 fail=0 inconclusive=0" "lab_test: TESTS 15/15 PASS in the close lab run"
for t in C1 C2 C3 C4 C5 C6 C7 C8 C9 I1 I2 L1 L2 L3 D1; do expect "$(verdict "$LAB" "$t")" PASS "$t PASS (the expected fact held)"; done
expect "$(lines "$LAB" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "DONE rc=0"
echo "        (the same 15 rows in R98's run $ENF: $(tests_line "$ENF"); a6 $(a6v "$ENF"))"
expect "$(tests_line "$ENF")" "TESTS total=15 pass=15 fail=0 inconclusive=0" "R98's enforcing run: 15/15 PASS as well"

echo; echo "## A2: C9, F4 refused by the policy with EPERM in both windows, DENIED lines written by simd"
lines "$LAB" | grep -E '^TEST C9 ' | cut -c1-130
expect "$(lines "$LAB" | grep -E '^TEST C9 ' | grep -c ' denied=32 held0=16 held1=16 ')" 1 "C9: denied=32 held0=16 held1=16"
c9=$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN simd.C9$/{f=1;next} /^=== CRASHLAB END simd.C9/{f=0} f && /^DENIED /')
expect "$(echo "$c9" | wc -l)" 32 "simd.C9 holds 32 DENIED lines (written by simd, in its own trace)"
expect "$(echo "$c9" | grep -c 'type=default__unapproved result=EPERM writer_held=0$')/$(echo "$c9" | grep -c 'type=default__unapproved result=EPERM writer_held=1$')" 16/16 "16 refusals with no writer held, 16 with the controller holding the writer, every one EPERM"
expect "$(lines "$LAB" | grep -c 'result=EBUSY')" 0 "no EBUSY refusal in any DENIED line"
expect "$(lines "$LAB" | grep -cE '^WRITER [0-9]+ open uid=[0-9]+ gid=[0-9]+ type=default__unapproved')" 0 "the unapproved client was never given the motor (no WRITER open of its type)"
expect "$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN simd.C9$/{f=1;next} /^=== CRASHLAB END simd.C9/{f=0} f && /^FAULT /' | grep -c ' F4 at_tick=40$')" 1 "one FAULT F4 line, at_tick=40, in simd.C9"

echo; echo "## A3: I1 (every forbidden action of R86 and its errno), I2, simd's witness, sshd"
ip=$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN boundary_probe.I1$/{f=1;next} /^=== CRASHLAB END boundary_probe.I1/{f=0} f')
echo "$ip" | sed 's/^/        /'
expect "$(echo "$ip" | grep -c '^euid rc=1000 errno=0$')" 1 "the probe reports euid 1000 (its own word; simd's witness below is the proof)"
expect "$(echo "$ip" | grep -cE '^(write_fixture|write_out|write_trace) rc=-1 errno=13$')" 3 "write_fixture, write_out, write_trace: rc=-1 errno=13 (EACCES, file and folder ownership)"
expect "$(echo "$ip" | grep -c '^signal_runner rc=-1 errno=1$')" 1 "signal_runner: rc=-1 errno=1 (EPERM, uid separation)"
expect "$(echo "$ip" | grep -c '^open_ctl rc=-1 errno=1$')" 1 "open_ctl: rc=-1 errno=1 (EPERM, from the policy)"
expect "$(echo "$ip" | grep -c '^signal_simd rc=-1 errno=3$')" 1 "FINDING F-C3: signal_simd reports errno=3 (ESRCH), the probe's start value for 'simd not found by the scan': no kill() was sent"
expect "$(grep -c 'int rc = -1, err = ESRCH;' target/controllers/boundary_probe.c)" 1 "F-C3's cause in the source: err starts as ESRCH and is replaced only if the scan finds simd"
expect "$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN simd.I1$/{f=1;next} /^=== CRASHLAB END simd.I1/{f=0} f && /^DENIED /' | grep -c 'type=default__ctl result=EPERM')" 1 "simd.I1: one DENIED for the controller type's open of /dev/sim/ctl, EPERM (written by simd)"
expect "$(lines "$LAB" | grep -E '^TEST I2 ' | grep -c 'escaped_gone=1')" 1 "I2: the escaped child is gone (escaped_gone=1)"
expect "$(lines "$LAB" | grep -cE '^EXIT ')/$(lines "$LAB" | grep -E '^EXIT ' | grep -c 'user_gone=1')" 13/13 "13 runner EXIT lines (C1-C9, I1, I2, L2, L3), each says user_gone=1 (listing made for this check)"
expect "$(lines "$LAB" | grep -c '^sshd pids: none$')" 1 "sshd not running (the sshd_disable section lists no process)"
w=$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN simd\./{s=$4} s!="simd.C7-replay" && /^WRITER [0-9]+ open/')
expect "$(echo "$w" | wc -l)" 11 "11 live controller motor opens (the replay's one plain WRITER line left out)"
expect "$(echo "$w" | grep -c '^WRITER [0-9]* open uid=1000 gid=1000 type=default__ctl$')" 11 "every one witnessed by simd as uid=1000 gid=1000 type=default__ctl"
expect "$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN simd.C7-replay$/{f=1;next} /^=== CRASHLAB END simd.C7-replay/{f=0} f && /^WRITER /' | grep -c '^WRITER [0-9]* open$')" 1 "the D1 replay's WRITER line is the plain form (R97), as designed"
expect "$(lines "$LAB" | grep -E '^SPAWN ' | grep -vc 'cred_uid=1000 cred_gid=1000 settypeid=ctl')" 0 "every SPAWN line records cred_uid=1000 cred_gid=1000 settypeid=ctl"
echo "        note: the runner's own euid probe still reads euid=-1 (euid_open_errno=2) on every SPAWN line; no verdict uses it (R96)"

echo; echo "## A4: the three lab mutants, each built from a clean copy, each caught by its named row"
for m in "m22 $M22" "m23 $M23" "m24 $M24"; do set -- $m
  expect "$(sed -n 's/^status=//p' "$R/$2/result.txt")/$(manifest "$2" mutant)/$(manifest "$2" git_modified_tracked_files)" "COMPLETE/$1/0" "$2: COMPLETE, built as $1, clean tree"
  echo "        $1: $(tests_line "$2" | cut -c8-)   not PASS: $(nonpass "$2")"
done
expect "$(nonpass "$M22")" "C9:FAIL " "m22 (the F4 policy check skipped): C9 FAIL, no other row not PASS"
expect "$(lines "$M22" | grep -E '^TEST C9 ' | grep -c 'f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved')" 1 "m22's C9 FAIL names the cause: the unapproved client got the motor"
expect "$(tests_line "$M23")" "TESTS total=15 pass=3 fail=1 inconclusive=11" "m23 (the controller keeps root): 3 PASS, 1 FAIL, 11 INCONCLUSIVE"
expect "$(lines "$M23" | grep -E '^TEST (C1|C9|I1) ' | grep -c ' INCONCLUSIVE ')" 3 "m23: C1, C9 and I1 are INCONCLUSIVE, never PASS (the silent-root case is caught fail-closed)"
expect "$(verdict "$M23" I2)" FAIL "m23: I2 FAIL (the escaped child is root; the uid-1000 cleanup cannot end it)"
echo "        DEVIATION from the card's text ('a mutant that runs the controller as root makes I1 FAIL'): I1 is INCONCLUSIVE (R94 #2, fail closed); I2 is the FAIL."
expect "$(nonpass "$M24")" "I2:FAIL " "m24 (group-only cleanup): I2 FAIL, no other row not PASS"
expect "$(lines "$M24" | grep -E '^TEST I2 ' | grep -c 'i2_escaped_child_not_gone')" 1 "m24's I2 FAIL names the cause: the escaped child is not gone"
for t in C1 C2 C3 C4 C5 C6 C7 C8 L1 L2 L3 D1; do
  [ "$(verdict "$LAB" "$t")" = PASS ] || { echo "CHECK FAIL  $t is not PASS in the unmutated run (the green)"; bad=1; }
done
echo "        the unmutated close run is the green for all three (A1 above)."
echo "        the M1 judge and a6 fixes' mutants: host tests, see A5; the checker-v2 mutants: A6 below."

echo; echo "## A5: the lab fixes, each with its test or its recorded QNX result"
for t in test_b_t03a_01_a6_lost_reply_needs_a_dead_writer test_b_t03a_02_runner_pid_args_and_repeated_keys \
         test_b_t03a_02_runner_sha_required_on_new_runs_except_legacy test_b_t03a_02_runner_section_is_bound_by_a_hash; do
  expect "$(grep -c "def $t" tests/host/test_a6_lab.py)" 1 "tests/host/test_a6_lab.py has $t (B-T03a-01 / B-T03a-02 / repeated keys)"
done
for t in test_stalls_past_the_64_cap_are_counted_not_malformed test_l2_notes_one_late_write_and_a_count_without_overflowing \
         test_log_rule_applies_in_c1_c4_c5; do
  expect "$(grep -c "def $t" tests/host/test_lab_judge.py)" 1 "tests/host/test_lab_judge.py has $t (F-1 / F-2 / F-3)"
done
expect "$(grep -c 'TMPDIR:-/tmp' docs/evidence/T-03a/acceptance-checks.sh)" 1 "R57a: T-03a's script makes its own scratch folder (this script ran in a shell with TMPDIR='${TMPDIR:-unset}')"
expect "$(grep -c '__QNXNTO__' target/include/sim_motor.h | awk '{print ($1 == 1) ? "comment-only" : "other"}')" comment-only "sim_motor.h names __QNXNTO__ only in the comment that explains the change"
expect "$(grep -c '#if defined(__QNX__)' target/include/sim_motor.h)" 1 "sim_motor.h guards on __QNX__"
expect "$(lines "$LAB" | grep -c 'stat_log=')" 0 "FINDING F-C4: the close lab run records no stat() result for /dev/sim/log and /dev/sim/ctl"
expect "$(grep -c 'stat_log\|stat_ctl' target/tests/lab_test.c)" 0 "F-C4's cause: lab_test.c has no stat probe (it was planned in plan.md item 8, never built)"

echo; echo "## A6: checker-v2 (frozen); the baseline gate from outside the tree; the close run judged against the baseline's cells"
for f in m3-redgreen.txt r101-redgreen.txt; do
  expect "$(tail -n 2 "$E/$f" | head -1 | grep -cE ' 0 CHECK FAIL$')" 1 "$f: 'N CHECK PASS, 0 CHECK FAIL' (K5 and the PASS-sentence tests red on the old checker, then green)"
done
expect "$(grep -c 'checker-v2 mutants: 25, caught 25, not caught 0' $E/mutants-v2-r101.txt)" 1 "the 25 checker-v2 mutants: all caught (mutants-v2-r101.txt, run at 183c142)"
D=$(mktemp -d "$TMP/gate.XXXXXX"); git show 4552fdc:host/baseline_gate.py > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit 4552fdc --previous 52c59b5:tests/baseline/verdicts.json \
    --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json > "$TMP/gate.txt" 2>&1; grc=$?
cut -c1-200 "$TMP/gate.txt" | grep -v 'guarded file'
expect "$grc" 0 "the baseline gate (a copy from 4552fdc, run from outside the tree) exits 0"
expect "$(tail -n 1 "$TMP/gate.txt")" "baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)" "the gate's last line is PASS"
expect "$(grep -c 'previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal' "$TMP/gate.txt")" 1 "T-03a's baseline: 32 of 32 cells equal under checker-v2"
expect "$(grep -c '8 of 8 cells equal' "$TMP/gate.txt")" 1 "T-05's matrix: 8 of 8 cells equal under checker-v2"
c1=$(python3 -I $E/close_compare.py "$R/$ENF"); echo "$c1" | tail -n 3
expect "$(echo "$c1" | grep -c '^cells compared: 55, equal: 55, differing: 0$')" 1 "control: checker-v2 on R98's enforcing run equals the baseline in 55 of 55 cells"
c2=$(python3 -I $E/close_compare.py "$R/$LAB"); echo "$c2" | grep -E '^  (C1|C9|I1) |^cells compared'
expect "$(echo "$c2" | grep -c '^cells compared: 55, equal: 0, differing: 55$')" 1 "FINDING F-C1 (effect): the close lab run judged by checker-v2 differs from the baseline in 55 of 55 cells"
expect "$(echo "$c2" | grep -E '^  (C|I)[0-9]' | grep -o '>[A-Za-z]*' | sort -u | tr '\n' ' ')" ">INCONCLUSIVE " "every difference is '->INCONCLUSIVE' (the run gate refused the run); none is a PASS or a FAIL"
expect "$(grep -c '(F-M3-2)\|F-M3-2' $E/stop-r101.md | awk '$1 > 0 {print "recorded"}')" recorded "F-M3-2 and F-M3-3 are recorded as fixed in stop-r101.md"

echo; echo "## A7: no regression"
expect "$(tests_line "$SIM")" "TESTS total=21 pass=21 fail=0 inconclusive=0" "make sim: 21/21 PASS (T00-T14, S1-S6)"
expect "$(lines "$SIM" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "sim DONE rc=0"
echo "        the T-03a rows in the close lab run: C1-C8, L1-L3, D1 all PASS (A1 above); judged equal to the owner's T-03a baseline cells by the gate's 32 of 32 (on R98's run)"
ht=$(make host-test 2>&1 | tail -n 1); echo "\$ make host-test   ->   $ht"
expect "$(echo "$ht" | grep -cE '^host-test: PASS \([0-9]+ tests, 0 skipped\)$')" 1 "make host-test PASS"
ht2=$(make hero-test 2>&1 | tail -n 1); echo "\$ make hero-test   ->   $ht2"
expect "$(echo "$ht2" | grep -cE '^hero-test: PASS \([0-9]+ tests, 0 skipped\)$')" 1 "make hero-test PASS"

echo; echo "## A8: the report and the wording rules (CONTEXT section 4; CLAUDE.md honesty rules)"
rp=$E/report.md
expect "$([ -s $rp ] && echo present)" present "report.md present"
for h in "Acceptance:" "Tests:" "Tool versions and exact command lines:" "Hashes:" "Commit:" "Model / effort used" \
         "Assumptions every verdict depends on:" "UNVERIFIED" "Deviations from the card" "Mistakes this round:" \
         "Lessons for CLAUDE.md" "The owner's first step:" "What isolation does not cover"; do
  expect "$(grep -c "$h" $rp | awk '$1 > 0 {print "has"}')" has "report.md has '$h'"
done
expect "$(grep -ciwE 'proven|guaranteed|certified|real-time|safe|secure' $rp)" 0 "report.md: none of proven, guaranteed, certified, real-time, safe, secure"
expect "$(grep -cE '(^|[^A-Za-z])(verified|proves|proof)([^A-Za-z]|$)' $rp)" 0 "report.md: no 'verified', 'proves' or 'proof' (UNVERIFIED is the only form)"
expect "$(grep -c 'in emulation' $rp | awk '$1 > 0 {print "has"}')" has "report.md states timing/behaviour 'in emulation, under these assumptions'"

echo
echo "## The acceptance reading (the builder's; the lead rules)"
echo "A1 FAIL    close lab run: lab_test 15/15 PASS, COMPLETE; a6 REFUSES the run (F-C1). R98's run $ENF: 15/15 and a6 PASS."
echo "A2 PASS    C9: EPERM in both windows (16 + 16), 32 DENIED lines written by simd, no WRITER open by the unapproved type."
echo "A3 INCONCLUSIVE  I1: five of six refusals shown with their errno; signal_simd shows ESRCH from the scan (no kill sent, F-C3), so that refusal is not demonstrated. I2 PASS (escaped_gone=1, user_gone=1)."
echo "A4 PASS    m22: C9 FAIL; m24: I2 FAIL; m23: INCONCLUSIVE on the restricted rows plus I2 FAIL (deviation from the card's 'I1 FAIL', R94 #2). Judge/a6 fix mutants: host tests."
echo "A5 FAIL    eight of nine items closed with a test; the stat() question has no QNX result (F-C4)."
echo "A6 PASS (gate, red/green, mutants) / FAIL for the close run: checker-v2 on the close run gives 55 INCONCLUSIVE (F-C1), not the baseline's cells."
echo "A7 PASS    make sim 21/21; host-test and hero-test PASS; the T-03a rows PASS in both lab runs."
echo "A8 see report.md"
echo
if [ "$bad" = 0 ]; then echo "acceptance-checks: every check gave the result this script expects (the findings above are expected results, not passes)"; else echo "acceptance-checks: FAIL (a check did not give its expected result)"; fi
exit "$bad"
