#!/bin/bash --norc
# T-11 step 3b's other records (docs/evidence/T-11/step2/checks.sh's form with step 3b's files). Usage (repository
# root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step3b/checks.sh NAME
# NAME is one of:
#   compile-try  docs/evidence/T-11/compile-try.sh on every target source that includes a header step 3b changes
#                (listed by the grep printed in the record)
#   mutants      docs/evidence/T-11/step3b/mutants.py
# Writes only build/t11/step3b-NAME.txt and .raw (refused if either exists): the command, HEAD, the status and
# sha256 of the step's files and of the script run, its output and exit code. The repository's absolute path and
# TMPDIR's value are written <repo> and <tmpdir>, replaced as data by Python.
set -u
N=${1:-}
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "checks: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "checks: TMPDIR is not a folder" >&2; exit 2; }
case "$N" in
  compile-try) S=docs/evidence/T-11/compile-try.sh ;;
  mutants) S=docs/evidence/T-11/step3b/mutants.py ;;
  *) echo "checks: give NAME (compile-try, mutants)" >&2; exit 2 ;;
esac
OUT=build/t11/step3b-$N.txt
[ -e "$OUT" ] && { echo "checks: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "checks: exists already: $OUT.raw" >&2; exit 2; }
FILES="target/include/run_faults.h target/include/run_launch.h target/include/run_snapshot.h target/include/lab_spawn.h
target/runner/runner.c target/runner/ham_setup.c tests/host/test_t11_launch.py tests/host/test_t11_reader.py
tests/host/test_t11_snapshot.py tests/host/test_t11_spawn.py docs/evidence/T-11/step3b/checks.sh $S"
{
  if [ "$N" = compile-try ]; then
    G='grep -rlE "#include \"(run_faults|run_launch|run_snapshot|lab_spawn)\.h\"" target --include=*.c | sort'
    echo "\$ $G"
    C=$(eval "$G")
    echo "$C"
    echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" bash --norc $S <the files above>"
  elif [ "${S##*.}" = sh ]; then
    echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" bash --norc $S"
  else
    echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" TMPDIR=\"\$TMPDIR\" python3 -I -B $S"
  fi
  echo "T-11 step 3b check $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "HEAD $(git rev-parse HEAD) branch $(git branch --show-current)"
  echo "\$ git status --porcelain -- (the step's files)"
  git status --porcelain -- $FILES
  echo "\$ sha256sum (each input; a missing file says so)"
  for f in $FILES; do
    if [ -f "$f" ]; then sha256sum "$f"; else echo "missing $f"; fi
  done
  echo
  if [ "$N" = compile-try ]; then
    # shellcheck disable=SC2086
    env -i PATH=/usr/bin:/bin HOME="$HOME" bash --norc "$S" $C 2>&1
  elif [ "${S##*.}" = sh ]; then
    env -i PATH=/usr/bin:/bin HOME="$HOME" bash --norc "$S" 2>&1
  else
    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B "$S" 2>&1
  fi
  echo "exit=$?"
} > "$OUT.raw" 2>&1 < /dev/null
R='import os, sys; t = open(sys.argv[1], encoding="utf-8").read()
t = t.replace(os.getcwd() + "/", "<repo>/").replace(os.environ["TMPDIR"], "<tmpdir>")
open(sys.argv[2], "w", encoding="utf-8").write(t)'
python3 -I -B -c "$R" "$OUT.raw" "$OUT"
echo "checks: done; see $OUT"
