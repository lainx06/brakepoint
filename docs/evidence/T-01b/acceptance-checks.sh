#!/bin/bash
# T-01b plan §4 step 11: the mechanical acceptance checks on the T-01b runs (A2, A3, A5 of the card). Host only;
# runs inside the sandbox. Usage, from the repository root: docs/evidence/T-01b/acceptance-checks.sh
# Prints each command and its output; exit 0 only if every check below gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
R=docs/evidence/T-01b/runs
bad=0
run() { echo "\$ $*"; "$@"; local rc=$?; echo "rc=$rc"; return $rc; }
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
newest() { ls -d "$R/$1"-2[0-9]* 2>/dev/null | grep -E "/$1-[0-9]{8}T[0-9]{6}Z$" | tail -1; }

echo "commit: $(git rev-parse HEAD)"
for f in host/a6_check.py host/features_table.py host/evidence.py; do echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"; done
runs=$(ls -d "$R"/*/ | wc -l)
echo "run folders in $R: $runs"
expect "$runs" 14 "14 run folders (2 red, 12 green and regression)"

echo; echo "## A6 checker on every T-01b run (acceptance run plus mutant runs, record only)"
out=$(python3 -I host/a6_check.py "$R"); rc=$?
echo "\$ python3 -I host/a6_check.py $R"; echo "$out"; echo "rc=$rc"
expect "$rc" 0 "a6_check exit 0"
expect "$(printf '%s\n' "$out" | grep -c '(acceptance)$')" 1 "exactly one acceptance run"

echo; echo "## evidence.py check-run on every run (A1 conditions included for boot-test)"
n=0
for d in "$R"/*/; do
  d=${d%/}
  o=$(python3 -I host/evidence.py check-run "$d"); c=$?
  echo "$o"
  [ "$c" = 0 ] && n=$((n + 1))
done
expect "$n" "$runs" "check-run PASS on every run"

echo; echo "## A3: the regression runs"
tt=$(newest target-test); ft=$(newest features); sp=$(newest secpol); tr=$(newest trace); bt=$(newest boot-test)
for d in "$tt" "$ft" "$sp" "$tr" "$bt"; do
  [ -n "$d" ] && [ -s "$d/result.txt" ] || { echo "missing run or result.txt: '$d'"; bad=1; continue; }
  expect "$(sed -n 's/^status=//p' "$d/result.txt")" COMPLETE "$(basename "$d") status=COMPLETE"
done
# serial.log keeps the guest console's CRLF line ends; strip the CR before anchoring a whole line.
expect "$(tr -d '\r' < "$tt/serial.log" | grep -c '^TESTS total=15 pass=15 fail=0 inconclusive=0$')" 1 "target-test: TESTS total=15 pass=15 fail=0 inconclusive=0"
grep '^EXPIRY_TRIALS ' "$tt/serial.log"
grep '^TRIAL T07 ' "$tt/serial.log"
trials=$(grep -c '^TRIAL T07 ' "$tt/serial.log")
inwin=$(awk '/^TRIAL T07 /{for(i=1;i<=NF;i++) if($i ~ /^motor_ms=/){v=substr($i,10); if(v+0>=100 && v+0<=120) n++}} END{print n+0}' "$tt/serial.log")
expect "$trials" 20 "target-test: 20 expiry trials"
expect "$inwin" 20 "target-test: all 20 trials within [100, 120] ms (motor clock)"
echo "\$ python3 -I host/features_table.py $ft $sp $tr"
tab=$(python3 -I host/features_table.py "$ft" "$sp" "$tr"); rc=$?
echo "rc=$rc"
expect "$rc" 0 "features_table exit 0"
expect "$(printf '%s\n' "$tab" | grep -c '^| .* | PASS | ')" 9 "features_table: 9 PASS rows"
expect "$(printf '%s\n' "$tab" | grep -cE '^\| .* \| (FAIL|INCONCLUSIVE|NOT AVAILABLE) \| ')" 0 "features_table: no other verdict"

echo; echo "## A2: mutants (green runs at the T06/T08 commit; red runs at the commit before it)"
for m in m1 m2 m3 m4 m5 m6 m7; do
  for d in $(ls -d "$R"/target-test-$m-2* 2>/dev/null); do
    c=$(sed -n 's/^git_commit=//p' "$d/deploy-manifest.txt" | cut -c1-7)
    s=$(grep '^TESTS ' "$d/serial.log")
    f=$(grep -E '^TEST T[0-9]+ FAIL ' "$d/serial.log" | awk '{print $2}' | tr '\n' ' ')
    echo "$m $(basename "$d") built_at=$c $s FAIL: ${f:-none}"
  done
done

echo; echo "## A5 of the card: motor and device contract unchanged since 3007b6d"
for p in target/motor/sim_motor.c docs/device-contract.md; do
  a=$(git cat-file -s "3007b6d:$p" 2>/dev/null || echo 0); b=$(wc -c < "$p" 2>/dev/null || echo 0)
  echo "$p: bytes at 3007b6d=$a, in the work tree=$b"
  [ "$a" -gt 0 ] && [ "$b" -gt 0 ] || { echo "CHECK FAIL  $p missing or empty"; bad=1; }
done
d=$(git diff 3007b6d -- target/motor/sim_motor.c docs/device-contract.md)
echo "\$ git diff 3007b6d -- target/motor/sim_motor.c docs/device-contract.md | wc -c"; printf '%s' "$d" | wc -c
expect "$(printf '%s' "$d" | wc -c)" 0 "git diff 3007b6d -- target/motor/sim_motor.c docs/device-contract.md is empty"
echo "\$ git diff --stat 3007b6d -- target/"; git diff --stat 3007b6d -- target/

echo; echo "## Recorded, not acceptance: sim_motor binary, T-01 reference run against T-01b (same source, path, flags)"
for d in docs/evidence/T-01/runs/target-test-20261110T020917Z "$tt"; do
  echo "$(basename "$d"): $(grep ' stage/bin/sim_motor$' "$d/deploy-manifest.txt")"
done
a=$(grep ' stage/bin/sim_motor$' docs/evidence/T-01/runs/target-test-20261110T020917Z/deploy-manifest.txt | cut -d' ' -f1)
b=$(grep ' stage/bin/sim_motor$' "$tt/deploy-manifest.txt" | cut -d' ' -f1)
echo "sim_motor whole-file sha256 equal: $([ -n "$a" ] && [ "$a" = "$b" ] && echo yes || echo no)"

echo
[ "$bad" = 0 ] && echo "acceptance checks: PASS" || echo "acceptance checks: FAIL"
exit "$bad"
