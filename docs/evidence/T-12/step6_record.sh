#!/bin/bash
# step6_record.sh: throwaway (T-12 step 6, NEXT 110 item 3; R385; plan section 8 step 6): checker-v8-pre's report
# (checker8/report.py) and its command (checker8/check.py), red and green.
#   timeout 3600 bash --norc docs/evidence/T-12/step6_record.sh
# Red 1: a clone of HEAD (step 5's commit; no checker8/report.py or checker8/check.py) in build/t12/step6-red/clone,
# with this step's two test files copied in (tests/host/test_t12_rules.py, tests/host/test_t12_independence.py). Red 2:
# the same clone with this step's checker8/report.py, checker8/check.py and checker8/rules.py copied in and one seeded
# change at a time (docs/evidence/T-12/step6_mutants.py). Green: the two test files in the working tree. Then every
# result's sentence and margin sentence (engineering evidence: every host fixture x rule, the 1D rows, the test's
# synthetic K4 and K5 results), and one `checker8/check.py matrix` run on the made-up lab run of
# tests/host/checker_lab.py with its printed lines and matrix.md. Writes docs/evidence/T-12/step6/{red,mutants,green,
# sentences,matrix}.txt. Every child runs under env -i with PATH and TMPDIR only (TMPDIR is build/t12/step6-tmp); the
# repository's absolute path is written `<repo>` and the lab run's scratch folder `<scratch>` in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step6_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step6
SCR=build/t12/step6-red
LAB=build/t12/step6-lab
TMPD="$PWD/build/t12/step6-tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/clone" "${LAB:?}"
mkdir -p "$LAB"
HEAD_SHA=$(git rev-parse HEAD)
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/clone"
rc=$?
[ "$rc" -eq 0 ] || { echo "step6_record: git clone failed ($rc)" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git -C "$SCR/clone" checkout -q --detach "$HEAD_SHA"
rc=$?
[ "$rc" -eq 0 ] || { echo "step6_record: checkout failed ($rc)" >&2; exit 1; }
for f in checker8/report.py checker8/check.py tests/host/test_t12_independence.py; do
  [ ! -e "$SCR/clone/$f" ] || { echo "step6_record: HEAD has $f already" >&2; exit 1; }
done
cp -- tests/host/test_t12_rules.py "$SCR/clone/tests/host/test_t12_rules.py"
cp -- tests/host/test_t12_independence.py "$SCR/clone/tests/host/test_t12_independence.py"
run() {   # run <test file>: one test file through unittest, as the suite's runner finds it
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover \
    -t tests/host -s tests/host -p "$1" -v
}
RUN_TEXT="env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B -W ignore::ResourceWarning -m unittest discover"
RUN_TEXT="$RUN_TEXT -t tests/host -s tests/host -p <file> -v"
{
  echo "# T-12 step 6 red 1: a clone of HEAD $HEAD_SHA (no checker8/report.py, no checker8/check.py) with"
  echo "# tests/host/test_t12_rules.py and tests/host/test_t12_independence.py copied in"
  echo "# (cd build/t12/step6-red/clone && $RUN_TEXT), for each of the two files"
  for t in test_t12_rules.py test_t12_independence.py; do
    echo "## $t"
    (cd "$SCR/clone" && run "$t" 2>&1)
    echo "exit=$?"
  done
} > "$OUT/red.txt"
cp -- checker8/report.py "$SCR/clone/checker8/report.py"
cp -- checker8/check.py "$SCR/clone/checker8/check.py"
cp -- checker8/rules.py "$SCR/clone/checker8/rules.py"
{
  echo "# T-12 step 6 red 2: the clone of HEAD $HEAD_SHA with this step's test files, checker8/report.py"
  echo "# (sha256 $(sha256sum checker8/report.py | cut -c1-64)), checker8/check.py"
  echo "# (sha256 $(sha256sum checker8/check.py | cut -c1-64)) and checker8/rules.py"
  echo "# (sha256 $(sha256sum checker8/rules.py | cut -c1-64)), one seeded change at a time"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/step6_mutants.py build/t12/step6-red/clone <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/step6_mutants.py "$SCR/clone" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"
{
  echo "# T-12 step 6 green: the working tree at HEAD $HEAD_SHA with step 6's files"
  echo "# $RUN_TEXT, for each of the two files"
  for t in test_t12_rules.py test_t12_independence.py; do
    echo "## $t"
    run "$t" 2>&1
    echo "exit=$?"
  done
} > "$OUT/green.txt"
{
  echo "# T-12 step 6: every result's sentence and margin sentence from checker8/report.py (engineering evidence):"
  echo "# the host fixtures x rules, the 1D rows and the synthetic results of tests/host/test_t12_rules.py"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B -c <below> <repo>"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -c '
import os, sys
sys.path.insert(0, os.path.join(sys.argv[1], "tests", "host"))
import test_t12_rules as t
t.setUpModule()
try:
    rep = t.load("step6_report8", os.path.join(t.CHECKER8, "report.py"))
    for tag, res in t.every_result():
        print("%s %s %s" % (tag, res["verdict"] or "none", rep.sentence(res)))
        m = rep.margin_sentence(res)
        if m is not None:
            print("%s   %s" % (" " * len(tag), m))
finally:
    t.tearDownModule()
' "$PWD" 2>&1
  echo "exit=$?"
} > "$OUT/sentences.txt"
{
  echo "# T-12 step 6: checker8/check.py matrix on the made-up lab run of tests/host/checker_lab.py (rows C1-C8),"
  echo "# written to <scratch> (build/t12/step6-lab), then its matrix.md"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B -c <write the lab run> <repo> <scratch>/runs"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B checker8/check.py matrix <run>"
  echo "#   --rows C1,C2,C3,C4,C5,C6,C7,C8 --out <scratch>/out"
  RUN_DIR=$(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -c '
import os, sys
sys.path.insert(0, os.path.join(sys.argv[1], "tests", "host"))
import checker_lab as cl
print(cl.write_run(sys.argv[2], cl.lab_run_files()))
' "$PWD" "$PWD/$LAB/runs")
  echo "write_run exit=$?"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B checker8/check.py matrix "$RUN_DIR" \
    --rows C1,C2,C3,C4,C5,C6,C7,C8 --out "$PWD/$LAB/out" 2>&1
  echo "matrix exit=$?"
  echo "## <scratch>/out/matrix.md"
  cat -- "$LAB/out/matrix.md"
} > "$OUT/matrix.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
lab = os.path.join(repo, sys.argv[1])
for f in sys.argv[2:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(lab, "<scratch>").replace(repo, "<repo>"))
' "$LAB" "$OUT/red.txt" "$OUT/mutants.txt" "$OUT/green.txt" "$OUT/sentences.txt" "$OUT/matrix.txt"
for f in red mutants green sentences matrix; do
  echo "== $OUT/$f.txt"
  grep -E '^(## |Ran |OK|FAILED|exit=|MUTANT|write_run exit|matrix exit)' "$OUT/$f.txt" | tail -n 30
done
