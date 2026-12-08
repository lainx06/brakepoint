#!/bin/bash
# r389_record.sh: throwaway (T-12, NEXT 111 item 2; R389 item 1; stop-7.md F-S7-1): checker8/check.py's blocked()
# gives checker-v7's result on a refused row (applies None, no facts, no chain, no margin), red and green.
#   timeout 1800 bash --norc docs/evidence/T-12/r389_record.sh
# Red: a clone of HEAD (the owner's R389 commit; blocked() as step 6 committed it) in build/t12/r389-red/clone, with
# this fix's tests/host/test_t12_independence.py copied in. Green: the working tree with the fix. Writes
# docs/evidence/T-12/r389/{red,green}.txt. Every child runs under env -i with PATH and TMPDIR only (TMPDIR is
# build/t12/r389-tmp); the repository's absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "r389_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/r389
SCR=build/t12/r389-red
TMPD="$PWD/build/t12/r389-tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/clone"
HEAD_SHA=$(git rev-parse HEAD)
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/clone"
rc=$?
[ "$rc" -eq 0 ] || { echo "r389_record: git clone failed ($rc)" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git -C "$SCR/clone" checkout -q --detach "$HEAD_SHA"
rc=$?
[ "$rc" -eq 0 ] || { echo "r389_record: checkout failed ($rc)" >&2; exit 1; }
grep -q 'return \[rules.inconclusive(name, reason) for name, _ in rules.RULES\]' "$SCR/clone/checker8/check.py" ||
  { echo "r389_record: HEAD's blocked() is not step 6's" >&2; exit 1; }
cp -- tests/host/test_t12_independence.py "$SCR/clone/tests/host/test_t12_independence.py"
RUN=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover
     -t tests/host -s tests/host -p test_t12_independence.py -v)
{
  echo "# T-12 R389 item 1 red: a clone of HEAD $HEAD_SHA (checker8/check.py sha256"
  echo "# $(sha256sum "$SCR/clone/checker8/check.py" | cut -c1-64)) with tests/host/test_t12_independence.py"
  echo "# (sha256 $(sha256sum tests/host/test_t12_independence.py | cut -c1-64)) copied in"
  echo "# (cd build/t12/r389-red/clone && ${RUN[*]})"
  (cd "$SCR/clone" && "${RUN[@]}" 2>&1)
  echo "exit=$?"
} > "$OUT/red.txt"
{
  echo "# T-12 R389 item 1 green: the working tree at HEAD $HEAD_SHA with the fix (checker8/check.py sha256"
  echo "# $(sha256sum checker8/check.py | cut -c1-64))"
  echo "# ${RUN[*]}"
  "${RUN[@]}" 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/green.txt"
for f in red green; do
  echo "== $OUT/$f.txt"
  grep -E '^(FAIL:|ERROR:|Ran |OK|FAILED|exit=)' "$OUT/$f.txt" | tail -n 20
done
