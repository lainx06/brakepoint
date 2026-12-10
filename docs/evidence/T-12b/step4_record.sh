#!/bin/bash
# step4_record.sh: throwaway (T-12b plan step 4, NEXT 117 item 2; plan sections 2.5, 2.6 and 8 step 4): the reader
# (checker8/evidence_in.py) keeps CYCLE's values, the manifest's git_commit and staged policy blob, the runner's EXIT
# line whole and lab_test's I1 descriptor report; red then green, then T-12's A4 again.
#   timeout 7200 bash --norc docs/evidence/T-12b/step4_record.sh
# Red: a clone of HEAD (checker8/ as it was) in build/t12b/step4-rec/red, with this step's
# tests/host/test_t12b_reader.py copied in and staged there (tests list files with git): every test_red_* FAILs, the
# controls pass. Green: the working tree with the change: the new test and T-12's and T-12b's checker8 test files
# (tests/host/test_t12*.py) pass. A4: docs/evidence/T-12/a4_compare.py unchanged, checker-v8-pre from the working tree
# against checker-v7 from a clone at the tag checker-v7: DIFF=0 and DIFF_V7=0 asked (the reader keeps more, and no rule
# reads it yet). Writes docs/evidence/T-12b/step4/{red,green,a4,assumptions}.txt. Every child runs under env -i with
# PATH and TMPDIR only (TMPDIR is build/t12b/step4-rec/tmp; the broad test run also HOME, as the suite sets it); the
# test harness builds tests/host/sim_section2d_host.c with gcc afresh in its own temporary folder on every run.
# Assumptions: step4_assumptions.py lists, per run folder checker8 judges, the record holding each of Requirement 4.A's
# per-run assumptions (plan section 2.5). The repository's absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step4_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step4
SCR=build/t12b/step4-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/v7-clone" "${SCR:?}/a4"
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_reader.py
grep -q '^def i1_report(log):' checker8/evidence_in.py ||
  { echo "step4_record: the working tree's checker8/evidence_in.py has no change" >&2; exit 1; }
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step4_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest -v)
keep() { grep -E '\.\.\. |^Ran |^OK|^FAILED|^(FAIL|ERROR): |^AssertionError|Error: T12B'; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }

env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/red" &&
  cp -- "$TEST" "$SCR/red/$TEST" && env -i PATH=/usr/bin:/bin git -C "$SCR/red" add -- "$TEST" ||
  { echo "step4_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 4 red: a clone of HEAD $HEAD_SHA (checker8/ as it was) with $TEST copied in and staged"
  (cd "$SCR/red" && hashes checker8/evidence_in.py "$TEST")
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest -v"
  echo "#   $TEST)"
  (cd "$SCR/red" && "${UT[@]}" "$TEST" 2>&1 | keep)
} > "$OUT/red.txt"
{
  echo "# T-12b step 4 green: the working tree at HEAD $HEAD_SHA with the change"
  hashes checker8/evidence_in.py "$TEST"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest -v $TEST"
  "${UT[@]}" "$TEST" 2>&1 | keep
  echo "# every test file of T-12 and T-12b (tests/host/test_t12*.py, this step's among them), found by discovery from"
  echo "# tests/host so that their helpers import as in the suite:"
  echo "# (HOME set as the suite sets it: test_t12b_a5.py runs host/a5-check.sh, which reads it)"
  echo "# env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest discover"
  echo "#   -s tests/host -p 'test_t12*.py'"
  env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover \
    -s tests/host \
    -p 'test_t12*.py' 2>&1 | grep -E '^Ran |^OK|^FAILED|^(FAIL|ERROR): '
} > "$OUT/green.txt"

{ echo "# base HEAD $HEAD_SHA"; hashes docs/evidence/T-12b/step4_assumptions.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step4_assumptions.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step4_assumptions.py 2>&1; echo "exit=$?"
} > "$OUT/assumptions.txt"
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/v7-clone" checkout -q --detach checker-v7 ||
  { echo "step4_record: the checker-v7 clone failed" >&2; exit 1; }
{
  me=docs/evidence/T-12b/step4_record.sh
  echo "# T-12b step 4 A4: checker-v8-pre in the working tree at HEAD $HEAD_SHA with step 4's change;"
  echo "# checker-v7 from the clone at checker-v7 ($(git rev-parse 'checker-v7^{commit}'))"
  echo "# script $me sha256 $(sha256sum "$me" | cut -c1-64)"
  hashes docs/evidence/T-12/a4_compare.py checker8/check.py checker8/evidence_in.py checker8/geometry.py \
    checker8/rules.py checker8/report.py checker8/thresholds.json host/a6_forms8.py host/evidence8.py host/evidence.py
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/a4_compare.py $SCR/a4"
  echo "#   --v7-root $SCR/v7-clone"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B docs/evidence/T-12/a4_compare.py "$SCR/a4" \
    --v7-root "$SCR/v7-clone" 2>&1
  echo "exit=$?"
} > "$OUT/a4.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/a4.txt"
for f in red green; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
tail -2 "$OUT/assumptions.txt"
grep -E '^(DIFF|exit=)' "$OUT/a4.txt"
