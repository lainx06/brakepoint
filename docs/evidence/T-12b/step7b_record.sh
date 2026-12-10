#!/bin/bash
# step7b_record.sh: T-12b plan step 7, K6 with the compliance computation (NEXT 117 item 2; plan sections 2.2, 2.3, 4
# and 8 step 7): checker8/rules.py's k6() and checker8/compliance.py.
# Run from the repository root with the change in the working tree and its files staged (tests list files with git):
# timeout 7200 bash --norc docs/evidence/T-12b/step7b_record.sh
# Red: a clone of HEAD (no k6(), no checker8/compliance.py) with the step's test files copied in and staged:
# tests/host/test_t12b_k6.py (new), the driver tests/host/sim_section_t12b_host.c (its CLIENT and REJECT entries) and
# tests/host/test_t12_independence.py (checker8's file list with compliance.py); every test of the new file fails, and
# so does the independence test's file list; the red keeps each error's own line (its kind). Green: the working tree:
# the two test files pass, then every test file of T-12 and T-12b (tests/host/test_t12*.py, by discovery from
# tests/host, with HOME as the suite sets it; K5's on the changed driver among them). Mutants: a clone of HEAD with the
# step's files copied in and staged; docs/evidence/T-12b/step7b_mutants.py seeds each change of checker8/rules.py or
# checker8/compliance.py there and runs the new test file. Calibration: docs/evidence/T-12b/calibration_list.py remade
# into the scratch folder and compared with the committed docs/evidence/T-12b/calibration.txt: its rows (every line not
# starting with #) must be the same (this step changes no row); its header lines that differ are printed, each with the
# commits that last changed that input. A4: docs/evidence/T-12/a4_compare.py unchanged, checker-v8-pre in the working
# tree against checker-v7 from a clone at the tag checker-v7: DIFF=0 and DIFF_V7=0 asked (k6() is not among the rules A4
# compares before plan step 9, and no committed lab or matrix run is of the allowance form). Writes
# docs/evidence/T-12b/step7b/{red,green,mutants,calibration,a4}.txt; every child runs under env -i with PATH and TMPDIR
# only (TMPDIR is build/t12b/step7b-rec/tmp; the broad test run also HOME). The repository's path is written `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step7b_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step7b
SCR=build/t12b/step7b-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/mut" "${SCR:?}/v7-clone" "${SCR:?}/a4"
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_k6.py
TESTS=("$TEST" tests/host/test_t12_independence.py)
RED=("$TEST" tests/host/sim_section_t12b_host.c tests/host/test_t12_independence.py)
STEP=(checker8/rules.py checker8/compliance.py docs/checker-rules-v8.md tests/host/sim_section_t12b_host.c
      "${TESTS[@]}")
[ -f checker8/compliance.py ] || { echo "step7b_record: the working tree has no checker8/compliance.py" >&2; exit 1; }
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step7b_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
for f in "${STEP[@]}"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step7b_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step7b_record: $f differs from its staged copy" >&2; exit 1; }
done
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover -t tests/host
    -s tests/host -v -p)
keep() { grep -E '\.\.\. |^Ran |^OK|^FAILED|^(FAIL|ERROR): |^AssertionError|Error: T12|^[A-Za-z]+Error: '; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone_with() {   # clone_with <folder> <file>...: a clone of HEAD with the files copied in from the tree and staged
  local d=$1 f; shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$d" || return 1
  for f in "$@"; do cp -- "$f" "$d/$f" || return 1; done
  env -i PATH=/usr/bin:/bin git -C "$d" add -- "$@"
}

clone_with "$SCR/red" "${RED[@]}" || { echo "step7b_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 7 (K6) red: a clone of HEAD $HEAD_SHA (checker8/rules.py as it was, no checker8/compliance.py)"
  echo "# with the step's test files copied in and staged"
  (cd "$SCR/red" && hashes checker8/rules.py "${RED[@]}"; ls checker8/compliance.py 2>&1)
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  for f in "${TESTS[@]}"; do
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest"
    echo "#   discover -t tests/host -s tests/host -v -p ${f#tests/host/})"
    (cd "$SCR/red" && "${UT[@]}" "${f#tests/host/}" 2>&1 | keep)
  done
} > "$OUT/red.txt"
{
  echo "# T-12b step 7 (K6) green: the working tree at HEAD $HEAD_SHA with the change"
  hashes "${STEP[@]}"
  for f in "${TESTS[@]}"; do
    echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest discover"
    echo "#   -t tests/host -s tests/host -v -p ${f#tests/host/}"
    "${UT[@]}" "${f#tests/host/}" 2>&1 | keep
  done
  echo "# every test file of T-12 and T-12b (tests/host/test_t12*.py, this step's among them), found by discovery from"
  echo "# tests/host so that their helpers import as in the suite (HOME set as the suite sets it):"
  echo "# env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest discover"
  echo "#   -s tests/host -p 'test_t12*.py'"
  env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover \
    -s tests/host -p 'test_t12*.py' 2>&1 | grep -E '^Ran |^OK|^FAILED|^(FAIL|ERROR): '
} > "$OUT/green.txt"

clone_with "$SCR/mut" "${STEP[@]}" || { echo "step7b_record: the mutants' clone failed" >&2; exit 1; }
{
  echo "# T-12b step 7 (K6) mutants: a clone of HEAD $HEAD_SHA with the step's files copied in and staged"
  (cd "$SCR/mut" && hashes "${STEP[@]}")
  hashes docs/evidence/T-12b/step7b_mutants.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step7b_mutants.py <clone> <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step7b_mutants.py "$SCR/mut" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"

{
  echo "# T-12b step 7 (K6) calibration list: remade at HEAD $HEAD_SHA with the change in the working tree"
  hashes docs/evidence/T-12b/calibration_list.py docs/evidence/T-12b/calibration.txt
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py $SCR/calibration.txt"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py "$SCR/calibration.txt" 2>&1
  echo "exit=$?"
  [ -s "$SCR/calibration.txt" ] && [ -s docs/evidence/T-12b/calibration.txt ] || echo "CAL_SAME=NO (a file is empty)"
  echo "# remade sha256 $(sha256sum "$SCR/calibration.txt" | cut -c1-64), $(wc -c < "$SCR/calibration.txt") bytes"
  if cmp -s <(grep -v '^#' "$SCR/calibration.txt") <(grep -v '^#' docs/evidence/T-12b/calibration.txt); then
    echo "CAL_ROWS_SAME=YES ($(grep -c -v '^#' "$SCR/calibration.txt") lines)"; else echo "CAL_ROWS_SAME=NO"; fi
  echo "# header lines that differ (< remade, > committed):"
  diff <(grep '^#' "$SCR/calibration.txt") <(grep '^#' docs/evidence/T-12b/calibration.txt) | grep -E '^[<>]'
  for f in checker8/thresholds.json docs/spec-v1.md; do
    echo "# $f: $(git log --format='%h' -3 -- "$f" | tr '\n' ' ')(newest first); sha256 at each:"
    for c in $(git log --format=%h -3 -- "$f"); do echo "#   $c $(git show "$c:$f" | sha256sum | cut -c1-64)"; done
  done
} > "$OUT/calibration.txt"

env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/v7-clone" checkout -q --detach checker-v7 ||
  { echo "step7b_record: the checker-v7 clone failed" >&2; exit 1; }
{
  me=docs/evidence/T-12b/step7b_record.sh
  echo "# T-12b step 7 (K6) A4: checker-v8-pre in the working tree at HEAD $HEAD_SHA with the change;"
  echo "# checker-v7 from the clone at checker-v7 ($(git rev-parse 'checker-v7^{commit}'))"
  echo "# script $me sha256 $(sha256sum "$me" | cut -c1-64)"
  hashes docs/evidence/T-12/a4_compare.py checker8/check.py checker8/compliance.py checker8/doubts.py \
    checker8/evidence_in.py checker8/gates.py \
    checker8/geometry.py checker8/rules.py checker8/report.py checker8/thresholds.json host/a6_forms8.py \
    host/evidence8.py host/evidence.py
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
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/mutants.txt" "$OUT/calibration.txt" "$OUT/a4.txt"
for f in red green; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
tail -2 "$OUT/mutants.txt"
grep -E '^CAL_ROWS_SAME|^exit=' "$OUT/calibration.txt"
grep -E '^(DIFF|exit=)' "$OUT/a4.txt"
