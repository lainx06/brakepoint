#!/bin/bash
# T-02 (R34, R36-R40, R44; plan section 11, plan-r39.md): the mechanical checks on every T-02 run: a6_check (rules 1-10),
# check-run on every run, the acceptance sim runs (A1), trace-hashes (A2), the mutant runs (A3: m1-m15 at the final
# commit, and the red/green pairs of m13, m14 and m15), S5 timing across every sim run and the S5 plant check (R37
# point 4), the carried items (A5), features_table on the T-02 feature runs and why they were not re-run (A6), the
# T-01b regression and the second-clone comparisons (L2).
# Runs are picked by the commit they were built at (each run's manifest git_commit), never by date order.
# Host only; runs inside the sandbox (the plant check and a6's rule 9 build host programs under build/ and $TMPDIR).
# Usage, from the repository root: docs/evidence/T-02/acceptance-checks.sh
# Prints each command and its output; exit 0 only if every check below gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
# R42/R43: a6's rule 9 and s5-plant-check.sh refuse to run with any GIT_* variable set; everything below runs with
# them removed, and their names are recorded here.
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"
R=docs/evidence/T-02/runs
L2=2eaa9492ce016208c9b48a4a8cdb809ccf6c0e4c    # R34 runs 3-22 (the L2 commit)
M14=1091beacfafc1c65ee7f1dd40b5a5f26d1aefe95   # R36 5b: m14 red, sim_test before the T10/T11 change
T1011=7f579c57d25a486790407de878abc78f3701d737 # R36 5d / R37: m14 green and the R37 sim run
R38=d3d15394ec5c209b918af20a8cb865e3bec2669b   # R38 b: m13 with the changed T10/T11
M15R=d7e679576c080e60a21de4d394ace03f554c60db  # R39 U1: m15 red, S2 before the B-T02-06 change
FINAL=41c8e3d364a7fe7447e286cd51b79432979c23d4 # R39 U2-U19: the wall-free core and the new S2 (the card's code)
CLOSE=301eb1e82d01c804562e8ce3cad74b640ea7eef8 # R44: the close run (make sim at the R44 record; target/ as at FINAL)
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
runs_of() { ls -d "$R/$1"-2[0-9]* 2>/dev/null | grep -E "/$1-[0-9]{8}T[0-9]{6}Z$"; }
commit_of() { sed -n 's/^git_commit=//p' "$1/deploy-manifest.txt"; }
run_at() {   # run_at SUITE COMMIT: the one run of that suite built at that commit (empty if not exactly one)
  local found=() d
  for d in $(runs_of "$1"); do [ "$(commit_of "$d")" = "$2" ] && found+=("$d"); done
  [ "${#found[@]}" = 1 ] && echo "${found[0]}"
}
# serial.log keeps the guest console's CRLF line ends: strip the CR before anchoring a whole line.
lines() { tr -d '\r' < "$1/serial.log"; }
test_line() { lines "$1" | grep -E "^TEST $2 "; }
verdict() { test_line "$1" "$2" | awk '{print $3}'; }
fails() { lines "$1" | grep -E '^TEST [TS][0-9]+ FAIL ' | awk '{print $2}' | tr '\n' ' '; }
simd_of() { grep ' stage/bin/simd$' "$1/deploy-manifest.txt" | cut -d' ' -f1; }

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in docs/evidence/T-02/acceptance-checks.sh host/a6_check.py host/features_table.py host/evidence.py \
         docs/evidence/T-02/s5-plant-check.sh tests/host/sim_replay.c; do
  echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done
runs=$(ls -d "$R"/*/ | wc -l)
echo "run folders in $R: $runs"
expect "$runs" 40 "40 run folders (R34 18; R36-R38 4; R39 17; R44 1)"
declare -A per
for d in "$R"/*/; do c=$(commit_of "${d%/}"); per[$c]=$(( ${per[$c]:-0} + 1 )); done
got=""; for c in $L2 $M14 $T1011 $R38 $M15R $FINAL $CLOSE; do got="$got${per[$c]:-0}/"; done
expect "$got" "18/1/2/1/1/16/1/" "runs per commit: ${L2:0:7} 18, ${M14:0:7} 1, ${T1011:0:7} 2, ${R38:0:7} 1, ${M15R:0:7} 1, ${FINAL:0:7} 16, ${CLOSE:0:7} 1"
expect "${#per[@]}" 7 "no run built at any other commit"

echo; echo "## A6 checker on every T-02 run (rules 1-10; the sim runs without a mutant are acceptance runs)"
out=$(python3 -I host/a6_check.py "$R"); rc=$?
echo "\$ python3 -I host/a6_check.py $R"; echo "$out"; echo "rc=$rc"
expect "$rc" 0 "a6_check exit 0"
expect "$(printf '%s\n' "$out" | grep -c '(acceptance)$')" 4 "four acceptance runs (R34, R37, R39, R44's close run)"
expect "$(printf '%s\n' "$out" | grep -c '^  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob ')" 4 \
       "rule 9 replayed each acceptance run and names the driver's blob (R40)"

echo; echo "## evidence.py check-run on every run (boot-test rules included)"
n=0
for d in "$R"/*/; do
  d=${d%/}
  o=$(python3 -I host/evidence.py check-run "$d"); c=$?
  echo "$o"
  [ "$c" = 0 ] && n=$((n + 1))
done
expect "$n" "$runs" "check-run PASS on every run"

echo; echo "## A1: the acceptance sim runs (the card's is the one at ${FINAL:0:7}, the close run the one at ${CLOSE:0:7}; the R34 and R37 runs stay as evidence)"
card=$(run_at sim "$FINAL")
close=$(run_at sim "$CLOSE")
expect "$([ -n "$card" ] && echo one)" one "one sim run at ${FINAL:0:7}, the card's"
expect "$([ -n "$close" ] && basename "$close")" "$(basename "$(runs_of sim | tail -1)")" "the close run (R44) is the latest sim run, at ${CLOSE:0:7}"
for sim in $(runs_of sim); do
  s=$(basename "$sim")
  expect "$(sed -n 's/^status=//p' "$sim/result.txt")" COMPLETE "$s status=COMPLETE"
  expect "$(sed -n 's/^mutant=//p' "$sim/deploy-manifest.txt")" none "$s built without a mutant"
  expect "$(lines "$sim" | grep -c '^TESTS total=21 pass=21 fail=0 inconclusive=0$')" 1 "$s: TESTS total=21 pass=21 fail=0 inconclusive=0"
  expect "$(lines "$sim" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "$s: DONE rc=0"
  lines "$sim" | grep -E '^TEST (S2|S5|S6) ' | cut -c1-200
done
expect "$(lines "$card" | grep -c '^=== CRASHLAB BEGIN simd.S2-early$')" 1 "the card's run has the S2-early section (B-T02-06)"
expect "$(lines "$close" | grep -c '^=== CRASHLAB BEGIN simd.S2-early$')" 1 "the close run has the S2-early section"

echo; echo "## A2: trace-hashes on each acceptance sim run"
field() { printf '%s\n' "$1" | awk -v s="$2" -v k="$3" '$1 == s { for (i = 2; i <= NF; i++) if (index($i, k "=") == 1) print substr($i, length(k) + 2) }'; }
replays=
for sim in $(runs_of sim); do
  s=$(basename "$sim")
  echo "\$ python3 -I host/evidence.py trace-hashes $sim"
  th=$(python3 -I host/evidence.py trace-hashes "$sim"); rc=$?
  echo "$th"; echo "rc=$rc"
  expect "$rc" 0 "$s: trace-hashes exit 0 (the markers of every simd section clean)"
  for k in plant_sha256 accept_log_sha256; do
    x=$(field "$th" simd.S4-replay1 $k); y=$(field "$th" simd.S4-replay2 $k)
    [ -n "$x" ] && expect "$x" "$y" "$s: S4-replay1 and S4-replay2 same $k" || { echo "CHECK FAIL  $s: S4-replay1 $k missing"; bad=1; }
    x=$(field "$th" simd.S4-live $k); y=$(field "$th" simd.S4-live-replay $k)
    [ -n "$x" ] && expect "$x" "$y" "$s: S4-live and S4-live-replay same $k" || { echo "CHECK FAIL  $s: S4-live $k missing"; bad=1; }
  done
  replays="$replays $(field "$th" simd.S4-replay1 plant_sha256)"
done
expect "$(printf '%s\n' $replays | sort -u | wc -l)" 1 "the S4 replays' plant hash is the same in all four sim runs (same fixture; old and new core)"

echo; echo "## A3: at ${FINAL:0:7}, each of m1-m15 makes at least one test FAIL"
for m in m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15; do
  d=$(run_at "sim-$m" "$FINAL")
  [ -n "$d" ] && [ -s "$d/result.txt" ] || { echo "CHECK FAIL  no single run of $m at ${FINAL:0:7}"; bad=1; continue; }
  st=$(sed -n 's/^status=//p' "$d/result.txt")
  mu=$(sed -n 's/^mutant=//p' "$d/deploy-manifest.txt")
  i=$(lines "$d" | grep -E '^TEST [TS][0-9]+ INCONCLUSIVE ' | awk '{print $2}' | tr '\n' ' ')
  echo "$m $(basename "$d") status=$st mutant=$mu $(lines "$d" | grep '^TESTS ') FAIL: $(fails "$d") INCONCLUSIVE: ${i:-none}"
  expect "$st/$mu" "COMPLETE/$m" "$m: status COMPLETE, built as $m"
  [ -n "$(fails "$d")" ] && echo "CHECK PASS  $m caught" || { echo "CHECK FAIL  $m survives (no test FAIL)"; bad=1; }
done
echo "## A3 history: the R34 runs at ${L2:0:7} (m1-m13), and each red/green pair"
for m in m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13; do
  d=$(run_at "sim-$m" "$L2")
  [ -n "$d" ] && [ -n "$(fails "$d")" ] && echo "CHECK PASS  $m at ${L2:0:7} caught ($(fails "$d"))" || { echo "CHECK FAIL  $m at ${L2:0:7}"; bad=1; }
done
red=$(run_at sim-m14 "$M14"); green=$(run_at sim-m14 "$T1011")
expect "$(verdict "$red" T10)/$(verdict "$red" T11)" "PASS/PASS" "m14 red ($(basename "$red")): T10 and T11 PASS (the gap, R36 5b)"
expect "$(fails "$red")" "S5 " "m14 red: its only FAIL is S5 (timing; not a catch, R37 point 1)"
expect "$(verdict "$green" T10)/$(verdict "$green" T11)" "FAIL/FAIL" "m14 green ($(basename "$green")): T10 and T11 FAIL"
expect "$(simd_of "$red")" "$(simd_of "$green")" "m14: the same simd bytes red and green (only sim_test changed)"
m13a=$(run_at sim-m13 "$L2"); m13b=$(run_at sim-m13 "$R38")
expect "$(verdict "$m13b" T10)/$(verdict "$m13b" T11)" "FAIL/FAIL" "m13 with the changed T10/T11 ($(basename "$m13b")): T10 and T11 FAIL"
expect "$(simd_of "$m13a")" "$(simd_of "$m13b")" "m13: the same simd bytes at ${L2:0:7} and ${R38:0:7} (only sim_test changed)"
m15a=$(run_at sim-m15 "$M15R"); m15b=$(run_at sim-m15 "$FINAL")
expect "$(lines "$m15a" | grep -c '^TESTS total=21 pass=21 fail=0 inconclusive=0$')" 1 "m15 red ($(basename "$m15a")): 21/21 PASS, m15 survives S2 as it was (R39 U1)"
expect "$(fails "$m15b")" "S2 " "m15 green ($(basename "$m15b")): S2 FAIL (B-T02-06)"
test_line "$m15b" S2 | cut -c1-220
expect "$(simd_of "$m15a")" "$(simd_of "$m15b")" "m15: the same simd bytes red and green (only sim_test and the fixtures changed)"
expect "$(grep -c '^core equivalence: IDENTICAL' docs/evidence/T-02/mutant-equivalence.txt)" 14 \
       "mutant-equivalence.txt: the wall-free core, and 13 mutant patches, give the same host output as before (B-T02-03)"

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
printf '%s\n' "$pc" | grep -E '^(EQUAL|DIFFER|FAIL) |^s5 plant'; echo "rc=$rc"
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

echo; echo "## A6: the feature runs and the boot test (R34, at ${L2:0:7}; not re-run in R39, see below)"
ft=$(run_at features "$L2"); sp=$(run_at secpol "$L2"); tr=$(run_at trace "$L2"); bt=$(run_at boot-test "$L2")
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
S=docs/evidence/T-02/second-clone
for b in fc_disconnect fc_msgpass fc_prio fc_procdeath fc_resmgr fc_secpol fc_sigstop fc_timer fc_trace hello; do
  h=$(awk -v b=$b '$2 == b {print $1}' "$S/r39-u18-sha256.txt")
  n=0; for d in "$ft" "$sp" "$tr" "$bt"; do grep -qx "$h  stage/bin/$b" "$d/deploy-manifest.txt" && n=$((n + 1)); done
  expect "$n" 4 "$b at ${FINAL:0:7} (R39 U18) is byte-identical to the 4 R34 feature/boot-test runs' (so they needed no re-run, R40)"
done

echo; echo "## Regression: the T-01b runs (historical target-test suite, R32 Q7) still pass the A6 checker"
o=$(python3 -I host/a6_check.py docs/evidence/T-01b/runs); rc=$?
echo "\$ python3 -I host/a6_check.py docs/evidence/T-01b/runs"; echo "$o"; echo "rc=$rc"
expect "$rc" 0 "a6_check on the T-01b runs exit 0"

echo; echo "## L2: the committed second-clone comparisons"
for f in red-compare.txt green-compare.txt r39-compare.txt; do [ -s "$S/$f" ] || { echo "CHECK FAIL  missing $S/$f"; bad=1; }; done
grep -h '^files=' "$S/red-compare.txt" "$S/green-compare.txt" "$S/r39-compare.txt"
expect "$(grep -c '^files=14 same=0 differ=14$' "$S/red-compare.txt")" 1 "red (runs 1-2, 10d904f): 14 of 14 differ"
expect "$(grep -c '^files=14 same=14 differ=0$' "$S/green-compare.txt")" 1 "green (runs 21-22, ${L2:0:7}): 14 of 14 identical"
expect "$(grep -c '^files=14 same=14 differ=0$' "$S/r39-compare.txt")" 1 "R39 U18-U19 (${FINAL:0:7}): 14 of 14 identical"
expect "$(simd_of "$card")" "$(awk '$2 == "simd" {print $1}' "$S/r39-u18-sha256.txt")" "the card's sim run's simd is the U18 build's simd"

echo; echo "## R44: the close run exercises R42/R43's Makefile and src_stamp paths on a real image build"
expect "$(commit_of "$close")" "$CLOSE" "the close run was built at ${CLOSE:0:7}"
expect "$(git diff --stat "$FINAL" "$CLOSE" -- target/ | wc -l)" 0 "target/ is unchanged from ${FINAL:0:7} to ${CLOSE:0:7}"
expect "$(simd_of "$close")" "$(simd_of "$card")" "the close run's simd is byte-identical to the card run's"
expect "$(grep -c '^git_env_removed=' "$close/make-output.txt")" 2 "make sim's git-guard ran twice and named the GIT_* variables it removed (R43)"
for k in git_modified_tracked_files git_untracked_target_files src_blob_mismatches stage_blob_mismatches; do
  expect "$(sed -n "s/^$k=//p" "$close/deploy-manifest.txt")" 0 "the close run's manifest: $k=0 (src_stamp.py on the real build)"
done

echo
[ "$bad" = 0 ] && echo "acceptance checks: PASS" || echo "acceptance checks: FAIL"
exit "$bad"
