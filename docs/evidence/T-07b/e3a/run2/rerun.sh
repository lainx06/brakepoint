#!/bin/bash --norc
# rerun.sh: throwaway (T-07b NEXT 73 step 1): re-runs each run2/ script once, in the form its committed .txt records,
# and compares the new output with that .txt byte for byte. Usage (repository root):
#   bash --norc docs/evidence/T-07b/e3a/run2/rerun.sh > docs/evidence/T-07b/e3a/run2/rerun.txt 2>&1
# Writes only build/t07b-read-rerun/{readcheck,learned,excerpt,rowdata}.txt (its old .txt files removed first). For
# readcheck.txt and learned.txt the first line ("$ <command>") and the last ("exit=<rc>") are written as the committed
# files hold them; each python3 runs under `timeout 300`, which those first lines do not show. A difference is printed
# with diff and is a finding for read-stop.md; nothing here edits a committed-to-be file.
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "rerun: run it from the repository root" >&2; exit 1; }
D=docs/evidence/T-07b/e3a/run2
R=build/t07b-read-rerun
mkdir -p "$R" || exit 1
rm -f -- "${R:?}"/readcheck.txt "${R:?}"/learned.txt "${R:?}"/excerpt.txt "${R:?}"/rowdata.txt
RUNDIR="$HOME/t07b-scratch/e3a/runs/e3l-20261202T193354Z"
echo "# rerun.sh (NEXT 73 step 1) at $(date -u +%Y-%m-%dT%H:%M:%SZ), HEAD $(git rev-parse --short=12 HEAD), $(python3 -I -B --version 2>&1)"
for s in "$D/readcheck.py" "$D/excerpt.py" "$D/rowdata.py" docs/evidence/T-07b/e3/learned.py; do
  echo "script $(sha256sum "$s")"
done
{
  echo "\$ python3 -I -B $D/readcheck.py"
  timeout 300 python3 -I -B "$D/readcheck.py" < /dev/null
  echo "exit=$?"
} > "$R/readcheck.txt" 2>&1
{
  echo "\$ python3 -I -B docs/evidence/T-07b/e3/learned.py --rev fabd48b --run ~/t07b-scratch/e3a/runs/e3l-20261202T193354Z"
  timeout 300 python3 -I -B docs/evidence/T-07b/e3/learned.py --rev fabd48b --run "$RUNDIR" < /dev/null
  echo "exit=$?"
} > "$R/learned.txt" 2>&1
timeout 300 python3 -I -B "$D/excerpt.py" > "$R/excerpt.txt" 2>&1 < /dev/null
echo "excerpt.py exit=$?"
timeout 300 python3 -I -B "$D/rowdata.py" > "$R/rowdata.txt" 2>&1 < /dev/null
echo "rowdata.py exit=$?"
same=0
for f in readcheck learned excerpt rowdata; do
  a="$D/$f.txt"; b="$R/$f.txt"
  if [ ! -s "$a" ] || [ ! -s "$b" ]; then echo "$f: MISSING or EMPTY (committed-to-be $a, new $b)"; continue; fi
  echo "$f: sizes committed-to-be=$(stat -c %s "$a") new=$(stat -c %s "$b"); lines $(grep -c '' "$a") $(grep -c '' "$b")"
  if cmp -s "$a" "$b"; then
    echo "$f: SAME (cmp)"; same=$((same + 1))
  else
    echo "$f: DIFFERENT (cmp); diff committed-to-be new:"
    diff "$a" "$b"
  fi
done
echo "rerun: same=$same of 4"
