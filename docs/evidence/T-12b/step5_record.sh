#!/bin/bash
# step5_record.sh: T-12b plan step 5 (NEXT 117 item 2; plan sections 2.5 and 8 step 5): the timing gate's records.
# Run from the repository root with step 5's change in the working tree and its files staged (tests list files with
# git): timeout 7200 bash --norc docs/evidence/T-12b/step5_record.sh
# Red: a clone of HEAD (checker8/ as it was: no gates.py, no timing_limit_ns) with the step's three test files copied in
# and staged: tests/host/test_t12b_timing.py (new), tests/host/test_t12_thresholds.py (timing_limit_ns expected) and
# tests/host/test_t12_independence.py (gates.py in checker8's file list); each of the new file's tests FAILs, and so do
# the two T-12 checks that name the step's additions. Green: the working tree: the three files pass, then every test
# file of T-12 and T-12b (tests/host/test_t12*.py, by discovery from tests/host, with HOME as the suite sets it).
# Mutants: a clone of HEAD with the step's files copied in and staged; docs/evidence/T-12b/step5_mutants.py seeds each
# change of checker8/gates.py there and runs the new test file. D4.7: docs/evidence/T-12b/step5_d47.py's facts on the
# working tree. A4: docs/evidence/T-12/a4_compare.py unchanged, checker-v8-pre in the working tree against checker-v7
# from a clone at the tag checker-v7: DIFF=0 and DIFF_V7=0 asked (check.py does not call the gate before plan step 9).
# Writes docs/evidence/T-12b/step5/{red,green,mutants,d47,a4}.txt; every child runs under env -i with PATH and TMPDIR
# only (TMPDIR is build/t12b/step5-rec/tmp; the broad test run also HOME). The repository's path is written `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step5_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step5
SCR=build/t12b/step5-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/mut" "${SCR:?}/v7-clone" "${SCR:?}/a4"
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_timing.py
TESTS=("$TEST" tests/host/test_t12_thresholds.py tests/host/test_t12_independence.py)
STEP=(checker8/gates.py checker8/thresholds.json checker8/evidence_in.py docs/checker-rules-v8.md "${TESTS[@]}")
[ -f checker8/gates.py ] || { echo "step5_record: the working tree has no checker8/gates.py" >&2; exit 1; }
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step5_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
for f in "${STEP[@]}"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step5_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step5_record: $f differs from its staged copy" >&2; exit 1; }
done
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover -t tests/host
    -s tests/host -v -p)
keep() { grep -E '\.\.\. |^Ran |^OK|^FAILED|^(FAIL|ERROR): |^AssertionError|Error: T12'; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone_with() {   # clone_with <folder> <file>...: a clone of HEAD with the files copied in from the tree and staged
  local d=$1 f; shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$d" || return 1
  for f in "$@"; do cp -- "$f" "$d/$f" || return 1; done
  env -i PATH=/usr/bin:/bin git -C "$d" add -- "$@"
}

clone_with "$SCR/red" "${TESTS[@]}" || { echo "step5_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 5 red: a clone of HEAD $HEAD_SHA (checker8/ as it was) with the step's three test files copied in"
  echo "# and staged"
  (cd "$SCR/red" && hashes checker8/evidence_in.py checker8/thresholds.json "${TESTS[@]}")
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  for f in "${TESTS[@]}"; do
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest"
    echo "#   discover -t tests/host -s tests/host -v -p ${f#tests/host/})"
    (cd "$SCR/red" && "${UT[@]}" "${f#tests/host/}" 2>&1 | keep)
  done
} > "$OUT/red.txt"
{
  echo "# T-12b step 5 green: the working tree at HEAD $HEAD_SHA with the change"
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

clone_with "$SCR/mut" "${STEP[@]}" || { echo "step5_record: the mutants' clone failed" >&2; exit 1; }
{
  echo "# T-12b step 5 mutants: a clone of HEAD $HEAD_SHA with the step's files copied in and staged"
  (cd "$SCR/mut" && hashes "${STEP[@]}")
  hashes docs/evidence/T-12b/step5_mutants.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step5_mutants.py <clone> <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step5_mutants.py "$SCR/mut" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"

{
  echo "# T-12b step 5 D4.7's four rows: the working tree at HEAD $HEAD_SHA with the change"
  hashes docs/evidence/T-12b/step5_d47.py checker8/gates.py checker8/evidence_in.py checker8/rules.py \
    checker8/thresholds.json
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step5_d47.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step5_d47.py 2>&1
  echo "exit=$?"
} > "$OUT/d47.txt"

env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/v7-clone" checkout -q --detach checker-v7 ||
  { echo "step5_record: the checker-v7 clone failed" >&2; exit 1; }
{
  me=docs/evidence/T-12b/step5_record.sh
  echo "# T-12b step 5 A4: checker-v8-pre in the working tree at HEAD $HEAD_SHA with step 5's change;"
  echo "# checker-v7 from the clone at checker-v7 ($(git rev-parse 'checker-v7^{commit}'))"
  echo "# script $me sha256 $(sha256sum "$me" | cut -c1-64)"
  hashes docs/evidence/T-12/a4_compare.py checker8/check.py checker8/evidence_in.py checker8/gates.py \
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
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/mutants.txt" "$OUT/d47.txt" "$OUT/a4.txt"
for f in red green; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
tail -2 "$OUT/mutants.txt"
grep -E '^(DIFF|exit=)' "$OUT/a4.txt"
