#!/bin/bash --norc
# T-11 step 1 record (plan "Steps after the ruling" 1; CLAUDE.md: red then green, every claim with its command and
# output). Usage (repository root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" bash --norc docs/evidence/T-11/step1/record.sh NAME
# NAME is red, pin or green (a-z only). Writes only build/t11/step1-NAME.txt (refused if it exists). Prints HEAD, the
# status of the step's files, the sha256 of every input, the compiler's and Python's versions, then runs, each with
# its exact command and exit code: test_contract_v5 and test_contract_doc (unittest discover -v with tests/host as
# the top folder, a fresh gcc build in a temporary folder each), the layout program contract_layout5 (built fresh
# under build/t11/step1-NAME/), docs/evidence/T-11/contract_check.py, and for green its --planted run. The
# repository's absolute path in the output (unittest's tracebacks) is written <repo>, replaced as data by Python
# (T-16's records do the same); the raw output stays in build/t11/step1-NAME.raw.
set -u
N=${1:-}
[[ $N =~ ^[a-z]{1,10}$ ]] || { echo "record: give NAME (red, pin or green)" >&2; exit 2; }
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "record: run it from the repository root" >&2; exit 2; }
OUT=build/t11/step1-$N.txt
B=build/t11/step1-$N
[ -e "$OUT" ] && { echo "record: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "record: exists already: $OUT.raw" >&2; exit 2; }
[ -e "$B" ] && { echo "record: exists already: $B" >&2; exit 2; }
mkdir -p "$B"
FILES="target/include/sim_motor.h target/include/sim_scan.h target/include/sim_core.h docs/device-contract.md
tests/host/contract_layout5.c tests/host/contract_layout.c tests/host/test_contract_v5.py
tests/host/test_contract_doc.py docs/evidence/T-11/contract_check.py docs/evidence/T-11/step1/record.sh"
{
  echo "T-11 step 1 record $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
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
  for t in test_contract_v5 test_contract_doc; do
    U="python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p $t.py"
    echo "\$ $U"
    $U 2>&1
    echo "exit=$?"
    echo
  done
  echo "\$ gcc -std=c11 -Wall -Wextra -Werror -Itarget/include -o $B/contract_layout5 tests/host/contract_layout5.c"
  gcc -std=c11 -Wall -Wextra -Werror -Itarget/include -o "$B/contract_layout5" tests/host/contract_layout5.c 2>&1 \
    | head -20
  rc=${PIPESTATUS[0]}
  echo "exit=$rc"
  if [ "$rc" = 0 ]; then
    echo "\$ $B/contract_layout5"
    "$B/contract_layout5"
    echo "exit=$?"
    sha256sum "$B/contract_layout5"
  fi
  echo
  echo "\$ python3 -I -B docs/evidence/T-11/contract_check.py"
  python3 -I -B docs/evidence/T-11/contract_check.py 2>&1
  echo "exit=$?"
  if [ "$N" = green ]; then
    echo
    echo "\$ python3 -I -B docs/evidence/T-11/contract_check.py --planted"
    python3 -I -B docs/evidence/T-11/contract_check.py --planted 2>&1
    echo "exit=$?"
  fi
} > "$OUT.raw" 2>&1
R='import os, sys; t = open(sys.argv[1], encoding="utf-8").read()
open(sys.argv[2], "w", encoding="utf-8").write(t.replace(os.getcwd() + "/", "<repo>/"))'
python3 -I -B -c "$R" "$OUT.raw" "$OUT"
echo "record: done; see $OUT"
