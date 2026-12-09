#!/bin/bash
# step1b_record.sh: throwaway (T-12b step 1b, NEXT 115 item 2; R393 items 1-3, R394 item 1, R395 items 1-3): the
# input-check fixes of checker8/ and host/a6_forms8.py, red then green.
#   timeout 3600 bash --norc docs/evidence/T-12b/step1b_record.sh
# Red: a clone of HEAD (checker8/ and host/a6_forms8.py as T-12 left them) in build/t12b/step1b-rec/red, with this
# step's tests/host/test_t12b_inputs.py and tests/host/test_t12_readers.py copied in and staged there (tests list
# files with git). Green: the working tree with the fixes. Readers (information): a clone of HEAD with the fixed
# checker8/rules.py, checker8/evidence_in.py and host/a6_forms8.py copied in and HEAD's own test_t12_readers.py: the
# one case R395 item 1 refuses (a host-made F7 row with no HOG line), the reason this step gives that case's row the
# runner's HOG line and the hog's record. Writes docs/evidence/T-12b/step1b/{red,green,readers-old}.txt. Every child
# runs under env -i with PATH and TMPDIR only (TMPDIR is build/t12b/step1b-rec/tmp); the test harness builds
# tests/host/sim_section2d_host.c with gcc afresh in its own temporary folder on every run. The repository's absolute
# path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step1b_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step1b
SCR=build/t12b/step1b-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/readers"
HEAD_SHA=$(git rev-parse HEAD)
FIXED=(checker8/rules.py checker8/evidence_in.py host/a6_forms8.py)
TESTS=(tests/host/test_t12b_inputs.py tests/host/test_t12_readers.py)
grep -q '^def f6_problem(row):' checker8/rules.py ||
  { echo "step1b_record: the working tree's checker8/rules.py has no fix" >&2; exit 1; }
clone() {   # clone <folder>: HEAD, detached
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$1" || return 1
  env -i PATH=/usr/bin:/bin git -C "$1" checkout -q --detach "$HEAD_SHA"
}
clone "$SCR/red" || { echo "step1b_record: the red clone failed" >&2; exit 1; }
clone "$SCR/readers" || { echo "step1b_record: the readers clone failed" >&2; exit 1; }
if grep -q '^def f6_problem(row):' "$SCR/red/checker8/rules.py"; then
  echo "step1b_record: HEAD's checker8/rules.py already has the fix" >&2; exit 1
fi
for f in "${TESTS[@]}"; do cp -- "$f" "$SCR/red/$f"; done
env -i PATH=/usr/bin:/bin git -C "$SCR/red" add -- "${TESTS[@]}" ||
  { echo "step1b_record: git add in the red clone failed" >&2; exit 1; }
for f in "${FIXED[@]}"; do cp -- "$f" "$SCR/readers/$f"; done
hashes() {   # hashes <root> <file>...: one "sha256  path" line per file
  local root=$1; shift
  for f in "$@"; do echo "#   $(sha256sum "$root/$f" | cut -c1-64)  $f"; done
}
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover
    -t tests/host -s tests/host -v -p)
tools() {
  local me=docs/evidence/T-12b/step1b_record.sh
  echo "# script $me sha256 $(sha256sum "$me" | cut -c1-64)"
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -n 1)"
}
{
  echo "# T-12b step 1b red: a clone of HEAD $HEAD_SHA with this step's tests copied in and staged"
  tools
  echo "# inputs (sha256):"
  hashes "$SCR/red" "${FIXED[@]}" "${TESTS[@]}"
  echo "# (cd build/t12b/step1b-rec/red && ${UT[*]} test_t12b_inputs.py)"
  (cd "$SCR/red" && "${UT[@]}" test_t12b_inputs.py 2>&1)
  echo "exit=$?"
  echo "# (cd build/t12b/step1b-rec/red && ${UT[*]} test_t12_readers.py)"
  (cd "$SCR/red" && "${UT[@]}" test_t12_readers.py 2>&1)
  echo "exit=$?"
} > "$OUT/red.txt"
{
  echo "# T-12b step 1b green: the working tree at HEAD $HEAD_SHA with the fixes"
  tools
  echo "# inputs (sha256):"
  hashes . "${FIXED[@]}" "${TESTS[@]}"
  echo "# ${UT[*]} test_t12b_inputs.py"
  "${UT[@]}" test_t12b_inputs.py 2>&1
  echo "exit=$?"
  echo "# ${UT[*]} 'test_t12_*.py'   (every T-12 test file: rules with EXPECTED.txt, readers, and the rest)"
  "${UT[@]}" 'test_t12_*.py' 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
{
  echo "# T-12b step 1b, information: a clone of HEAD $HEAD_SHA with the fixed files copied in and HEAD's own"
  echo "# tests/host/test_t12_readers.py"
  tools
  echo "# inputs (sha256):"
  hashes "$SCR/readers" "${FIXED[@]}" tests/host/test_t12_readers.py
  echo "# (cd build/t12b/step1b-rec/readers && ${UT[*]} test_t12_readers.py)"
  (cd "$SCR/readers" && "${UT[@]}" test_t12_readers.py 2>&1)
  echo "exit=$?"
} > "$OUT/readers-old.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/readers-old.txt"
for f in red green readers-old; do
  echo "== $OUT/$f.txt"
  grep -E '^(FAIL:|ERROR:|Ran |OK|FAILED|exit=)' "$OUT/$f.txt" | sed -E 's/ \(test_[a-z0-9_]+\.[A-Za-z0-9_.]+\)$//'
done
