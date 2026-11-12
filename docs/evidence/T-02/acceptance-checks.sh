#!/bin/bash
# T-02 (R34, plan section 11): the mechanical checks on the T-02 runs after the 22 unsandboxed commands: a6_check,
# check-run on every run, trace-hashes (A2), the mutant runs (A3), features_table on the three T-02 feature runs (A6)
# and the two second-clone comparisons (L2). Host only; runs inside the sandbox.
# Usage, from the repository root: docs/evidence/T-02/acceptance-checks.sh
# Prints each command and its output; exit 0 only if every check below gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
R=docs/evidence/T-02/runs
L2=2eaa9492ce016208c9b48a4a8cdb809ccf6c0e4c
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
newest() { ls -d "$R/$1"-2[0-9]* 2>/dev/null | grep -E "/$1-[0-9]{8}T[0-9]{6}Z$" | tail -1; }
# serial.log keeps the guest console's CRLF line ends: strip the CR before anchoring a whole line.
lines() { tr -d '\r' < "$1/serial.log"; }

echo "commit: $(git rev-parse HEAD)"
for f in host/a6_check.py host/features_table.py host/evidence.py; do echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"; done
runs=$(ls -d "$R"/*/ | wc -l)
echo "run folders in $R: $runs"
expect "$runs" 18 "18 run folders (13 mutant, sim, features, secpol, trace, boot-test)"
n=0
for d in "$R"/*/; do
  c=$(sed -n 's/^git_commit=//p' "${d%/}/deploy-manifest.txt")
  [ "$c" = "$L2" ] && n=$((n + 1))
done
expect "$n" "$runs" "every run built at the L2 commit ${L2:0:7}"

echo; echo "## A6 checker on every T-02 run (the sim run is the acceptance run; mutant runs are record only)"
out=$(python3 -I host/a6_check.py "$R"); rc=$?
echo "\$ python3 -I host/a6_check.py $R"; echo "$out"; echo "rc=$rc"
expect "$rc" 0 "a6_check exit 0"
expect "$(printf '%s\n' "$out" | grep -c '(acceptance)$')" 1 "exactly one acceptance run"

echo; echo "## evidence.py check-run on every run (boot-test rules included)"
n=0
for d in "$R"/*/; do
  d=${d%/}
  o=$(python3 -I host/evidence.py check-run "$d"); c=$?
  echo "$o"
  [ "$c" = 0 ] && n=$((n + 1))
done
expect "$n" "$runs" "check-run PASS on every run"

echo; echo "## A1: the acceptance sim run"
sim=$(newest sim)
[ -n "$sim" ] && [ -s "$sim/result.txt" ] || { echo "CHECK FAIL  no sim run"; bad=1; }
expect "$(sed -n 's/^status=//p' "$sim/result.txt")" COMPLETE "$(basename "$sim") status=COMPLETE"
expect "$(sed -n 's/^mutant=//p' "$sim/deploy-manifest.txt")" none "$(basename "$sim") built without a mutant"
expect "$(lines "$sim" | grep -c '^TESTS total=21 pass=21 fail=0 inconclusive=0$')" 1 "sim: TESTS total=21 pass=21 fail=0 inconclusive=0"
expect "$(lines "$sim" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "sim: DONE rc=0"
lines "$sim" | grep -E '^TEST (S5|S6) '

echo; echo "## A2: trace-hashes on the acceptance sim run"
echo "\$ python3 -I host/evidence.py trace-hashes $sim"
th=$(python3 -I host/evidence.py trace-hashes "$sim"); rc=$?
echo "$th"; echo "rc=$rc"
expect "$rc" 0 "trace-hashes exit 0 (every simd section clean)"
field() { printf '%s\n' "$th" | awk -v s="$1" -v k="$2" '$1 == s { for (i = 2; i <= NF; i++) if (index($i, k "=") == 1) print substr($i, length(k) + 2) }'; }
for k in plant_sha256 accept_log_sha256; do
  a=$(field simd.S4-replay1 $k); b=$(field simd.S4-replay2 $k)
  [ -n "$a" ] && expect "$a" "$b" "S4-replay1 and S4-replay2: same $k" || { echo "CHECK FAIL  S4-replay1 $k missing"; bad=1; }
  a=$(field simd.S4-live $k); b=$(field simd.S4-live-replay $k)
  [ -n "$a" ] && expect "$a" "$b" "S4-live and S4-live-replay: same $k" || { echo "CHECK FAIL  S4-live $k missing"; bad=1; }
done

echo; echo "## A3: each mutant makes at least one test FAIL"
for m in m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13; do
  d=$(newest "sim-$m")
  [ -n "$d" ] && [ -s "$d/result.txt" ] || { echo "CHECK FAIL  no run for $m"; bad=1; continue; }
  st=$(sed -n 's/^status=//p' "$d/result.txt")
  mu=$(sed -n 's/^mutant=//p' "$d/deploy-manifest.txt")
  s=$(lines "$d" | grep '^TESTS ')
  f=$(lines "$d" | grep -E '^TEST [TS][0-9]+ FAIL ' | awk '{print $2}' | tr '\n' ' ')
  i=$(lines "$d" | grep -E '^TEST [TS][0-9]+ INCONCLUSIVE ' | awk '{print $2}' | tr '\n' ' ')
  echo "$m $(basename "$d") status=$st mutant=$mu $s FAIL: ${f:-none} INCONCLUSIVE: ${i:-none}"
  expect "$st/$mu" "COMPLETE/$m" "$m: status COMPLETE, built as $m"
  [ -n "$f" ] && echo "CHECK PASS  $m caught" || { echo "CHECK FAIL  $m survives (no test FAIL)"; bad=1; }
done

echo; echo "## A6: the feature runs and the boot test"
ft=$(newest features); sp=$(newest secpol); tr=$(newest trace); bt=$(newest boot-test)
for d in "$ft" "$sp" "$tr" "$bt"; do
  [ -n "$d" ] && [ -s "$d/result.txt" ] || { echo "CHECK FAIL  missing run or result.txt: '$d'"; bad=1; continue; }
  expect "$(sed -n 's/^status=//p' "$d/result.txt")" COMPLETE "$(basename "$d") status=COMPLETE"
  expect "$(lines "$d" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "$(basename "$d") DONE rc=0"
done
echo "\$ python3 -I host/features_table.py $ft $sp $tr"
tab=$(python3 -I host/features_table.py "$ft" "$sp" "$tr"); rc=$?
echo "$tab"; echo "rc=$rc"
expect "$rc" 0 "features_table exit 0"
expect "$(printf '%s\n' "$tab" | grep -c '^| .* | PASS | ')" 9 "features_table: 9 PASS rows"
expect "$(printf '%s\n' "$tab" | grep -cE '^\| .* \| (FAIL|INCONCLUSIVE|NOT AVAILABLE) \| ')" 0 "features_table: no other verdict"

echo; echo "## Regression: the T-01b runs (historical target-test suite, R32 Q7) still pass the A6 checker"
o=$(python3 -I host/a6_check.py docs/evidence/T-01b/runs); rc=$?
echo "\$ python3 -I host/a6_check.py docs/evidence/T-01b/runs"; echo "$o"; echo "rc=$rc"
expect "$rc" 0 "a6_check on the T-01b runs exit 0"

echo; echo "## L2: the committed second-clone comparisons"
S=docs/evidence/T-02/second-clone
for f in red-compare.txt green-compare.txt; do [ -s "$S/$f" ] || { echo "CHECK FAIL  missing $S/$f"; bad=1; }; done
grep -h '^files=' "$S/red-compare.txt" "$S/green-compare.txt"
expect "$(grep -c '^files=14 same=0 differ=14$' "$S/red-compare.txt")" 1 "red (runs 1-2, 10d904f): 14 of 14 differ"
expect "$(grep -c '^files=14 same=14 differ=0$' "$S/green-compare.txt")" 1 "green (runs 21-22, ${L2:0:7}): 14 of 14 identical"

echo
[ "$bad" = 0 ] && echo "acceptance checks: PASS" || echo "acceptance checks: FAIL"
exit "$bad"
