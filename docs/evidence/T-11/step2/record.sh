#!/bin/bash --norc
# T-11 step 2 record (plan "Steps after the ruling" 2; Q-P3, Q-P4, D7.4; CLAUDE.md: red then green, every claim with
# its command and output). Usage (repository root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step2/record.sh NAME
# NAME is red or green (a-z only). TMPDIR is passed because this sandbox's /tmp is read-only: without it Python's
# tempfile uses the working folder, the repository root (step 1's record ran so; its tests removed their folders).
# Writes only build/t11/step2-NAME.txt and .raw (refused if either exists). Prints HEAD, the status of the step's
# files, the sha256 of every input, the compiler's and Python's versions, then runs test_t11_motor and
# test_t11_simd_source, each with its exact command and exit code (unittest discover -v with tests/host as the top
# folder; test_t11_motor builds its driver fresh with gcc in a temporary folder, three ways). The repository's
# absolute path and TMPDIR's value in the output are written <repo> and <tmpdir>, replaced as data by Python; the raw
# output stays in build/t11/step2-NAME.raw.
set -u
N=${1:-}
[[ $N =~ ^[a-z]{1,10}$ ]] || { echo "record: give NAME (red or green)" >&2; exit 2; }
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "record: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "record: TMPDIR is not a folder" >&2; exit 2; }
OUT=build/t11/step2-$N.txt
[ -e "$OUT" ] && { echo "record: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "record: exists already: $OUT.raw" >&2; exit 2; }
FILES="target/include/sim_core.h target/include/sim_scenario.h target/include/sim_motor.h target/include/sim_scan.h
target/sim/simd.c tests/host/t11_motor_host.c tests/host/test_t11_motor.py tests/host/test_t11_simd_source.py
tests/host/test_simd_source.py docs/evidence/T-11/step2/record.sh"
{
  echo "T-11 step 2 record $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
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
  for t in test_t11_motor test_t11_simd_source; do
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
