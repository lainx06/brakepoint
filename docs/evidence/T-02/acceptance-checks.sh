#!/bin/bash
# T-02 (R34, R36, R37, R38; plan section 11): the mechanical checks on every T-02 run: a6_check, check-run on every run,
# the two acceptance sim runs (A1), trace-hashes (A2), the mutant runs including m14 red and green (A3), S5 timing
# across every sim run and the S5 plant check (R37 point 4), the carried items (A5), features_table on the three T-02
# feature runs (A6), the T-01b regression and the two second-clone comparisons (L2).
# Host only; runs inside the sandbox (the plant check builds tests/host/sim_host.c under build/s5-plant/).
# Usage, from the repository root: docs/evidence/T-02/acceptance-checks.sh
# Prints each command and its output; exit 0 only if every check below gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
R=docs/evidence/T-02/runs
L2=2eaa9492ce016208c9b48a4a8cdb809ccf6c0e4c   # R34 runs 3-22 (the L2 commit)
M14=1091beacfafc1c65ee7f1dd40b5a5f26d1aefe95  # R36 5b: m14 red, sim_test before the T10/T11 change
T1011=7f579c57d25a486790407de878abc78f3701d737 # R36 5d / R37: m14 green and the unmutated sim run, after it
R38=d3d15394ec5c209b918af20a8cb865e3bec2669b   # R38 b: m13 again, with the changed T10/T11 (target/ as at T1011)
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
runs_of() { ls -d "$R/$1"-2[0-9]* 2>/dev/null | grep -E "/$1-[0-9]{8}T[0-9]{6}Z$"; }
newest() { runs_of "$1" | tail -1; }
oldest() { runs_of "$1" | head -1; }
# serial.log keeps the guest console's CRLF line ends: strip the CR before anchoring a whole line.
lines() { tr -d '\r' < "$1/serial.log"; }
commit_of() { sed -n 's/^git_commit=//p' "$1/deploy-manifest.txt"; }
test_line() { lines "$1" | grep -E "^TEST $2 "; }
verdict() { test_line "$1" "$2" | awk '{print $3}'; }

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in docs/evidence/T-02/acceptance-checks.sh host/a6_check.py host/features_table.py host/evidence.py \
         docs/evidence/T-02/s5-plant-check.sh; do
  echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done
runs=$(ls -d "$R"/*/ | wc -l)
echo "run folders in $R: $runs"
expect "$runs" 22 "22 run folders (R34: 13 mutant, sim, features, secpol, trace, boot-test; R36/R37: m14 twice, sim; R38: m13)"
a=0; b=0; c=0; e=0; o=0
for d in "$R"/*/; do
  case "$(commit_of "${d%/}")" in
    "$L2") a=$((a + 1)) ;; "$M14") b=$((b + 1)) ;; "$T1011") c=$((c + 1)) ;; "$R38") e=$((e + 1)) ;; *) o=$((o + 1)) ;;
  esac
done
expect "$a/$b/$c/$e/$o" "18/1/2/1/0" "runs per commit: 18 at ${L2:0:7}, 1 at ${M14:0:7}, 2 at ${T1011:0:7}, 1 at ${R38:0:7}, none elsewhere"

echo; echo "## A6 checker on every T-02 run (both sim runs are acceptance runs; mutant runs are record only)"
out=$(python3 -I host/a6_check.py "$R"); rc=$?
echo "\$ python3 -I host/a6_check.py $R"; echo "$out"; echo "rc=$rc"
expect "$rc" 0 "a6_check exit 0"
expect "$(printf '%s\n' "$out" | grep -c '(acceptance)$')" 2 "two acceptance runs (the R34 and the R37 sim run)"

echo; echo "## evidence.py check-run on every run (boot-test rules included)"
n=0
for d in "$R"/*/; do
  d=${d%/}
  o=$(python3 -I host/evidence.py check-run "$d"); c=$?
  echo "$o"
  [ "$c" = 0 ] && n=$((n + 1))
done
expect "$n" "$runs" "check-run PASS on every run"

echo; echo "## A1: the acceptance sim runs (the R37 run at ${T1011:0:7} is the card's; the R34 run at ${L2:0:7} stays)"
for sim in $(runs_of sim); do
  s=$(basename "$sim")
  expect "$(sed -n 's/^status=//p' "$sim/result.txt")" COMPLETE "$s status=COMPLETE"
  expect "$(sed -n 's/^mutant=//p' "$sim/deploy-manifest.txt")" none "$s built without a mutant"
  expect "$(lines "$sim" | grep -c '^TESTS total=21 pass=21 fail=0 inconclusive=0$')" 1 "$s: TESTS total=21 pass=21 fail=0 inconclusive=0"
  expect "$(lines "$sim" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "$s: DONE rc=0"
  lines "$sim" | grep -E '^TEST (T10|T11|S5|S6) '
done
expect "$(commit_of "$(newest sim)")" "$T1011" "the newest sim run is at ${T1011:0:7} (T10/T11 as changed in R36)"

echo; echo "## A2: trace-hashes on each acceptance sim run"
field() { printf '%s\n' "$1" | awk -v s="$2" -v k="$3" '$1 == s { for (i = 2; i <= NF; i++) if (index($i, k "=") == 1) print substr($i, length(k) + 2) }'; }
replays=
for sim in $(runs_of sim); do
  s=$(basename "$sim")
  echo "\$ python3 -I host/evidence.py trace-hashes $sim"
  th=$(python3 -I host/evidence.py trace-hashes "$sim"); rc=$?
  echo "$th"; echo "rc=$rc"
  expect "$rc" 0 "$s: trace-hashes exit 0 (every simd section clean)"
  for k in plant_sha256 accept_log_sha256; do
    x=$(field "$th" simd.S4-replay1 $k); y=$(field "$th" simd.S4-replay2 $k)
    [ -n "$x" ] && expect "$x" "$y" "$s: S4-replay1 and S4-replay2 same $k" || { echo "CHECK FAIL  $s: S4-replay1 $k missing"; bad=1; }
    x=$(field "$th" simd.S4-live $k); y=$(field "$th" simd.S4-live-replay $k)
    [ -n "$x" ] && expect "$x" "$y" "$s: S4-live and S4-live-replay same $k" || { echo "CHECK FAIL  $s: S4-live $k missing"; bad=1; }
  done
  replays="$replays $(field "$th" simd.S4-replay1 plant_sha256)"
done
expect "$(printf '%s\n' $replays | sort -u | wc -l)" 1 "the S4 replays' plant hash is the same in both sim runs (same fixture, same simd bytes)"

echo; echo "## A3: each mutant makes at least one test FAIL (the newest run of each); m14 red and green (R36)"
for m in m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14; do
  d=$(newest "sim-$m")
  [ -n "$d" ] && [ -s "$d/result.txt" ] || { echo "CHECK FAIL  no run for $m"; bad=1; continue; }
  st=$(sed -n 's/^status=//p' "$d/result.txt")
  mu=$(sed -n 's/^mutant=//p' "$d/deploy-manifest.txt")
  s=$(lines "$d" | grep '^TESTS ')
  f=$(lines "$d" | grep -E '^TEST [TS][0-9]+ FAIL ' | awk '{print $2}' | tr '\n' ' ')
  i=$(lines "$d" | grep -E '^TEST [TS][0-9]+ INCONCLUSIVE ' | awk '{print $2}' | tr '\n' ' ')
  echo "$m $(basename "$d") commit=$(commit_of "$d" | cut -c1-7) status=$st mutant=$mu $s FAIL: ${f:-none} INCONCLUSIVE: ${i:-none}"
  expect "$st/$mu" "COMPLETE/$m" "$m: status COMPLETE, built as $m"
  [ -n "$f" ] && echo "CHECK PASS  $m caught" || { echo "CHECK FAIL  $m survives (no test FAIL)"; bad=1; }
done
red=$(oldest sim-m14); green=$(newest sim-m14)
echo "m14 red: $(basename "$red"); m14 green: $(basename "$green")"
expect "$(commit_of "$red")" "$M14" "m14 red built at ${M14:0:7} (sim_test before the T10/T11 change)"
expect "$(verdict "$red" T10)/$(verdict "$red" T11)" "PASS/PASS" "m14 red: T10 and T11 PASS (the gap, R36 5b)"
expect "$(lines "$red" | grep -E '^TEST [TS][0-9]+ FAIL ' | awk '{print $2}' | tr '\n' ' ')" "S5 " "m14 red: its only FAIL is S5 (timing; not a catch, R37 point 1)"
expect "$(commit_of "$green")" "$T1011" "m14 green built at ${T1011:0:7}"
expect "$(verdict "$green" T10)/$(verdict "$green" T11)" "FAIL/FAIL" "m14 green: T10 and T11 FAIL"
test_line "$green" T10; test_line "$green" T11
expect "$(grep ' stage/bin/simd$' "$red/deploy-manifest.txt" | cut -d' ' -f1)" \
       "$(grep ' stage/bin/simd$' "$green/deploy-manifest.txt" | cut -d' ' -f1)" "m14: the same simd bytes red and green (only sim_test changed)"
m13a=$(oldest sim-m13); m13b=$(newest sim-m13)
echo "m13 at ${L2:0:7}: $(basename "$m13a"); m13 with the changed T10/T11 (R38 b): $(basename "$m13b")"
expect "$(commit_of "$m13b")" "$R38" "m13 re-run built at ${R38:0:7}"
expect "$(git diff --quiet "$T1011" "$R38" -- target/ && echo same)" same "target/ at ${R38:0:7} is as at ${T1011:0:7}"
expect "$(verdict "$m13b" T10)/$(verdict "$m13b" T11)" "FAIL/FAIL" "m13 with the changed T10/T11: T10 and T11 FAIL"
test_line "$m13b" T10; test_line "$m13b" T11
expect "$(grep ' stage/bin/simd$' "$m13a/deploy-manifest.txt" | cut -d' ' -f1)" \
       "$(grep ' stage/bin/simd$' "$m13b/deploy-manifest.txt" | cut -d' ' -f1)" "m13: the same simd bytes in both runs (only sim_test changed)"

echo; echo "## A late tick while the robot moved (R31a): S4-replay2 in the R38 m13 run"
th=$(python3 -I host/evidence.py trace-hashes "$m13b")
s4r2=$(lines "$m13b" | awk '/^=== CRASHLAB BEGIN simd.S4-replay2$/{s=1; next} /^=== CRASHLAB END/{s=0} s')
printf '%s\n' "$s4r2" | grep '^STALL '
printf '%s\n' "$s4r2" | awk '$1 == "TRACE" && $2 >= 237 && $2 <= 240'
expect "$(printf '%s\n' "$s4r2" | grep -c '^STALL 239 ')" 1 "S4-replay2 has a STALL at tick 239"
expect "$(printf '%s\n' "$s4r2" | awk '$1 == "TRACE" && $2 == 238 {x = $3} $1 == "TRACE" && $2 == 239 {ok = ($3 - x == int($4 / 100)) && $4 != 0; print ok + 0}')" 1 \
       "at tick 239 the robot moved, by exactly one tick's motion (x_239 - x_238 = v_239 / 100)"
expect "$(field "$th" simd.S4-replay2 plant_sha256)" "$(field "$th" simd.S4-replay1 plant_sha256)" "S4-replay2 (with the late tick) has S4-replay1's plant hash"
expect "$(field "$th" simd.S4-replay2 plant_sha256)" "$(printf '%s\n' $replays | sort -u)" "and the acceptance runs' replay plant hash"

echo; echo "## S5 timing across every sim run (R33a limits, frozen: lateness <= 5 ms per tick, 10-tick window <= 105 ms)"
n=0; k=0; ku=0
printf '%-28s %-8s %-13s %-14s %-9s %s\n' run commit worst_gap_ms worst_window_ms over sim_test_S5
for d in $(ls -d "$R"/sim-* | sort); do
  g=$(lines "$d" | awk '/^=== CRASHLAB BEGIN simd.S5$/{s=1; next} /^=== CRASHLAB END/{s=0} s && /^TRACE /{w[$2] = $NF; t = $2}
      END { for (i = 1; i <= t; i++) { x = w[i] - w[i-1]; if (x > g) g = x } for (i = 10; i <= t; i++) { x = w[i] - w[i-10]; if (x > m) m = x }
            printf "%.3f %.3f %d", g / 1e6, m / 1e6, (g - 10000000 > 5000000 || m > 105000000) }')
  set -- $g
  n=$((n + 1)); k=$((k + $3))
  case "$(basename "$d")" in sim-2*) ku=$((ku + $3)) ;; esac
  printf '%-28s %-8s %-13s %-14s %-9s %s\n' "$(basename "$d")" "$(commit_of "$d" | cut -c1-7)" "$1" "$2" \
    "$([ "$3" = 1 ] && echo yes || echo no)" "$(verdict "$d" S5)"
done
echo "S5 timing over the limits: $k of $n sim runs (unmutated runs: $ku)"
expect "$ku" 0 "no unmutated sim run over S5's limits"

echo; echo "## R37 point 4: each run's S5 plant trace against a replay of its own accept log with a perfect clock"
echo "\$ docs/evidence/T-02/s5-plant-check.sh $R/sim-*"
pc=$(docs/evidence/T-02/s5-plant-check.sh "$R"/sim-*); rc=$?
echo "$pc"; echo "rc=$rc"
for d in $(ls -d "$R"/sim-*); do
  s=$(basename "$d")
  want=EQUAL; case "$s" in sim-m10-*) want=DIFFER ;; esac   # m10 counts the lease in wall time: its replay must differ
  expect "$(printf '%s\n' "$pc" | awk -v s="$s:" '$2 == s {print $1}')" "$want" "$s: S5 plant trace vs perfect-clock replay"
done

echo; echo "## A5: carried items"
echo "\$ grep -n _NTO_CHF_FIXED_PRIORITY target/sim/simd.c"; grep -n _NTO_CHF_FIXED_PRIORITY target/sim/simd.c
expect "$(grep -c '^#define SIMD_CHANNEL_FLAGS (_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)$' target/sim/simd.c)" 1 "simd's channel flags include _NTO_CHF_FIXED_PRIORITY"
echo "\$ grep -n 'F5, ruling R28 Q3' docs/device-contract.md"; grep -n 'F5, ruling R28 Q3' docs/device-contract.md
expect "$(grep -c 'F5, ruling R28 Q3' docs/device-contract.md)" 1 "the F5 sentence is in the contract"
echo "\$ grep -n 'A new writer.s open (L3' docs/device-contract.md"; grep -n "A new writer's open (L3" docs/device-contract.md
expect "$(grep -c "A new writer's open (L3, ruling R32 Q1)" docs/device-contract.md)" 1 "the L3 rule is in the contract"
echo "\$ ls locks/"; ls locks/
expect "$(ls locks/ | tr '\n' ' ')" "accel card host-tools.lock " "locks/ holds accel, card, host-tools.lock"
expect "$(cat locks/card)" T-02 "locks/card names T-02"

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
expect "$(grep ' stage/bin/simd$' "$(newest sim)/deploy-manifest.txt" | cut -c1-64)" \
       "$(awk '$2 == "simd" {print $1}' "$S/r21-sha256.txt")" "the R37 sim run's simd is the L2-green build's simd"

echo
[ "$bad" = 0 ] && echo "acceptance checks: PASS" || echo "acceptance checks: FAIL"
exit "$bad"
