#!/bin/bash
# step4_record.sh: throwaway (T-12 step 4, NEXT 109 item 2; R385; plan sections 4 and 8 step 4): the geometry's
# agreement with the core, red and green.
#   timeout 3600 bash --norc docs/evidence/T-12/step4_record.sh
# Red 1: a clone of HEAD (step 3's commit; no checker8/geometry.py) in build/t12/step4-red/clone, with this step's
# test file copied in. Red 2: the same clone with this step's checker8/geometry.py copied in and one seeded change at a
# time (docs/evidence/T-12/step4_mutants.py). Green: the test file in the working tree. Then the committed 2D rows'
# counts (committed_2d_counts of the test file) and the sections they cover. Writes docs/evidence/T-12/step4/
# {red,mutants,green,rows}.txt. Every child runs under env -i with PATH and TMPDIR only (TMPDIR is
# build/t12/step4-tmp); the repository's absolute path is written `<repo>` in the records.
# Run 2 of this script: run 1's step4/mutants.txt is kept as step4/mutants-run1.txt (16 of 17 caught;
# g-edge-on-beam survived and is now listed in step4_mutants.py's EQUIVALENT, with g-edge-behind added).
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step4_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step4
SCR=build/t12/step4-red
TMPD="$PWD/build/t12/step4-tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/clone"
HEAD_SHA=$(git rev-parse HEAD)
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/clone"
rc=$?
[ "$rc" -eq 0 ] || { echo "step4_record: git clone failed ($rc)" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git -C "$SCR/clone" checkout -q --detach "$HEAD_SHA"
rc=$?
[ "$rc" -eq 0 ] || { echo "step4_record: checkout failed ($rc)" >&2; exit 1; }
[ ! -e "$SCR/clone/checker8/geometry.py" ] || { echo "step4_record: HEAD has a geometry.py already" >&2; exit 1; }
cp -- tests/host/test_t12_geometry.py "$SCR/clone/tests/host/test_t12_geometry.py"
RUN=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover
     -t tests/host -s tests/host -p test_t12_geometry.py -v)
{
  echo "# T-12 step 4 red 1: a clone of HEAD $HEAD_SHA (no checker8/geometry.py) with tests/host/test_t12_geometry.py"
  echo "# copied in"
  echo "# (cd build/t12/step4-red/clone && ${RUN[*]})"
  (cd "$SCR/clone" && "${RUN[@]}" 2>&1)
  echo "exit=$?"
} > "$OUT/red.txt"
cp -- checker8/geometry.py "$SCR/clone/checker8/geometry.py"
{
  echo "# T-12 step 4 red 2: the clone of HEAD $HEAD_SHA with this step's tests/host/test_t12_geometry.py and"
  echo "# checker8/geometry.py (sha256 $(sha256sum checker8/geometry.py | cut -c1-64)), one seeded change at a time"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/step4_mutants.py build/t12/step4-red/clone <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/step4_mutants.py "$SCR/clone" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"
{
  echo "# T-12 step 4 green: the working tree at HEAD $HEAD_SHA with step 4's files"
  echo "# ${RUN[*]}"
  "${RUN[@]}" 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
{
  echo "# T-12 step 4: every committed 2D section against checker8/geometry.py (committed_2d_counts of the test file)"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B -c <below> <repo>"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -c '
import os, sys
sys.path.insert(0, os.path.join(sys.argv[1], "tests", "host"))
import test_t12_geometry as t
t.setUpModule()
try:
    for path, name, sec, fixture, sc in t.committed_2d_sections():
        print("SECTION %s %s fixture=%s ticks=%d contacts=%s goal_tick=%s" % (
            path, name, fixture, len(sec["trace"]), ",".join("%d:%s" % c[:2] for c in sec["contacts2d"]) or "-",
            next((k for k, d in enumerate(sec["trace2d"]) if d[4] == 1), "-")))
    n, bad = t.committed_2d_counts()
    print("COUNTS " + " ".join("%s=%d" % kv for kv in n.items()))
    print("DIFFERENCES %d" % len(bad))
    for b in bad[:20]:
        print("DIFF %r" % (b,))
finally:
    t.tearDownModule()
' "$PWD" 2>&1
  echo "exit=$?"
} > "$OUT/rows.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/mutants.txt" "$OUT/green.txt" "$OUT/rows.txt"
for f in red mutants green rows; do
  echo "== $OUT/$f.txt"
  grep -E '^(Ran |OK|FAILED|exit=|MUTANT|COUNTS|DIFFERENCES)' "$OUT/$f.txt" | tail -n 20
done
