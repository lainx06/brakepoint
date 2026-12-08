#!/bin/bash
# step5_record.sh: throwaway (T-12 step 5, NEXT 109 item 2; R385; plan sections 5, 6 and 8 step 5): checker-v8-pre's
# rules K1, K7, K2, K3 and K4 on the host fixtures, red and green.
#   timeout 3600 bash --norc docs/evidence/T-12/step5_record.sh
# Red 1: a clone of HEAD (step 4's commit; no checker8/rules.py) in build/t12/step5-red/clone, with this step's test
# file and fixtures folder copied in. Red 2: the same clone with this step's checker8/rules.py and checker8/geometry.py
# copied in and one seeded change at a time (docs/evidence/T-12/step5_mutants.py). Green: the test file in the working
# tree; then every fixture's result for every rule (engineering evidence, read from the rules as the test calls them),
# and R384 item 3's list remade from its committed input and compared with the committed v8-list.txt. Writes
# docs/evidence/T-12/step5/{red,mutants,green,results,v8list}.txt. Every child runs under env -i with PATH and TMPDIR
# only (TMPDIR is build/t12/step5-tmp); the repository's absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step5_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step5
SCR=build/t12/step5-red
TMPD="$PWD/build/t12/step5-tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/clone"
HEAD_SHA=$(git rev-parse HEAD)
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/clone"
rc=$?
[ "$rc" -eq 0 ] || { echo "step5_record: git clone failed ($rc)" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git -C "$SCR/clone" checkout -q --detach "$HEAD_SHA"
rc=$?
[ "$rc" -eq 0 ] || { echo "step5_record: checkout failed ($rc)" >&2; exit 1; }
[ ! -e "$SCR/clone/checker8/rules.py" ] || { echo "step5_record: HEAD has a checker8/rules.py already" >&2; exit 1; }
[ ! -e "$SCR/clone/tests/host/fixtures-t12" ] || { echo "step5_record: HEAD has the fixtures already" >&2; exit 1; }
cp -- tests/host/test_t12_rules.py "$SCR/clone/tests/host/test_t12_rules.py"
cp -R -- tests/host/fixtures-t12 "$SCR/clone/tests/host/fixtures-t12"
RUN=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover
     -t tests/host -s tests/host -p test_t12_rules.py -v)
{
  echo "# T-12 step 5 red 1: a clone of HEAD $HEAD_SHA (no checker8/rules.py) with tests/host/test_t12_rules.py and"
  echo "# tests/host/fixtures-t12/ copied in"
  echo "# (cd build/t12/step5-red/clone && ${RUN[*]})"
  (cd "$SCR/clone" && "${RUN[@]}" 2>&1)
  echo "exit=$?"
} > "$OUT/red.txt"
cp -- checker8/rules.py "$SCR/clone/checker8/rules.py"
cp -- checker8/geometry.py "$SCR/clone/checker8/geometry.py"
{
  echo "# T-12 step 5 red 2: the clone of HEAD $HEAD_SHA with this step's test file, fixtures, checker8/rules.py"
  echo "# (sha256 $(sha256sum checker8/rules.py | cut -c1-64)) and checker8/geometry.py"
  echo "# (sha256 $(sha256sum checker8/geometry.py | cut -c1-64)), one seeded change at a time"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/step5_mutants.py build/t12/step5-red/clone <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/step5_mutants.py "$SCR/clone" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"
{
  echo "# T-12 step 5 green: the working tree at HEAD $HEAD_SHA with step 5's files"
  echo "# ${RUN[*]}"
  "${RUN[@]}" 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
{
  echo "# T-12 step 5: every host fixture's result for every rule of checker-v8-pre (engineering evidence)"
  echo "# tests/host/fixtures-t12/EXPECTED.txt sha256 $(sha256sum tests/host/fixtures-t12/EXPECTED.txt | cut -c1-64)"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B -c <below> <repo>"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -c '
import os, sys
sys.path.insert(0, os.path.join(sys.argv[1], "tests", "host"))
import test_t12_rules as t
t.setUpModule()
try:
    for name in t.fixture_names():
        for rule, res in t.results(t.row(name)).items():
            m = res["margin"]
            print("%s %s %s margin=%s%s" % (
                name, rule, res["verdict"] or "none",
                ("%d%s" % (m["value"], m["unit"]) + (" id=%d" % m["id"] if "id" in m else "")) if m else
                "none" if res["margin_note"] is None else repr(res["margin_note"]),
                (" reason=%r" % res["reason"]) if res["reason"] else ""))
finally:
    t.tearDownModule()
' "$PWD" 2>&1
  echo "exit=$?"
} > "$OUT/results.txt"
{
  echo "# T-12 step 5: R384 item 3's list remade from its committed input, compared with docs/evidence/T-12/v8-list.txt"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/v8_list.py > <tmp>/v8-list.txt; cmp"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/v8_list.py > "$TMPD/v8-list.txt"
  echo "v8_list exit=$?"
  cmp -- "$TMPD/v8-list.txt" docs/evidence/T-12/v8-list.txt
  echo "cmp exit=$?"
  sha256sum -- docs/evidence/T-12/v8-list.txt docs/evidence/T-12/q-p1-facts.txt
  tail -n 1 docs/evidence/T-12/v8-list.txt
} > "$OUT/v8list.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/mutants.txt" "$OUT/green.txt" "$OUT/results.txt" "$OUT/v8list.txt"
for f in red mutants green results v8list; do
  echo "== $OUT/$f.txt"
  grep -E '^(Ran |OK|FAILED|exit=|MUTANT|cmp exit|v8_list exit|LISTED)' "$OUT/$f.txt" | tail -n 20
done
