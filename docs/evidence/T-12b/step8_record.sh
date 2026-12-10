#!/bin/bash
# step8_record.sh: T-12b plan step 8, the feasibility witness (NEXT 119 item 2; plan sections 3 and 8 step 8; D2.9 (a)
# ruled by R255, D6.7 (c) by R253; R394 items 9-11: Q-W1 (a), Q-W2 (b), Q-W3 (a)), with R399 item 3's addendum to the
# calibration list: checker8/witness.py (new), checker8/plant.py (new, the host model's frozen copy, written by
# docs/evidence/T-12b/step8_plant.py), the rules document's witness section, the independence test's lists.
# Run from the repository root with the change in the working tree and its files staged (tests list files with git):
# timeout 7200 bash --norc docs/evidence/T-12b/step8_record.sh
# Red: a clone of HEAD (no witness, no plant copy) with the step's two test files copied in and staged:
# tests/host/test_t12b_witness.py (new) and tests/host/test_t12_independence.py (its lists name plant.py and
# witness.py). Green: the working tree: the two test files, then every test file of T-12 and T-12b
# (tests/host/test_t12*.py, by discovery from tests/host, with HOME as the suite sets it). Order: suite run 1 (step8)
# failed in test_t12b_witness.py's module setup, because make host-test runs it in one process after
# test_checker_rules.py, which imports checker/rules.py as `rules`; red: a clone of HEAD with the step's files and the
# test file record run 2 used (build/t12b/step8/test_t12b_witness-run2.py, the staged blob of that run), green: the
# tree, each running test_checker_rules then test_t12b_witness in one process. Plant: step8_plant.py --check.
# Facts: docs/evidence/T-12b/step8_facts.py (the walks over the committed sections, the W rows beside the list's
# expected results, the witness on the committed FAIL rows). Mutants: a clone of HEAD with the step's files copied in
# and staged; docs/evidence/T-12b/step8_mutants.py seeds each change there and runs the new test file. Addendum: R399
# item 3's, appended before this record by docs/evidence/T-12b/r399_addendum.py (its output kept in
# build/t12b/step8/r399-run.txt): HEAD's list is a prefix of the tree's (APPEND_ONLY), the lines appended, the script
# refusing a second run. Calibration: calibration_list.py remade into the scratch folder (it reads HEAD's blobs), its
# rows compared with the tree's list; cal_inputs.py, the list's input hashes against HEAD (R398 item 2). A4:
# docs/evidence/T-12/a4_compare.py unchanged, checker-v8-pre in the working tree against checker-v7 from a clone at the
# tag checker-v7 (the witness is not called by check.py before plan step 9: DIFF=0 and DIFF_V7=0 asked). Writes
# docs/evidence/T-12b/step8/{red,green,order,plant,facts,mutants,r399,calibration,a4}.txt; every child runs under
# env -i with PATH and TMPDIR only (TMPDIR is build/t12b/step8-rec/tmp; the broad test run, the order runs and the
# facts also HOME). The repository's path is `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step8_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step8
SCR=build/t12b/step8-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/mut" "${SCR:?}/v7-clone" "${SCR:?}/a4" "${SCR:?}/cal" "${SCR:?}/again" \
  "${SCR:?}/order"
OLD=build/t12b/step8/test_t12b_witness-run2.py
[ "$(sha256sum "$OLD" 2>/dev/null | cut -c1-64)" = b8c341cdf84bb9dfec3119dd04567d98daf593de5bf6540cf4143c51966a6723 ] ||
  { echo "step8_record: $OLD is missing or not record run 2's test file" >&2; exit 1; }
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_witness.py
TESTS=("$TEST" tests/host/test_t12_independence.py)
NEW=(checker8/plant.py checker8/witness.py docs/evidence/T-12b/step8_plant.py)
STEP=("${NEW[@]}" docs/checker-rules-v8.md "${TESTS[@]}")
ADD=docs/evidence/T-12b/r399_addendum.py
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step8_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
for f in "${STEP[@]}" docs/evidence/T-12b/step8_mutants.py docs/evidence/T-12b/step8_facts.py \
         docs/evidence/T-12b/step8_record.sh "$ADD" docs/evidence/T-12b/calibration.txt; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step8_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step8_record: $f differs from its staged copy" >&2; exit 1; }
done
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover -t tests/host
    -s tests/host -v -p)
keep() { grep -E '\.\.\. |^Ran |^OK|^FAILED|^(FAIL|ERROR): |^AssertionError|Error: T12|^[A-Za-z]+Error: '; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone_with() {   # clone_with <folder> <file>...: a clone of HEAD with the files copied in from the tree and staged
  local d=$1 f; shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$d" || return 1
  for f in "$@"; do mkdir -p "$d/$(dirname "$f")" && cp -- "$f" "$d/$f" || return 1; done
  env -i PATH=/usr/bin:/bin git -C "$d" add -- "$@"
}

clone_with "$SCR/red" "${TESTS[@]}" || { echo "step8_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 8 (the feasibility witness) red: a clone of HEAD $HEAD_SHA (no checker8/witness.py, no"
  echo "# checker8/plant.py) with the step's test files copied in and staged"
  (cd "$SCR/red" && hashes "${TESTS[@]}")
  (cd "$SCR/red" && for f in "${NEW[@]}"; do [ -e "$f" ] && echo "# $f exists" || echo "# $f does not exist"; done)
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  for f in "${TESTS[@]}"; do
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest"
    echo "#   discover -t tests/host -s tests/host -v -p ${f#tests/host/})"
    (cd "$SCR/red" && "${UT[@]}" "${f#tests/host/}" 2>&1 | keep)
  done
} > "$OUT/red.txt"
{
  echo "# T-12b step 8 (the feasibility witness) green: the working tree at HEAD $HEAD_SHA with the change"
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
clone_with "$SCR/order" "${STEP[@]}" && cp -- "$OLD" "$SCR/order/$TEST" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/order" add -- "$TEST" ||
  { echo "step8_record: the order clone failed" >&2; exit 1; }
ORD=(env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest -v
     test_checker_rules test_t12b_witness)
{
  echo "# T-12b step 8, the suite's order: make host-test runs test_checker_rules.py (it imports checker/rules.py as"
  echo "# rules) before test_t12b_witness.py in one process; suite run 1 (step8) failed in the witness test's setup"
  echo "# red: a clone of HEAD $HEAD_SHA with the step's files, the test file the one record run 2 used"
  (cd "$SCR/order" && hashes "$TEST" tests/host/test_checker_rules.py)
  echo "# (cd <clone>/tests/host && env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning"
  echo "#   -m unittest -v test_checker_rules test_t12b_witness)"
  (cd "$SCR/order/tests/host" && "${ORD[@]}" 2>&1 | keep)
  echo "# green: the working tree"
  hashes "$TEST" tests/host/test_checker_rules.py
  echo "# (cd tests/host && env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning"
  echo "#   -m unittest -v test_checker_rules test_t12b_witness)"
  (cd tests/host && "${ORD[@]}" 2>&1 | keep)
} > "$OUT/order.txt"
{
  echo "# T-12b step 8: checker8/plant.py against what docs/evidence/T-12b/step8_plant.py writes from the host model"
  hashes checker8/plant.py docs/evidence/T-12b/step8_plant.py tests/host/sim_model.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step8_plant.py --check"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step8_plant.py --check 2>&1
  echo "exit=$?"
} > "$OUT/plant.txt"
{
  echo "# T-12b step 8 facts: the working tree at HEAD $HEAD_SHA with the change"
  hashes docs/evidence/T-12b/step8_facts.py "$TEST" checker8/witness.py checker8/plant.py
  echo "# env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning"
  echo "#   docs/evidence/T-12b/step8_facts.py"
  env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning \
    docs/evidence/T-12b/step8_facts.py 2>&1
  echo "exit=$?"
} > "$OUT/facts.txt"

clone_with "$SCR/mut" "${STEP[@]}" || { echo "step8_record: the mutants' clone failed" >&2; exit 1; }
{
  echo "# T-12b step 8 (the feasibility witness) mutants: a clone of HEAD $HEAD_SHA with the step's files copied in and"
  echo "# staged"
  (cd "$SCR/mut" && hashes "${STEP[@]}")
  hashes docs/evidence/T-12b/step8_mutants.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step8_mutants.py <clone> <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step8_mutants.py "$SCR/mut" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"

{
  L=docs/evidence/T-12b/calibration.txt
  echo "# T-12b R399 item 3: the calibration list's addendum, appended before this record (NEXT 119 item 2) by"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B $ADD <repo>/build/t12b/step8/r399-tmp"
  hashes "$ADD"
  echo "# its output, as kept in build/t12b/step8/r399-run.txt:"
  sed 's/^/  /' build/t12b/step8/r399-run.txt
  echo "# HEAD:$L sha256 $(git show "HEAD:$L" | sha256sum | cut -c1-64), $(git show "HEAD:$L" | wc -l) lines"
  echo "# the tree's $L sha256 $(sha256sum "$L" | cut -c1-64), $(wc -l < "$L") lines"
  n=$(git show "HEAD:$L" | wc -c)
  if [ "$n" -gt 0 ] && cmp -s <(git show "HEAD:$L") <(head -c "$n" "$L"); then echo "APPEND_ONLY=YES"
  else echo "APPEND_ONLY=NO"; fi
  echo "# the lines appended:"
  tail -c +"$((n + 1))" "$L" | sed 's/^/  /'
  echo "# a second run refuses (the list is no longer HEAD's blob):"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B $ADD <repo>/$SCR/again"
  env -i PATH=/usr/bin:/bin python3 -I -B "$ADD" "$PWD/$SCR/again" 2>&1
  echo "exit=$?"
} > "$OUT/r399.txt"
{
  echo "# T-12b step 8 calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
  hashes docs/evidence/T-12b/calibration_list.py docs/evidence/T-12b/calibration.txt
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py $SCR/cal/calibration.txt"
  mkdir -p "$SCR/cal"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py "$SCR/cal/calibration.txt" 2>&1 |
    tail -3
  echo "exit=${PIPESTATUS[0]}"
  C="$SCR/cal/calibration.txt"
  [ -s "$C" ] && [ -s docs/evidence/T-12b/calibration.txt ] || echo "CAL_ROWS_SAME=NO (a file is empty)"
  echo "# remade sha256 $(sha256sum "$C" | cut -c1-64), $(wc -c < "$C") bytes"
  if cmp -s <(grep -v '^#' "$C") <(grep -v '^#' docs/evidence/T-12b/calibration.txt); then
    echo "CAL_ROWS_SAME=YES ($(grep -c -v '^#' "$C") lines)"; else echo "CAL_ROWS_SAME=NO"; fi
  echo "# R398 item 2: the list's input hashes (the header's, an addendum's in their place) against HEAD; a MOVED line"
  echo "# names an input a commit since the list changed; an INDEX line one this step stages with another blob"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py 2>&1 | grep -v '^SAME '
  echo "exit=${PIPESTATUS[0]}"
} > "$OUT/calibration.txt"

env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/v7-clone" checkout -q --detach checker-v7 ||
  { echo "step8_record: the checker-v7 clone failed" >&2; exit 1; }
{
  me=docs/evidence/T-12b/step8_record.sh
  echo "# T-12b step 8 (the feasibility witness) A4: checker-v8-pre in the working tree at HEAD $HEAD_SHA with the"
  echo "# change; checker-v7 from the clone at checker-v7 ($(git rev-parse 'checker-v7^{commit}'))"
  echo "# script $me sha256 $(sha256sum "$me" | cut -c1-64)"
  hashes docs/evidence/T-12/a4_compare.py checker8/check.py checker8/compliance.py checker8/doubts.py \
    checker8/evidence_in.py checker8/gates.py checker8/geometry.py checker8/plant.py checker8/rules.py \
    checker8/report.py checker8/thresholds.json checker8/witness.py host/a6_forms8.py host/evidence8.py \
    host/evidence.py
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
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/order.txt" "$OUT/plant.txt" "$OUT/facts.txt" "$OUT/mutants.txt" \
  "$OUT/r399.txt" "$OUT/calibration.txt" "$OUT/a4.txt"
for f in red green order; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
grep -E '^(PLANT_COPY|exit=)' "$OUT/plant.txt"
grep -E '^(RUNS rows|EXCERPTS files|ROW [a-z(].* expected|FAILROWS|exit=)' "$OUT/facts.txt"
tail -2 "$OUT/mutants.txt"
grep -E '^(APPEND_ONLY|exit=)' "$OUT/r399.txt"
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"
grep -E '^(DIFF|exit=)' "$OUT/a4.txt"
