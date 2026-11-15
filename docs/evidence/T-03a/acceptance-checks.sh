#!/bin/bash
# T-03a (card acceptance A1-A6; R50, R51, R56): the mechanical checks on every T-03a run.
# - a6_check (rules 1-11 and Q12) and check-run on every run.
# - A1: the acceptance lab run. A2: the log rule on its LOG lines, and L2.
# - A3: the lab mutant runs and their greens. A4: docs and make host-test.
# - A5: one runner and one simd hash, three controller hashes, the __QNXNTO__ answer.
# - A6: make sim 21/21, the feature runs and the boot test, the second-clone build.
# - The regressions: a6 on the T-02 and T-01b runs. R56's device wait, and R51's 0-byte write.
# Runs are picked by the commit they were built at (each run's manifest git_commit) and by a clean tree, never by date.
# Host only. Runs in a plain shell with no TMPDIR set (R57a): it makes its own scratch dir with mktemp below, and
# a6's rule 9 builds its host programs under build/ and its own temp (a6 falls back to /tmp when TMPDIR is unset).
# Usage, from the repository root: docs/evidence/T-03a/acceptance-checks.sh
# Prints each command and its output; exit 0 only if every check below gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
# R42/R43: a6's rule 9 refuses to run with any GIT_* variable set; everything below runs with them removed.
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"
# R57a (T-03b R84): this script must run in a plain shell with no TMPDIR set. Make our own scratch dir and clean it up.
TMP=$(mktemp -d "${TMPDIR:-/tmp}/t03a-acc.XXXXXX") || exit 2
trap 'rm -rf -- "${TMP:?}"' EXIT
E=docs/evidence/T-03a
R=$E/runs
FINAL=5d95174dd03422e6b6b0220627bbf60e62cbdcf8    # R56: the card's code; U1-U15 after the device-wait fix
PRE=3e1784297530d1eb9670255092088eca3b6ed5c1      # R51: the first U1 (stopped, stop-u1.md); R56's red
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
commit_of() { sed -n 's/^git_commit=//p' "$1/deploy-manifest.txt"; }
dirty_of() { sed -n 's/^git_modified_tracked_files=//p' "$1/deploy-manifest.txt"; }
runs_of() { ls -d "$R/$1"-2[0-9]* 2>/dev/null | grep -E "/$1-[0-9]{8}T[0-9]{6}Z$"; }
run_at() {   # run_at SUITE COMMIT: the one run of that suite built at that commit from a clean tree (empty if not one)
  local found=() d
  for d in $(runs_of "$1"); do [ "$(commit_of "$d")" = "$2" ] && [ "$(dirty_of "$d")" = 0 ] && found+=("$d"); done
  [ "${#found[@]}" = 1 ] && echo "${found[0]}"
}
# serial.log keeps the guest console's CRLF line ends: strip the CR before anchoring a whole line.
lines() { tr -d '\r' < "$1/serial.log"; }
verdict() { lines "$1" | grep -E "^TEST $2 " | awk '{print $3}'; }
fails() { lines "$1" | grep -E '^TEST [CLD][0-9] FAIL ' | awk '{print $2}' | tr '\n' ' '; }
incs() { lines "$1" | grep -E '^TEST [CLD][0-9] INCONCLUSIVE ' | awk '{print $2}' | tr '\n' ' '; }
man_sha() { grep " stage/bin/$2\$" "$1/deploy-manifest.txt" | cut -d' ' -f1; }

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh host/a6_check.py host/evidence.py host/features_table.py tests/host/sim_replay.c \
         docs/evidence/T-02/second-clone/compare.sh; do
  echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done
runs=$(ls -d "$R"/*/ | wc -l)
echo "run folders in $R: $runs"
expect "$runs" 15 "15 run folders (1 before R56; 14 after: 9 lab, sim, features, boot-test, secpol, trace)"
declare -A per
for d in "$R"/*/; do c=$(commit_of "${d%/}"); per[$c]=$(( ${per[$c]:-0} + 1 )); done
expect "${per[$PRE]:-0}/${per[$FINAL]:-0}/${#per[@]}" "1/14/2" "runs per commit: ${PRE:0:7} 1, ${FINAL:0:7} 14, no other"

echo; echo "## evidence.py check-run on every run"
n=0; failed=""
for d in "$R"/*/; do
  d=${d%/}
  o=$(python3 -I host/evidence.py check-run "$d"); c=$?
  echo "$o"
  if [ "$c" = 0 ]; then n=$((n + 1)); else failed="$failed$(basename "$d") "; fi
done
expect "$n" 14 "check-run PASS on 14 of 15 runs"
expect "$failed" "lab-m16-20261113T152925Z " "the one check-run FAIL is lab-m16-20261113T152925Z (R21: built with pre-run.txt modified, the builder's mistake; mutation.md)"

echo; echo "## A6 checker on every T-03a run (rules 1-11 and Q12; unmutated lab and sim runs are acceptance runs)"
out=$(python3 -I host/a6_check.py "$R"); rc=$?
echo "\$ python3 -I host/a6_check.py $R"; echo "$out"; echo "rc=$rc"
expect "$rc" 1 "a6_check exit 1: two mutant runs are refused (below)"
expect "$(printf '%s\n' "$out" | grep -c '^A6 FAIL run=')" 2 "exactly two runs refused"
expect "$(printf '%s\n' "$out" | grep -A1 '^A6 FAIL run=lab-m16-20261113T152925Z ' | grep -c 'modified tracked files (1) (R21)')" 1 \
       "refused: lab-m16-20261113T152925Z, for R21 only (the builder's mistake)"
expect "$(printf '%s\n' "$out" | grep -A1 '^A6 FAIL run=lab-m19-20261113T154202Z ' | grep -c 'Q12: TEST L2 FAIL has no trace_sha256')" 1 \
       "refused: lab-m19-20261113T154202Z, for Q12 only (L2's TEST line truncated: finding F-2, mutation.md)"
expect "$(printf '%s\n' "$out" | grep -c '^  - ')" 2 "no other a6 problem in any run"
expect "$(printf '%s\n' "$out" | grep -c '(acceptance)$')" 2 "two acceptance runs: the lab run and the sim run"
expect "$(printf '%s\n' "$out" | grep -c "^  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob .*; core ${FINAL:0:7}:target/include$")" 2 \
       "rule 9 replayed both acceptance runs through the run commit's core"

echo; echo "## A1: the acceptance lab run (U8)"
lab=$(run_at lab "$FINAL")
expect "$([ -n "$lab" ] && echo one)" one "one lab run at ${FINAL:0:7} from a clean tree: $(basename "${lab:-none}")"
grep -E '^(status|reason)=' "$lab/result.txt"
expect "$(sed -n 's/^status=//p' "$lab/result.txt")" COMPLETE "the lab run is COMPLETE"
expect "$(sed -n 's/^mutant=//p' "$lab/deploy-manifest.txt")" none "no mutant"
lines "$lab" | grep -E '^(TEST|TESTS) ' | cut -c1-160
expect "$(lines "$lab" | grep -E '^TESTS ')" "TESTS total=12 pass=12 fail=0 inconclusive=0" "TESTS 12/12 PASS"
for t in C1 C2 C3 C4 C5 C6 C7 C8; do expect "$(verdict "$lab" "$t")" PASS "$t PASS (the expected plant fact held)"; done
expect "$(lines "$lab" | grep -c '^=== CRASHLAB DONE rc=0$')" 1 "DONE rc=0"
expect "$(printf '%s\n' "$out" | grep -c "^A6 PASS run=$(basename "$lab") (acceptance)$")" 1 "a6 PASS on the lab run as an acceptance run"

echo; echo "## A2: the log rule on every LOG line of the lab run, and row L2 (the S5 limits while a writer is blocked)"
lines "$lab" > "$TMP/t03a-lab.log"
a2=$(python3 -I - "$TMP/t03a-lab.log" <<'PY'
import re, sys
sec, L, total, n, bad = None, None, None, 0, []
for l in open(sys.argv[1], encoding="utf-8"):
    l = l.rstrip("\n")
    m = re.match(r"^=== CRASHLAB BEGIN (simd\.\S+)$", l)
    if m:
        sec, L, total = m.group(1), None, None
        continue
    if sec is None:
        continue
    if l.startswith("=== CRASHLAB END "):
        sec = None
    elif l.startswith("SCENARIO "):
        kv = dict(x.split("=", 1) for x in l.split()[1:] if "=" in x)
        L, total = int(kv.get("log_latency_ticks", "0")), int(kv["ticks_total"])
    elif l.startswith("LOG ") and "-replay" not in sec:
        _, tick, nbytes, outcome, done = l.split()
        a = int(tick)
        n += 1
        ok = {"replied": lambda: int(done) == a + L, "lost": lambda: int(done) == a + L,
              "unblocked": lambda: a <= int(done) < a + L, "closed": lambda: a <= int(done) < a + L,
              "end": lambda: done == "none" and a + L > total}[outcome]()
        if not ok:
            bad.append("%s: %s (L=%d)" % (sec, l, L))
print("log_lines=%d broken=%d" % (n, len(bad)))
for b in bad[:5]:
    print("  " + b)
PY
)
echo "$a2"
expect "$(printf '%s\n' "$a2" | head -1 | sed 's/log_lines=[0-9]* //')" "broken=0" "every live LOG line obeys the rule for its section's L (replied/lost at a+L; unblocked/closed in [a, a+L); end only past the run)"
expect "$(printf '%s\n' "$a2" | head -1 | sed -n 's/^log_lines=\([0-9]*\) .*/\1/p' | awk '$1 > 0 {print "some"}')" some "there are LOG lines to check"
expect "$(verdict "$lab" L2)" PASS "L2 PASS (writes replied exactly L ticks after acceptance; the tick grid's S5 limits held)"
lines "$lab" | grep -E '^TEST L2 ' | cut -c1-200
expect "$(awk '/^=== CRASHLAB BEGIN simd.L2$/{f=1} f&&/^SUMMARY /{print; exit}' "$TMP/t03a-lab.log" | grep -o ' stall=[0-9]*')" " stall=0" "no STALL line in L2's section"

echo; echo "## A3: the lab mutant runs at ${FINAL:0:7} (mutation.md); each FAIL row is PASS in the lab run (its green)"
for m in m16 m17 m18 m19 m20 m21 m1; do
  d=$(run_at "lab-$m" "$FINAL")
  expect "$([ -n "$d" ] && echo one)" one "lab-$m: one run at ${FINAL:0:7} from a clean tree: $(basename "${d:-none}")"
  [ -n "$d" ] || continue
  expect "$(sed -n 's/^status=//p' "$d/result.txt")/$(sed -n 's/^mutant=//p' "$d/deploy-manifest.txt")" "COMPLETE/$m" "lab-$m COMPLETE, built as $m"
  f=$(fails "$d")
  echo "        $m FAIL: ${f:-none}   INCONCLUSIVE: $(incs "$d")   $(lines "$d" | grep -E '^TESTS ')"
  expect "$([ -n "$f" ] && echo caught)" caught "$m makes at least one row FAIL"
  for t in $f; do
    [ "$(verdict "$lab" "$t")" = PASS ] || { echo "CHECK FAIL  $m: $t is not PASS in the lab run"; bad=1; }
  done
done
d=$(run_at lab-m1 "$FINAL")
expect "$(verdict "$d" C5)" FAIL "make lab MUTANT=m1 turns C5 into FAIL (card A3)"
pre=$(ls -d "$R"/lab-m16-* | while read -r x; do [ "$(commit_of "$x")" = "$PRE" ] && echo "$x"; done)
expect "$(lines "$pre" | grep -E '^TESTS ')" "TESTS total=12 pass=0 fail=0 inconclusive=12" \
       "R56's red: the U1 run at ${PRE:0:7} ($(basename "$pre")) has every row INCONCLUSIVE (stop-u1.md)"

echo; echo "## R56: the device wait in the lab run; R51: L1's 0-byte write"
expect "$(lines "$lab" | grep -c '^runner: device_wait path=/dev/sim/ctl result=ok errno=[A-Z0-9a-z]* elapsed_ms=[0-9]*$')" 10 \
       "10 runner rows, each 'runner: device_wait path=/dev/sim/ctl result=ok ...'"
expect "$(lines "$lab" | grep -c '^runner: device_wait ' )" 10 "no other device_wait line"
expect "$(lines "$lab" | grep -E '^TEST L1 ' | grep -c ' device_wait path=/dev/sim/ctl result=ok errno=[A-Z]* elapsed_ms=[0-9]* ')" 1 "L1 notes its wait (path, result, last errno, elapsed time)"
z=$(lines "$lab" | grep -E '^TEST L1 ' | grep -o ' zero_write=[a-z0-9]*')
echo "        L1:$z"
expect "$(echo "$z" | grep -cE '^ zero_write=(einval|rc0)$')" 1 "L1 records which 0-byte-write result it got (R51)"

echo; echo "## A4: the documents and the host tests"
for f in docs/device-contract.md docs/scenario-format.md docs/trace-format.md docs/controller-guide.md; do
  expect "$([ -s "$f" ] && echo present)" present "$f present"
done
expect "$(grep -c '/dev/sim/log' docs/device-contract.md | awk '$1 > 0 {print "yes"}')" yes "device-contract.md documents /dev/sim/log"
expect "$(grep -c 'log_latency_ticks' docs/scenario-format.md | awk '$1 > 0 {print "yes"}')" yes "scenario-format.md documents log_latency_ticks"
expect "$(grep -cE '^(LOG|FAULT) ' docs/trace-format.md | awk '$1 > 0 {print "yes"}')" yes "trace-format.md shows LOG and FAULT lines"
ht=$(make host-test 2>&1 | tail -1)
echo "\$ make host-test   ->   $ht"
expect "$(echo "$ht" | grep -cE '^host-test: PASS \([0-9]+ tests, 0 skipped\)$')" 1 "make host-test PASS (includes test_contract_doc: the headers against the contract)"

echo; echo "## A5: one runner and one simd hash across C1-C8; three controller hashes; __QNXNTO__"
a5=$(python3 -I - "$TMP/t03a-lab.log" "$lab/deploy-manifest.txt" <<'PY'
import re, sys
log, man = open(sys.argv[1], encoding="utf-8").read(), open(sys.argv[2], encoding="utf-8").read()
mh = dict((p, h) for h, p in re.findall(r"(?m)^([0-9a-f]{64})  stage/bin/(\S+)$", man))
lab = dict(x.split("=", 1) for x in re.search(r"(?m)^LAB (.*)$", log).group(1).split())
runs = {}
for name, body in re.findall(r"(?ms)^=== CRASHLAB BEGIN runner\.(\S+)\n(.*?)^=== CRASHLAB END runner\.", log):
    m = re.search(r"(?m)^RUN (.*)$", body)
    runs[name] = dict(x.split("=", 1) for x in m.group(1).split())
c = {k: v for k, v in runs.items() if k.startswith("C")}
print("runner_sha256 %s manifest_match=%s" % (lab["runner_sha256"], lab["runner_sha256"] == mh.get("runner")))
print("simd_sha256 %s manifest_match=%s" % (lab["simd_sha256"], lab["simd_sha256"] == mh.get("simd")))
print("C rows=%d simd_hashes=%d all_lab_simd=%s" % (len(c), len({r["simd_sha256"] for r in c.values()}),
                                                     all(r["simd_sha256"] == lab["simd_sha256"] for r in runs.values())))
ctl = {}
for r in c.values():   # A5 is about C1-C8; L2 and L3 run lab_test's log_client, reported on its own line
    ctl.setdefault(r["controller"], set()).add(r["controller_sha256"])
for name in sorted(ctl):
    print("controller %s hashes=%d %s manifest_match=%s" % (name, len(ctl[name]), sorted(ctl[name])[0][:16],
                                                            ctl[name] == {mh.get(name)}))
other = sorted({(r["controller"], r["controller_sha256"][:16]) for k, r in runs.items() if not k.startswith("C")})
print("L rows run: %s" % ", ".join("%s %s" % x for x in other))
print("controllers=%d distinct_hashes=%d" % (len(ctl), len(set().union(*ctl.values()))))
PY
)
echo "$a5"
expect "$(printf '%s\n' "$a5" | grep -c 'manifest_match=True')" 5 "runner, simd and the 3 controllers match the manifest"
expect "$(printf '%s\n' "$a5" | grep -o 'C rows=[0-9]* simd_hashes=[0-9]* all_lab_simd=[A-Za-z]*')" "C rows=8 simd_hashes=1 all_lab_simd=True" \
       "C1-C8: one simd hash, the LAB line's (one runner binary: the LAB line names one)"
expect "$(printf '%s\n' "$a5" | tail -1)" "controllers=3 distinct_hashes=3" "three controllers, three hashes"
new="target/runner target/controllers target/tests/lab_test.c target/tests/log_client.c target/include/ctrl_core.h target/include/lab_judge.h target/include/sim_log.h target/include/sim_ctl.h"
# shellcheck disable=SC2086
expect "$(grep -rc '__QNXNTO__' $new | awk -F: '{s += $NF} END {print s + 0}')" 0 "no new T-03a file uses __QNXNTO__ (deprecated: the Manifests page)"
expect "$(grep -c 'topic/manifests.html' $E/plan.md | awk '$1 > 0 {print "cited"}')" cited "plan.md cites the QNX 8.0 Manifests page"

echo; echo "## A6: no regression"
sim=$(run_at sim "$FINAL")
expect "$([ -n "$sim" ] && echo one)" one "one sim run at ${FINAL:0:7}: $(basename "${sim:-none}")"
expect "$(sed -n 's/^status=//p' "$sim/result.txt")" COMPLETE "sim run COMPLETE"
expect "$(lines "$sim" | grep -E '^TESTS ')" "TESTS total=21 pass=21 fail=0 inconclusive=0" "make sim 21/21 PASS"
expect "$(printf '%s\n' "$out" | grep -c "^A6 PASS run=$(basename "$sim") (acceptance)$")" 1 "a6 PASS on the sim run as an acceptance run"
ft=$(run_at features "$FINAL"); sp=$(run_at secpol "$FINAL"); tr=$(run_at trace "$FINAL"); bt=$(run_at boot-test "$FINAL")
for d in "$ft" "$sp" "$tr" "$bt"; do
  expect "$(sed -n 's/^status=//p' "$d/result.txt")" COMPLETE "$(basename "${d:-none}") COMPLETE"
done
expect "$(lines "$bt" | grep -c '^hello from crashlab: QNX')" 1 "boot-test: the hello line"
echo "\$ python3 -I host/features_table.py $ft $sp $tr"
tab=$(python3 -I host/features_table.py "$ft" "$sp" "$tr"); rc=$?
echo "$tab"
expect "$rc" 0 "features_table exit 0"
expect "$(printf '%s\n' "$tab" | grep -c '^| .* | PASS | ')" 9 "features_table: 9 PASS rows"
expect "$(printf '%s\n' "$tab" | grep -cE '^\| .* \| (FAIL|INCONCLUSIVE|NOT AVAILABLE) \| ')" 0 "features_table: no other verdict"
S=$E/second-clone
cat "$S/compare.txt"
expect "$(grep -c '^files=20 same=20 differ=0$' "$S/compare.txt")" 1 "L2: the second clone's 20 binaries are identical (U14, U15)"
expect "$(grep ' simd$' "$S/u14-sha256.txt" | cut -d' ' -f1)" "$(man_sha "$lab" simd)" "U14's simd is the lab run's simd"
expect "$(grep ' runner$' "$S/u14-sha256.txt" | cut -d' ' -f1)" "$(man_sha "$lab" runner)" "U14's runner is the lab run's runner"

echo; echo "## Regression: a6 on the T-02 and T-01b runs (the same a6 that checks T-03a)"
for c in T-02 T-01b; do
  o=$(python3 -I host/a6_check.py "docs/evidence/$c/runs"); rc=$?
  echo "\$ python3 -I host/a6_check.py docs/evidence/$c/runs   ->   $(printf '%s\n' "$o" | tail -1)"
  expect "$rc" 0 "a6_check on the $c runs exit 0"
done

echo; echo "## trace-hashes: the lab run (determinism.md) and the sim run's S4"
for d in "$lab" "$sim"; do
  echo "\$ python3 -I host/evidence.py trace-hashes $d"
  python3 -I host/evidence.py trace-hashes "$d"
done
th=$(python3 -I host/evidence.py trace-hashes "$lab")
p7=$(printf '%s\n' "$th" | grep '^simd.C7 ' | grep -o 'plant_sha256=[0-9a-f]* accept_log_sha256=[0-9a-f]*')
p7r=$(printf '%s\n' "$th" | grep '^simd.C7-replay ' | grep -o 'plant_sha256=[0-9a-f]* accept_log_sha256=[0-9a-f]*')
expect "$([ -n "$p7" ] && [ "$p7" = "$p7r" ] && echo equal)" equal "C7-replay's plant and accept-log hashes are C7's (D1)"
expect "$(verdict "$lab" D1)" PASS "D1 PASS (C7 replayed on the target)"
for d in $(for m in m16 m17 m18 m19 m20 m21 m1; do run_at "lab-$m" "$FINAL"; done) "$lab"; do
  t=$(python3 -I host/evidence.py trace-hashes "$d")
  a=$(printf '%s\n' "$t" | grep '^simd.C7 ' | grep -o 'plant_sha256=[0-9a-f]* accept_log_sha256=[0-9a-f]*')
  b=$(printf '%s\n' "$t" | grep '^simd.C7-replay ' | grep -o 'plant_sha256=[0-9a-f]* accept_log_sha256=[0-9a-f]*')
  r="$(verdict "$d" D1)"
  echo "        $(basename "$d"): D1 $r; C7 ${a:0:30}... C7-replay ${b:0:30}..."
  if [ "$r" = PASS ] && [ "$a" != "$b" ]; then echo "CHECK FAIL  $(basename "$d"): D1 PASS but the hashes differ"; bad=1; fi
done
s4=$(python3 -I host/evidence.py trace-hashes "$sim")
r1=$(printf '%s\n' "$s4" | grep '^simd.S4-replay1 ' | grep -o 'plant_sha256=[0-9a-f]*')
r2=$(printf '%s\n' "$s4" | grep '^simd.S4-replay2 ' | grep -o 'plant_sha256=[0-9a-f]*')
expect "$r1" "$r2" "S4: the two replays' plant hashes are equal"
expect "${r1:13:16}" "6b0ff5df68d3b1f3" "S4: the replays' plant hash is T-02's (docs/evidence/T-02/determinism.md)"

echo
if [ "$bad" = 0 ]; then echo "acceptance-checks: PASS (every check above gave its expected result)"; else echo "acceptance-checks: FAIL"; fi
exit "$bad"
