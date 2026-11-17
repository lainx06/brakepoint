#!/bin/bash
# T-03c (card acceptance A1-A7): the mechanical checks on the card's committed runs and records, after the owner's
# baseline (61385e5) and tag checker-v3. Host only: it reads the committed runs and runs the host checks (a6, checker-v3,
# the baseline gate, the suites). It starts no QEMU and no QNX tool. Plain shell: it names no TMPDIR (its scratch
# folder comes from a bare `mktemp -d`, deleted at the end).
# Usage, from the repository root:  docs/evidence/T-03c/acceptance-checks.sh
# Prints each command and its output. Exit 0 means every CHECK gave the result this script expects. Runs are named by
# id, never found by counting folders (the T-03a lesson). The stopped first lab run is checked as history: its a6
# refusal is an expected result there, named as such.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"
TMP=$(mktemp -d) || exit 2
trap 'rm -rf -- "${TMP:?}"' EXIT
REPO=$(pwd -P)
E=docs/evidence/T-03c
R=$E/runs
LAB=lab-20261116T222413Z      # R131 #3 run 1 of 5, make lab (pre-run record lab2-prerun.md); the baseline's run
SIM=sim-20261116T224747Z      # run 2 of 5, make sim (sim-prerun.md)
M22=lab-m22-20261116T230230Z  # run 3 of 5 (m22-prerun.md)
M23=lab-m23-20261116T232547Z  # run 4 of 5 (m23-prerun.md)
M24=lab-m24-20261116T234710Z  # run 5 of 5 (m24-prerun.md)
STOP=lab-20261116T212748Z     # history: the R129 run 1 that stopped on CLIENT access=? (stop-run1.md)
ALL="$LAB $SIM $M22 $M23 $M24 $STOP"
T05=8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json
RES=docs/evidence/T-05/runs/lab-20261114T043339Z/result.txt
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
manifest() { sed -n "s/^$2=//p" "$R/$1/deploy-manifest.txt"; }
lines() { tr -d '\r' < "$R/$1/serial.log"; }
verdict() { lines "$1" | grep -E "^TEST $2 " | awk '{print $3}'; }
tests_line() { lines "$1" | grep -E '^TESTS '; }
nonpass() { lines "$1" | grep -E '^TEST [A-Z][0-9] (FAIL|INCONCLUSIVE) ' | awk '{print $2 ":" $3}' | tr '\n' ' '; }
section() { lines "$1" | awk -v b="=== CRASHLAB BEGIN $2" -v e="=== CRASHLAB END $2 " '$0 == b {f=1; next} index($0, e) == 1 {f=0} f'; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
has() { grep -c -- "$2" "$1" | awk '$1 > 0 {print "has"}'; }
for x in $ALL; do
  [ -s "$R/$x/serial.log" ] || { echo "input missing or empty: $R/$x/serial.log"; exit 2; }
done

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh docs/evidence/T-03b/close_compare.py host/a6_check.py host/baseline_gate.py \
         checker/check.py checker/evidence_in.py checker/rules.py checker/report.py checker/thresholds.json \
         docs/checker-rules.md tests/baseline/verdicts.json target/include/lab_judge.h target/include/sim_core.h \
         target/include/sim_trace_read.h target/sim/simd.c target/runner/runner.c target/tests/lab_test.c \
         target/controllers/forking_controller.c target/secpol/lab-policy.txt; do
  echo "sha256 $(sha "$f")  $f"
done
for x in $ALL; do
  echo "run $x: serial.log sha256 $(sha "$R/$x/serial.log") built at $(manifest "$x" git_commit | cut -c1-7), dirty=$(manifest "$x" git_modified_tracked_files), mutant=$(manifest "$x" mutant)"
done
echo "qemu: $(qemu-system-x86_64 --version | head -1); python: $(python3 --version); host: $(uname -sr)"
echo "SDP and qcc, from the lab run's own record: $(sed -n 's/^sdp_version_tree=//p' "$R/$LAB/env.txt" | cut -c1-80); $(grep -m1 '^qcc_flags=' "$R/$LAB/deploy-manifest.txt" | cut -c1-90); gcc $(grep -m1 'gcc_ntox86_64.(default)' "$R/$LAB/env.txt" | tr -d ' \t' | cut -d, -f1)"

echo; echo "## The owner's step: the baseline and the tag checker-v3; nothing guarded changed since"
expect "$(git cat-file -t checker-v3)/$(git rev-parse 'checker-v3^{commit}' | cut -c1-7)" tag/61385e5 "checker-v3 is an annotated tag on 61385e5"
expect "$(git show --name-only --format= 61385e5)" tests/baseline/verdicts.json "61385e5 changes tests/baseline/verdicts.json only"
expect "$(cmp -s <(git show 61385e5:tests/baseline/verdicts.json) $E/proposed-baseline-r132.json && echo same)" same "the baseline is proposed-baseline-r132.json, byte for byte"
expect "$(git diff --name-only 61385e5 HEAD -- checker/ docs/checker-rules.md tests/baseline host/ target/include tests/host/sim_replay.c | wc -l)" 0 "nothing under checker/, host/, target/include, docs/checker-rules.md, tests/host/sim_replay.c or tests/baseline/ changed since 61385e5"
g=$(python3 -I -c "
import hashlib, json
b = json.load(open('tests/baseline/verdicts.json'))
bad = [f for f, h in sorted(b['guarded'].items()) if hashlib.sha256(open(f, 'rb').read()).hexdigest() != h]
print('%d %d %s %d' % (len(b['guarded']), len(bad), b['card'], len(b['rows'])))")
expect "$g" "18 0 T-03c 55" "the 18 baseline-guarded files hash as the baseline records (0 changed); its card is T-03c (R132); 55 cells"

echo; echo "## The runs: COMPLETE, built from a clean tree at their pre-run record's commit"
for x in "$LAB none 6fc3d7f" "$SIM none 1302f25" "$M22 m22 128dff7" "$M23 m23 e26cf40" "$M24 m24 c98e4c1" "$STOP none 98463ac"; do set -- $x
  expect "$(sed -n 's/^status=//p' "$R/$1/result.txt")/$(manifest "$1" mutant)/$(manifest "$1" git_modified_tracked_files)/$(manifest "$1" git_commit | cut -c1-7)" "COMPLETE/$2/0/$3" "$1: COMPLETE, mutant $2, clean tree, built at $3"
  o=$(python3 -I host/evidence.py check-run "$R/$1"); echo "        $o"
  expect "$(echo "$o" | grep -c '^PASS run=')" 1 "$1: evidence.py check-run PASS"
done
for x in "$LAB 6fc3d7f" "$SIM 1302f25" "$M22 128dff7" "$M23 e26cf40" "$M24 c98e4c1"; do set -- $x
  expect "$(git diff --name-only "$2^" "$2" | grep -vc "^$E/[a-z0-9]*-prerun.md$")" 0 "$1's build commit $2 adds only its pre-run record on top of the commit before it"
done

echo; echo "## a6 on the committed T-03c runs (one call; each run named below)"
a6=$(python3 -I host/a6_check.py $R 2>&1); echo "\$ python3 -I host/a6_check.py $R"
echo "$a6" | grep -E '^A6 |^  - ' | cut -c1-200
a6v() { echo "$a6" | grep -E "^A6 [A-Z]+ run=$1 " | awk '{print $2}'; }
a6p() { echo "$a6" | awk -v r="$1" '$0 ~ "^A6 [A-Z]+ run="r" " {f=1; next} /^A6 / {f=0} f && /^  - /'; }
expect "$(a6v "$LAB")/$(a6p "$LAB" | wc -l)" PASS/0 "a6 PASS on the lab run as an acceptance run, no problem"
expect "$(echo "$a6" | grep -A1 "^A6 PASS run=$LAB (acceptance)$" | tail -n 1 | grep -c '^  rule 9: replay driver ')" 1 "a6 replayed the lab run's simd sections (its rule 9 line)"
expect "$(a6v "$SIM")/$(a6p "$SIM" | wc -l)" PASS/0 "a6 PASS on the sim run as an acceptance run"
expect "$(a6v "$M22")/$(a6v "$M23")/$(a6v "$M24")" PASS/PASS/PASS "a6 PASS on the m22, m23 and m24 records (record only)"
expect "$(a6v "$STOP")/$(a6p "$STOP" | wc -l)/$(a6p "$STOP" | grep -c "CLIENT line 'CLIENT 4 device=log access=? ")" FAIL/4/1 "history: a6 refused the stopped run 1 (4 problems, the access=? CLIENT line among them; stop-run1.md)"

echo; echo "## A1: every ruling R113-R123 has a host test red before its fix and green after (red/green records)"
for x in "redgreen-m1.txt 86" "redgreen-m2.txt 75" "redgreen-r131.txt 23" "redgreen-r132.txt 17"; do set -- $x
  expect "$(grep -c '^CHECK PASS' $E/$1)/$(grep -c '^CHECK FAIL' $E/$1)/$(grep -v '^ *$' $E/$1 | tail -n 1 | grep -c 'red/green: every CHECK passed$')" "$2/0/1" "$1: $2 CHECK PASS, 0 CHECK FAIL, ends 'every CHECK passed'"
done
reds=$(sed -n 's/^CHECK PASS red, \(R[0-9]*\)[^,]*, .*/\1/p' $E/redgreen-m1.txt $E/redgreen-m2.txt | sort | uniq -c | awk '{print $2 ":" $1}' | tr '\n' ' ')
echo "        red tests per ruling (milestones 1 and 2): $reds"
for r in R113 R114 R115 R116 R117 R118 R119 R120 R121 R122 R123; do
  expect "$(echo "$reds" | grep -oE "(^| )$r:[1-9][0-9]*" | wc -l)" 1 "$r: at least one test red for its own reason, then green"
done
expect "$(grep -v '^ *$' $E/t03b-redgreen-recheck.txt | tail -n 1)" "T-03b red/green re-check: every record reproduced" "R128 #7: T-03b's red/green records reproduce with the fixed parser"

echo; echo "## A2: every new mutant caught; m22, m23 and m24 give their restated results"
for x in "mutants-m1.txt 22 evidence mutants m1: every mutant caught" "mutants-r131.txt 45 milestone 2 mutants: every mutant caught" \
         "evidence-mutants-run2.txt 18 evidence mutants run2: every mutant caught"; do set -- $x; f=$1; n=$2; shift 2
  expect "$(grep -c '^CHECK PASS' $E/$f)/$(grep -c '^CHECK FAIL' $E/$f)/$(grep -v '^ *$' $E/$f | tail -n 1)" "$n/0/T-03c $*" "$f: $n CHECK PASS, 0 CHECK FAIL, '$*'"
done
names=$(cat $E/mutants-m1.txt $E/mutants-r131.txt | grep -oE '^CHECK PASS M[0-9]+[a-z0-9-]*' | awk '{print $3}' | sort -u | tr '\n' ' ')
echo "        mutants: $names"
for r in 113 114 115 116 117 118; do
  expect "$(echo " $names" | grep -oE " M$r[a-z]* " | wc -l | awk '$1 > 0 {print "some"}')" some "R$r has at least one mutant, caught"
done
echo "        m22: $(tests_line "$M22")   not PASS: $(nonpass "$M22")"
expect "$(nonpass "$M22")" "C9:FAIL " "m22: C9 FAIL, no other row not PASS"
expect "$(lines "$M22" | grep -E '^TEST C9 ' | grep -cE ' f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved controller=signaled:9 runner_section_sha256=[0-9a-f]{64} trace_sha256=[0-9a-f]{64}$')" 1 "m22's C9 FAIL names the cause and carries both hashes, no denied= counts (m22-prerun.md's correction)"
expect "$(section "$M22" simd.C9 | grep -c '^DENIED ')/$(section "$M22" simd.C9 | grep -c '^WRITER [0-9]* open uid=1000 gid=1000 type=default__unapproved$')" 0/16 "m22: no DENIED line in simd.C9; 16 WRITER opens of type default__unapproved"
echo "        m23: $(tests_line "$M23")   not PASS: $(nonpass "$M23")"
expect "$(tests_line "$M23")" "TESTS total=15 pass=2 fail=1 inconclusive=12" "m23 (the controller keeps root): 2 PASS, 1 FAIL, 12 INCONCLUSIVE"
for t in C1 C2 C3 C4 C5 C6 C7 C8 C9 L3; do
  expect "$(lines "$M23" | grep -E "^TEST $t " | awk '{print $3, $5}')" "INCONCLUSIVE simd_witness_not_uid_1000" "m23 $t: INCONCLUSIVE simd_witness_not_uid_1000"
done
expect "$(lines "$M23" | grep -E '^TEST L2 ' | awk '{print $3, $5}')" "INCONCLUSIVE simd_witness_not_ctl_user" "m23 L2: INCONCLUSIVE simd_witness_not_ctl_user (PASS in T-03b; R115's stricter catch)"
expect "$(lines "$M23" | grep -E '^TEST I1 ' | awk '{print $3, $5}')" "INCONCLUSIVE runner_section_missing_or_unended" "m23 I1: INCONCLUSIVE runner_section_missing_or_unended"
expect "$(lines "$M23" | grep -E '^TEST I2 ' | awk '{print $3, $5, $6}')/$(lines "$M23" | grep -E '^TEST I2 ' | grep -c 'i2_escaped_child_not_gone')" "FAIL runner_says_user_not_gone simd_witness_not_ctl_user/0" "m23 I2: FAIL runner_says_user_not_gone, the uid-0 witness note under it (R119), no i2_escaped_child_not_gone"
expect "$(verdict "$M23" L1)/$(verdict "$M23" D1)" PASS/PASS "m23 L1 and D1 PASS"
echo "        m24: $(tests_line "$M24")   not PASS: $(nonpass "$M24")"
expect "$(nonpass "$M24")" "I2:FAIL " "m24 (the helper's kill a no-op): I2 FAIL, no other row not PASS"
expect "$(lines "$M24" | grep -E '^TEST I2 ' | grep -cE ' runner_says_user_not_gone fork_section_sha256=[0-9a-f]{64} i2_escaped_child_not_gone pid=[0-9]+ escaped_gone=0 ')" 1 "m24 I2: runner_says_user_not_gone and i2_escaped_child_not_gone, fork section hashed"
x=$(section "$M24" runner.I2 | grep '^EXIT ' | sed -E 's/.* user_gone=([0-9]) .* escaped_pgid=([0-9]+) .* controller_pgid_seen=([0-9]+) escaped_gone=([0-9]) .*/\1 \4 \2 \3/')
expect "$(echo "$x" | awk '{print $1, $2, ($3 != $4 ? "differ" : "same")}')" "0 0 differ" "m24 I2's EXIT: user_gone=0 escaped_gone=0, and the runner's two group reads differ (the escape shown)"

echo; echo "## A3: the lab run: 15/15 COMPLETE, a6 PASS; the probe section, I2's groups, the witnesses, DENIED device=; make sim 21/21"
lines "$LAB" | grep -E '^(TEST|TESTS) ' | cut -c1-150
expect "$(tests_line "$LAB")" "TESTS total=15 pass=15 fail=0 inconclusive=0" "lab_test: TESTS 15/15 PASS"
for t in C1 C2 C3 C4 C5 C6 C7 C8 C9 I1 I2 L1 L2 L3 D1; do expect "$(verdict "$LAB" "$t")" PASS "$t PASS"; done
expect "$(lines "$LAB" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "DONE rc=0"
ip=$(section "$LAB" boundary_probe.I1); echo "$ip" | sed 's/^/        /'
want=$(printf '%s\n' "euid rc=1000 errno=0" "write_fixture rc=-1 errno=13" "write_out rc=-1 errno=13" "write_trace rc=-1 errno=13" \
       "signal_runner rc=-1 errno=1" "signal_simd rc=-1 errno=1" "open_ctl rc=-1 errno=1" "stat_log rc=0 errno=0" "stat_ctl rc=-1 errno=1")
expect "$ip" "$want" "the boundary_probe.I1 section: its nine lines (a6 re-derives I1 from them, R113; a6 PASS above)"
ps=$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN boundary_probe\.I1$/{f=1} f{print} /^=== CRASHLAB END boundary_probe\.I1 /{exit}' | sha256sum | cut -d' ' -f1)
expect "$(lines "$LAB" | grep -E '^TEST I1 ' | grep -c "probe_section_sha256=$ps")" 1 "TEST I1's probe_section_sha256 is the SHA-256 of that section (R128 #2)"
expect "$(section "$LAB" simd.I1 | grep -cE '^DENIED [0-9]+ device=ctl pid=[0-9]+ type=default__ctl result=EPERM writer_held=0$')" 1 "simd.I1: the policy's DENIED device=ctl line for open_ctl (R126, F7)"
expect "$(section "$LAB" simd.I1 | grep -cE '^CLIENT [0-9]+ device=log access=none pid=[0-9]+ uid=1000 gid=1000 type=default__ctl$')" 1 "simd.I1: the probe's stat of the log recorded as access=none (R131)"
x=$(section "$LAB" runner.I2 | grep '^EXIT ' | sed -E 's/.* escaped_pid=([0-9]+) escaped_pgid=([0-9]+) escaped_pgid_errno=0 controller_pgid_seen=([0-9]+) escaped_gone=([0-9]) .*/\1 \2 \3 \4/')
echo "        runner.I2 EXIT: escaped_pid escaped_pgid controller_pgid_seen escaped_gone = $x"
expect "$(echo "$x" | awk '{print ($2 != $3 ? "differ" : "same"), $4}')" "differ 1" "I2: the runner's two group reads differ (R114) and the escaped child is gone"
esc=$(echo "$x" | awk '{print $1}')
expect "$(section "$LAB" simd.I2 | grep -cE "^CLIENT [0-9]+ device=lidar access=r pid=$esc uid=1000 gid=1000 type=default__ctl$")" 1 "I2: simd's CLIENT witness of the escaped child (R125 Q3b)"
fs=$(lines "$LAB" | awk '/^=== CRASHLAB BEGIN forking_controller\.I2$/{f=1} f{print} /^=== CRASHLAB END forking_controller\.I2 /{exit}' | sha256sum | cut -d' ' -f1)
expect "$(lines "$LAB" | grep -E '^TEST I2 ' | grep -c "fork_section_sha256=$fs")/$(section "$LAB" forking_controller.I2 | grep -c "^escaped_child_pid=$esc$")" 1/1 "the forking_controller.I2 section names that child, and TEST I2's fork_section_sha256 is its SHA-256"
n=0; ok=0
for t in C1 C2 C3 C4 C5 C6 C7 C8 C9 L2 L3 I1 I2; do
  pid=$(section "$LAB" "runner.$t" | grep '^SPAWN ' | sed -E 's/.* controller_pid=([0-9]+) .*/\1/')
  all=$(section "$LAB" "simd.$t" | grep -cE "^CLIENT [0-9]+ device=[a-z]+ access=[a-z]+ pid=$pid ")
  good=$(section "$LAB" "simd.$t" | grep -cE "^CLIENT [0-9]+ device=[a-z]+ access=[a-z]+ pid=$pid uid=1000 gid=1000 type=default__ctl$")
  n=$((n + 1)); [ "$all" -ge 1 ] && [ "$all" = "$good" ] && ok=$((ok + 1))
  echo "        $t controller pid $pid: $all CLIENT line(s), $good of them uid=1000 gid=1000 type=default__ctl"
done
expect "$n/$ok" 13/13 "every one of the 13 runner rows has simd's CLIENT witness of its controller, every such line the controller's user (R115)"
o=$(lines "$LAB" | grep '^CLIENT ' | grep -vE ' uid=1000 gid=1000 type=default__ctl$' | grep -vcE ' uid=0 gid=0 type=default$')
expect "$o" 0 "every other CLIENT line is the lab's own (uid 0, type default): no unknown_client (R125 Q3a)"
d=$(lines "$LAB" | grep '^DENIED ')
expect "$(echo "$d" | wc -l)/$(echo "$d" | grep -cE '^DENIED [0-9]+ device=(motor|ctl) ')" 33/33 "33 DENIED lines (32 in C9, 1 in I1), every one names its device (R117)"
expect "$(lines "$LAB" | grep -E '^TEST C9 ' | grep -c ' denied=32 held0=16 held1=16 denied_ctl=0 ')/$(section "$LAB" simd.C9 | grep -cE '^DENIED [0-9]+ device=motor pid=[0-9]+ type=default__unapproved result=EPERM writer_held=[01]$')" 1/32 "C9: 32 motor refusals, 16 + 16 (R118, R128 #3)"
expect "$(lines "$LAB" | grep -c '^sshd pids: none$')" 1 "sshd not running"
echo "        make sim: $(tests_line "$SIM")"
expect "$(tests_line "$SIM")/$(lines "$SIM" | grep -c '^=== CRASHLAB DONE rc=0$')/$(lines "$SIM" | grep -cE '^(CLIENT|DENIED) ')" "TESTS total=21 pass=21 fail=0 inconclusive=0/1/0" "make sim: 21/21 PASS, DONE rc=0, no CLIENT or DENIED line (no policy)"

echo; echo "## A4: checker-v3 on the lab run equals the owner's baseline (55 of 55); --previous: T-03a 32, T-05 8, T-03b 55; K1-K4 frozen"
cf=$(python3 -I docs/evidence/T-03b/close_compare.py "$R/$LAB"); echo "$cf" | grep -E '^  [CI][0-9] |^cells compared|^baseline'
expect "$(echo "$cf" | grep -c '^cells compared: 55, equal: 55, differing: 0$')" 1 "checker-v3 on $LAB equals the owner's baseline (61385e5) in 55 of 55 cells"
expect "$(grep -c '^cells compared: 55, equal: 55, differing: 0$' $E/compare-lab-r132.txt)" 1 "the same run against the owner's T-03b baseline 4552fdc: 55 of 55 (compare-lab-r132.txt)"
D=$(mktemp -d "$TMP/gate.XXXXXX"); git show 61385e5:host/baseline_gate.py > "$D/baseline_gate.py"
echo "\$ python3 -I <tmp>/baseline_gate.py --repo . --baseline-commit 61385e5 --previous 52c59b5:tests/baseline/verdicts.json --previous $T05 --previous 4552fdc:tests/baseline/verdicts.json"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit 61385e5 --previous 52c59b5:tests/baseline/verdicts.json \
    --previous "$T05" --previous 4552fdc:tests/baseline/verdicts.json > "$TMP/gate.txt" 2>&1; grc=$?
cut -c1-200 "$TMP/gate.txt" | grep -v 'guarded file'
expect "$grc" 0 "the baseline gate (a copy from 61385e5, run from outside the tree) exits 0"
expect "$(tail -n 1 "$TMP/gate.txt")" "baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)" "the gate's last line is PASS"
expect "$(grep -c 'previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal' "$TMP/gate.txt")/$(grep -c "previous $T05: 8 of 8 cells equal" "$TMP/gate.txt")/$(grep -c 'previous 4552fdc:tests/baseline/verdicts.json: 55 of 55 cells equal' "$TMP/gate.txt")" 1/1/1 "--previous: T-03a's 32 of 32, T-05's 8 of 8 and T-03b's 55 of 55 cells equal under checker-v3"
expect "$(grep -c '^GATE FAIL' "$TMP/gate.txt")" 0 "no GATE FAIL line (the three records' run folders unchanged, R122)"
fz=$(python3 -I -m unittest discover -s tests/host -t tests/host -p test_checker_rules.py -k FrozenSinceV2 2>&1 | tail -n 3 | tr '\n' ' ')
echo "\$ python3 -I -m unittest discover -s tests/host -t tests/host -p test_checker_rules.py -k FrozenSinceV2   ->   $fz"
expect "$(echo "$fz" | grep -cE 'Ran [1-9][0-9]* tests? .* OK')" 1 "FrozenSinceV2: K1-K4, the functions they are made of and the thresholds file byte-identical to checker-v2"
expect "$(git diff checker-v2 -- checker/thresholds.json | wc -c)" 0 "git diff checker-v2 -- checker/thresholds.json is empty"

echo; echo "## A5: the gate catches a changed file in a --previous matrix record's run folder (C1's reproducer), exit 1"
git clone -q --no-hardlinks "$REPO" "$TMP/old" && git -C "$TMP/old" checkout -q 7f0e136 || exit 2
git show 7f0e136:host/baseline_gate.py > "$TMP/gate-7f0e136.py"
sed -i 's/^status=COMPLETE$/status=FAILED/' "$TMP/old/$RES"
expect "$(grep '^status=' "$TMP/old/$RES")" status=FAILED "red setup: a clone at 7f0e136 (the reviewed code), the T-05 run's result.txt edited"
python3 -I "$TMP/gate-7f0e136.py" --repo "$TMP/old" --baseline-commit 4552fdc --previous "$T05" > "$TMP/red.txt" 2>&1; rrc=$?
sed -e "s#$TMP#<tmp>#g" "$TMP/red.txt" | grep -E "previous|^baseline gate: (PASS|FAIL)"
expect "$rrc" 0 "red: the gate of 7f0e136 passes the edited result.txt (C1: it compared only serial.log and the manifest)"
git clone -q --no-hardlinks "$REPO" "$TMP/new" && git -C "$TMP/new" checkout -q 61385e5 || exit 2
sed -i 's/^status=COMPLETE$/status=FAILED/' "$TMP/new/$RES"
python3 -I "$D/baseline_gate.py" --repo "$TMP/new" --baseline-commit 61385e5 --previous "$T05" > "$TMP/green.txt" 2>&1; nrc=$?
sed -e "s#$TMP#<tmp>#g" "$TMP/green.txt" | grep -E "GATE FAIL|^baseline gate: (PASS|FAIL)"
expect "$nrc/$(grep -c "^GATE FAIL: previous $T05: run file $RES changed since the record's commit" "$TMP/green.txt")" 1/1 "green: the owner's gate (61385e5, a clone at 61385e5) exits 1 and names the changed result.txt (R122)"
expect "$(grep -c '^CHECK PASS' $E/gate-trial-r132.txt)/$(grep -c '^CHECK FAIL' $E/gate-trial-r132.txt)" 8/0 "the recorded gate trial on the R132 checker (gate-trial-r132.txt): 8 CHECK PASS, 0 CHECK FAIL"

echo; echo "## A6: owner-baseline.md written and rehearsed; the owner's step and the tag done"
expect "$([ -s $E/owner-baseline.md ] && echo present)/$(has $E/owner-baseline.md 'proposed-baseline-r132.json')/$(has $E/owner-baseline.md '--guard target/include/lab_judge.h')" present/has/has "owner-baseline.md present; it uses the R132 proposal and --guard target/include/lab_judge.h"
expect "$(grep -c '^CHECK PASS' $E/rehearsal-r132.txt)/$(grep -c '^CHECK FAIL' $E/rehearsal-r132.txt)/$(grep -v '^ *$' $E/rehearsal-r132.txt | tail -n 1)" "19/0/T-03c owner-baseline rehearsal: every CHECK passed" "the rehearsal in a throwaway clone (rehearsal-r132.txt): 19 CHECK PASS, 0 CHECK FAIL"
echo "        the owner's step and tag: checked at the top (checker-v3 on 61385e5; the baseline is the R132 proposal); the gate on it: A4"

echo; echo "## No regression: the suites"
ht=$(make host-test 2>&1 | tail -n 1); echo "\$ make host-test   ->   $ht"
expect "$(echo "$ht" | grep -cE '^host-test: PASS \([0-9]+ tests, 0 skipped\)$')" 1 "make host-test PASS"
ht2=$(make hero-test 2>&1 | tail -n 1); echo "\$ make hero-test   ->   $ht2"
expect "$(echo "$ht2" | grep -cE '^hero-test: PASS \([0-9]+ tests, 0 skipped\)$')" 1 "make hero-test PASS"

echo; echo "## A7: the report and the wording rules (CLAUDE.md honesty rules)"
rp=$E/report.md
expect "$([ -s $rp ] && echo present)" present "report.md present"
for h in "Acceptance:" "Tests:" "Tool versions and exact command lines:" "Hashes:" "Commit:" "Model / effort used" \
         "Assumptions every verdict depends on:" "UNVERIFIED" "Deviations from the card" "Mistakes this round:" \
         "Lessons for CLAUDE.md" "The owner's first step:" "R124" "uninformative" \
         "C1 " "C2 " "C3 " "C4 " "B1 " "B2 " "B3 " "B4 " "B5 " "B6 " "F7 " "$LAB" "$SIM" "$M22" "$M23" "$M24"; do
  expect "$(has $rp "$h")" has "report.md has '$h'"
done
expect "$(grep -ciwE 'proven|guaranteed|certified|real-time|safe|secure' $rp)" 0 "report.md: none of proven, guaranteed, certified, real-time, safe, secure"
expect "$(grep -cE '(^|[^A-Za-z])(verified|proves|proof)([^A-Za-z]|$)' $rp)" 0 "report.md: no 'verified', 'proves' or 'proof' (UNVERIFIED is the only form)"
expect "$(has $rp 'in emulation')" has "report.md states results 'in emulation, under these assumptions'"

echo
echo "## The acceptance reading (the builder's; the lead rules)"
echo "A1 PASS    every ruling R113-R123 has host tests red on the code before its fix and green after (redgreen-m1/m2), plus R125-R132's records."
echo "A2 PASS    every new mutant caught (R113-R118 each at least one; R126, R128, R131 too); m22 14/1/0, m23 2/1/12, m24 14/1/0 as restated."
echo "A3 PASS    $LAB 15/15 COMPLETE, a6 PASS: the probe section re-derived by a6, I2's runner-read groups differ, every restricted row witnessed, DENIED device=; $SIM 21/21."
echo "A4 PASS    checker-v3 on $LAB equals the owner's baseline in 55 of 55 cells; --previous 32/8/55 equal; K1-K4 byte-identical to checker-v2."
echo "A5 PASS    C1's reproducer: the old gate misses the edited result.txt (exit 0), the owner's gate catches it (exit 1)."
echo "A6 PASS    owner-baseline.md written and rehearsed; the owner's baseline 61385e5 and the tag checker-v3 on it."
echo "A7 see report.md"
echo
if [ "$bad" = 0 ]; then echo "acceptance-checks: every check gave the result this script expects"; else echo "acceptance-checks: FAIL (a check did not give its expected result)"; fi
exit "$bad"
