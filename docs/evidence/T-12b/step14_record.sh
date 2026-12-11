#!/bin/bash
# step14_record.sh: T-12b plan step 14 up to its stop (NEXT 124 item 2; R401 items 1 and 2; R394 item 14; R396 item 4;
# R388 item 2). Run from the repository root with the step's files staged:
#   timeout 3600 bash --norc docs/evidence/T-12b/step14_record.sh
# Red 1 (red-lists): a clone of HEAD with the step's new target files copied in and staged (the two mutants and the six
#   block C scenarios) and the grammar tests as HEAD has them: tests/host/test_t11b_grammar.py and
#   test_t11b_unchanged.py must fail on the four allowance files the lists do not name (G3-allowance, A7-left-out).
# Red 2 (red-mu): a clone of HEAD with tests/host/test_t12b_mutants.py copied in and staged, without the mutants'
#   folder: every test must fail, each with its tag.
# Green: the working tree, the three test files.
# The try: docs/evidence/T-12b/try-t12b-c.sh (its record docs/evidence/T-12b/step14/try-build-t12b-c.txt is removed
#   first: this step's own output, never committed before this run).
# The blocks: the sha256 of block C's files, for the lead's list.
# Calibration (R398 item 2): calibration_list.py remade and its rows compared with the committed list; cal_inputs.py.
# Writes docs/evidence/T-12b/step14/{red-lists,red-mu,green,try-t12b-c,blocks,calibration}.txt; every test runs under env -i with
# PATH, HOME, LANG and a TMPDIR under build/t12b/step14-rec/. The repository's path is written `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step14_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step14
SCR=build/t12b/step14-rec
TMPD="$PWD/$SCR/tmp"
rm -rf -- "${SCR:?}/red-lists" "${SCR:?}/red-mu" "${SCR:?}/cal" "${SCR:?}/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
NEWT=(target/tests/mutants-t12b/quit_after_speed.c target/tests/mutants-t12b/standstill.c)
for s in lb-d0 lb-d30 lb-d60 lb-d100 qs-2d f7-person; do NEWT+=("target/tests/fixtures-t12b/$s.scn"); done
TESTS=(tests/host/test_t11b_grammar.py tests/host/test_t11b_unchanged.py tests/host/test_t12b_mutants.py)
BLOCKC=(docs/evidence/T-12b/block-t12b-c.sh docs/evidence/T-12b/t12b-c-run.sh docs/evidence/T-12b/build-t12b-c.sh
        docs/evidence/T-12b/t12b_c_autorun.sh)
EV=("${NEWT[@]}" "${TESTS[@]}" "${BLOCKC[@]}" docs/evidence/T-12b/try-t12b-c.sh docs/evidence/T-12b/step14_record.sh
    docs/evidence/T-12b/step14/sdp_stand_in_c.py docs/evidence/T-12b/step14/guest_stand_in_c.py)
for f in "${EV[@]}"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step14_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step14_record: $f differs from its staged copy" >&2; exit 1; }
done
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone_with() {   # clone_with <folder> <file>...: a clone of HEAD with the files copied in from the tree and staged
  local d=$1 f; shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$d" || return 1
  for f in "$@"; do mkdir -p "$d/$(dirname "$f")" && cp -- "$f" "$d/$f" || return 1; done
  env -i PATH=/usr/bin:/bin git -C "$d" add -- "$@"
}
ut() {   # ut <dir> <module>...: unittest -v in <dir>, the repository's path written <repo>
  ( cd "$1" && shift && env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 TMPDIR="$TMPD" \
      timeout 1200 python3 -B -W ignore::ResourceWarning -m unittest -v "$@" < /dev/null 2>&1 )
  local rc=$?
  return $rc
}
repo() { python3 -I -c 'import sys
r = sys.argv[1]
sys.stdout.write(sys.stdin.read().replace(r, "<repo>"))' "$PWD"; }

HEAD_SHA=$(git rev-parse HEAD)
{
  echo "# T-12b step 14 red 1 (red-lists): a clone of HEAD ($HEAD_SHA) with the step's new target files copied in and"
  echo "# staged, and the grammar tests as HEAD has them; wanted: failures on G3-allowance and A7-left-out only"
  hashes "${NEWT[@]}"
  clone_with "$SCR/red-lists" "${NEWT[@]}" || echo "clone failed"
  echo "# (cd <clone> && env -i PATH HOME LANG TMPDIR python3 -B -W ignore::ResourceWarning -m unittest -v tests.host.test_t11b_grammar tests.host.test_t11b_unchanged)"
  ut "$SCR/red-lists" tests.host.test_t11b_grammar tests.host.test_t11b_unchanged
  echo "exit=$?"
} 2>&1 | repo > "$OUT/red-lists.txt"
{
  echo "# T-12b step 14 red 2 (red-mu): a clone of HEAD ($HEAD_SHA) with tests/host/test_t12b_mutants.py copied in and"
  echo "# staged, without target/tests/mutants-t12b/; wanted: every test fails, each with its tag"
  hashes tests/host/test_t12b_mutants.py
  clone_with "$SCR/red-mu" tests/host/test_t12b_mutants.py || echo "clone failed"
  echo "# (cd <clone> && env -i PATH HOME LANG TMPDIR python3 -B -W ignore::ResourceWarning -m unittest -v tests.host.test_t12b_mutants)"
  ut "$SCR/red-mu" tests.host.test_t12b_mutants
  echo "exit=$?"
} 2>&1 | repo > "$OUT/red-mu.txt"
{
  echo "# T-12b step 14 green: the working tree (HEAD $HEAD_SHA with the step's files staged)"
  hashes "${TESTS[@]}" "${NEWT[@]}"
  echo "# env -i PATH HOME LANG TMPDIR python3 -B -W ignore::ResourceWarning -m unittest -v tests.host.test_t11b_grammar tests.host.test_t11b_unchanged tests.host.test_t12b_mutants"
  ut . tests.host.test_t11b_grammar tests.host.test_t11b_unchanged tests.host.test_t12b_mutants
  echo "exit=$?"
} 2>&1 | repo > "$OUT/green.txt"
rm -f -- "$OUT/try-build-t12b-c.txt"
timeout 1500 bash --norc docs/evidence/T-12b/try-t12b-c.sh < /dev/null > "$OUT/try-t12b-c.txt" 2>&1
echo "try exit=$?" >> "$OUT/try-t12b-c.txt"
{
  echo "# T-12b step 14: block C's files (the lead lists block-t12b-c.sh's sha256 in _lead/APPROVED.txt; its # uses:"
  echo "# line names t12b-c-run.sh's)"
  hashes "${BLOCKC[@]}"
  echo "uses_line=$(grep '^# uses:' docs/evidence/T-12b/block-t12b-c.sh)"
  echo "timeout_line=$(grep '^# timeout:' docs/evidence/T-12b/block-t12b-c.sh)"
} > "$OUT/blocks.txt"
{
  echo "# T-12b step 14 calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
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
echo "step14_record: red-lists $(grep -E '^(OK|FAILED)' "$OUT/red-lists.txt" | tail -n 1); red-mu $(grep -E '^(OK|FAILED)' "$OUT/red-mu.txt" | tail -n 1); green $(grep -E '^(OK|FAILED)' "$OUT/green.txt" | tail -n 1); try $(grep '^try-t12b-c: ' "$OUT/try-t12b-c.txt" | tail -n 1); $(grep -E '^(CAL_ROWS_SAME|CAL_INPUTS|INDEX)' "$OUT/calibration.txt" | tr '\n' ' ')"
