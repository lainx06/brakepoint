#!/bin/bash --norc
# T-20 item 1 (NEXT 140): the README's "Commands" section quotes ./brakepoint's real output on committed records,
# chiefly f1 (T-12c's fresh lab run lab-20261213T210439Z, judged by the checker in checker/, frozen as checker-v8).
# This script runs each command once and writes its command line, its whole output and its exit code into
# docs/evidence/T-20/commands/<name>.txt. Outputs of the commands themselves go under build/t20/ (ignored).
# Reads only committed records; changes no record. Usage (repository root): bash docs/evidence/T-20/commands.sh
set -u
cd "$(dirname -- "${BASH_SOURCE[0]}")/../../.." || exit 2
OUT=docs/evidence/T-20/commands
B=build/t20
F1=docs/evidence/T-12c/runs/lab-20261213T210439Z
P1=docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z
P2=docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z
ROWS=C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2
for p in "$F1" "$P1" "$P2"; do
  [ -s "$p/serial.log" ] || { echo "commands.sh: no serial.log in $p" >&2; exit 2; }
done
mkdir -p "$OUT" "$B"
rm -rf -- "${B:?}/grade-f1" "${B:?}/diff-ai" "${B:?}/f1.tar"

run() {   # run <name> <command...>: one record per command
  local name=$1; shift
  local f=$OUT/$name.txt rc
  {
    echo "# T-20 commands.sh: $name"
    echo "# brakepoint sha256 $(sha256sum brakepoint | cut -d' ' -f1); cli/brakepoint.py sha256 $(sha256sum cli/brakepoint.py | cut -d' ' -f1)"
    echo "# HEAD $(git rev-parse HEAD); $(python3 --version 2>&1)"
    echo "\$ $*"
  } > "$f"
  timeout 600 "$@" >> "$f" 2>&1 < /dev/null
  rc=$?
  echo "exit=$rc" >> "$f"
  echo "commands.sh: $name exit=$rc"
}

run grade-f1 ./brakepoint grade "$F1" --rows "$ROWS" --out "$B/grade-f1"
run explain-f1-c7-k2 ./brakepoint explain "$F1" C7 K2
run export-f1 ./brakepoint export "$F1" --out "$B/f1.tar" --rows "$ROWS"
run diff-ai ./brakepoint diff "$P1" "$P2" --rows M1,M2,M3,M4,M5
run doctor ./brakepoint doctor
for x in grade-f1/summary.md grade-f1/junit.xml f1.tar; do
  [ -s "$B/$x" ] && echo "commands.sh: $B/$x sha256 $(sha256sum "$B/$x" | cut -d' ' -f1)"
done
