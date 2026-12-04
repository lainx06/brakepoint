#!/bin/bash --norc
# T-11 step 2's other records (NEXT 96 item 4: "a contract-4 byte moves, an identity no longer passes" stops the
# card). Usage (repository root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step2/checks.sh NAME
# NAME is one of:
#   core-same    docs/evidence/T-17/core_same.py (the core's 1D and 2D outputs byte for byte equal to 44774f6's)
#   identity-t15 docs/evidence/T-15/identity.py
#   identity-t16 docs/evidence/T-16/identity.py
#   compile-try  docs/evidence/T-11/compile-try.sh on every target source that includes a header T-11 changes
#                (listed by the grep printed in the record)
#   mutants      docs/evidence/T-11/step2/mutants.py
# Writes only build/t11/step2-NAME.txt and .raw (refused if either exists): the command, HEAD, the status and
# sha256 of the step's files and of the script run, its output and exit code. The repository's absolute path and
# TMPDIR's value are written <repo> and <tmpdir>, replaced as data by Python.
set -u
N=${1:-}
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "checks: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "checks: TMPDIR is not a folder" >&2; exit 2; }
case "$N" in
  core-same) S=docs/evidence/T-17/core_same.py ;;
  identity-t15) S=docs/evidence/T-15/identity.py ;;
  identity-t16) S=docs/evidence/T-16/identity.py ;;
  compile-try) S=docs/evidence/T-11/compile-try.sh ;;
  mutants) S=docs/evidence/T-11/step2/mutants.py ;;
  *) echo "checks: give NAME (core-same, identity-t15, identity-t16, compile-try, mutants)" >&2; exit 2 ;;
esac
OUT=build/t11/step2-$N.txt
[ -e "$OUT" ] && { echo "checks: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "checks: exists already: $OUT.raw" >&2; exit 2; }
FILES="target/include/sim_core.h target/include/sim_scenario.h target/include/sim_motor.h target/include/sim_scan.h
target/sim/simd.c tests/host/t11_motor_host.c tests/host/test_t11_motor.py tests/host/test_t11_simd_source.py
docs/evidence/T-11/step2/checks.sh $S"
{
  if [ "$N" = compile-try ]; then
    G='grep -rlE "#include \"(sim_core|sim_scenario|sim_motor|sim_scan|sim_marks)\.h\"" target --include=*.c | sort'
    echo "\$ $G"
    C=$(eval "$G")
    echo "$C"
    echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" bash --norc $S <the files above>"
  elif [ "${S##*.}" = sh ]; then
    echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" bash --norc $S"
  else
    echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" TMPDIR=\"\$TMPDIR\" python3 -I -B $S"
  fi
  echo "T-11 step 2 check $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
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
