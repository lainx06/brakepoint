#!/bin/bash --norc
# red-green.sh (T-07b M2, NEXT 79 step 2, R346): the red and the green record of M2's tests.
#   red:   the tests of this milestone (the new tests/host/test_ham_conf.py, test_t07b_runner_report.py and
#          test_t07b_spawn_source.py, and the changed test_run_faults.py and test_runner_source.py), with their host
#          harnesses (tests/host/run_faults_host.c, ham_conf_host.c) and the Q-D3 record (tests/host/
#          t07b_report_base.txt), on HEAD's code: `git archive HEAD` of target, tests/host, docs (without
#          docs/evidence) and the two mutant folders, into build/t07b/m2/red-tree (emptied first), with those files
#          copied in from the working tree. HEAD must be M1's commit (its runner has no F8, no set-up, no spawn checks).
#   green: the same five modules on the working tree (M2's code).
# Each module runs alone, under env -i with PATH=/usr/bin:/bin, HOME, LANG and the caller's TMPDIR only if it is set
# (the sandbox's scratch; never a path in the repository), by python3 -B -W ignore::ResourceWarning -m unittest -v,
# with stdin from /dev/null and a timeout. Every module that builds a host harness builds it from scratch in a new
# temporary folder, so each run is a clean build. The records go to build/t07b/m2/<side>/ (emptied first):
# <side>-<module>.txt, with the home folder's path written as ~ (replaced as data, python3 -I), and <side>-inputs.txt
# (HEAD, the tree, the sha256 of every input file, gcc's and python3's versions, each exit code).
# Usage (repository root): bash --norc docs/evidence/T-07b/m2/red-green.sh red|green
set -u -o pipefail   # pipefail: a failed git archive fails its pipe
[ -f docs/tasks/T-07b.md ] || { echo "red-green: run me from the repository root"; exit 1; }
side=${1:-}
case "$side" in
  red|green) ;;
  *) echo "red-green: usage: red-green.sh red|green"; exit 1 ;;
esac
TESTS=(tests/host/test_run_faults.py tests/host/test_ham_conf.py tests/host/test_t07b_runner_report.py
       tests/host/test_t07b_spawn_source.py tests/host/test_runner_source.py)
TDATA=(tests/host/run_faults_host.c tests/host/ham_conf_host.c tests/host/t07b_report_base.txt)
CODE=(target/include/run_faults.h target/include/ham_conf.h target/include/lab_spawn.h target/image/ham.conf
      target/runner/runner.c target/runner/ham_setup.c)
OUT=build/t07b/m2/$side
mkdir -p -- "$OUT"
rm -f -- "${OUT:?}"/*.txt
for f in "${TESTS[@]}" "${TDATA[@]}"; do
  [ -s "$f" ] || { echo "red-green: no $f"; exit 1; }
done
if [ "$side" = red ]; then
  T=build/t07b/m2/red-tree
  rm -rf -- "${T:?}"
  mkdir -p -- "$T"
  # two archives: an exclusion (:!docs/evidence) also drops a folder named beside it (red run 1 lost the mutants)
  git archive HEAD target tests/host docs ':!docs/evidence' | tar -x -C "$T" || { echo "red-green: archive 1"; exit 1; }
  git archive HEAD docs/evidence/T-02/mutants docs/evidence/T-03a/mutants | tar -x -C "$T" ||
    { echo "red-green: archive 2"; exit 1; }
  for f in "${TESTS[@]}" "${TDATA[@]}"; do
    cp -- "$f" "$T/$f" || exit 1
  done
  ROOT=$T
else
  ROOT=.
fi
envs=(PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8)
[ -n "${TMPDIR:-}" ] && envs+=(TMPDIR="$TMPDIR")
{
  echo "side=$side head=$(git rev-parse HEAD) tree=$([ "$side" = red ] && echo build/t07b/m2/red-tree || echo working)"
  echo "gcc: $(env -i "${envs[@]}" gcc --version < /dev/null | head -n 1)"
  echo "python3: $(env -i "${envs[@]}" python3 --version < /dev/null 2>&1)"
  for f in "${TESTS[@]}" "${TDATA[@]}" "${CODE[@]}"; do
    [ -s "$ROOT/$f" ] || { echo "MISSING $f"; continue; }
    echo "$(sha256sum < "$ROOT/$f" | cut -d' ' -f1)  $f"
  done
} > "$OUT/$side-inputs.txt"
fail=0
for f in "${TESTS[@]}"; do
  m=$(basename "$f" .py)
  ( cd "$ROOT/tests/host" && env -i "${envs[@]}" timeout --kill-after=10 600 python3 -B -W ignore::ResourceWarning \
      -m unittest -v "$m" < /dev/null ) > "$OUT/raw-$m.txt" 2>&1
  rc=$?
  echo "$m exit=$rc" >> "$OUT/$side-inputs.txt"
  [ "$rc" = 0 ] || fail=1
  python3 -I -c 'import sys
h = sys.argv[1]
t = open(sys.argv[2], encoding="utf-8", errors="surrogateescape").read()
open(sys.argv[3], "w", encoding="utf-8", errors="surrogateescape").write(t.replace(h, "~") if h else t)' \
    "$HOME" "$OUT/raw-$m.txt" "$OUT/$side-$m.txt" < /dev/null || exit 1
  rm -f -- "${OUT:?}/raw-$m.txt"
  echo "red-green: $side $m exit=$rc; $(tail -n 1 "$OUT/$side-$m.txt")"
done
echo "red-green: $side overall=$([ "$fail" = 0 ] && echo all-OK || echo some-FAILED)"
