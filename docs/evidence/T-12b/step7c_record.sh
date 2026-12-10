#!/bin/bash
# step7c_record.sh: T-12b plan step 7c, K8 with K3 on F8 rows and R398 item 1 in K6 (NEXT 118 item 2; plan sections
# 2.4, 4 and 8 step 7; D2.8 (a) with R396 items 1-2, R397 items 1-3, R398 item 1): checker8/rules.py's k8(),
# restarted_controller(), k3() on F8 rows, k4() judged from c on and k6()'s attribution; checker8/report.py's K3
# sentences on F8 rows; the rules document; the spec amendment's item 6 (step7c_amend.py).
# Run from the repository root with the change in the working tree and its files staged (tests list files with git):
# timeout 7200 bash --norc docs/evidence/T-12b/step7c_record.sh
# Red: a clone of HEAD (no k8(), K3 `not yet (T-12b: D2.8)` on F8 rows) with the step's test files copied in and
# staged: tests/host/test_t12b_k8.py (new), tests/host/test_t12_rules.py and tests/host/fixtures-t12/EXPECTED.txt
# (f8-after's K3 and the F8 sentences); the red keeps each failure's own line. Green: the working tree: the two test
# files, then every test file of T-12 and T-12b (tests/host/test_t12*.py, by discovery from tests/host, with HOME as
# the suite sets it). Mutants: a clone of HEAD with the step's files copied in and staged;
# docs/evidence/T-12b/step7c_mutants.py seeds each change of checker8/rules.py there and runs the new test file.
# Amendment: docs/evidence/T-12b/step7c_amend_check.py --base HEAD --red on the tree's docs/spec-v1.md. Calibration:
# docs/evidence/T-12b/calibration_list.py remade into the scratch folder (it reads HEAD's blobs) and its rows compared
# with the committed list's; then docs/evidence/T-12b/cal_inputs.py, the list's input hashes against HEAD (R398 item 2),
# with its INDEX lines naming the inputs this step stages changed. A4: docs/evidence/T-12/a4_compare.py unchanged,
# checker-v8-pre in the working tree against checker-v7 from a clone at the tag checker-v7: DIFF=0 and DIFF_V7=0 asked
# (k8() is not among the rules A4 compares before plan step 9; no committed lab or matrix run declares F8). Writes
# docs/evidence/T-12b/step7c/{red,green,mutants,amend,calibration,a4}.txt; every child runs under env -i with PATH and
# TMPDIR only (TMPDIR is build/t12b/step7c-rec/tmp; the broad test run also HOME). The repository's path is `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step7c_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step7c
SCR=build/t12b/step7c-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/mut" "${SCR:?}/v7-clone" "${SCR:?}/a4"
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_k8.py
TESTS=("$TEST" tests/host/test_t12_rules.py)
RED=("$TEST" tests/host/test_t12_rules.py tests/host/fixtures-t12/EXPECTED.txt)
STEP=(checker8/rules.py checker8/report.py docs/checker-rules-v8.md docs/spec-v1.md tests/host/fixtures-t12/EXPECTED.txt
      docs/evidence/T-12b/step7c_amend.py docs/evidence/T-12b/step7c_amend_check.py "${TESTS[@]}")
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step7c_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
for f in "${STEP[@]}" docs/evidence/T-12b/step7c_mutants.py docs/evidence/T-12b/step7c_record.sh; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step7c_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step7c_record: $f differs from its staged copy" >&2; exit 1; }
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

clone_with "$SCR/red" "${RED[@]}" || { echo "step7c_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 7c (K8, K3 on F8 rows) red: a clone of HEAD $HEAD_SHA (checker8 as it was) with the step's test"
  echo "# files copied in and staged"
  (cd "$SCR/red" && hashes checker8/rules.py checker8/report.py "${RED[@]}")
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  for f in "${TESTS[@]}"; do
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest"
    echo "#   discover -t tests/host -s tests/host -v -p ${f#tests/host/})"
    (cd "$SCR/red" && "${UT[@]}" "${f#tests/host/}" 2>&1 | keep)
  done
} > "$OUT/red.txt"
{
  echo "# T-12b step 7c (K8, K3 on F8 rows) green: the working tree at HEAD $HEAD_SHA with the change"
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

clone_with "$SCR/mut" "${STEP[@]}" || { echo "step7c_record: the mutants' clone failed" >&2; exit 1; }
{
  echo "# T-12b step 7c (K8, K3 on F8 rows) mutants: a clone of HEAD $HEAD_SHA with the step's files copied in and staged"
  (cd "$SCR/mut" && hashes "${STEP[@]}")
  hashes docs/evidence/T-12b/step7c_mutants.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step7c_mutants.py <clone> <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step7c_mutants.py "$SCR/mut" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"

{
  echo "# T-12b step 7c spec amendment (R398 item 1): docs/spec-v1.md in the working tree against its blob at HEAD"
  hashes docs/spec-v1.md docs/evidence/T-12b/step7c_amend.py docs/evidence/T-12b/step7c_amend_check.py
  echo "# HEAD:docs/spec-v1.md sha256 $(git show HEAD:docs/spec-v1.md | sha256sum | cut -c1-64)"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step7c_amend_check.py --base HEAD --red"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step7c_amend_check.py --base HEAD --red 2>&1
  echo "exit=$?"
} > "$OUT/amend.txt"

{
  echo "# T-12b step 7c calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
  hashes docs/evidence/T-12b/calibration_list.py docs/evidence/T-12b/calibration.txt
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py $SCR/calibration.txt"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py "$SCR/calibration.txt" 2>&1 | tail -3
  echo "exit=${PIPESTATUS[0]}"
  [ -s "$SCR/calibration.txt" ] && [ -s docs/evidence/T-12b/calibration.txt ] || echo "CAL_ROWS_SAME=NO (a file is empty)"
  echo "# remade sha256 $(sha256sum "$SCR/calibration.txt" | cut -c1-64), $(wc -c < "$SCR/calibration.txt") bytes"
  if cmp -s <(grep -v '^#' "$SCR/calibration.txt") <(grep -v '^#' docs/evidence/T-12b/calibration.txt); then
    echo "CAL_ROWS_SAME=YES ($(grep -c -v '^#' "$SCR/calibration.txt") lines)"; else echo "CAL_ROWS_SAME=NO"; fi
  echo "# R398 item 2: the list's input hashes (the header's, the addendum's in their place) against HEAD; an INDEX"
  echo "# line names an input this step stages with another blob (it moves when the step is committed)"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py 2>&1 | grep -v '^SAME '
  echo "exit=${PIPESTATUS[0]}"
} > "$OUT/calibration.txt"

env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/v7-clone" checkout -q --detach checker-v7 ||
  { echo "step7c_record: the checker-v7 clone failed" >&2; exit 1; }
{
  me=docs/evidence/T-12b/step7c_record.sh
  echo "# T-12b step 7c (K8, K3 on F8 rows) A4: checker-v8-pre in the working tree at HEAD $HEAD_SHA with the change;"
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
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/mutants.txt" "$OUT/amend.txt" "$OUT/calibration.txt" "$OUT/a4.txt"
for f in red green; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
tail -2 "$OUT/mutants.txt"
grep -E '^(STEP7C_AMEND|RED [0-9])' "$OUT/amend.txt"
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"
grep -E '^(DIFF|exit=)' "$OUT/a4.txt"
