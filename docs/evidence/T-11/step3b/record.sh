#!/bin/bash --norc
# T-11 step 3b record (plan "Steps after the ruling" 3: "3b the reader table, snapshot, R352 D, E1"; Q-P5; R366
# item 8; CLAUDE.md: red then green, every claim with its command and output). Usage (repository root, a shell
# without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step3b/record.sh NAME
# NAME is red or green (a-z only). docs/evidence/T-11/step3a/record.sh's form with step 3b's files and tests.
# Writes only build/t11/step3b-NAME.txt and .raw (refused if either exists). Prints HEAD, the status of the step's
# files, the sha256 of every input, the compiler's and Python's versions, then runs the four step-3b test modules
# (each builds its driver fresh with gcc in a temporary folder) and the runner's older tests, each with its exact
# command and exit code (unittest discover -v with tests/host as the top folder). The repository's absolute path and
# TMPDIR's value in the output are written <repo> and <tmpdir>, replaced as data by Python; the raw output stays in
# build/t11/step3b-NAME.raw.
set -u
N=${1:-}
[[ $N =~ ^[a-z]{1,10}$ ]] || { echo "record: give NAME (red or green)" >&2; exit 2; }
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "record: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "record: TMPDIR is not a folder" >&2; exit 2; }
OUT=build/t11/step3b-$N.txt
[ -e "$OUT" ] && { echo "record: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "record: exists already: $OUT.raw" >&2; exit 2; }
FILES="target/include/run_faults.h target/include/run_launch.h target/include/run_snapshot.h target/include/lab_spawn.h
target/runner/runner.c target/runner/ham_setup.c tests/host/run_launch_host.c tests/host/run_reader_host.c
tests/host/run_snapshot_host.c tests/host/t11_spawn_host.c tests/host/stub_qnx/spawn.h
tests/host/stub_qnx/secpol/secpol.h tests/host/test_t11_launch.py tests/host/test_t11_reader.py
tests/host/test_t11_snapshot.py tests/host/test_t11_spawn.py tests/host/sim_host.c tests/host/test_runner_source.py
tests/host/test_run_faults.py tests/host/test_t07b_spawn_source.py tests/host/test_t07b_runner_report.py
docs/evidence/T-11/step3b/record.sh"
{
  echo "T-11 step 3b record $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "HEAD $(git rev-parse HEAD) branch $(git branch --show-current)"
  echo "\$ git status --porcelain -- (the step's files)"
  git status --porcelain -- $FILES
  echo "\$ sha256sum (each input; a missing file says so)"
  for f in $FILES; do
    if [ -f "$f" ]; then sha256sum "$f"; else echo "missing $f"; fi
  done
  echo "gcc: $(gcc --version | head -1)"
  echo "python3: $(python3 --version 2>&1)"
  echo
  for t in test_t11_launch test_t11_reader test_t11_snapshot test_t11_spawn test_runner_source test_run_faults \
      test_t07b_spawn_source test_t07b_runner_report test_ham_conf; do
    U="python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p $t.py"
    echo "\$ $U"
    $U 2>&1
    echo "exit=$?"
    echo
  done
} > "$OUT.raw" 2>&1
R='import os, sys; t = open(sys.argv[1], encoding="utf-8").read()
t = t.replace(os.getcwd() + "/", "<repo>/").replace(os.environ["TMPDIR"], "<tmpdir>")
open(sys.argv[2], "w", encoding="utf-8").write(t)'
python3 -I -B -c "$R" "$OUT.raw" "$OUT"
echo "record: done; see $OUT"
