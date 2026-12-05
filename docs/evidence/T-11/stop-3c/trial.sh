#!/bin/bash --norc
# T-11 stop 3c trial (NEXT 97 items 2, 3; R367): what R367's two changes do to the tests, in a trial clone at 3f96ce8
# (the working tree is not changed). Usage (repository root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/stop-3c/trial.sh
# Refuses to run if build/t11/trial3c or the record exists (remove them first). Clones the repository into
# build/t11/trial3c (git clone --no-hardlinks, then checkout 3f96ce8), then:
#   A1  runner.c's RUN line gains R367's field in its words, the folder of SIM_CTL_PATH (edit_run.py ctl), and
#       test_t07b_runner_report runs; the file is restored (git checkout).
#   A2  the same with the literal /dev/sim (edit_run.py literal), a form that harness can build; restored.
#   B1  the overflow half's test and driver (this folder's test_t11_launch.py, run_launch_host.c) on 3f96ce8's code:
#       test_t11_launch runs (red expected).
#   B2  patch_3c_overflow.py applied in the clone; test_t11_launch and every other host test module whose file names
#       runner.c (grep -l, 18 at 337b556; run_launch.h is named only by two of them), and test_ham_conf, run (green
#       expected), then the compile try of runner.c (docs/evidence/T-11/compile-try.sh).
# Each test module runs by itself (unittest discover -v, tests/host as the top folder) and builds its drivers fresh.
# Writes build/t11/stop3c-trial.txt (the repository's path and TMPDIR's value written <repo> and <tmpdir>, replaced
# as data by Python) and .raw.
set -u
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "trial: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "trial: TMPDIR is not a folder" >&2; exit 2; }
OUT=build/t11/stop3c-trial.txt
W=build/t11/trial3c
S=docs/evidence/T-11/stop-3c
for x in "$OUT" "$OUT.raw" "$W"; do
  [ -e "$x" ] && { echo "trial: exists already: $x" >&2; exit 2; }
done
UT="python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p"
TESTS="test_t11_launch test_t07b_runner_report test_t07b_spawn_source test_runner_source test_t07_runner_hog
test_run_faults test_t11_reader test_t11_snapshot test_t11_spawn test_ham_conf test_t03b_r103 test_t03c_m2_source
test_t04c_r147 test_t04b_r141 test_ctrl test_mutants test_matrix_target test_t01e_build_chain test_t01g_build_chain
test_t03c_docs"
unit() {
  echo "\$ (in $W) $UT $1.py"
  ( cd "$W" && $UT "$1.py" 2>&1 )
  echo "exit=$?"
  echo
}
{
  echo "T-11 stop 3c trial, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "HEAD $(git rev-parse HEAD) branch $(git branch --show-current)"
  echo "\$ sha256sum (this folder's files)"
  sha256sum "$S/trial.sh" "$S/edit_run.py" "$S/patch_3c_overflow.py" "$S/test_t11_launch.py" "$S/run_launch_host.c"
  echo "gcc: $(gcc --version | head -1)"
  echo "python3: $(python3 --version 2>&1)"
  echo "\$ git clone -q --no-hardlinks . $W && git -C $W checkout -q 3f96ce8"
  git clone -q --no-hardlinks . "$W" && git -C "$W" checkout -q 3f96ce8
  echo "exit=$? clone HEAD $(git -C "$W" rev-parse HEAD)"
  echo "\$ sha256sum (the clone's runner.c and run_launch.h at 3f96ce8)"
  ( cd "$W" && sha256sum target/runner/runner.c target/include/run_launch.h )
  echo
  for form in ctl literal; do
    echo "=== A: RUN's field, form $form"
    python3 -I -B "$S/edit_run.py" "$form" "$W/target/runner/runner.c"
    echo "edit exit=$?"
    ( cd "$W" && git diff -U0 -- target/runner/runner.c )
    unit test_t07b_runner_report
    git -C "$W" checkout -q -- target/runner/runner.c
    echo "restored: $(git -C "$W" status --porcelain -- target/runner/runner.c | wc -l) changed files"
    echo
  done
  echo "=== B1: the overflow half's test and driver on 3f96ce8's code"
  cp "$S/test_t11_launch.py" "$S/run_launch_host.c" "$W/tests/host/"
  unit test_t11_launch
  echo "=== B2: patch_3c_overflow.py applied in the clone"
  ( cd "$W" && python3 -I -B "../../../$S/patch_3c_overflow.py" && git diff -U0 -- target )
  echo "patch exit=$?"
  for t in $TESTS; do
    unit "$t"
  done
  echo "\$ (in $W) bash --norc docs/evidence/T-11/compile-try.sh target/runner/runner.c"
  ( cd "$W" && bash --norc docs/evidence/T-11/compile-try.sh target/runner/runner.c 2>&1 )
  echo "exit=$?"
} > "$OUT.raw" 2>&1
R='import os, sys; t = open(sys.argv[1], encoding="utf-8").read()
t = t.replace(os.getcwd() + "/", "<repo>/").replace(os.environ["TMPDIR"], "<tmpdir>")
open(sys.argv[2], "w", encoding="utf-8").write(t)'
python3 -I -B -c "$R" "$OUT.raw" "$OUT"
echo "trial: done; see $OUT"
