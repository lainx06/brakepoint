#!/bin/bash --norc
# T-11 step 3a record (plan "Steps after the ruling" 3: "3a the verbatim move of launch_list (no behaviour change)";
# Q-P5, R352 E1; CLAUDE.md: red then green, every claim with its command and output). Usage (repository root, a shell
# without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step3a/record.sh NAME
# NAME is red or green (a-z only). docs/evidence/T-11/step2/record.sh's form with step 3a's files and tests.
# Writes only build/t11/step3a-NAME.txt and .raw (refused if either exists). Prints HEAD, the status of the step's
# files, the sha256 of every input, the compiler's and Python's versions, then runs test_t11_launch (it builds its
# driver fresh with gcc in a temporary folder) and the runner's older source and report tests, each with its exact
# command and exit code (unittest discover -v with tests/host as the top folder). The repository's absolute path and
# TMPDIR's value in the output are written <repo> and <tmpdir>, replaced as data by Python; the raw output stays in
# build/t11/step3a-NAME.raw.
set -u
N=${1:-}
[[ $N =~ ^[a-z]{1,10}$ ]] || { echo "record: give NAME (red or green)" >&2; exit 2; }
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "record: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "record: TMPDIR is not a folder" >&2; exit 2; }
OUT=build/t11/step3a-$N.txt
[ -e "$OUT" ] && { echo "record: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "record: exists already: $OUT.raw" >&2; exit 2; }
FILES="target/include/run_launch.h target/include/run_faults.h target/runner/runner.c tests/host/run_launch_host.c
tests/host/test_t11_launch.py tests/host/test_runner_source.py tests/host/test_t07b_spawn_source.py
tests/host/test_t07b_runner_report.py docs/evidence/T-11/step3a/record.sh"
{
  echo "T-11 step 3a record $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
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
  for t in test_t11_launch test_runner_source test_t07b_spawn_source test_t07b_runner_report; do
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
