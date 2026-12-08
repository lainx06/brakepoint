#!/bin/bash
# step3_record.sh: throwaway (T-12 step 3, NEXT 108 item 2; R385; plan section 8 step 3): rule 9 by form, red and green.
#   timeout 1800 bash --norc docs/evidence/T-12/step3_record.sh
# Red: a clone of HEAD (step 2's commit) in build/t12/step3-red/clone, with this step's test file copied in; there
# host/a6_forms8.py is step 2's, whose gate replays every section with host/a6_check.py's own rule 9
# (tests/host/sim_replay.c, fixtures from target/tests/fixtures only). Green: the same test file in the working tree.
# Writes docs/evidence/T-12/step3/{red,green}.txt and prints each one's summary lines. Every child runs under env -i
# with PATH and TMPDIR only (TMPDIR is build/t12/step3-tmp); the repository's absolute path is written `<repo>` in the
# records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step3_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step3
SCR=build/t12/step3-red
TMPD="$PWD/build/t12/step3-tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/clone"
HEAD_SHA=$(git rev-parse HEAD)
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/clone"
rc=$?
[ "$rc" -eq 0 ] || { echo "step3_record: git clone failed ($rc)" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git -C "$SCR/clone" checkout -q --detach "$HEAD_SHA"
rc=$?
[ "$rc" -eq 0 ] || { echo "step3_record: checkout failed ($rc)" >&2; exit 1; }
cp -- tests/host/test_t12_rule9.py "$SCR/clone/tests/host/test_t12_rule9.py"
RUN=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover
     -t tests/host -s tests/host -p test_t12_rule9.py -v)
{
  echo "# T-12 step 3 red: a clone of HEAD $HEAD_SHA (step 2's host/a6_forms8.py) with tests/host/test_t12_rule9.py"
  echo "# copied in"
  echo "# (cd build/t12/step3-red/clone && ${RUN[*]})"
  (cd "$SCR/clone" && "${RUN[@]}" 2>&1)
  echo "exit=$?"
} > "$OUT/red.txt"
{
  echo "# T-12 step 3 green: the working tree at HEAD $HEAD_SHA with step 3's files"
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
  grep -E '^(test_|Ran |OK|FAILED|exit=)' "$OUT/$f.txt" | tail -n 12
done
