#!/bin/bash
# step12_record.sh: T-12b plan step 12, the lab-side reader (NEXT 122 item 2; plan sections 5 and 8 step 12; R394
# item 3 = Q-L1 (a); R385 item 17): target/include/sim_trace_read.h reads the T-07 form in 1D and refuses a 2D and an
# allowance section by name; tests/host/trace_read_host.c prints what it reads; tests/host/test_t12b_trace_read.py.
# Run from the repository root with the change in the working tree and its files staged (tests list files with git):
# timeout 7200 bash --norc docs/evidence/T-12b/step12_record.sh
# Pins: docs/evidence/T-12b/step12_pins.py at HEAD (the listing plan section 5 asks for before step 12). Red: a clone of
# HEAD with the new test file copied in and staged (HEAD's reader and harness). Green: the working tree: the new test,
# the reader's other tests (tests/host/test_fixtures.py, test_lab_judge.py), the independence tests that name the
# reader, and every test file of T-12 and T-12b. Same: step12_same.py with HEAD's harness (built in the red clone) and
# the tree's, on every simd section of every committed serial log and excerpt. Mutants: a clone of HEAD with the step's
# files copied in and staged; step12_mutants.py seeds each change there. Calibration: calibration_list.py remade, its
# rows compared with the tree's list; cal_inputs.py (R398 item 2). Writes docs/evidence/T-12b/step12/{pins,red,green,
# same,mutants,calibration}.txt; every child runs under env -i with PATH and TMPDIR (TMPDIR under
# build/t12b/step12-rec/; the broad test run also HOME). The repository's path is `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step12_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step12
SCR=build/t12b/step12-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/mut" "${SCR:?}/cal" "${SCR:?}/same" "${SCR:?}/exe"
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_trace_read.py
TESTS=("$TEST")
CODE=(target/include/sim_trace_read.h tests/host/trace_read_host.c)
STEP=("${CODE[@]}" "${TESTS[@]}")
EV=(docs/evidence/T-12b/step12_pins.py docs/evidence/T-12b/step12_same.py docs/evidence/T-12b/step12_mutants.py
    docs/evidence/T-12b/step12_record.sh)
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step12_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
for f in "${STEP[@]}" "${EV[@]}"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step12_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step12_record: $f differs from its staged copy" >&2; exit 1; }
done
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover -t tests/host
    -s tests/host -v -p)
CC=(env -i PATH=/usr/bin:/bin gcc -std=c11 -O2 -Wall -Wextra -Werror)
keep() { grep -E '\.\.\. |^Ran |^OK|^FAILED|^(FAIL|ERROR): |^AssertionError|Error: T12|^[A-Za-z]+Error: '; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone_with() {   # clone_with <folder> <file>...: a clone of HEAD with the files copied in from the tree and staged
  local d=$1 f; shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$d" || return 1
  for f in "$@"; do mkdir -p "$d/$(dirname "$f")" && cp -- "$f" "$d/$f" || return 1; done
  env -i PATH=/usr/bin:/bin git -C "$d" add -- "$@"
}

{
  echo "# T-12b step 12: every line of a test, tool, target file or ruling that names the lab-side readers, their"
  echo "# harnesses or the reader's printed texts, listed from git's tree at HEAD $HEAD_SHA (before the step)"
  hashes docs/evidence/T-12b/step12_pins.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step12_pins.py HEAD"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step12_pins.py HEAD 2>&1
  echo "exit=$?"
} > "$OUT/pins.txt"

clone_with "$SCR/red" "${TESTS[@]}" || { echo "step12_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 12 red: a clone of HEAD $HEAD_SHA with the step's test file copied in and staged (HEAD's reader"
  echo "# and harness)"
  (cd "$SCR/red" && hashes "${TESTS[@]}" "${CODE[@]}")
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  for f in "${TESTS[@]}"; do
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest"
    echo "#   discover -t tests/host -s tests/host -v -p ${f#tests/host/})"
    (cd "$SCR/red" && "${UT[@]}" "${f#tests/host/}" 2>&1 | keep)
  done
} > "$OUT/red.txt"
{
  echo "# T-12b step 12 green: the working tree at HEAD $HEAD_SHA with the change"
  hashes "${STEP[@]}"
  for f in "${TESTS[@]}" tests/host/test_fixtures.py tests/host/test_lab_judge.py \
           tests/host/test_checker_independence.py; do
    echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest discover"
    echo "#   -t tests/host -s tests/host -v -p ${f#tests/host/}"
    "${UT[@]}" "${f#tests/host/}" 2>&1 | grep -E '^Ran |^OK|^FAILED|^(FAIL|ERROR): '
  done
  echo "# every test file of T-12 and T-12b (tests/host/test_t12*.py, this step's among them), found by discovery from"
  echo "# tests/host so that their helpers import as in the suite (HOME set as the suite sets it):"
  echo "# env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest discover"
  echo "#   -s tests/host -p 'test_t12*.py'"
  env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover \
    -s tests/host -p 'test_t12*.py' 2>&1 | grep -E '^Ran |^OK|^FAILED|^(FAIL|ERROR): '
} > "$OUT/green.txt"
mkdir -p "$SCR/exe"
{
  echo "# T-12b step 12: the reader before and after on every simd section of every committed serial log and excerpt"
  echo "# (git's tree at HEAD $HEAD_SHA). HEAD's harness is the red clone's, the step's the tree's, each built as"
  echo "# env -i PATH=/usr/bin:/bin gcc -std=c11 -O2 -Wall -Wextra -Werror -I <src>/target/include -o <exe>"
  echo "#   <src>/tests/host/trace_read_host.c"
  (cd "$SCR/red" && hashes "${CODE[@]}")
  hashes "${CODE[@]}" docs/evidence/T-12b/step12_same.py
  "${CC[@]}" -I "$SCR/red/target/include" -o "$SCR/exe/head" "$SCR/red/tests/host/trace_read_host.c" &&
    "${CC[@]}" -I target/include -o "$SCR/exe/new" tests/host/trace_read_host.c || echo "BUILD FAILED"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step12_same.py <head-exe> <new-exe> <scratch> HEAD"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step12_same.py "$PWD/$SCR/exe/head" "$PWD/$SCR/exe/new" \
    "$SCR/same" HEAD 2>&1
  echo "exit=$?"
} > "$OUT/same.txt"

clone_with "$SCR/mut" "${STEP[@]}" || { echo "step12_record: the mutants' clone failed" >&2; exit 1; }
{
  echo "# T-12b step 12 mutants: a clone of HEAD $HEAD_SHA with the step's files copied in and staged"
  (cd "$SCR/mut" && hashes "${STEP[@]}")
  hashes docs/evidence/T-12b/step12_mutants.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step12_mutants.py <clone> <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step12_mutants.py "$SCR/mut" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"
{
  echo "# T-12b step 12 calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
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
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    if repo in t:
        with open(f, "w", encoding="utf-8") as h:
            h.write(t.replace(repo, "<repo>"))
' "$OUT"/pins.txt "$OUT"/red.txt "$OUT"/green.txt "$OUT"/same.txt "$OUT"/mutants.txt "$OUT"/calibration.txt
tail -1 "$OUT/pins.txt"
for f in red green; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
grep -E '^TOTAL|^SAME_COMMITTED|^DIFF|^BUILD|^exit=' "$OUT/same.txt"
tail -2 "$OUT/mutants.txt"
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"
